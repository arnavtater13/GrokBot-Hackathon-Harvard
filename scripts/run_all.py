"""Run every check on every report + the portfolio, write out/flags.json for the app.

  python scripts/run_all.py            # rule checks only (no API key needed, ~1 min)
  python scripts/run_all.py --llm      # also send the real PUBLIC reports to Grok for extraction
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent import checks as C  # noqa: E402
from agent import context as ctx  # noqa: E402
from agent.report_parser import parse  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "out"


def main(use_llm=False):
    docs = ctx.DATA / "docs"
    reports = [r for f in sorted(docs.glob("SIMULATED_inspection_reports*/*.pdf")) if (r := parse(f))]
    print(f"parsed {len(reports)} reports")
    by_bridge = {}
    for r in reports:
        by_bridge.setdefault(r["header"]["structure_no"], []).append(r)

    flags = []
    for r in reports:
        sn = r["header"]["structure_no"]
        hist = ctx.rating_history(sn).rename(columns={"deck": "DECK_COND_058", "super": "SUPERSTRUCTURE_COND_059", "sub": "SUBSTRUCTURE_COND_060"})
        full = ctx.q("SELECT * FROM derived_rating_history WHERE CURRENT_STRUCTURE_NUMBER_008 = ?", (sn,))
        flags += C.severity_vs_handbook(r)
        flags += C.critical_not_immediate(r)
        flags += C.rating_vs_findings(r)
        flags += C.rating_vs_nbi(r, full)
        flags += C.urgent_no_work_order(r, ctx.q("SELECT * FROM simulated_work_orders WHERE STRUCTURE_NUMBER_008 = ?", (sn,)))
        flags += C.special_vs_routine(r, [o for o in by_bridge[sn] if o is not r])
    flags += C.fast_deterioration()
    flags += C.flood_no_followup()
    flags += C.deferred_urgent()

    public = []
    if use_llm:
        from agent.extract import extract
        for f in sorted((docs / "PUBLIC_inspection_reports").glob("*.pdf")):
            try:
                public.append({"file": f.name, "extracted": extract(f)})
                print("extracted", f.name)
            except Exception as e:  # keep going on one bad report
                print("LLM failed on", f.name, e)

    # one flag per id, highest priority first
    seen, uniq = set(), []
    for f in sorted(flags, key=lambda f: -f["priority"]):
        if f["id"] not in seen:
            seen.add(f["id"])
            uniq.append(f)
    OUT.mkdir(exist_ok=True)
    (OUT / "flags.json").write_text(json.dumps({"reports_checked": len(reports), "bridges": 200, "flags": uniq, "public": public},
                                               indent=1, default=str))
    print(f"{len(uniq)} flags ->", OUT / "flags.json")
    print(Counter(f["check"] for f in uniq).most_common())


if __name__ == "__main__":
    main("--llm" in sys.argv)
