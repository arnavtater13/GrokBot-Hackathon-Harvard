"""SQLite lookups. Every value returned is a row from bridges.sqlite."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

COUNTY_TO_ZONE = {
    "003": "BERKSHIRE",
    "011": "FRANKLIN",
    "017": "MIDDLESEX",
    "025": "SUFFOLK",
}

NBI_ITEMS = {
    "58": "DECK_COND_058",
    "59": "SUPERSTRUCTURE_COND_059",
    "60": "SUBSTRUCTURE_COND_060",
    "61": "CHANNEL_COND_061",
    "62": "CULVERT_COND_062",
}


@dataclass
class NbiRating:
    item: str
    value: str
    nbi_year: str
    inspect_mmyy: str
    structure_number: str


@dataclass
class WorkOrder:
    work_order_id: str
    structure_number: str
    bdept: str
    town: str
    date_opened: str
    work_type: str
    category: str
    crew: str
    status: str
    est_hours: str


@dataclass
class Storm:
    event_id: str
    event_type: str
    zone: str
    location: str
    date: str  # YYYY-MM-DD
    narrative: str


@dataclass
class BridgeRecord:
    structure_number: str
    bdept: str
    town: str
    facility: str
    district: str
    county_code: str
    zone: str
    features: str
    scour: str
    ratings: dict[str, str]
    inspect_mmyy: str
    over_water: bool


@dataclass
class CostItem:
    item_no: str
    description: str
    unit: str
    low_bid_unit: str
    source_pdf: str


def parse_nbi_mmyy(raw: str | None) -> str | None:
    if not raw:
        return None
    digits = "".join(ch for ch in str(raw) if ch.isdigit())
    if len(digits) < 3:
        return None
    if len(digits) == 3:
        month, year = int(digits[0]), int(digits[1:])
    else:
        month, year = int(digits[:-2]), int(digits[-2:])
    if not 1 <= month <= 12:
        return None
    year = 2000 + year if year < 100 else year
    return f"{year:04d}-{month:02d}-01"


def _iso_from_noaa(label: str | None) -> str | None:
    if not label:
        return None
    # 29-JUL-26 15:35:00
    head = label.strip().split()[0]
    try:
        return datetime.strptime(head, "%d-%b-%y").date().isoformat()
    except ValueError:
        return None


class Store:
    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row

    def close(self) -> None:
        self.conn.close()

    def bridge(self, structure_number: str) -> BridgeRecord | None:
        row = self.conn.execute(
            """
            SELECT STRUCTURE_NUMBER_008, TOWN, FACILITY_CARRIED_007,
                   HIGHWAY_DISTRICT_002, COUNTY_CODE_003, FEATURES_DESC_006A,
                   SCOUR_CRITICAL_113, DECK_COND_058, SUPERSTRUCTURE_COND_059,
                   SUBSTRUCTURE_COND_060, CHANNEL_COND_061, CULVERT_COND_062,
                   DATE_OF_INSPECT_090
            FROM derived_bridges
            WHERE STRUCTURE_NUMBER_008 = ?
            """,
            (structure_number,),
        ).fetchone()
        if row is None:
            return None
        ratings = {item: (row[col] or "").strip() for item, col in NBI_ITEMS.items()}
        features = (row["FEATURES_DESC_006A"] or "").strip()
        channel = ratings.get("61", "")
        over_water = channel not in ("", "N") or "WATER" in features.upper()
        district = (row["HIGHWAY_DISTRICT_002"] or "").strip()
        county = (row["COUNTY_CODE_003"] or "").strip()
        return BridgeRecord(
            structure_number=row["STRUCTURE_NUMBER_008"],
            bdept=_bdept(row["STRUCTURE_NUMBER_008"]),
            town=(row["TOWN"] or "").strip(),
            facility=" ".join((row["FACILITY_CARRIED_007"] or "").split()),
            district=district,
            county_code=county,
            zone=COUNTY_TO_ZONE.get(county, ""),
            features=" ".join(features.split()),
            scour=(row["SCOUR_CRITICAL_113"] or "").strip(),
            ratings=ratings,
            inspect_mmyy=(row["DATE_OF_INSPECT_090"] or "").strip(),
            over_water=over_water,
        )

    def bridges(self) -> list[BridgeRecord]:
        rows = self.conn.execute(
            "SELECT STRUCTURE_NUMBER_008 FROM derived_bridges"
        ).fetchall()
        out = []
        for row in rows:
            rec = self.bridge(row["STRUCTURE_NUMBER_008"])
            if rec:
                out.append(rec)
        return out

    def nbi_latest(self, structure_number: str) -> dict[str, NbiRating]:
        row = self.conn.execute(
            """
            SELECT NBI_YEAR, DATE_OF_INSPECT_090, DECK_COND_058,
                   SUPERSTRUCTURE_COND_059, SUBSTRUCTURE_COND_060,
                   CHANNEL_COND_061, CULVERT_COND_062
            FROM derived_rating_history
            WHERE CURRENT_STRUCTURE_NUMBER_008 = ?
            ORDER BY CAST(NBI_YEAR AS INTEGER) DESC
            LIMIT 1
            """,
            (structure_number,),
        ).fetchone()
        if row is None:
            bridge = self.bridge(structure_number)
            if bridge is None:
                return {}
            return {
                item: NbiRating(item, value, "", bridge.inspect_mmyy, structure_number)
                for item, value in bridge.ratings.items()
                if value
            }
        values = {
            "58": row["DECK_COND_058"],
            "59": row["SUPERSTRUCTURE_COND_059"],
            "60": row["SUBSTRUCTURE_COND_060"],
            "61": row["CHANNEL_COND_061"],
            "62": row["CULVERT_COND_062"],
        }
        return {
            item: NbiRating(
                item=item,
                value=(value or "").strip(),
                nbi_year=str(row["NBI_YEAR"]),
                inspect_mmyy=str(row["DATE_OF_INSPECT_090"] or ""),
                structure_number=structure_number,
            )
            for item, value in values.items()
            if value and str(value).strip()
        }

    def work_orders(self, bdept: str | None = None) -> list[WorkOrder]:
        if bdept:
            rows = self.conn.execute(
                "SELECT * FROM simulated_work_orders WHERE BDEPT = ? ORDER BY DATE_OPENED",
                (bdept,),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM simulated_work_orders ORDER BY DATE_OPENED"
            ).fetchall()
        return [_work_order(row) for row in rows]

    def storms(self) -> list[Storm]:
        rows = self.conn.execute(
            """
            SELECT EVENT_ID, EVENT_TYPE, CZ_NAME, BEGIN_LOCATION, BEGIN_DATE_TIME,
                   EVENT_NARRATIVE
            FROM public_storm_events
            WHERE EVENT_TYPE LIKE '%Flood%'
            """
        ).fetchall()
        storms = []
        for row in rows:
            date = _iso_from_noaa(row["BEGIN_DATE_TIME"])
            if not date:
                continue
            storms.append(
                Storm(
                    event_id=str(row["EVENT_ID"]),
                    event_type=row["EVENT_TYPE"],
                    zone=(row["CZ_NAME"] or "").upper(),
                    location=(row["BEGIN_LOCATION"] or "").strip(),
                    date=date,
                    narrative=" ".join((row["EVENT_NARRATIVE"] or "").split()),
                )
            )
        return storms

    def cost(self, like: str) -> CostItem | None:
        row = self.conn.execute(
            """
            SELECT item_no, item_description, unit, low_bid_unit, source_pdf
            FROM derived_unit_costs
            WHERE UPPER(item_description) LIKE ?
            ORDER BY CAST(low_bid_unit AS REAL) ASC
            LIMIT 1
            """,
            (like.upper(),),
        ).fetchone()
        if row is None:
            return None
        return CostItem(
            item_no=str(row["item_no"]),
            description=row["item_description"],
            unit=row["unit"],
            low_bid_unit=str(row["low_bid_unit"]),
            source_pdf=row["source_pdf"],
        )


def _work_order(row: sqlite3.Row) -> WorkOrder:
    return WorkOrder(
        work_order_id=row["WORK_ORDER_ID"],
        structure_number=row["STRUCTURE_NUMBER_008"],
        bdept=row["BDEPT"],
        town=row["TOWN"],
        date_opened=row["DATE_OPENED"] or "",
        work_type=row["WORK_TYPE"] or "",
        category=row["CATEGORY"] or "",
        crew=row["CREW"] or "",
        status=row["STATUS"] or "",
        est_hours=str(row["EST_HOURS"] or ""),
    )


def _bdept(structure_number: str) -> str:
    # B161173HFDOT634 -> B-16-117
    if len(structure_number) < 6:
        return structure_number
    return f"{structure_number[0]}-{structure_number[1:3]}-{structure_number[3:6]}"
