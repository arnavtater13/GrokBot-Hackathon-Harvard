"""Step 1 of the agent: inspection report PDF -> structured findings (JSON).

Run:  python -m agent.extract data/docs/SIMULATED_inspection_reports/B-16-117_3HF_Boston_special_2023-12-03.pdf
Add --dry-run to see the text + prompt without calling Grok.
"""
import json
import sys
from pathlib import Path

import pdfplumber

SYSTEM = """You are a MassDOT bridge inspection assistant. You read one inspection report and
return ONLY JSON. Never invent findings. Every finding must quote where it came from.

JSON shape:
{
  "bridge": {"br_dept_no": str, "bin": str, "structure_no": str, "town": str, "inspection_date": "YYYY-MM-DD", "inspection_type": str},
  "ratings": {"deck": str, "superstructure": str, "substructure": str, "channel": str, "culvert": str},
  "findings": [
    {"component": str, "element": str, "description": str, "quantity": str, "unit": str,
     "severity": "Minor|Moderate|Severe|Critical", "urgency": "Immediate|ASAP|Prioritize|Schedule",
     "cost_keyword": "one word to search bid prices, e.g. deck, joint, bearing, concrete, steel",
     "source": {"page": int, "quote": "short exact quote from the report"}}
  ],
  "changes_noted_by_inspector": [str],
  "scour_concern": bool
}"""


def pdf_text(path: Path) -> str:
    """Text with page markers so the model can cite pages."""
    out = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            out.append(f"\n=== PAGE {i} ===\n{page.extract_text() or ''}")
    return "".join(out)


def extract(path: Path) -> dict:
    from agent.llm import ask_json

    return ask_json(SYSTEM, f"Report file: {path.name}\n{pdf_text(path)}")


if __name__ == "__main__":
    p = Path(sys.argv[1])
    if "--dry-run" in sys.argv:
        t = pdf_text(p)
        print(t[:3000], f"\n... ({len(t)} chars total)")
    else:
        print(json.dumps(extract(p), indent=2))
