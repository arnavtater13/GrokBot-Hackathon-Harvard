"""Draft a work order from an approved flag. Prices come from the 2026 bid tabulation.

Quantities that are not in the same unit as the bid item are labeled as planning allowances.
The draft is not issued until a person approves it.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

# Planning conversions. Each one is named in the draft so a reviewer can reject it.
RIPRAP_TONS_PER_LF = 1.0
REPAIR_DEPTH_INCHES = 2.0


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    # "06 Oct 2026"
    try:
        return datetime.strptime(value.strip(), "%d %b %Y").date()
    except ValueError:
        return None


ELEMENT_KIND = {
    "scour": "scour",
    "channel": "scour",
    "bearings": "bearing",
    "railing": "railing",
    "joints": "joint",
    "diaphragms": "steel",
    "beams/girders": "steel",
    "piers": "concrete",
    "abutments": "concrete",
    "deck": "concrete",
}


def _classify(flag: dict) -> str:
    if flag.get("check_type") == "DEFERRED_URGENT":
        return "deferred"
    if flag.get("check_type") == "FAST_DETERIORATION":
        return "reinspect"
    work = flag.get("work") or {}
    element = (work.get("element") or "").lower()
    blob = " ".join([
        flag.get("headline") or "",
        work.get("keywords") or "",
        work.get("summary") or "",
    ]).lower()
    # Footing scour is riprap even when the sentence also says "bearing".
    if element != "bearings" and any(word in blob for word in ("undermin", "scour", "riprap")):
        return "scour"
    if element in ELEMENT_KIND:
        return ELEMENT_KIND[element]
    if "railing" in blob or "guardrail" in blob:
        return "railing"
    if "joint" in blob:
        return "joint"
    if any(word in blob for word in ("diaphragm", "rusted-through", "rusted through", "section loss", "section-lost")):
        return "steel"
    if any(word in blob for word in ("rebar", "spall", "pier", "pedestal")):
        return "concrete"
    if "bearing" in blob:
        return "bearing"
    if "paint" in blob or "corrosion" in blob:
        return "paint"
    if (work.get("quantity") in (None, "")) and flag.get("check_type") in {"RATING_CONFLICT", "FLOOD_NO_FOLLOWUP"}:
        return "reinspect"
    return "reinspect"


def _pick_cost(costs: list[dict], phrases: list[str]) -> dict | None:
    for phrase in phrases:
        hits = [
            row for row in costs
            if phrase.lower() in (row.get("item_description") or "").lower()
            and "COMPOST" not in (row.get("item_description") or "").upper()
            and "REMOVED AND STACKED" not in (row.get("item_description") or "").upper()
        ]
        if not hits:
            continue
        hits.sort(key=lambda row: _parse_date(row.get("bid_open_date")) or date.min, reverse=True)
        return hits[0]
    return None


CATALOG = {
    "scour": ["BRIDGE RIPRAP"],
    "concrete": ["RAPID HARDENING CEMENTITIOUS PRODUCTS FOR CONCRETE REPAIRS"],
    "bearing": ["ANCHOR BOLT CORRECTIVE ACTION AT BEARINGS NOT SCHEDULED FOR REPLACEMENT"],
    "railing": ["GUARDRAIL, TL-3 (SINGLE FACED)"],
    "joint": ["SAWING AND SEALING JOINTS IN ASPHALT PAVEMENT AT BRIDGES"],
    "steel": ["STRUCTURAL STEEL REPAIRS"],
    "paint": ["CLEAN (FULL REMOVAL) AND PAINT"],
}

CREW_ROLE = {
    "scour": "contractor",
    "steel": "contractor",
    "bearing": "contractor",
    "concrete": "contractor",
    "paint": "contractor",
    "railing": "bridge",
    "joint": "bridge",
    "deferred": "bridge",
    "reinspect": "inspection",
}

WINTER_KINDS = {"joint", "concrete"}


def _district_crews(crews: list[dict], district: str) -> list[dict]:
    code = str(district or "").lstrip("0")
    picked = []
    for crew in crews:
        label = crew.get("DISTRICT") or ""
        if code and f"District {code}" in label:
            picked.append(crew)
        elif code == "1" and "District 1" in label:
            picked.append(crew)
        elif code == "6" and "District 6" in label:
            picked.append(crew)
    return picked


def _suggest_crew(crews: list[dict], district: str, kind: str, as_of: date) -> dict:
    role = CREW_ROLE.get(kind, "bridge")
    pool = _district_crews(crews, district)
    if role == "inspection":
        return {
            "crew": "District Bridge Inspection",
            "reason": "This flag asks for a rating or a post-flood inspection, not a maintenance crew.",
            "booked_through": None,
            "winter_restriction": "",
            "suggested_start": (as_of + timedelta(days=14)).isoformat(),
        }
    if role == "contractor":
        choices = [crew for crew in pool if "CONTRACTOR" in (crew.get("CREW") or "")]
    else:
        choices = [crew for crew in pool if "CONTRACTOR" not in (crew.get("CREW") or "")]
    if not choices:
        choices = pool
    if not choices:
        return {
            "crew": "",
            "reason": f"No crew calendar row for district {district}.",
            "booked_through": None,
            "winter_restriction": "",
            "suggested_start": as_of.isoformat(),
        }
    choices.sort(key=lambda crew: crew.get("BOOKED_THROUGH") or "9999")
    crew = choices[0]
    booked = _parse_date(crew.get("BOOKED_THROUGH"))
    start = as_of
    if booked and booked >= start:
        start = booked + timedelta(days=1)
    restriction = crew.get("WINTER_RESTRICTION") or ""
    if kind in WINTER_KINDS and start.month in {12, 1, 2, 3}:
        year = start.year + 1 if start.month == 12 else start.year
        start = date(year, 4, 1)
    if kind == "deferred":
        # The order was deferred for winter. Restart on the next April 1, or later if the crew is booked.
        year = as_of.year + 1 if as_of.month >= 11 else as_of.year
        april = date(year, 4, 1)
        if booked and booked + timedelta(days=1) > april:
            start = booked + timedelta(days=1)
        else:
            start = april
    if role == "contractor":
        reason = (
            "On-call contract crew. District bridge crews cannot do scour countermeasures, "
            "structural steel repair, or bearing replacement."
        )
    else:
        reason = crew.get("CAN_DO") or ""
    return {
        "crew": crew.get("CREW"),
        "reason": reason.strip(),
        "booked_through": crew.get("BOOKED_THROUGH"),
        "winter_restriction": restriction,
        "can_do": crew.get("CAN_DO"),
        "cannot_do": crew.get("CANNOT_DO"),
        "suggested_start": start.isoformat(),
    }


def _extend(kind: str, work: dict, cost: dict | None) -> dict:
    quantity = work.get("quantity")
    unit = (work.get("unit") or "").upper()
    result = {
        "quantity": None,
        "unit": "",
        "basis": "",
        "extended_low_bid": None,
        "extended_office_estimate": None,
    }
    if not cost or quantity in (None, ""):
        if cost:
            result["basis"] = "The report has no quantity in this bid item's unit. Unit price only."
        return result
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        result["basis"] = "Quantity in the report could not be read as a number."
        return result
    low = _money(cost.get("low_bid_unit"))
    office = _money(cost.get("office_estimate_unit"))
    if kind == "scour" and unit in {"LF", "FT"}:
        tons = round(qty * RIPRAP_TONS_PER_LF, 1)
        result.update({
            "quantity": tons,
            "unit": "TON",
            "basis": (
                f"Planning allowance: {RIPRAP_TONS_PER_LF:g} ton of bridge riprap per linear foot "
                f"of the {qty:g} {unit} in the report. Field measure required."
            ),
        })
    elif kind == "concrete" and unit == "SF":
        cy = round(qty * (REPAIR_DEPTH_INCHES / 12) / 27, 2)
        result.update({
            "quantity": cy,
            "unit": "CY",
            "basis": (
                f"Planning allowance: {REPAIR_DEPTH_INCHES:g}-inch repair depth over {qty:g} SF "
                f"({cy} CY). Field measure required."
            ),
        })
    elif kind == "railing" and unit in {"LF", "FT"}:
        result.update({"quantity": qty, "unit": "FT", "basis": "Report quantity, treated as feet of rail."})
    elif kind == "joint" and unit in {"LF", "FT"}:
        result.update({"quantity": qty, "unit": "FT", "basis": "Report quantity, in feet."})
    elif kind == "bearing" and unit == "EA":
        result.update({"quantity": qty, "unit": "EA", "basis": "Report quantity, in each."})
    elif unit == (cost.get("unit") or "").upper():
        result.update({"quantity": qty, "unit": unit, "basis": "Report quantity matches the bid unit."})
    else:
        result["basis"] = (
            f"Report quantity is {qty:g} {unit}. Bid item is priced per {cost.get('unit')}. "
            "Extended price omitted because the units differ."
        )
        return result
    if result["quantity"] is not None and low is not None:
        result["extended_low_bid"] = round(result["quantity"] * low, 2)
    if result["quantity"] is not None and office is not None:
        result["extended_office_estimate"] = round(result["quantity"] * office, 2)
    return result


def _money(value) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def draft_work_order(flag: dict, db, note: str = "", action: str = "repair", as_of: date | None = None) -> dict:
    as_of = as_of or date.today()
    kind = "reinspect" if action == "reinspect" else _classify(flag)
    # A flood flag with no measured quantity is an inspection. Still show the riprap unit price.
    price_kind = kind
    crew_kind = kind
    if action != "reinspect" and flag.get("check_type") == "FLOOD_NO_FOLLOWUP":
        price_kind = "scour"
        crew_kind = "reinspect"
    work = flag.get("work") or {}
    cost = _pick_cost(db.costs, CATALOG.get(price_kind, [])) if price_kind in CATALOG and action != "reinspect" else None
    if action == "reinspect":
        pricing = {
            "quantity": None, "unit": "",
            "basis": "Re-inspection is not a pay item from the bid tabulation.",
            "extended_low_bid": None, "extended_office_estimate": None,
        }
        cost = None
    else:
        pricing = _extend(price_kind, work, cost)
    crew = _suggest_crew(db.crews, flag.get("district") or "", crew_kind, as_of)
    scope = work.get("summary") or flag.get("headline") or ""
    if flag.get("check_type") == "DEFERRED_URGENT":
        scope = work.get("summary") or scope
        if work.get("existing_crew"):
            crew["crew"] = work["existing_crew"]
            crew["reason"] = "Crew already named on the deferred work order. Date below is the suggested restart."
    return {
        "id": "",
        "action": "reinspect" if action == "reinspect" else "repair",
        "status": "draft",
        "flag_id": flag.get("id"),
        "check_type": flag.get("check_type"),
        "structure_number": flag.get("bridge_id"),
        "bdept": flag.get("bdept"),
        "town": flag.get("town"),
        "district": flag.get("district"),
        "facility": flag.get("facility"),
        "headline": flag.get("headline"),
        "report_file": flag.get("report_file"),
        "report_date": flag.get("report_date"),
        "source": flag.get("source"),
        "scope": scope,
        "item_description": (cost or {}).get("item_description") or "",
        "item_unit": (cost or {}).get("unit") or "",
        "project_id": (cost or {}).get("project_id") or "",
        "bid_open_date": (cost or {}).get("bid_open_date") or "",
        "source_pdf": (cost or {}).get("source_pdf") or "",
        "low_bid_unit": _money((cost or {}).get("low_bid_unit")),
        "office_estimate_unit": _money((cost or {}).get("office_estimate_unit")),
        "avg_other_bids_unit": _money((cost or {}).get("avg_other_bids_unit")),
        "quantity": pricing["quantity"],
        "quantity_unit": pricing["unit"],
        "quantity_basis": pricing["basis"],
        "extended_low_bid": pricing["extended_low_bid"],
        "extended_office_estimate": pricing["extended_office_estimate"],
        "crew": crew.get("crew"),
        "crew_reason": crew.get("reason"),
        "booked_through": crew.get("booked_through"),
        "winter_restriction": crew.get("winter_restriction"),
        "suggested_start": crew.get("suggested_start"),
        "existing_work_order": work.get("existing_work_order") or "",
        "reviewer_note": note,
        "created_on": as_of.isoformat(),
    }


def preview(flag: dict, db, as_of: date | None = None) -> dict:
    """The proposal shown before a person clicks Approve. Not saved."""
    return draft_work_order(flag, db, action="repair", as_of=as_of)
