"""Approved flag -> draft work order: who does it, earliest date, reference cost from real 2026 MassDOT bids."""
import re
from datetime import date, timedelta

from agent import context as ctx

TODAY = date(2026, 12, 5)  # demo day

# element keyword -> (bid-item search words, in-house crew can do it?)
WORK = [
    (r"joint", ["SAWING AND SEALING JOINTS"], True, "Reseal deck joint"),
    (r"drain|scupper", ["DRAINAGE STRUCTURE ADJUSTED"], True, "Clean deck drains and scuppers"),
    (r"rail", ["GUARDRAIL, TL-3 (SINGLE FACED)"], True, "Repair guardrail / bridge railing"),
    (r"bearing", ["ANCHOR BOLT CORRECTIVE ACTION AT BEARINGS"], False, "Bearing repair / replacement"),
    (r"scour|undermin|channel", ["BRIDGE RIPRAP", "DUMPED RIPRAP"], False, "Scour countermeasure (riprap)"),
    (r"pier|abutment|cap|spall|concrete|wingwall", ["RAPID HARDENING CEMENTITIOUS PRODUCTS FOR CONCRETE REPAIRS"], False, "Structural concrete repair"),
    (r"deck|pothole|wearing", ["HMA FOR PATCHING"], True, "Patch bridge deck"),
    (r"paint|corros|girder|beam|diaphragm|steel", ["STRUCTURAL STEEL"], False, "Structural steel repair / spot paint"),
]


def _match(text, element=""):
    """Match on the element name first (most reliable), then on the full text."""
    for t in (element, text):
        for pat, items, in_house, label in WORK:
            if t and re.search(pat, t, re.I):
                return items, in_house, label
    return ["CONCRETE"], False, "Repair"


def price_refs(items):
    out = []
    for kw in items:
        df = ctx.q("""SELECT item_no, item_description, unit, office_estimate_unit, low_bid_unit, avg_other_bids_unit, project_id, bid_open_date
                      FROM derived_unit_costs WHERE item_description LIKE ? LIMIT 2""", (f"%{kw}%",))
        out += df.to_dict("records")
    return out


def _winter_ok(text):
    return not re.search(r"deck|joint|concrete|pier|spall|cap", text, re.I)


INSPECTION_CHECKS = {
    "FLOOD_NO_FOLLOWUP": "Post-flood scour inspection",
    "FAST_DETERIORATION": "Interim / in-depth inspection",
    "RATING_CONFLICT_NBI": "Field verification of rating",
}


def draft(flag) -> dict:
    d = flag.get("deficiency") or (flag.get("deficiencies") or [{}])[0]
    if flag["check"] in INSPECTION_CHECKS:
        return dict(
            work_order_id=f"DRAFT-{flag['br_dept_no']}-{abs(hash(flag['id'])) % 10000:04d}", bridge=flag["bridge"],
            br_dept_no=flag["br_dept_no"], town=flag["town"], work_type=INSPECTION_CHECKS[flag["check"]], category="Inspection",
            source_flag=flag["check"], description=flag["headline"], qty="", crew="District bridge inspection team",
            earliest_start=str(TODAY + timedelta(days=14)), scheduling_note="Inspection request, not a repair.",
            cost_estimate=None, price_references=[], status="DRAFT - needs District Bridge Engineer approval",
        )
    text = f"{d.get('element', '')} {d.get('description', '')} {flag['headline']}"
    items, in_house, label = _match(text, d.get('element', ''))
    district = {"01": "District 1", "06": "District 6"}.get(
        str(ctx.q("SELECT HIGHWAY_DISTRICT_002 FROM derived_bridges WHERE STRUCTURE_NUMBER_008 = ?", (flag["bridge"],)).iloc[0, 0])
        if flag["bridge"] else "", None)
    crews = ctx.crews(district) if district else ctx.crews().iloc[0:0]
    crews = crews[crews["CREW"].str.contains("CONTRACTOR") != in_house] if len(crews) else crews
    crew, start, note = None, None, ""
    if len(crews):
        c = crews.sort_values("BOOKED_THROUGH").iloc[0]
        crew = c["CREW"]
        start = max(TODAY, date.fromisoformat(c["BOOKED_THROUGH"]) + timedelta(days=1))
        if in_house and not _winter_ok(text) and (start.month in (12, 1, 2, 3)):
            start, note = date(start.year if start.month < 4 else start.year + 1, 4, 1), "In-house crews: no deck concrete or joint work Dec 1 - Mar 31."
        elif not in_house:
            note = "On-call contractor: concrete only with cold-weather protection."
    else:
        note = f"No crew for this district in the crew calendar ({district or 'unknown district'}): route to contract."
    emergency = d.get("severity") == "Critical" or d.get("urgency") == "Immediate" or flag["check"] == "CRITICAL_NOT_IMMEDIATE"
    if emergency:
        crew = crew if (crew and "CONTRACTOR" in crew) else f"{district or 'District'} on-call contractor"
        start, note = TODAY, "EMERGENCY: handbook requires Immediate action and DBIE notification. Overrides the crew calendar."
    qty = d.get("qty", "")
    refs = price_refs(items)
    est = None
    m = re.match(r"([\d.]+)\s*(LF|SF|EA)", qty or "")
    if m and refs:
        n, u = float(m.group(1)), m.group(2)
        r = next((r for r in refs if (u == "LF" and r["unit"] == "FT") or r["unit"] == u), None)
        if r and r["low_bid_unit"]:
            est = dict(qty=n, unit=u, unit_price=float(r["low_bid_unit"]), total=round(n * float(r["low_bid_unit"])), item=r["item_description"])
    return dict(
        work_order_id=f"DRAFT-{flag['br_dept_no']}-{abs(hash(flag['id'])) % 10000:04d}",
        bridge=flag["bridge"], br_dept_no=flag["br_dept_no"], town=flag["town"], work_type=label,
        category="Emergency" if emergency else ("Repair" if flag["priority"] >= 60 else "Preventive"), source_flag=flag["check"],
        description=d.get("description", flag["headline"]), qty=qty, crew=crew or "Contract (none in calendar)",
        earliest_start=str(start) if start else "", scheduling_note=note, cost_estimate=est, price_references=refs,
        status="DRAFT - needs District Bridge Engineer approval",
    )
