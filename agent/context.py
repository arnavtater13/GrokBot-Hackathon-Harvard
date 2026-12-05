"""Everything the agent looks up in bridges.sqlite. No LLM here, just data.

Join key: STRUCTURE_NUMBER_008 (e.g. B161173HFDOT634).
Reports name the same bridge as BR. DEPT. NO. B-16-117 + BIN 3HF
-> first 9 chars of the structure number are 'B16117' + '3HF'.
"""
import math
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
DB = DATA / "bridges.sqlite"


def db():
    return sqlite3.connect(DB)


def q(sql, params=()):
    with db() as c:
        return pd.read_sql_query(sql, c, params=params)


# ---------- identify the bridge from a report file name ----------
FNAME = re.compile(r"(?P<bdept>[A-Z]-\d{2}-\d{3})_(?P<bin>[0-9A-Z]{3})_.*?_(?P<date>\d{4}-\d{2}-\d{2})")


def parse_filename(name: str) -> dict | None:
    m = FNAME.search(name)
    if not m:
        return None
    d = m.groupdict()
    d["prefix"] = d["bdept"].replace("-", "") + d["bin"]
    return d


def structure_number(prefix: str) -> str | None:
    df = q("SELECT STRUCTURE_NUMBER_008 FROM derived_bridges WHERE STRUCTURE_NUMBER_008 LIKE ?", (prefix + "%",))
    return df.iloc[0, 0] if len(df) else None


# ---------- lookups ----------
def bridge_info(sn: str) -> dict:
    df = q(
        """SELECT STRUCTURE_NUMBER_008, TOWN, FACILITY_CARRIED_007, FEATURES_DESC_006A,
                  YEAR_BUILT_027, ADT_029, DECK_COND_058, SUPERSTRUCTURE_COND_059,
                  SUBSTRUCTURE_COND_060, SCOUR_CRITICAL_113, LAT_016, LONG_017
           FROM derived_bridges WHERE STRUCTURE_NUMBER_008 = ?""",
        (sn,),
    )
    return df.iloc[0].to_dict() if len(df) else {}


def rating_history(sn: str) -> pd.DataFrame:
    """Deck / super / sub ratings by year (NBI 0-9, lower = worse)."""
    return q(
        """SELECT NBI_YEAR, DECK_COND_058 AS deck, SUPERSTRUCTURE_COND_059 AS super,
                  SUBSTRUCTURE_COND_060 AS sub
           FROM derived_rating_history WHERE CURRENT_STRUCTURE_NUMBER_008 = ?
           ORDER BY NBI_YEAR""",
        (sn,),
    )


def _nbi_latlon(lat: str, lon: str):
    """NBI stores DDMMSSss / DDDMMSSss. Convert to decimal degrees (west = negative)."""
    def conv(s, deg_digits):
        s = str(s).zfill(deg_digits + 6)
        d, m, sec = int(s[:deg_digits]), int(s[deg_digits:deg_digits + 2]), int(s[deg_digits + 2:]) / 100
        return d + m / 60 + sec / 3600
    return conv(lat, 2), -conv(lon, 3)


def _km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def floods_near(sn: str, before: str, radius_km=15, days=365) -> pd.DataFrame:
    """NOAA flood events within radius_km of the bridge in the `days` before a date (scour risk)."""
    info = bridge_info(sn)
    if not info:
        return pd.DataFrame()
    here = _nbi_latlon(info["LAT_016"], info["LONG_017"])
    df = q("""SELECT EVENT_TYPE, CZ_NAME, BEGIN_DATE_TIME, BEGIN_LAT, BEGIN_LON, EVENT_NARRATIVE
              FROM public_storm_events WHERE EVENT_TYPE LIKE '%Flood%' AND BEGIN_LAT != ''""")
    df["date"] = pd.to_datetime(df["BEGIN_DATE_TIME"], format="%d-%b-%y %H:%M:%S", errors="coerce")
    end = datetime.fromisoformat(before)
    df = df[(df["date"] <= end) & (df["date"] >= end - timedelta(days=days))]
    df["km"] = [_km(here, (float(a), float(b))) for a, b in zip(df["BEGIN_LAT"], df["BEGIN_LON"])]
    return df[df["km"] <= radius_km].sort_values("date")


def unit_costs(keyword: str, limit=5) -> pd.DataFrame:
    """Real 2026 MassDOT bid prices matching a keyword (e.g. 'deck', 'joint', 'bearing')."""
    return q(
        """SELECT item_no, item_description, unit, office_estimate_unit, low_bid_unit, avg_other_bids_unit, project_id
           FROM derived_unit_costs WHERE item_description LIKE ? LIMIT ?""",
        (f"%{keyword.upper()}%", limit),
    )


def crews(district: str | None = None) -> pd.DataFrame:
    df = q("SELECT * FROM simulated_crews_calendar")
    return df[df["DISTRICT"].str.contains(district, na=False)] if district else df


def open_work_orders(sn: str) -> pd.DataFrame:
    return q(
        "SELECT * FROM simulated_work_orders WHERE STRUCTURE_NUMBER_008 = ? AND STATUS != 'Closed' ORDER BY DATE_OPENED",
        (sn,),
    )


def prior_report(report_path: Path) -> Path | None:
    """Previous-cycle report for the same bridge, if the organizers gave us one."""
    meta = parse_filename(report_path.name)
    if not meta:
        return None
    hits = []
    for sub in ("SIMULATED_inspection_reports_prior", "SIMULATED_inspection_reports"):
        hits += (DATA / "docs" / sub).glob(f"{meta['bdept']}_{meta['bin']}_*.pdf")
    hits = [h for h in hits if parse_filename(h.name)["date"] < meta["date"]]
    return max(hits, key=lambda h: parse_filename(h.name)["date"]) if hits else None
