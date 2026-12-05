"""Pull structured fields out of a simulated or text-based inspection PDF.

Nothing here is invented. If a field is not on the page, it stays empty.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from pypdf import PdfReader

MONTHS = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
}

ITEM_NAMES = {
    "58": "Deck",
    "59": "Superstructure",
    "60": "Substructure",
    "61": "Channel",
    "62": "Culvert",
}

# Longest first so "Wearing surface" wins over a shorter token.
ELEMENTS = [
    "Wearing surface",
    "Beams/girders",
    "Diaphragms",
    "Abutments",
    "Wingwalls",
    "Bearings",
    "Channel",
    "Railing",
    "Joints",
    "Scour",
    "Piers",
    "Deck",
    "Culvert",
]

RATING_RE = re.compile(
    r"\b(58|59|60|61|62)\s+"
    r"(DECK|SUPERSTRUCTURE|SUBSTRUCTURE|CHANNEL(?:\s*&\s*CHANNEL PROTECTION)?|CULVERT)"
    r"\s+([0-9]|N)\s+([A-Z][A-Z ]*)"
)
HEADER_RE = re.compile(
    r"([A-Z]-\d{2}-\d{3})\s+([0-9A-Z]{3})\s+(.+?)\s+"
    r"([A-Z]\d{5}[0-9A-Z]+)\s+([A-Z]{3}\s+\d{1,2},\s+\d{4})"
)
QTY_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s+(SF|LF|EA|CY|SY|CF|TON|LS)\s+"
    r"(Minor|Moderate|Severe|Critical)\s+"
    r"(Immediate|ASAP|Prioritize|Schedule)\s*$"
)
TYPE_RE = re.compile(
    r"(ROUTINE INSPECTION|SPECIAL MEMBER INSPECTION|SPECIAL \(POST-FLOOD\) INSPECTION|"
    r"SPECIAL INSPECTION|FRACTURE CRITICAL INSPECTION)"
)


@dataclass
class Finding:
    number: int
    component: str
    element: str
    description: str
    quantity: str
    unit: str
    severity: str
    urgency: str
    page: int
    quote: str


@dataclass
class Rating:
    item: str
    name: str
    value: str  # "0"-"9" or "N"
    condition: str
    page: int
    quote: str


@dataclass
class Report:
    path: str
    filename: str
    bdept: str
    bin_code: str
    town_on_report: str
    structure_number: str
    inspection_date: str  # YYYY-MM-DD
    inspection_date_label: str
    inspection_type: str
    pages: list[str] = field(default_factory=list)
    ratings: dict[str, Rating] = field(default_factory=dict)
    findings: list[Finding] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(self.pages)


def parse_report_date(label: str) -> str:
    label = " ".join(label.split())
    month, rest = label.split(" ", 1)
    day, year = rest.replace(",", "").split()
    dt = datetime(int(year), MONTHS[month[:3].upper()], int(day))
    return dt.date().isoformat()


def extract_pdf(path: str | Path) -> Report:
    path = Path(path)
    reader = PdfReader(str(path))
    pages = [(page.extract_text() or "") for page in reader.pages]
    full = "\n".join(pages)

    header = HEADER_RE.search(full.replace("\n", " "))
    if not header:
        raise ValueError(f"No bridge header in {path.name}")
    bdept, bin_code, town, structure, date_label = header.groups()
    type_match = TYPE_RE.search(full)
    inspection_type = type_match.group(1) if type_match else "INSPECTION"

    report = Report(
        path=str(path),
        filename=path.name,
        bdept=bdept,
        bin_code=bin_code,
        town_on_report=" ".join(town.split()),
        structure_number=structure,
        inspection_date=parse_report_date(date_label),
        inspection_date_label=date_label,
        inspection_type=inspection_type,
        pages=pages,
    )

    for page_no, text in enumerate(pages, start=1):
        flat = " ".join(text.split())
        for match in RATING_RE.finditer(flat):
            item, _name, value, condition = match.groups()
            if item in report.ratings:
                continue
            start = max(0, match.start() - 0)
            quote = flat[match.start():match.end()].strip()
            report.ratings[item] = Rating(
                item=item,
                name=ITEM_NAMES[item],
                value=value,
                condition=" ".join(condition.split()),
                page=page_no,
                quote=quote,
            )

    report.findings = _findings(pages)
    return report


def _findings(pages: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    for page_no, text in enumerate(pages, start=1):
        if "DEFICIENCY SUMMARY" not in text:
            continue
        body = text.split("DEFICIENCY SUMMARY", 1)[1]
        body = body.split("Severity:", 1)[0]
        lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
        blocks: list[list[str]] = []
        for line in lines:
            if re.match(r"^\d+\s+[A-Z]{2,}\s*/", line):
                blocks.append([line])
            elif blocks:
                blocks[-1].append(line)
        for block in blocks:
            joined = " ".join(block)
            joined = re.sub(r"\s+", " ", joined).strip()
            qty = QTY_RE.search(joined)
            if not qty:
                continue
            head = joined[: qty.start()].strip()
            head_match = re.match(r"^(\d+)\s+([A-Z]+)\s*/\s*(.+)$", head)
            if not head_match:
                continue
            number = int(head_match.group(1))
            component = head_match.group(2)
            rest = head_match.group(3).strip()
            element, description = _split_element(rest)
            quantity, unit, severity, urgency = qty.groups()
            findings.append(
                Finding(
                    number=number,
                    component=component,
                    element=element,
                    description=description,
                    quantity=quantity,
                    unit=unit,
                    severity=severity,
                    urgency=urgency,
                    page=page_no,
                    quote=joined,
                )
            )
    return findings


def _split_element(rest: str) -> tuple[str, str]:
    for element in ELEMENTS:
        if rest.lower().startswith(element.lower()):
            desc = rest[len(element):].strip(" -:")
            return element, desc or rest
    parts = rest.split(" ", 1)
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], parts[1]
