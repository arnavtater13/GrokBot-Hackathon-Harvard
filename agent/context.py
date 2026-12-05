"""SQLite lookups for the 200-bridge packet. Loaded once per batch or app session."""

from __future__ import annotations

import math
import sqlite3
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FLOOD_TYPES = ("Flood", "Flash Flood", "Coastal Flood")

RATING_ITEMS = {
    "58": ("DECK_COND_058", "deck"),
    "59": ("SUPERSTRUCTURE_COND_059", "superstructure"),
    "60": ("SUBSTRUCTURE_COND_060", "substructure"),
    "61": ("CHANNEL_COND_061", "channel"),
    "62": ("CULVERT_COND_062", "culvert"),
}

CONDITION_WORD = {
    9: "excellent",
    8: "very good",
    7: "good",
    6: "satisfactory",
    5: "fair",
    4: "poor",
    3: "serious",
    2: "critical",
    1: "imminent failure",
    0: "failed",
}


def default_data_dir() -> Path:
    candidates = [
        ROOT / "data" / "bridges",
        ROOT / "data",
        Path("/agent/repos/Grokathon/data/bridges"),
    ]
    for candidate in candidates:
        if (candidate / "bridges.sqlite").exists():
            return candidate
    raise FileNotFoundError("bridges.sqlite not found. Expected data/bridges.sqlite or data/bridges/bridges.sqlite.")


def nbi_latlon(lat: str, lon: str) -> tuple[float, float] | None:
    """NBI lat is DDMMSSss (8 digits). Lon is DDDMMSSss (9 digits). Longitude is west."""
    lat = str(lat or "").strip().zfill(8)
    lon = str(lon or "").strip().zfill(9)
    if not lat.isdigit() or not lon.isdigit():
        return None
    latitude = (
        int(lat[0:2])
        + int(lat[2:4]) / 60
        + int(lat[4:6]) / 3600
        + int(lat[6:8]) / 360000
    )
    longitude = (
        int(lon[0:3])
        + int(lon[3:5]) / 60
        + int(lon[5:7]) / 3600
        + int(lon[7:9]) / 360000
    )
    return latitude, -longitude


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def parse_noaa_date(value: str) -> str | None:
    """'06-JUN-25 16:30:00' -> '2025-06-06'."""
    if not value:
        return None
    token = value.strip().split()[0]
    try:
        return datetime.strptime(token, "%d-%b-%y").date().isoformat()
    except ValueError:
        return None


def bdept_and_bin(structure_number: str) -> tuple[str, str]:
    """A130200FMMUNNBI -> ('A-13-020', '0FM'). B161173HFDOT634 -> ('B-16-117', '3HF')."""
    sn = structure_number or ""
    if len(sn) < 9:
        return "", ""
    return f"{sn[0]}-{sn[1:3]}-{sn[3:6]}", sn[6:9]


def numeric_rating(value) -> int | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.upper() == "N":
        return None
    try:
        number = int(text)
    except ValueError:
        return None
    if 0 <= number <= 9:
        return number
    return None


def over_water(bridge: dict) -> bool:
    channel = str(bridge.get("CHANNEL_COND_061") or "").strip().upper()
    features = str(bridge.get("FEATURES_DESC_006A") or "").upper()
    scour = str(bridge.get("SCOUR_CRITICAL_113") or "").strip().upper()
    if "WATER" in features:
        return True
    if channel not in {"", "N"}:
        return True
    if scour not in {"", "N"}:
        return True
    return False


class BridgeDB:
    def __init__(self, data_dir: Path | None = None):
        self.data_dir = Path(data_dir) if data_dir else default_data_dir()
        self.db_path = self.data_dir / "bridges.sqlite"
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        self.bridges = {}
        for row in con.execute("SELECT * FROM derived_bridges"):
            bridge = dict(row)
            coords = nbi_latlon(bridge.get("LAT_016"), bridge.get("LONG_017"))
            bridge["latitude"] = coords[0] if coords else None
            bridge["longitude"] = coords[1] if coords else None
            bdept, bin_code = bdept_and_bin(bridge["STRUCTURE_NUMBER_008"])
            bridge["bdept"] = bdept
            bridge["bin"] = bin_code
            self.bridges[bridge["STRUCTURE_NUMBER_008"]] = bridge

        self.by_prefix9: dict[str, list[dict]] = {}
        self.by_prefix6: dict[str, list[dict]] = {}
        for bridge in self.bridges.values():
            sn = bridge["STRUCTURE_NUMBER_008"]
            self.by_prefix9.setdefault(sn[:9], []).append(bridge)
            self.by_prefix6.setdefault(sn[:6], []).append(bridge)

        self.history: dict[str, list[dict]] = {}
        for row in con.execute(
            "SELECT * FROM derived_rating_history ORDER BY CURRENT_STRUCTURE_NUMBER_008, NBI_YEAR"
        ):
            item = dict(row)
            self.history.setdefault(item["CURRENT_STRUCTURE_NUMBER_008"], []).append(item)

        self.work_orders: dict[str, list[dict]] = {}
        for row in con.execute("SELECT * FROM simulated_work_orders"):
            item = dict(row)
            self.work_orders.setdefault(item["STRUCTURE_NUMBER_008"], []).append(item)

        self.crews = [dict(row) for row in con.execute("SELECT * FROM simulated_crews_calendar")]
        self.costs = [dict(row) for row in con.execute("SELECT * FROM derived_unit_costs")]

        self.floods = []
        for row in con.execute(
            """
            SELECT EVENT_ID, EVENT_TYPE, BEGIN_DATE_TIME, BEGIN_LAT, BEGIN_LON,
                   BEGIN_LOCATION, CZ_NAME, FLOOD_CAUSE, EVENT_NARRATIVE
            FROM public_storm_events
            WHERE EVENT_TYPE IN ('Flood', 'Flash Flood', 'Coastal Flood')
            """
        ):
            item = dict(row)
            try:
                item["lat"] = float(item["BEGIN_LAT"])
                item["lon"] = float(item["BEGIN_LON"])
            except (TypeError, ValueError):
                continue
            if item["lat"] == 0 or item["lon"] == 0:
                continue
            item["date"] = parse_noaa_date(item.get("BEGIN_DATE_TIME") or "")
            if not item["date"]:
                continue
            self.floods.append(item)
        con.close()

    def bridge(self, structure_number: str | None) -> dict | None:
        if not structure_number:
            return None
        key = structure_number.replace("-", "").replace(" ", "").upper()
        if key in self.bridges:
            return self.bridges[key]
        if structure_number in self.bridges:
            return self.bridges[structure_number]
        return None

    def match_structure_number(self, text: str) -> str | None:
        """Find a structure number that actually appears in the extracted text."""
        if not text:
            return None
        compact = text.upper().replace("-", "").replace(" ", "")
        hits = [sn for sn in self.bridges if sn in compact]
        if not hits:
            return None
        hits.sort(key=len, reverse=True)
        return hits[0]

    def lookup_bdept(self, bdept: str, bin_code: str | None = None) -> dict | None:
        compact = (bdept or "").replace("-", "").upper()
        if bin_code:
            hits = self.by_prefix9.get(compact + bin_code.upper(), [])
            if len(hits) == 1:
                return hits[0]
        hits = self.by_prefix6.get(compact, [])
        if len(hits) == 1:
            return hits[0]
        return None

    def history_for(self, structure_number: str) -> list[dict]:
        return self.history.get(structure_number, [])

    def orders_for(self, structure_number: str) -> list[dict]:
        return self.work_orders.get(structure_number, [])

    def nearest_floods(self, bridge: dict, since: str = "2021-01-01", limit: int = 5) -> list[dict]:
        if bridge.get("latitude") is None:
            return []
        found = []
        for flood in self.floods:
            if flood["date"] < since:
                continue
            distance = haversine_km(bridge["latitude"], bridge["longitude"], flood["lat"], flood["lon"])
            if distance <= 15:
                found.append({**flood, "distance_km": round(distance, 1)})
        found.sort(key=lambda item: item["date"], reverse=True)
        return found[:limit]
