"""The full agent: report in -> action list out (engineer approves each line).

Run:  python -m agent.pipeline data/docs/SIMULATED_inspection_reports/B-16-117_3HF_Boston_special_2023-12-03.pdf
"""
import json
import sys
from pathlib import Path

from agent import context as ctx
from agent.extract import extract
from agent.llm import ask_json

COMPARE_SYSTEM = """You compare a bridge's current inspection findings with the previous cycle's.
Return ONLY JSON: {"new": [str], "worse": [str], "unchanged": [str], "resolved": [str],
"headline": "one sentence an engineer reads first"}. Use only facts in the two inputs."""


def _cost(keyword: str):
    df = ctx.unit_costs(keyword or "concrete", limit=3)
    return df.to_dict("records")


def run(report: Path) -> dict:
    meta = ctx.parse_filename(report.name) or {}
    sn = ctx.structure_number(meta["prefix"]) if meta else None

    current = extract(report)
    out = {"report": report.name, "structure_number": sn, "extracted": current}

    if sn:
        out["bridge"] = ctx.bridge_info(sn)
        out["rating_history"] = ctx.rating_history(sn).tail(10).to_dict("records")
        floods = ctx.floods_near(sn, meta["date"])
        out["floods_last_year"] = floods[["CZ_NAME", "BEGIN_DATE_TIME", "km"]].head(10).to_dict("records")
        out["open_work_orders"] = ctx.open_work_orders(sn).to_dict("records")

    prior = ctx.prior_report(report)
    if prior:
        previous = extract(prior)
        out["prior_report"] = prior.name
        out["comparison"] = ask_json(
            COMPARE_SYSTEM,
            f"PREVIOUS ({prior.name}):\n{json.dumps(previous)}\n\nCURRENT ({report.name}):\n{json.dumps(current)}",
        )

    # one action per finding, with real bid prices attached
    out["actions"] = [
        {**f, "price_refs": _cost(f.get("cost_keyword", "")), "status": "pending"}
        for f in current.get("findings", [])
    ]
    out["crews"] = ctx.crews().to_dict("records")
    return out


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), indent=2, default=str))
