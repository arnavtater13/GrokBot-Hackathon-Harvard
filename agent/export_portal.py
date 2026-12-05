"""Export flags.json into the exact shape the React portal inbox expects.

Also produces portal_export/costs.json with estimate totals.
Every number traces to a bid item or is left blank with a reason.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from agent.context import BridgeDB
from agent.workorders import preview

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache" / "flags.json"
OUT_DIR = ROOT / "portal_export"
FLAGS_OUT = OUT_DIR / "flags.json"
COSTS_OUT = OUT_DIR / "costs.json"

# Unit aliases that count as a match
UNIT_ALIASES = {
    "LF": {"LF", "FT", "FEET", "FOOT"},
    "FT": {"LF", "FT", "FEET", "FOOT"},
    "SF": {"SF", "SQFT", "SQ FT"},
    "EA": {"EA", "EACH", "LS"},
    "CY": {"CY", "CUYD", "CU YD"},
    "TON": {"TON", "TONS", "T"},
}


def _title(headline: str) -> str:
    prefix = "Flag for review: "
    if headline.startswith(prefix):
        return headline[len(prefix):].strip()
    return headline.strip()


def _map_evidence(ev: dict) -> dict:
    kind_raw = ev.get("type") or ""
    if kind_raw == "report":
        kind = "report_quote"
        source = Path(ev.get("file") or "").name or "report"
        quote = ev.get("quote") or ""
        page = ev.get("page")
    elif kind_raw == "data":
        kind = "data_row"
        source = ev.get("table") or "data"
        quote = ev.get("label") or ev.get("quote") or ""
        page = None
    else:
        kind = kind_raw or "unknown"
        source = ev.get("file") or ev.get("table") or ""
        quote = ev.get("quote") or ev.get("label") or ""
        page = ev.get("page")
    return {"kind": kind, "source": source, "quote": quote, "page": page}


def _normalize_unit(u: str | None) -> str:
    if not u:
        return ""
    return u.upper().strip().replace(".", "")


def _units_match(report_unit: str | None, bid_unit: str | None) -> bool:
    ru = _normalize_unit(report_unit)
    bu = _normalize_unit(bid_unit)
    if not ru or not bu:
        return False
    aliases = UNIT_ALIASES.get(ru, {ru})
    return bu in aliases or ru in UNIT_ALIASES.get(bu, set())


def _estimate(flag: dict, wo: dict) -> tuple[float | None, float | None, str]:
    work = flag.get("work") or {}
    qty = work.get("quantity")
    report_unit = work.get("unit")
    low = wo.get("low_bid_unit")
    avg = wo.get("avg_other_bids_unit")
    bid_unit = wo.get("item_unit") or ""
    bid_item = wo.get("item_description") or ""

    if qty is None or not isinstance(qty, (int, float)):
        return None, None, "no quantity in report"
    if low is None and avg is None:
        return None, None, "no matching bid item"
    if not _units_match(report_unit, bid_unit):
        return None, None, f"report measured {report_unit or 'unknown'}, bid is per {bid_unit or 'unknown'}"

    est_low = round(qty * low, 2) if low is not None else None
    est_high = round(qty * avg, 2) if avg is not None else None
    note = f"{qty} {report_unit} × 2026 {bid_item[:40]} ({bid_unit})"
    return est_low, est_high, note


def export() -> tuple[list[dict], dict]:
    data = json.loads(CACHE.read_text())
    flags = data.get("flags") or []
    db = BridgeDB()

    rows = []
    by_district = defaultdict(lambda: {"low": 0.0, "high": 0.0, "count": 0})
    by_urgency = defaultdict(lambda: {"low": 0.0, "high": 0.0, "count": 0})
    no_estimate = 0

    for flag in flags:
        try:
            wo = preview(flag, db)
        except Exception:
            wo = {}

        est_low, est_high, est_note = _estimate(flag, wo)
        if est_low is None and est_high is None:
            no_estimate += 1

        urgency = None
        for ev in flag.get("evidence") or []:
            if ev.get("coded_urgency"):
                urgency = ev["coded_urgency"]
                break
        urgency = urgency or "Unknown"

        mapped = {
            "id": flag.get("id"),
            "check": flag.get("check_type"),
            "rank": flag.get("rank"),
            "bdept": flag.get("bdept"),
            "structure_number": flag.get("bridge_id"),
            "town": flag.get("town"),
            "facility": flag.get("facility"),
            "report_file": flag.get("report_file"),
            "inspection_date": flag.get("report_date"),
            "inspection_type": flag.get("report_kind"),
            "title": _title(flag.get("headline") or ""),
            "summary": (flag.get("work") or {}).get("summary") or flag.get("headline"),
            "suggested_action": wo.get("scope") or "Review and decide",
            "bid_item": wo.get("item_description") or "",
            "bid_price": wo.get("low_bid_unit"),
            "bid_source": wo.get("source_pdf") or wo.get("project_id") or "",
            "suggested_crew": wo.get("crew") or "",
            "district": flag.get("district"),
            "status": "open",
            "evidence": [_map_evidence(e) for e in (flag.get("evidence") or [])],
            "estimate_low": est_low,
            "estimate_high": est_high,
            "estimate_note": est_note,
        }
        rows.append(mapped)

        dist = flag.get("district") or "Unknown"
        if est_low is not None:
            by_district[dist]["low"] += est_low
            by_district[dist]["count"] += 1
        if est_high is not None:
            by_district[dist]["high"] += est_high
        if est_low is not None or est_high is not None:
            by_urgency[urgency]["low"] += est_low or 0
            by_urgency[urgency]["high"] += est_high or 0
            by_urgency[urgency]["count"] += 1

    rows.sort(key=lambda x: (x.get("rank") is None, x.get("rank") or 9999))

    costs = {
        "by_district": {k: {"estimate_low": round(v["low"], 2), "estimate_high": round(v["high"], 2), "flags_with_estimate": v["count"]} for k, v in by_district.items()},
        "by_urgency": {k: {"estimate_low": round(v["low"], 2), "estimate_high": round(v["high"], 2), "flags_with_estimate": v["count"]} for k, v in by_urgency.items()},
        "flags_with_no_estimate": no_estimate,
        "total_flags": len(rows),
    }
    return rows, costs


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    rows, costs = export()
    FLAGS_OUT.write_text(json.dumps(rows, indent=2))
    COSTS_OUT.write_text(json.dumps(costs, indent=2))
    print(f"Wrote {len(rows)} flags to {FLAGS_OUT}")
    print(f"Wrote costs to {COSTS_OUT}")
    from collections import Counter
    counts = Counter(r["check"] for r in rows)
    for check, n in counts.most_common():
        print(f"  {check}: {n}")
    print(f"Flags with no estimate: {costs['flags_with_no_estimate']}")
    print("By district (low total):")
    for d, v in sorted(costs["by_district"].items()):
        print(f"  {d}: ${v['estimate_low']:,.0f}")


if __name__ == "__main__":
    main()
