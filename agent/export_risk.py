"""Risk ranking for bridges that have flags.

Score parts are stored so a reviewer can see why a bridge ranks high.
Writes portal_export/bridge_risk.json and prints the top 10.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from agent.context import BridgeDB, numeric_rating

ROOT = Path(__file__).resolve().parent.parent
FLAGS_JSON = ROOT / "portal_export" / "flags.json"
OUT = ROOT / "portal_export" / "bridge_risk.json"


def _lowest_rating(bridge: dict) -> int | None:
    ratings = []
    for col in ("DECK_COND_058", "SUPERSTRUCTURE_COND_059", "SUBSTRUCTURE_COND_060"):
        r = numeric_rating(bridge.get(col))
        if r is not None:
            ratings.append(r)
    return min(ratings) if ratings else None


def compute() -> list[dict]:
    flags = json.loads(FLAGS_JSON.read_text())
    db = BridgeDB()

    by_bridge: dict[str, list[dict]] = defaultdict(list)
    for f in flags:
        sn = f.get("structure_number")
        if sn:
            by_bridge[sn].append(f)

    rows = []
    for sn, flist in by_bridge.items():
        bridge = db.bridge(sn) or {}
        lowest = _lowest_rating(bridge)
        adt = numeric_rating(bridge.get("ADT_029")) or 0
        detour = numeric_rating(bridge.get("DETOUR_KILOS_019")) or 0
        scour = numeric_rating(bridge.get("SCOUR_CRITICAL_113"))
        scour_crit = scour is not None and scour <= 3

        # Score parts (higher = more risk)
        rating_part = (9 - lowest) * 10 if lowest is not None else 0          # 0-90
        traffic_part = min(adt / 1000, 30)                                     # 0-30
        detour_part = min(detour * 2, 20)                                      # 0-20
        scour_part = 25 if scour_crit else 0                                   # 0 or 25
        flag_part = min(len(flist) * 5 + sum((f.get("rank") or 50) for f in flist) / 10, 40)

        score = round(rating_part + traffic_part + detour_part + scour_part + flag_part, 1)

        rows.append({
            "structure_number": sn,
            "bdept": flist[0].get("bdept"),
            "town": flist[0].get("town"),
            "facility": flist[0].get("facility"),
            "district": flist[0].get("district"),
            "open_flags": len(flist),
            "lowest_rating": lowest,
            "adt": adt,
            "detour_kilos": detour,
            "scour_critical": scour,
            "scour_is_critical": scour_crit,
            "score": score,
            "score_parts": {
                "rating": round(rating_part, 1),
                "traffic": round(traffic_part, 1),
                "detour": round(detour_part, 1),
                "scour": scour_part,
                "flags": round(flag_part, 1),
            },
            "flag_ids": [f["id"] for f in flist],
        })

    rows.sort(key=lambda r: r["score"], reverse=True)
    return rows


def main() -> None:
    rows = compute()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(rows, indent=2))
    print(f"Wrote {len(rows)} bridges to {OUT}")
    print("Top 10 by risk score:")
    for i, r in enumerate(rows[:10], 1):
        print(f"  {i}. {r['bdept']} ({r['town']}) score={r['score']}  "
              f"rating={r['lowest_rating']} flags={r['open_flags']} scour={r['scour_critical']}")


if __name__ == "__main__":
    main()
