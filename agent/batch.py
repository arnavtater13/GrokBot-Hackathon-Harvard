"""Parse every report, run the checks, and write cache/flags.json.

    python -m agent.batch
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import date
from pathlib import Path

from .checks import deferred_urgent, fast_deterioration, flood_no_followup
from .context import BridgeDB, default_data_dir
from .extract import iter_report_files, parse_pdf
from .pipeline import run_report

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "cache"


def _latest(reports: list[dict]) -> dict:
    def key(report: dict) -> str:
        return report.get("inspection_date") or ""
    return sorted(reports, key=key)[-1]


def build(data_dir: Path | None = None) -> dict:
    data_dir = Path(data_dir) if data_dir else default_data_dir()
    db = BridgeDB(data_dir)
    parsed = []
    for path, source, role in iter_report_files(data_dir):
        parsed.append(parse_pdf(path, source, role, db, data_dir))

    by_bridge: dict[str, list[dict]] = defaultdict(list)
    for report in parsed:
        if report.get("structure_number"):
            by_bridge[report["structure_number"]].append(report)

    flags = []
    cleared = []
    notes = []
    primary = [report for report in parsed if report.get("role") == "primary"]

    for report in primary:
        structure = report.get("structure_number")
        bridge = db.bridge(structure) if structure else None
        peers = by_bridge.get(structure, []) if structure else []
        history = db.history_for(structure) if structure else []
        orders = db.orders_for(structure) if structure else []
        reviewed = run_report(report, peers, bridge, history, orders)
        flags.extend(reviewed["flags"])
        notes.extend(reviewed["notes"])

    seen_bridge = set()
    for report in primary:
        structure = report.get("structure_number")
        if not structure or structure in seen_bridge:
            continue
        group = [item for item in by_bridge.get(structure, []) if item.get("role") == "primary"]
        if not group:
            continue
        seen_bridge.add(structure)
        anchor = _latest(group)
        bridge = db.bridge(structure)
        history = db.history_for(structure)
        orders = db.orders_for(structure)
        peers = by_bridge.get(structure, [])
        flags.extend(fast_deterioration(anchor, history))
        floods = db.nearest_floods(bridge) if bridge else []
        outcome = flood_no_followup(anchor, bridge, peers, orders, floods)
        if outcome and outcome.get("kind") == "flag":
            flags.append(outcome["flag"])
        elif outcome and outcome.get("kind") == "cleared":
            cleared.append(outcome)

    bridges_with_flags = {flag["bridge_id"] for flag in flags}
    deferred_seen = set()
    for structure, orders in db.work_orders.items():
        bridge = db.bridge(structure)
        group = [item for item in by_bridge.get(structure, []) if item.get("role") == "primary"]
        anchor = _latest(group) if group else None
        for order in orders:
            flag = deferred_urgent(anchor, order, bridge)
            if not flag or flag["id"] in deferred_seen:
                continue
            deferred_seen.add(flag["id"])
            flags.append(flag)
            bridges_with_flags.add(structure)

    flags.sort(key=lambda flag: (-flag["priority"], flag.get("bdept") or "", flag["check_type"]))
    for index, flag in enumerate(flags, start=1):
        flag["rank"] = index

    summary = _summarize(parsed, flags, cleared)
    payload = {
        "generated_on": date.today().isoformat(),
        "data_dir": str(data_dir),
        "summary": summary,
        "flags": flags,
        "cleared": cleared,
        "notes": notes,
        "reports": [_public_report(report) for report in parsed],
    }
    return payload


def _public_report(report: dict) -> dict:
    """Drop nothing the inbox needs, but don't keep duplicate full-page text twice."""
    return {
        "file": report.get("file"),
        "filename": report.get("filename"),
        "source": report.get("source"),
        "role": report.get("role"),
        "parsed": report.get("parsed"),
        "parse_notes": report.get("parse_notes"),
        "structure_number": report.get("structure_number"),
        "bdept": report.get("bdept"),
        "bin": report.get("bin"),
        "town": report.get("town"),
        "facility": report.get("facility"),
        "district": report.get("district"),
        "inspection_date": report.get("inspection_date"),
        "inspection_type": report.get("inspection_type"),
        "ratings": report.get("ratings"),
        "findings": report.get("findings"),
        "remarks": report.get("remarks"),
        "deficiency_codes": report.get("deficiency_codes"),
    }


def _summarize(reports: list[dict], flags: list[dict], cleared: list[dict]) -> dict:
    primary = [report for report in reports if report.get("role") == "primary"]
    by_type: dict[str, int] = defaultdict(int)
    for flag in flags:
        by_type[flag["check_type"]] += 1
    unparsed = [
        {"file": report.get("filename"), "notes": report.get("parse_notes")}
        for report in primary
        if not report.get("parsed")
    ]
    return {
        "primary_reports": len(primary),
        "prior_reports": sum(1 for report in reports if report.get("role") == "prior"),
        "public_reports": sum(1 for report in primary if report.get("source") == "PUBLIC"),
        "simulated_reports": sum(1 for report in primary if report.get("source") == "SIMULATED"),
        "parsed_primary": sum(1 for report in primary if report.get("parsed")),
        "flags": len(flags),
        "by_type": dict(sorted(by_type.items())),
        "cleared": len(cleared),
        "unparsed": unparsed,
    }


def write_cache(payload: dict) -> Path:
    CACHE.mkdir(exist_ok=True)
    path = CACHE / "flags.json"
    path.write_text(json.dumps(payload, indent=2))
    return path


def verify(payload: dict) -> list[str]:
    """Fail the batch if the three demo stories are not in the real output."""
    problems = []
    flags = payload["flags"]

    def has(bdept: str, check: str, *needles: str) -> bool:
        for flag in flags:
            if flag.get("bdept") != bdept or flag.get("check_type") != check:
                continue
            blob = json.dumps(flag).lower()
            if all(needle.lower() in blob for needle in needles):
                return True
        return False

    if not has("B-03-052", "SEVERITY_MISMATCH", "undermin", "minor", "severe"):
        problems.append("Becket B-03-052 undermining was not flagged as SEVERITY_MISMATCH.")
    if not has("B-16-117", "RATING_CONFLICT", "substructure", "4", "6"):
        problems.append("B-16-117 substructure 4 vs 6 was not flagged as RATING_CONFLICT.")
    ashfield_flood_flags = [
        flag for flag in flags
        if flag.get("bdept") == "A-13-001" and flag.get("check_type") == "FLOOD_NO_FOLLOWUP"
    ]
    ashfield_cleared = [item for item in payload["cleared"] if item.get("bdept") == "A-13-001"]
    if ashfield_flood_flags or not ashfield_cleared:
        problems.append("A-13-001 should be the cleared post-flood example, not a flood flag.")
    public_flags = [flag for flag in flags if flag.get("source") == "PUBLIC"]
    if not public_flags:
        problems.append("No flag is tied to a real PUBLIC report.")
    if not has("A-13-020", "FAST_DETERIORATION", "substructure", "7", "4"):
        problems.append("Public Apple Valley A-13-020 substructure drop 7 to 4 was not flagged.")
    return problems


def main() -> None:
    payload = build()
    path = write_cache(payload)
    summary = payload["summary"]
    print(json.dumps(summary, indent=2))
    print(f"wrote {path}")
    print("\nTop flags:")
    for flag in payload["flags"][:12]:
        print(f"  {flag['priority']:3}  {flag['source'][:3]}  {flag['bdept']:9}  {flag['check_type']:22}  {flag['headline'][:110]}")
    problems = verify(payload)
    if problems:
        print("\nDEMO CHECK FAILED")
        for problem in problems:
            print(" -", problem)
        raise SystemExit(1)
    print("\nDemo checks passed.")


if __name__ == "__main__":
    main()
