"""Turn an inspection PDF into findings. Simulated reports have a structured table.

Public MassDOT forms are read for identity, dates, remarks, and deficiency codes.
Nothing is added that is not in the file. pdftotext (poppler) does the extraction.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .context import BridgeDB, bdept_and_bin

MONTHS = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
}

ELEMENTS = [
    "Beams/girders",
    "Wearing surface",
    "Diaphragms",
    "Abutments",
    "Wingwalls",
    "Bearings",
    "Railing",
    "Joints",
    "Piers",
    "Scour",
    "Channel",
    "Culvert",
    "Sidewalk",
    "Drains",
    "Deck",
    "Curbs",
]

RATING_RE = re.compile(
    r"\b(58|59|60|61|62)\s+(.+?)\s+(\d|N)\s+"
    r"(EXCELLENT|VERY GOOD|GOOD|SATISFACTORY|FAIR|POOR|SERIOUS|CRITICAL|"
    r"NOT APPLICABLE|IMMINENT FAILURE|FAILED)\b"
)
HEADER_RE = re.compile(
    r"([A-Z]-\d{2}-\d{3})\s+([A-Z0-9]{3})\s+([A-Z][A-Z ]*?)\s+"
    r"([A-Z]\d{5}[A-Z0-9]{6,})\s+([A-Z]{3}\s+\d{1,2},\s+\d{4})\s+(\d{2})"
)
TAIL_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s+(LF|SF|EA|CY|TON|FT)\s+"
    r"(Minor|Moderate|Severe|Critical)\s+(Immediate|ASAP|Prioritize|Schedule)\s*$"
)
DATE_RE = re.compile(
    r"\b(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[A-Z]*\.?\s+(\d{1,2}),?\s+(\d{4})\b",
    re.I,
)
CODE_RE = re.compile(r"\b(C-S|C-H|M|S)-(I|A|P)\b")
ISO_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")


def pdftotext(path: Path) -> str:
    try:
        return subprocess.check_output(
            ["pdftotext", "-raw", str(path), "-"],
            text=True,
            errors="replace",
        )
    except FileNotFoundError as exc:
        raise RuntimeError("pdftotext is required (poppler-utils).") from exc


def _clean_page(page: str) -> str:
    kept = []
    for line in page.splitlines():
        text = line.strip()
        if not text:
            continue
        if text in {"SYNTHETIC", "- NO", "T", "A", "REAL", "INSPECTIO", "N"}:
            continue
        if text.startswith("SIMULATED report for the Agents"):
            continue
        if re.fullmatch(r"PAGE\s+\d+", text):
            continue
        kept.append(text)
    return "\n".join(kept)


def _pages(raw: str) -> list[str]:
    return [_clean_page(page) for page in raw.split("\f")]


def _iso_from_header(token: str) -> str | None:
    match = re.match(r"([A-Z]{3})\s+(\d{1,2}),\s+(\d{4})", token.strip())
    if not match:
        return None
    month = MONTHS.get(match.group(1))
    if not month:
        return None
    return f"{int(match.group(3)):04d}-{month:02d}-{int(match.group(2)):02d}"


def _filename_date(path: Path) -> str | None:
    match = ISO_RE.search(path.name)
    return match.group(1) if match else None


def _inspection_type(path: Path, text: str) -> str:
    """Use the report title, not a mention of the word somewhere in the form."""
    name = path.name.lower()
    head = "\n".join(text.splitlines()[:40]).upper()
    if "POST-FLOOD" in head or "POST FLOOD" in head:
        return "post-flood"
    if "_special_" in name or "SPECIAL MEMBER" in head or head.startswith("SPECIAL"):
        return "special"
    if "_routine_" in name or "routine" in name or "ROUTINE INSPECTION" in head:
        return "routine"
    return "inspection"


def _split_element(rest: str) -> tuple[str, str]:
    for element in ELEMENTS:
        if rest.lower().startswith(element.lower()):
            return element, rest[len(element):].strip(" -:")
    parts = rest.split(None, 1)
    if not parts:
        return "", ""
    return parts[0], parts[1] if len(parts) > 1 else ""


def _parse_findings(page_text: str, page_number: int) -> list[dict]:
    if "DEFICIENCY SUMMARY" not in page_text:
        return []
    block = page_text.split("DEFICIENCY SUMMARY", 1)[1]
    block = block.split("\nSeverity:", 1)[0]
    buffer = ""
    findings = []
    for line in block.splitlines():
        line = line.strip()
        if not line or "COMPONENT" in line and "SEVERITY" in line:
            continue
        buffer = f"{buffer} {line}".strip() if buffer else line
        tail = TAIL_RE.search(buffer)
        if not tail:
            continue
        body = buffer[: tail.start()].strip()
        match = re.match(r"^(\d+)\s+([A-Z]+)\s*/\s*(.*)$", body)
        if not match:
            buffer = ""
            continue
        element, description = _split_element(match.group(3).strip())
        findings.append(
            {
                "number": int(match.group(1)),
                "component": match.group(2),
                "element": element,
                "description": description,
                "quantity": float(tail.group(1)) if "." in tail.group(1) else int(tail.group(1)),
                "unit": tail.group(2),
                "severity": tail.group(3),
                "urgency": tail.group(4),
                "page": page_number,
                "quote": description,
            }
        )
        buffer = ""
    return findings


def _parse_ratings(text: str) -> dict:
    section = text.split("DEFICIENCY SUMMARY", 1)[0]
    ratings = {}
    for match in RATING_RE.finditer(section):
        item = match.group(1)
        raw = match.group(3)
        ratings[item] = {
            "component": match.group(2).strip(),
            "rating": None if raw == "N" else int(raw),
            "word": match.group(4).title() if raw != "N" else "Not applicable",
        }
    return ratings


def _remarks(pages: list[str]) -> list[dict]:
    notes = []
    for index, page in enumerate(pages, start=1):
        if "REMARKS" not in page and "BRIDGE ORIENTATION" not in page and "ITEM " not in page:
            continue
        lines = []
        started = False
        for line in page.splitlines():
            if (
                line.startswith(("BRIDGE ORIENTATION", "GENERAL REMARKS", "DECK:", "SUPERSTRUCTURE:", "SUBSTRUCTURE:", "CHANNEL:", "RECOMMENDATIONS"))
                or re.match(r"ITEM \d", line)
            ):
                started = True
            if not started:
                continue
            if line.startswith("RECOMMENDATIONS"):
                break
            if len(line) < 25 and line.isupper():
                continue
            lines.append(line)
        text = " ".join(lines).strip()
        if len(text) >= 40:
            notes.append({"page": index, "text": text[:2500]})
    return notes


def _public_dates(text: str) -> str | None:
    counts: dict[str, int] = {}
    for match in DATE_RE.finditer(text):
        month = MONTHS.get(match.group(1)[:3].upper())
        if not month:
            continue
        iso = f"{int(match.group(3)):04d}-{month:02d}-{int(match.group(2)):02d}"
        if iso < "1990-01-01" or iso > "2030-12-31":
            continue
        counts[iso] = counts.get(iso, 0) + 1
    if not counts:
        return None
    # Repeated header dates are the inspection. Break ties toward the later date.
    ranked = sorted(counts.items(), key=lambda item: (item[1], item[0]), reverse=True)
    top_count = ranked[0][1]
    leaders = [iso for iso, count in ranked if count == top_count]
    return max(leaders)


def _blank(path: Path, source: str, role: str) -> dict:
    return {
        "file": "",
        "filename": path.name,
        "source": source,
        "role": role,
        "parsed": False,
        "parse_notes": [],
        "structure_number": None,
        "bdept": "",
        "bin": "",
        "town": "",
        "facility": "",
        "district": "",
        "inspection_date": _filename_date(path),
        "inspection_type": "inspection",
        "ratings": {},
        "findings": [],
        "remarks": [],
        "deficiency_codes": [],
    }


def parse_pdf(path: Path, source: str, role: str, db: BridgeDB, data_dir: Path) -> dict:
    report = _blank(path, source, role)
    try:
        report["file"] = str(path.relative_to(data_dir))
    except ValueError:
        report["file"] = str(path)
    try:
        raw = pdftotext(path)
    except subprocess.CalledProcessError as exc:
        report["parse_notes"].append(f"pdftotext failed: {exc}")
        return report

    pages = _pages(raw)
    text = "\n".join(pages)
    if not any(
        marker in text
        for marker in (
            "DEFICIENCY SUMMARY",
            "STRUCTURES INSPECTION FIELD REPORT",
            "BRIDGE ORIENTATION",
            "CONDITION RATINGS (NBI",
        )
    ):
        report["parse_notes"].append("This PDF is not an inspection report.")
        return report

    report["inspection_type"] = _inspection_type(path, text)
    report["deficiency_codes"] = sorted(
        {f"{kind}-{urgency}" for kind, urgency in CODE_RE.findall(text)}
    )

    structure = db.match_structure_number(text)
    header = HEADER_RE.search(text)
    if header:
        report["bdept"] = header.group(1)
        report["bin"] = header.group(2)
        report["inspection_date"] = _iso_from_header(header.group(5)) or report["inspection_date"]
        if not structure:
            structure = header.group(4)
    if not structure:
        bdept_match = re.search(r"\b([A-Z]-\d{2}-\d{3})\b", text)
        bin_match = re.search(r"\bBIN\s+([A-Z0-9]{3})\b", text)
        if bdept_match:
            report["bdept"] = bdept_match.group(1)
            found = db.lookup_bdept(report["bdept"], bin_match.group(1) if bin_match else None)
            if found:
                structure = found["STRUCTURE_NUMBER_008"]
    if structure:
        bridge = db.bridge(structure)
        if bridge:
            report["structure_number"] = bridge["STRUCTURE_NUMBER_008"]
            report["bdept"] = bridge["bdept"]
            report["bin"] = bridge["bin"]
            report["town"] = bridge.get("TOWN") or ""
            report["facility"] = (bridge.get("FACILITY_CARRIED_007") or "").strip()
            report["district"] = str(bridge.get("HIGHWAY_DISTRICT_002") or "").zfill(2)
        else:
            report["structure_number"] = structure.replace("-", "")
            bdept, bin_code = bdept_and_bin(report["structure_number"])
            report["bdept"] = report["bdept"] or bdept
            report["bin"] = report["bin"] or bin_code
            report["parse_notes"].append("Structure number is not in the 200-bridge extract.")

    if report["source"] == "PUBLIC" and not header:
        parsed_date = _public_dates(text)
        if parsed_date:
            report["inspection_date"] = parsed_date

    if _filename_date(path) and report["source"] == "SIMULATED":
        report["inspection_date"] = _filename_date(path)

    for index, page in enumerate(pages, start=1):
        found = _parse_findings(page, index)
        if found:
            report["findings"].extend(found)
            break
    report["ratings"] = _parse_ratings(text)
    report["remarks"] = _remarks(pages)
    if report["bdept"] and not report["structure_number"]:
        report["parse_notes"].append(
            f"{report['bdept']} is not in the 200-bridge NBI extract, so inventory checks were skipped."
        )
    report["parsed"] = bool(report["structure_number"] or report["findings"] or report["bdept"])
    if not report["parsed"]:
        report["parse_notes"].append("No bridge identity or deficiency table found.")
    return report


def iter_report_files(data_dir: Path) -> list[tuple[Path, str, str]]:
    groups = [
        (data_dir / "docs" / "SIMULATED_inspection_reports", "SIMULATED", "primary"),
        (data_dir / "docs" / "PUBLIC_inspection_reports", "PUBLIC", "primary"),
        (data_dir / "docs" / "SIMULATED_inspection_reports_prior", "SIMULATED", "prior"),
    ]
    files = []
    for folder, source, role in groups:
        if not folder.exists():
            continue
        for path in sorted(folder.glob("*.pdf")):
            files.append((path, source, role))
    return files
