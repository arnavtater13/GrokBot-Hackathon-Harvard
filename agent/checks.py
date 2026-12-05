"""Quality-control checks.

Each flag cites a real quote, page, or database row. The agent proposes.
A person approves, dismisses, or sends the bridge back for re-inspection.

Checks
------
RATING_CONFLICT
    A component rating on this report differs by 2 or more points from the
    current NBI rating, or from another report on the same bridge.
SEVERITY_MISMATCH
    The coded severity is below the MassDOT Bridge Inspection Handbook
    category for that kind of defect. Handbook §4.6.4 (Chapter 4, p. 4-12
    and 4-13): Minor examples include "Minor scouring". Severe/Major
    examples include "Considerable scouring or undermining" and
    "Exposed and corroding rebars".
FLOOD_NO_FOLLOWUP
    A NOAA flood in the bridge's county, and no special / post-flood
    inspection and no scour work order in the 90 days after it.
ASAP_NO_WORK_ORDER
    The report codes Immediate or ASAP, and no work order opened in the
    next 180 days matches that defect.
DEFERRED_URGENT
    An Emergency work order is marked "Deferred - winter".
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from agent.context import NbiRating, Store, WorkOrder, parse_nbi_mmyy
from agent.extract import ITEM_NAMES, Finding, Report

SEVERITY_RANK = {"Minor": 1, "Moderate": 2, "Severe": 3, "Critical": 4}
URGENCY_RANK = {"Schedule": 1, "Prioritize": 2, "ASAP": 3, "Immediate": 4}

# Direct examples from MassDOT Bridge Inspection Handbook §4.6.4.
HANDBOOK_SEVERE = (
    'MassDOT Bridge Inspection Handbook §4.6.4, Severe/Major Deficiency: '
    '"Deficiencies which are more extensive in nature... Examples may include '
    'but are not limited to: Moderate to major deterioration in concrete, '
    'Exposed and corroding rebars, Considerable settlement, Considerable '
    'scouring or undermining, Moderate to extensive corrosion to structural '
    'steel with measurable loss of section." '
    'Minor is limited to examples such as "Minor scouring," not undermining.'
)
HANDBOOK_SOURCE = "rules/PUBLIC_massdot_inspection_handbook/bih_chapter4.pdf (pp. 4-12 to 4-13)"

# (id, pattern, minimum severity the handbook example requires)
SEVERITY_RULES: list[tuple[str, re.Pattern[str], str, str]] = [
    (
        "undermining",
        re.compile(r"undermin", re.I),
        "Severe",
        "Undermining is a Severe/Major example in Handbook §4.6.4 "
        '("Considerable scouring or undermining"), not a Minor deficiency. '
        'Minor scour is a different example ("Minor scouring").',
    ),
    (
        "exposed_rebar",
        re.compile(r"exposed (?:and )?(?:section-lost |corroding )?rebar", re.I),
        "Severe",
        'Exposed rebar is a Severe/Major example in Handbook §4.6.4 '
        '("Exposed and corroding rebars").',
    ),
]


@dataclass
class Evidence:
    kind: str
    source: str
    quote: str
    page: int | None = None
    detail: str = ""


@dataclass
class Flag:
    check: str
    rank: int
    bdept: str
    structure_number: str
    town: str
    facility: str
    report_file: str
    inspection_date: str
    inspection_type: str
    title: str
    summary: str
    evidence: list[Evidence] = field(default_factory=list)
    suggested_action: str = ""
    bid_item: str = ""
    bid_price: str = ""
    bid_source: str = ""
    suggested_crew: str = ""
    district: str = ""

    def key(self) -> str:
        return "|".join(
            [
                self.check,
                self.structure_number,
                self.report_file,
                self.title,
            ]
        )


def rating_conflict(
    report: Report,
    peers: list[Report],
    nbi: dict[str, NbiRating],
) -> list[Flag]:
    """Flag a component whose rating disagrees by 2+ points."""
    flags: list[Flag] = []
    for item, rating in report.ratings.items():
        if not rating.value.isdigit():
            continue
        mine = int(rating.value)
        conflicts: list[str] = []
        evidence = [
            Evidence(
                kind="report_quote",
                source=report.filename,
                quote=rating.quote,
                page=rating.page,
                detail=f"Item {item} {rating.name} coded {rating.value} {rating.condition}",
            )
        ]
        nbi_row = nbi.get(item)
        if nbi_row and nbi_row.value.isdigit() and abs(mine - int(nbi_row.value)) >= 2:
            inspected = parse_nbi_mmyy(nbi_row.inspect_mmyy) or nbi_row.inspect_mmyy
            conflicts.append(
                f"NBI Item {item} is {nbi_row.value} "
                f"(submission {nbi_row.nbi_year}, inspection date {nbi_row.inspect_mmyy}, {inspected})"
            )
            evidence.append(
                Evidence(
                    kind="nbi_rating",
                    source=f"derived_rating_history NBI {nbi_row.nbi_year}",
                    quote=(
                        f"Item {item} {ITEM_NAMES[item]} = {nbi_row.value}; "
                        f"DATE_OF_INSPECT_090 = {nbi_row.inspect_mmyy}"
                    ),
                    detail=nbi_row.structure_number,
                )
            )
        for peer in peers:
            if peer.filename == report.filename:
                continue
            other = peer.ratings.get(item)
            if other is None or not other.value.isdigit():
                continue
            # Only the later report owns the flag, so a pair is not counted twice.
            if report.inspection_date < peer.inspection_date:
                continue
            if abs(mine - int(other.value)) < 2:
                continue
            conflicts.append(
                f"{peer.inspection_type.title()} on {peer.inspection_date_label} "
                f"codes Item {item} as {other.value} {other.condition}"
            )
            evidence.append(
                Evidence(
                    kind="report_quote",
                    source=peer.filename,
                    quote=other.quote,
                    page=other.page,
                    detail=f"{peer.inspection_date} {peer.inspection_type}",
                )
            )
        if not conflicts:
            continue
        flags.append(
            Flag(
                check="RATING_CONFLICT",
                rank=10 if item == "60" else 18,
                bdept=report.bdept,
                structure_number=report.structure_number,
                town=report.town_on_report.title(),
                facility="",
                report_file=report.filename,
                inspection_date=report.inspection_date,
                inspection_type=report.inspection_type,
                title=f"Item {item} {rating.name} {rating.value} conflicts with another record",
                summary=(
                    f"{report.inspection_type.title()} on {report.inspection_date_label} "
                    f"rates {rating.name.lower()} {rating.value} ({rating.condition}). "
                    + ". ".join(conflicts)
                    + "."
                ),
                evidence=evidence,
                suggested_action="Re-inspect or correct the NBI item before the next submission.",
            )
        )
    return flags


def severity_mismatch(report: Report) -> list[Flag]:
    flags: list[Flag] = []
    for finding in report.findings:
        coded = SEVERITY_RANK.get(finding.severity)
        if coded is None:
            continue
        for rule_id, pattern, minimum, why in SEVERITY_RULES:
            if not pattern.search(finding.description) and not pattern.search(finding.quote):
                continue
            needed = SEVERITY_RANK[minimum]
            if coded >= needed:
                continue
            flags.append(
                Flag(
                    check="SEVERITY_MISMATCH",
                    rank=12 if rule_id == "undermining" and finding.severity == "Minor" else 22,
                    bdept=report.bdept,
                    structure_number=report.structure_number,
                    town=report.town_on_report.title(),
                    facility="",
                    report_file=report.filename,
                    inspection_date=report.inspection_date,
                    inspection_type=report.inspection_type,
                    title=(
                        f"{finding.element} coded {finding.severity}, "
                        f"handbook says {minimum}"
                    ),
                    summary=(
                        f'Finding {finding.number} calls "{_short(finding.description)}" '
                        f"{finding.severity} / {finding.urgency}. {why}"
                    ),
                    evidence=[
                        Evidence(
                            kind="report_quote",
                            source=report.filename,
                            quote=finding.quote,
                            page=finding.page,
                            detail=f"{finding.quantity} {finding.unit}",
                        ),
                        Evidence(
                            kind="handbook_rule",
                            source=HANDBOOK_SOURCE,
                            quote=HANDBOOK_SEVERE,
                            page=13,
                            detail=why,
                        ),
                    ],
                    suggested_action=(
                        f"Recode to {minimum} or document why this is not "
                        f"the handbook's {minimum.lower()} example. "
                        "Do not open work until a reviewer agrees."
                    ),
                )
            )
    return flags


def asap_no_work_order(report: Report, orders: list[WorkOrder]) -> list[Flag]:
    flags: list[Flag] = []
    opened = _parse_date(report.inspection_date)
    if opened is None:
        return flags
    window_end = opened + timedelta(days=180)
    for finding in report.findings:
        if finding.urgency not in ("Immediate", "ASAP"):
            continue
        matches = [
            order
            for order in orders
            if order.bdept == report.bdept
            and _in_window(order.date_opened, opened, window_end)
            and _work_matches(finding, order)
        ]
        if matches:
            continue
        later = [
            order.work_order_id
            for order in orders
            if order.bdept == report.bdept and order.date_opened >= report.inspection_date
        ]
        if later:
            noun = "order" if len(later) == 1 else "orders"
            tail = f" ({len(later)} other {noun} exist on this bridge after the inspection)."
        else:
            tail = "."
        description = finding.description.rstrip(" .")
        flags.append(
            Flag(
                check="ASAP_NO_WORK_ORDER",
                rank=8 if finding.urgency == "Immediate" else 28,
                bdept=report.bdept,
                structure_number=report.structure_number,
                town=report.town_on_report.title(),
                facility="",
                report_file=report.filename,
                inspection_date=report.inspection_date,
                inspection_type=report.inspection_type,
                title=f"{finding.urgency} {finding.element.lower()} has no matching work order",
                summary=(
                    f"Finding {finding.number} is {finding.severity} / {finding.urgency}: "
                    f"{_short(description)}. No work order opened in the next 180 days "
                    f"matches this defect{tail}"
                ),
                evidence=[
                    Evidence(
                        kind="report_quote",
                        source=report.filename,
                        quote=finding.quote,
                        page=finding.page,
                    ),
                    Evidence(
                        kind="work_order",
                        source="simulated_work_orders",
                        quote=(
                            "No row with DATE_OPENED within 180 days whose WORK_TYPE "
                            f"matches {finding.element}."
                        ),
                        detail=", ".join(later[:8]),
                    ),
                ],
                suggested_action=f"Draft a work order for {finding.element.lower()}: {_short(finding.description)}",
            )
        )
    return flags


def deferred_urgent(orders: list[WorkOrder], bridge_town: dict[str, str]) -> list[Flag]:
    flags: list[Flag] = []
    for order in orders:
        if "deferred" not in order.status.lower():
            continue
        urgent = order.category.lower() == "emergency" or bool(
            re.search(r"emergency|shoring|scour|undermin", order.work_type, re.I)
        )
        if not urgent:
            continue
        note = ""
        if order.category.lower() == "emergency" and "CONTRACTOR" not in order.crew.upper():
            note = (
                f" Assigned crew {order.crew} does bridge maintenance, not emergency shoring."
            )
        flags.append(
            Flag(
                check="DEFERRED_URGENT",
                rank=14,
                bdept=order.bdept,
                structure_number=order.structure_number,
                town=order.town or bridge_town.get(order.bdept, ""),
                facility="",
                report_file="",
                inspection_date=order.date_opened,
                inspection_type="WORK ORDER",
                title=f"{order.work_order_id} urgent work deferred for winter",
                summary=(
                    f"{order.category} work order {order.work_order_id} "
                    f"({order.work_type}) opened {order.date_opened} is '{order.status}'.{note}"
                ),
                evidence=[
                    Evidence(
                        kind="work_order",
                        source="simulated_work_orders",
                        quote=(
                            f"{order.work_order_id} | {order.bdept} | {order.date_opened} | "
                            f"{order.work_type} | {order.category} | {order.status} | crew {order.crew}"
                        ),
                    )
                ],
                suggested_action="Put this back on the active list or record why winter deferral is safe.",
                suggested_crew="" if note else order.crew,
            )
        )
    return flags


def flood_no_followup(
    store_storms_by_zone: dict[str, list],
    bridges,
    reports_by_bdept: dict[str, list[Report]],
    orders_by_bdept: dict[str, list[WorkOrder]],
) -> list[Flag]:
    """One flag per bridge for the latest qualifying flood with no follow-up.

    A follow-up is a special or post-flood inspection, or a scour / riprap /
    emergency work order, within 90 days. A-13-001's 2026-08-07 special is
    the follow-up for the 2026-07-29 Franklin flood, so it is not flagged.
    """
    flags: list[Flag] = []
    for bridge in bridges:
        if not bridge.over_water or not bridge.zone:
            continue
        storms = [
            storm
            for storm in store_storms_by_zone.get(bridge.zone, [])
            if storm.date >= "2026-01-01"
        ]
        if not storms:
            continue
        storm = max(storms, key=lambda item: item.date)
        flood_day = _parse_date(storm.date)
        if flood_day is None:
            continue
        deadline = flood_day + timedelta(days=90)
        reports = reports_by_bdept.get(bridge.bdept, [])
        followed = False
        for report in reports:
            day = _parse_date(report.inspection_date)
            if day is None or not (flood_day < day <= deadline):
                continue
            kind = report.inspection_type.upper()
            if "SPECIAL" in kind or "FLOOD" in kind or "POST-FLOOD" in kind:
                followed = True
                break
        if not followed:
            for order in orders_by_bdept.get(bridge.bdept, []):
                day = _parse_date(order.date_opened)
                if day is None or not (flood_day <= day <= deadline):
                    continue
                if re.search(r"scour|riprap|undermin|channel|emergency|shoring", order.work_type, re.I):
                    followed = True
                    break
        if followed:
            continue
        flags.append(
            Flag(
                check="FLOOD_NO_FOLLOWUP",
                rank=36,
                bdept=bridge.bdept,
                structure_number=bridge.structure_number,
                town=bridge.town,
                facility=bridge.facility,
                report_file="",
                inspection_date=storm.date,
                inspection_type="NOAA STORM",
                title="Flood with no special inspection or scour order",
                summary=(
                    f"NOAA {storm.event_type.lower()} on {storm.date} in {storm.zone} "
                    f"({storm.location or 'zone'}). No special inspection and no scour "
                    f"work order on {bridge.bdept} in the next 90 days."
                ),
                evidence=[
                    Evidence(
                        kind="storm_event",
                        source=f"public_storm_events EVENT_ID {storm.event_id}",
                        quote=(
                            f"{storm.event_type} | {storm.zone} | {storm.location} | {storm.date}. "
                            f"{_short(storm.narrative, 280)}"
                        ),
                    )
                ],
                suggested_action="Schedule a post-flood special inspection and check the footing for scour.",
            )
        )
    return flags


def attach_prices(flags: list[Flag], store: Store) -> None:
    riprap = store.cost("%BRIDGE RIPRAP%")
    concrete = store.cost("%CEMENTITIOUS PRODUCTS FOR CONCRETE REPAIRS%")
    for flag in flags:
        if flag.check not in ("SEVERITY_MISMATCH", "ASAP_NO_WORK_ORDER", "FLOOD_NO_FOLLOWUP", "DEFERRED_URGENT"):
            continue
        text = f"{flag.title} {flag.summary}".lower()
        crew = "D1-CONTRACTOR" if flag.district.strip() in ("01", "1") else "D6-CONTRACTOR"
        if any(word in text for word in ("undermin", "scour", "riprap", "flood")) and riprap:
            flag.bid_item = f"{riprap.item_no} {riprap.description}"
            flag.bid_price = f"${_money(riprap.low_bid_unit)} per {riprap.unit} (2026 low bid)"
            flag.bid_source = riprap.source_pdf
            if not flag.suggested_crew:
                flag.suggested_crew = crew
        elif any(word in text for word in ("rebar", "spall", "concrete", "pier", "bearing", "diaphragm", "shoring")) and concrete:
            flag.bid_item = f"{concrete.item_no} {concrete.description}"
            flag.bid_price = f"${_money(concrete.low_bid_unit)} per {concrete.unit} (2026 low bid)"
            flag.bid_source = concrete.source_pdf
            if not flag.suggested_crew:
                flag.suggested_crew = crew


def _work_matches(finding: Finding, order: WorkOrder) -> bool:
    blob = f"{finding.element} {finding.component} {finding.description}".lower()
    work = order.work_type.lower()
    pairs = [
        (r"scour|undermin|riprap|footing", r"scour|riprap|undermin|channel"),
        (r"bearing", r"bearing"),
        (r"diaphragm", r"diaphragm|steel|bolt"),
        (r"beam|girder|paint|corrosion", r"paint|steel|girder|beam|corrosion"),
        (r"joint", r"joint"),
        (r"railing|guardrail", r"railing|guardrail"),
        (r"pier|abutment|rebar|spall", r"shoring|spall|concrete|pier|abutment"),
        (r"deck|pothole|wearing", r"pothole|deck|wearing"),
    ]
    for defect, repair in pairs:
        if re.search(defect, blob) and re.search(repair, work):
            return True
    return False


def _in_window(opened: str, start: datetime, end: datetime) -> bool:
    day = _parse_date(opened)
    return day is not None and start <= day <= end


def _parse_date(value: str) -> datetime | None:
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d")
    except ValueError:
        return None


def _money(value: str) -> str:
    try:
        number = float(value)
    except ValueError:
        return value
    if number.is_integer():
        return f"{int(number):,}"
    return f"{number:,.2f}"


def _short(text: str, limit: int = 160) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"
