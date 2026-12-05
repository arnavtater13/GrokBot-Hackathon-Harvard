"""Statewide scale run for the demo line: \"it already runs statewide\".

Scans the 5,311 Massachusetts NBI records in data/stretch/.
History-based checks (fast deterioration) can only run where multi-year
ratings exist (the 200 bridges in derived_rating_history). Current-condition
flags are produced for all bridges.
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

from agent.context import numeric_rating

ROOT = Path(__file__).resolve().parent.parent
STRETCH = ROOT / "data" / "stretch" / "PUBLIC_nbi_massachusetts_full_2025.txt"
OUT = ROOT / "portal_export" / "statewide_summary.json"


def main() -> None:
    flags_by_type = Counter()
    top = []
    scanned = 0

    with STRETCH.open(newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            scanned += 1
            sn = row.get("STRUCTURE_NUMBER_008") or ""
            lowest = None
            for col in ("DECK_COND_058", "SUPERSTRUCTURE_COND_059", "SUBSTRUCTURE_COND_060"):
                r = numeric_rating(row.get(col))
                if r is not None and (lowest is None or r < lowest):
                    lowest = r
            scour = numeric_rating(row.get("SCOUR_CRITICAL_113"))
            adt = numeric_rating(row.get("ADT_029")) or 0

            reasons = []
            if lowest is not None and lowest <= 4:
                reasons.append(f"poor rating {lowest}")
                flags_by_type["POOR_CURRENT_RATING"] += 1
            if scour is not None and scour <= 3:
                reasons.append(f"scour critical {scour}")
                flags_by_type["SCOUR_CRITICAL"] += 1
            if reasons:
                score = (9 - (lowest or 9)) * 10 + (25 if (scour is not None and scour <= 3) else 0) + min(adt / 2000, 20)
                top.append({
                    "structure_number": sn,
                    "facility": row.get("FACILITY_CARRIED_007"),
                    "location": row.get("LOCATION_009"),
                    "lowest_rating": lowest,
                    "scour": scour,
                    "adt": adt,
                    "reasons": reasons,
                    "score": round(score, 1),
                })

    top.sort(key=lambda x: x["score"], reverse=True)
    summary = {
        "bridges_scanned": scanned,
        "flags_by_type": dict(flags_by_type),
        "top_20": top[:20],
        "note": "History-based checks (FAST_DETERIORATION) require multi-year ratings and were limited to the 200 bridges already in derived_rating_history. Current-condition flags above cover all 5,311 MA bridges from the 2025 NBI extract.",
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(summary, indent=2))
    print(f"Scanned {scanned} bridges")
    print("Flags by type:", dict(flags_by_type))
    print("Top 5:")
    for i, t in enumerate(summary["top_20"][:5], 1):
        print(f"  {i}. {t['structure_number']} score={t['score']} {t['reasons']}")


if __name__ == "__main__":
    main()
