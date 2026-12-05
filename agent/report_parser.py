"""Deterministic parser for MassDOT-format inspection reports (the simulated ones use this format).

No LLM: reads the PDF tables directly, so results are exact and auditable.
Real PUBLIC reports use other formats -> use agent/extract.py (Grok) for those.
"""
import re
from datetime import datetime
from pathlib import Path

import pdfplumber


def _clean(s):
    """Strip watermark letters that pdfplumber glues onto cells ('A\\nRailing...' -> 'Railing...')."""
    if s is None:
        return ""
    lines = [ln.strip() for ln in str(s).split("\n")]
    lines = [ln for ln in lines if not re.fullmatch(r"[A-Z\-]", ln)]
    return " ".join(lines).strip()


def parse(path: Path) -> dict | None:
    out = {"file": path.name, "header": {}, "ratings": {}, "deficiencies": [], "pages": 0}
    with pdfplumber.open(path) as pdf:
        out["pages"] = len(pdf.pages)
        for pno, page in enumerate(pdf.pages, 1):
            text = page.extract_text() or ""
            if pno == 1:
                m = re.search(r"\n(SPECIAL.*?INSPECTION|ROUTINE.*?INSPECTION|.*?INSPECTION)\n", text)
                out["header"]["inspection_type"] = m.group(1).strip() if m else ""
            for t in page.extract_tables():
                if not t or not t[0]:
                    continue
                head = [_clean(c) for c in t[0]]
                rows = [[_clean(c) for c in r] for r in t[1:]]
                if head[:2] == ["BR. DEPT. NO.", "B.I.N."] and rows:
                    r = rows[0]
                    out["header"].update(br_dept_no=r[0], bin=r[1], town=r[2].title(), structure_no=r[3])
                    try:
                        out["header"]["date"] = datetime.strptime(r[4], "%b %d, %Y").date().isoformat()
                    except ValueError:
                        out["header"]["date"] = r[4]
                elif head[:3] == ["ITEM", "COMPONENT", "RATING"]:
                    for r in rows:
                        out["ratings"][r[1]] = r[2]
                elif head[:2] == ["#", "COMPONENT / ELEMENT"]:
                    for r in rows:
                        if len(r) < 6 or not r[0].isdigit():
                            continue
                        comp, _, elem = r[1].partition(" / ")
                        out["deficiencies"].append(
                            dict(n=int(r[0]), component=comp.strip(), element=elem.strip(), description=r[2],
                                 qty=r[3], severity=r[4], urgency=r[5], page=pno)
                        )
    if "structure_no" not in out["header"]:
        return None  # not our format (e.g. a real town report) -> use the LLM extractor
    return out


# component name in report -> NBI column
NBI_ITEM = {
    "DECK": "DECK_COND_058",
    "SUPERSTRUCTURE": "SUPERSTRUCTURE_COND_059",
    "SUBSTRUCTURE": "SUBSTRUCTURE_COND_060",
    "CHANNEL & CHANNEL PROTECTION": "CHANNEL_COND_061",
    "CULVERT": "CULVERT_COND_062",
}
# deficiency component prefix -> rated component
COMPONENT_OF = {"DECK": "DECK", "SUPER": "SUPERSTRUCTURE", "SUB": "SUBSTRUCTURE", "CHANNEL": "CHANNEL & CHANNEL PROTECTION"}
