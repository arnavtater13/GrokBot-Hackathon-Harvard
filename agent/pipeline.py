"""Run every report through the checks. Writes nothing by itself."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from agent.checks import (
    Flag,
    asap_no_work_order,
    attach_prices,
    deferred_urgent,
    flood_no_followup,
    rating_conflict,
    severity_mismatch,
)
from agent.context import Store
from agent.extract import Report, extract_pdf


def discover_reports(root: Path) -> list[Path]:
    folder = root / "data" / "docs" / "SIMULATED_inspection_reports"
    return sorted(folder.glob("*.pdf"))


def run_report(report: Report, peers: list[Report], store: Store) -> list[Flag]:
    bridge = store.bridge(report.structure_number)
    nbi = store.nbi_latest(report.structure_number)
    orders = store.work_orders(report.bdept)
    flags = []
    flags.extend(rating_conflict(report, peers, nbi))
    flags.extend(severity_mismatch(report))
    flags.extend(asap_no_work_order(report, orders))
    for flag in flags:
        if bridge:
            flag.town = bridge.town or flag.town
            flag.facility = bridge.facility
            flag.bdept = bridge.bdept or flag.bdept
            flag.district = bridge.district
    return flags


def run_all(root: str | Path) -> list[Flag]:
    root = Path(root)
    store = Store(root / "data" / "bridges.sqlite")
    reports: list[Report] = []
    for path in discover_reports(root):
        reports.append(extract_pdf(path))
    by_bridge: dict[str, list[Report]] = defaultdict(list)
    by_bdept: dict[str, list[Report]] = defaultdict(list)
    for report in reports:
        by_bridge[report.structure_number].append(report)
        by_bdept[report.bdept].append(report)

    flags: list[Flag] = []
    for report in reports:
        flags.extend(run_report(report, by_bridge[report.structure_number], store))

    orders = store.work_orders()
    towns = {bridge.bdept: bridge.town for bridge in store.bridges()}
    flags.extend(deferred_urgent(orders, towns))

    storms_by_zone: dict[str, list] = defaultdict(list)
    for storm in store.storms():
        storms_by_zone[storm.zone].append(storm)
    orders_by_bdept: dict[str, list] = defaultdict(list)
    for order in orders:
        orders_by_bdept[order.bdept].append(order)
    flags.extend(
        flood_no_followup(storms_by_zone, store.bridges(), by_bdept, orders_by_bdept)
    )
    by_bdept_record = {bridge.bdept: bridge for bridge in store.bridges()}
    for flag in flags:
        bridge = by_bdept_record.get(flag.bdept)
        if not bridge:
            continue
        flag.town = bridge.town or flag.town
        flag.facility = flag.facility or bridge.facility
        flag.district = bridge.district
        flag.structure_number = flag.structure_number or bridge.structure_number
    attach_prices(flags, store)
    store.close()

    seen: set[str] = set()
    unique: list[Flag] = []
    for flag in sorted(flags, key=lambda item: (item.rank, item.bdept, item.inspection_date)):
        if flag.key() in seen:
            continue
        seen.add(flag.key())
        unique.append(flag)
    return unique


def flags_to_json(flags: list[Flag]) -> list[dict]:
    rows = []
    for index, flag in enumerate(flags, start=1):
        rows.append(
            {
                "id": f"F{index:03d}",
                "check": flag.check,
                "rank": flag.rank,
                "bdept": flag.bdept,
                "structure_number": flag.structure_number,
                "town": flag.town,
                "facility": flag.facility,
                "report_file": flag.report_file,
                "inspection_date": flag.inspection_date,
                "inspection_type": flag.inspection_type,
                "title": flag.title,
                "summary": flag.summary,
                "suggested_action": flag.suggested_action,
                "bid_item": flag.bid_item,
                "bid_price": flag.bid_price,
                "bid_source": flag.bid_source,
                "suggested_crew": flag.suggested_crew,
                "district": flag.district,
                "status": "open",
                "evidence": [
                    {
                        "kind": item.kind,
                        "source": item.source,
                        "quote": item.quote,
                        "page": item.page,
                        "detail": item.detail,
                    }
                    for item in flag.evidence
                ],
            }
        )
    return rows


def write_flags(root: str | Path, dest: str | Path) -> list[dict]:
    payload = flags_to_json(run_all(root))
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    import sys

    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    dest = Path(sys.argv[2] if len(sys.argv) > 2 else root / "out" / "flags.json")
    rows = write_flags(root, dest)
    print(f"Wrote {len(rows)} flags to {dest}")
