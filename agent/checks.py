"""Quality checks. Edit the rules here. The inbox only displays what these functions return.

Every flag cites a report quote, a handbook sentence, or a database row.
The wording is "flag for review". The agent does not decide the report is wrong.

SEVERITY_MISMATCH uses the MassDOT Bridge Inspection Handbook, chapter 4, section 4.6.4.
If GROK_API_KEY is set, a Grok review is attached. The handbook rule still stands for a person to accept or dismiss.
"""

from __future__ import annotations

import hashlib
from datetime import date, datetime

from .context import CONDITION_WORD, RATING_ITEMS, numeric_rating, over_water
from .llm import ask_json, grok_configured

# Copied from Bridge Inspection Handbook chapter 4, section 4.6.4 (page 4-13).
HANDBOOK_CITE = "MassDOT Bridge Inspection Handbook, chapter 4, section 4.6.4, page 4-13"
SEVERE_QUOTE = (
    "S = Severe/Major Deficiency: Deficiencies which are more extensive in nature and need more "
    "planning and effort to repair. Examples may include but are not limited to: Moderate to major "
    "deterioration in concrete, Exposed and corroding rebars, Considerable settlement, Considerable "
    "scouring or undermining, Moderate to extensive corrosion to structural steel with measurable "
    "loss of section, etc."
)
MINOR_QUOTE = (
    "M = Minor Deficiency: Deficiencies which are minor in nature, generally do not impact the "
    "structural integrity of the bridge and could easily be repaired. Examples may include but are "
    "not limited to: Spalled concrete, Minor pot holes, Minor corrosion to steel, Minor scouring, "
    "Clogged drainage, Minor damage to guard rail, etc."
)
CRITICAL_QUOTE = (
    "C-S = Critical-Structural Deficiency: A deficiency in a structural element of a bridge that poses "
    "an extreme unsafe condition due to the failure or imminent failure of the element which will "
    "affect the structural integrity of the bridge. All Critical-Structural Deficiencies need Immediate "
    "corrective action."
)
URGENCY_QUOTE = (
    "I = Immediate Corrective Action: This level of urgency shall only apply to C-S and C-H deficiencies."
)

CLOSE_DAYS = 548  # about 18 months
DROP_YEARS = 5
FLOOD_SINCE = "2021-01-01"
FOLLOWUP_DAYS = 730  # 24 months

RANK = {
    "Minor": 1,
    "Moderate": 2,
    "Severe": 3,
    "Critical": 4,
}


def _flag_id(*parts: object) -> str:
    raw = "|".join(str(part) for part in parts)
    return hashlib.sha1(raw.encode()).hexdigest()[:12]


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def _base(report: dict, check_type: str, headline: str, priority: int) -> dict:
    return {
        "id": "",
        "bridge_id": report.get("structure_number") or "",
        "bdept": report.get("bdept") or "",
        "bin": report.get("bin") or "",
        "town": report.get("town") or "",
        "facility": report.get("facility") or "",
        "district": report.get("district") or "",
        "check_type": check_type,
        "headline": headline,
        "priority": priority,
        "report_file": report.get("file") or "",
        "report_filename": report.get("filename") or "",
        "report_date": report.get("inspection_date") or "",
        "report_kind": report.get("inspection_type") or "",
        "source": report.get("source") or "",
        "evidence": [],
        "work": {},
    }


def _finish(flag: dict, *id_parts: object) -> dict:
    flag["id"] = _flag_id(flag["check_type"], flag["bridge_id"], flag["report_file"], *id_parts)
    return flag


def _report_evidence(report: dict, quote: str, page: int | None, **extra) -> dict:
    item = {
        "type": "report",
        "quote": quote,
        "page": page,
        "file": report.get("file") or "",
        "report_date": report.get("inspection_date") or "",
    }
    item.update(extra)
    return item


def _finding_work(finding: dict) -> dict:
    return {
        "summary": finding.get("description") or "",
        "component": finding.get("component") or "",
        "element": finding.get("element") or "",
        "quantity": finding.get("quantity"),
        "unit": finding.get("unit") or "",
        "keywords": " ".join(
            part for part in [
                finding.get("component") or "",
                finding.get("element") or "",
                finding.get("description") or "",
            ]
        ),
    }


def rating_conflict(report: dict, peers: list[dict], history: list[dict]) -> list[dict]:
    """Report rating differs from the NBI rating that year, or from another report within 18 months.

    The newer report owns a report-to-report pair, so the same disagreement is not listed twice.
    """
    ratings = report.get("ratings") or {}
    if not ratings:
        return []
    this_date = _parse_date(report.get("inspection_date"))
    year = this_date.year if this_date else None
    nbi_row = _nbi_row(history, year) if year else None
    flags = []
    for item, meta in ratings.items():
        this_rating = meta.get("rating")
        if this_rating is None or item not in RATING_ITEMS:
            continue
        column, name = RATING_ITEMS[item]
        evidence = []
        if nbi_row is not None:
            nbi_rating = numeric_rating(nbi_row.get(column))
            if nbi_rating is not None and nbi_rating != this_rating:
                evidence.append({
                    "type": "data",
                    "table": "derived_rating_history",
                    "label": f"NBI {nbi_row.get('NBI_YEAR')} {name} rating is {nbi_rating} ({CONDITION_WORD.get(nbi_rating, '')})",
                    "row": {
                        "NBI_YEAR": nbi_row.get("NBI_YEAR"),
                        "CURRENT_STRUCTURE_NUMBER_008": nbi_row.get("CURRENT_STRUCTURE_NUMBER_008"),
                        column: nbi_row.get(column),
                    },
                })
        for other in peers:
            if other.get("file") == report.get("file"):
                continue
            other_date = _parse_date(other.get("inspection_date"))
            if this_date and other_date:
                if other_date > this_date:
                    continue
                if abs((this_date - other_date).days) > CLOSE_DAYS:
                    continue
            other_meta = (other.get("ratings") or {}).get(item) or {}
            other_rating = other_meta.get("rating")
            if other_rating is None or other_rating == this_rating:
                continue
            evidence.append(_report_evidence(
                other,
                f"{name.title()} rated {other_rating} ({other_meta.get('word') or CONDITION_WORD.get(other_rating, '')}) on the {other.get('inspection_date')} {other.get('inspection_type')} report.",
                page=None,
                coded_severity=None,
            ))
        if not evidence:
            continue
        word = meta.get("word") or CONDITION_WORD.get(this_rating, "")
        deltas = []
        for item_ev in evidence:
            if item_ev["type"] == "data":
                other_value = numeric_rating(item_ev["row"].get(column))
            else:
                other_value = None
                for peer in peers:
                    if peer.get("file") and peer.get("file") == item_ev.get("file"):
                        other_value = ((peer.get("ratings") or {}).get(item) or {}).get("rating")
            if other_value is not None:
                deltas.append(abs(this_rating - other_value))
        delta = max(deltas) if deltas else 1
        priority = 90 + min(delta, 3) * 2 if delta >= 2 else 64
        if this_rating <= 4:
            priority += 2
        bits = []
        for ev in evidence:
            if ev["type"] == "data":
                bits.append(ev["label"])
            else:
                bits.append(ev["quote"])
        sentences = " ".join(bit if str(bit).rstrip().endswith(".") else f"{bit}." for bit in bits)
        headline = f"Flag for review: {name} rated {this_rating} ({word}) here. {sentences}"
        flag = _base(report, "RATING_CONFLICT", headline, priority)
        quote = _component_quote(report, item)
        if quote:
            flag["evidence"].append(quote)
        else:
            flag["evidence"].append(_report_evidence(
                report,
                f"Condition ratings table: item {item} {name} = {this_rating} ({word}).",
                page=1,
            ))
        flag["evidence"].extend(evidence)
        related = _related_finding(report, item)
        flag["work"] = _finding_work(related) if related else {
            "summary": f"Confirm the {name} rating before opening a repair.",
            "keywords": name,
            "quantity": None,
            "unit": "",
        }
        flags.append(_finish(flag, item, this_rating))
    return flags


def _nbi_row(history: list[dict], year: int) -> dict | None:
    by_year = {}
    for row in history:
        try:
            by_year[int(row.get("NBI_YEAR"))] = row
        except (TypeError, ValueError):
            continue
    if year in by_year:
        return by_year[year]
    if year - 1 in by_year:
        return by_year[year - 1]
    if year + 1 in by_year:
        return by_year[year + 1]
    return None


def _related_finding(report: dict, item: str) -> dict | None:
    component = {"58": "DECK", "59": "SUPER", "60": "SUB", "61": "CHANNEL", "62": "CULVERT"}.get(item)
    for finding in report.get("findings") or []:
        if finding.get("component") == component:
            return finding
    return None


def _component_quote(report: dict, item: str) -> dict | None:
    finding = _related_finding(report, item)
    if not finding:
        return None
    return _report_evidence(
        report,
        finding.get("quote") or finding.get("description") or "",
        finding.get("page"),
        quantity=f"{finding.get('quantity')} {finding.get('unit')}",
        coded_severity=finding.get("severity"),
        coded_urgency=finding.get("urgency"),
        component=f"{finding.get('component')} / {finding.get('element')}",
    )


def fast_deterioration(report: dict, history: list[dict]) -> list[dict]:
    """Deck, superstructure, or substructure dropped 2 or more points inside five years, and is still down."""
    if not history:
        return []
    series = []
    for row in history:
        try:
            year = int(row.get("NBI_YEAR"))
        except (TypeError, ValueError):
            continue
        series.append((year, row))
    if not series:
        return []
    latest_year, latest = series[-1]
    flags = []
    for item, (column, name) in RATING_ITEMS.items():
        if item not in {"58", "59", "60"}:
            continue
        now = numeric_rating(latest.get(column))
        if now is None:
            continue
        best = None
        for year, row in series:
            gap = latest_year - year
            if not 0 < gap <= DROP_YEARS:
                continue
            then = numeric_rating(row.get(column))
            if then is None or now > then - 2:
                continue
            drop = then - now
            if best is None or drop > best[0] or (drop == best[0] and year > best[1]):
                best = (drop, year, row, then)
        if not best:
            continue
        drop, year, row, then = best
        priority = 70 + drop * 5 + (8 if now <= 4 else 0)
        headline = (
            f"Flag for review: {name} fell from {then} ({CONDITION_WORD.get(then, '')}) in {year} "
            f"to {now} ({CONDITION_WORD.get(now, '')}) in {latest_year}, a drop of {drop} in {latest_year - year} year(s)."
        )
        flag = _base(report, "FAST_DETERIORATION", headline, priority)
        flag["evidence"] = [
            {
                "type": "data",
                "table": "derived_rating_history",
                "label": f"NBI {year} {name} = {then}",
                "row": {"NBI_YEAR": str(year), column: str(then), "CURRENT_STRUCTURE_NUMBER_008": row.get("CURRENT_STRUCTURE_NUMBER_008")},
            },
            {
                "type": "data",
                "table": "derived_rating_history",
                "label": f"NBI {latest_year} {name} = {now}",
                "row": {"NBI_YEAR": str(latest_year), column: str(now), "CURRENT_STRUCTURE_NUMBER_008": latest.get("CURRENT_STRUCTURE_NUMBER_008")},
            },
        ]
        flag["work"] = {
            "summary": f"Special inspection to confirm the {name} rating before a repair is scoped.",
            "keywords": name,
            "quantity": None,
            "unit": "",
        }
        flags.append(_finish(flag, column, year, latest_year))
    return flags


def flood_no_followup(report: dict, bridge: dict, peers: list[dict], orders: list[dict], floods: list[dict]) -> dict | None:
    """Return a flag, or a cleared record when a post-flood inspection is already on file.

    Uses the most recent Flood, Flash Flood, or Coastal Flood since 2021 within 15 km.
    """
    if not bridge or not over_water(bridge) or not floods:
        return None
    flood = floods[0]
    flood_date = _parse_date(flood["date"])
    if not flood_date:
        return None
    followups = []
    for peer in peers:
        if peer.get("inspection_type") != "post-flood":
            continue
        peer_date = _parse_date(peer.get("inspection_date"))
        if not peer_date or peer_date < flood_date:
            continue
        if (peer_date - flood_date).days > FOLLOWUP_DAYS:
            continue
        followups.append(peer)
    scour_orders = []
    for order in orders:
        opened = _parse_date(order.get("DATE_OPENED"))
        if not opened or opened < flood_date:
            continue
        work = (order.get("WORK_TYPE") or "").lower()
        if any(word in work for word in ("scour", "riprap", "undermin", "channel protection")):
            scour_orders.append(order)
    storm = {
        "type": "data",
        "table": "public_storm_events",
        "label": (
            f"NOAA {flood['EVENT_TYPE']} at {flood.get('BEGIN_LOCATION')} on {flood['date']}, "
            f"{flood['distance_km']} km from the bridge"
        ),
        "row": {
            "EVENT_ID": flood.get("EVENT_ID"),
            "EVENT_TYPE": flood.get("EVENT_TYPE"),
            "BEGIN_DATE_TIME": flood.get("BEGIN_DATE_TIME"),
            "BEGIN_LOCATION": flood.get("BEGIN_LOCATION"),
            "CZ_NAME": flood.get("CZ_NAME"),
            "BEGIN_LAT": flood.get("BEGIN_LAT"),
            "BEGIN_LON": flood.get("BEGIN_LON"),
            "distance_km": flood["distance_km"],
        },
    }
    if followups or scour_orders:
        follow = followups[0] if followups else None
        return {
            "kind": "cleared",
            "id": _flag_id("CLEARED_FLOOD", report.get("structure_number"), flood.get("EVENT_ID")),
            "bridge_id": report.get("structure_number"),
            "bdept": report.get("bdept"),
            "town": report.get("town"),
            "facility": report.get("facility"),
            "source": report.get("source"),
            "storm_event_id": str(flood.get("EVENT_ID")),
            "headline": (
                f"No flag: {flood['EVENT_TYPE'].lower()} at {flood.get('BEGIN_LOCATION')} on {flood['date']} "
                f"was {flood['distance_km']} km away, and a follow-up is on file."
            ),
            "evidence": [storm] + (
                [_report_evidence(
                    follow,
                    _flood_quote(follow) or f"Post-flood inspection dated {follow.get('inspection_date')}.",
                    _flood_page(follow),
                )] if follow else []
            ) + [
                {
                    "type": "data",
                    "table": "simulated_work_orders",
                    "label": "Scour work order opened after the flood",
                    "row": {key: order.get(key) for key in ("WORK_ORDER_ID", "DATE_OPENED", "WORK_TYPE", "STATUS")},
                }
                for order in scour_orders[:3]
            ],
        }
    later_reports = []
    for peer in peers:
        peer_date = _parse_date(peer.get("inspection_date"))
        if peer_date and peer_date >= flood_date:
            later_reports.append({
                "file": peer.get("filename"),
                "date": peer.get("inspection_date"),
                "type": peer.get("inspection_type"),
                "source": peer.get("source"),
            })
    priority = 78 if flood["date"] >= "2024-01-01" else 66
    headline = (
        f"Flag for review: NOAA {flood['EVENT_TYPE'].lower()} at {flood.get('BEGIN_LOCATION')} "
        f"on {flood['date']} was {flood['distance_km']} km away. "
        f"No post-flood special inspection and no scour work order afterward."
    )
    flag = _base(report, "FLOOD_NO_FOLLOWUP", headline, priority)
    flag["storm_event_id"] = str(flood.get("EVENT_ID"))
    flag["evidence"] = [
        storm,
        {
            "type": "data",
            "table": "inspection_reports",
            "label": "Reports and scour work orders after the flood",
            "row": {"reports_after_flood": later_reports, "scour_work_orders_after_flood": []},
        },
    ]
    flag["work"] = {
        "summary": "Post-flood channel and scour inspection. Riprap quantity is not in the storm record.",
        "keywords": "scour undermining riprap",
        "quantity": None,
        "unit": "",
    }
    return {"kind": "flag", "flag": _finish(flag, flood.get("EVENT_ID"))}


def _flood_quote(report: dict) -> str:
    for finding in report.get("findings") or []:
        description = finding.get("description") or ""
        if "flood" in description.lower():
            return description
    for note in report.get("remarks") or []:
        for sentence in _sentences(note.get("text") or ""):
            if "flood" in sentence.lower() and len(sentence) <= 400:
                return sentence
    return ""


def _flood_page(report: dict) -> int | None:
    for note in report.get("remarks") or []:
        if "flood" in (note.get("text") or "").lower():
            return note.get("page")
    for finding in report.get("findings") or []:
        if "flood" in (finding.get("description") or "").lower():
            return finding.get("page")
    return None


def _sentences(text: str) -> list[str]:
    parts = []
    buf = ""
    for chunk in text.replace("\n", " ").split(". "):
        buf = f"{buf}. {chunk}".strip(" .") if buf else chunk
        if len(buf) > 40:
            parts.append(buf.strip() + ("." if not buf.endswith(".") else ""))
            buf = ""
    if buf.strip():
        parts.append(buf.strip())
    return parts


def asap_no_work_order(report: dict, orders: list[dict]) -> list[dict]:
    """Immediate or ASAP deficiency with no matching work order opened on or after the report date."""
    report_date = _parse_date(report.get("inspection_date"))
    flags = []
    for finding in report.get("findings") or []:
        if finding.get("urgency") not in {"Immediate", "ASAP"}:
            continue
        match = _matching_order(finding, orders, report_date)
        if match:
            continue
        severe = finding.get("severity") in {"Severe", "Critical"}
        priority = 88 if finding.get("urgency") == "Immediate" else (82 if severe else 60)
        headline = (
            f"Flag for review: {finding.get('component')} / {finding.get('element')} coded "
            f"{finding.get('severity')} / {finding.get('urgency')} on {report.get('inspection_date')}, "
            f"with no matching work order opened afterward."
        )
        flag = _base(report, "ASAP_NO_WORK_ORDER", headline, priority)
        flag["evidence"] = [_report_evidence(
            report,
            finding.get("quote") or "",
            finding.get("page"),
            quantity=f"{finding.get('quantity')} {finding.get('unit')}",
            coded_severity=finding.get("severity"),
            coded_urgency=finding.get("urgency"),
            component=f"{finding.get('component')} / {finding.get('element')}",
        )]
        flag["work"] = _finding_work(finding)
        flags.append(_finish(flag, finding.get("number"), finding.get("description")))
    return flags


def _matching_order(finding: dict, orders: list[dict], report_date: date | None) -> dict | None:
    for order in orders:
        opened = _parse_date(order.get("DATE_OPENED"))
        if report_date and opened and opened < report_date:
            continue
        if _order_matches(finding, order.get("WORK_TYPE") or ""):
            return order
    return None


def _order_matches(finding: dict, work_type: str) -> bool:
    text = " ".join([
        finding.get("component") or "",
        finding.get("element") or "",
        finding.get("description") or "",
    ]).lower()
    work = work_type.lower()
    if any(word in text for word in ("scour", "undermin", "riprap")):
        return any(word in work for word in ("scour", "riprap", "undermin"))
    if "railing" in text or "guardrail" in text:
        return "rail" in work or "guardrail" in work
    if "joint" in text:
        return "joint" in work
    if "drain" in text or "scupper" in text:
        return "drain" in work or "scupper" in work
    if "bearing" in text:
        structural = any(word in text for word in ("frozen", "tipped", "section", "corrod", "undermin", "crack"))
        if structural:
            return "bearing" in work and "clean" not in work and "lubricat" not in work
        return "bearing" in work
    if any(word in text for word in ("diaphragm", "rusted-through", "rusted through", "section loss", "section-lost")):
        return any(word in work for word in ("steel", "shoring"))
    if "paint" in text and "corrosion" in text:
        return "paint" in work
    if any(word in text for word in ("rebar", "spall")):
        return "shoring" in work
    if "pothole" in text or (finding.get("component") == "DECK" and "spall" in text):
        return "pothole" in work or "crack" in work
    return False


def deferred_urgent(report: dict | None, order: dict, bridge: dict | None) -> dict | None:
    """Repair or emergency work left in Deferred - winter. Routine cleaning is not treated as urgent."""
    if (order.get("STATUS") or "") != "Deferred - winter":
        return None
    if (order.get("CATEGORY") or "") not in {"Repair", "Emergency"}:
        return None
    work = order.get("WORK_TYPE") or ""
    category = order.get("CATEGORY") or ""
    lower = work.lower()
    if category == "Emergency" or "shoring" in lower:
        priority = 80
    elif "rail" in lower or "guardrail" in lower:
        priority = 72
    elif "joint" in lower:
        priority = 66
    else:
        priority = 50
    anchor = report or {
        "structure_number": order.get("STRUCTURE_NUMBER_008"),
        "bdept": (bridge or {}).get("bdept") or order.get("BDEPT") or "",
        "bin": (bridge or {}).get("bin") or "",
        "town": (bridge or {}).get("TOWN") or order.get("TOWN") or "",
        "facility": ((bridge or {}).get("FACILITY_CARRIED_007") or "").strip(),
        "district": str((bridge or {}).get("HIGHWAY_DISTRICT_002") or "").zfill(2),
        "file": "",
        "filename": "",
        "inspection_date": "",
        "inspection_type": "",
        "source": "SIMULATED",
    }
    headline = (
        f"Flag for review: {order.get('WORK_ORDER_ID')} ({work}) is {order.get('STATUS')}. "
        f"Opened {order.get('DATE_OPENED')} as {category}."
    )
    flag = _base(anchor, "DEFERRED_URGENT", headline, priority)
    if not report:
        flag["source"] = "SIMULATED"
    flag["evidence"] = [{
        "type": "data",
        "table": "simulated_work_orders",
        "label": f"{order.get('WORK_ORDER_ID')} status is Deferred - winter",
        "row": {
            "WORK_ORDER_ID": order.get("WORK_ORDER_ID"),
            "STRUCTURE_NUMBER_008": order.get("STRUCTURE_NUMBER_008"),
            "BDEPT": order.get("BDEPT"),
            "DATE_OPENED": order.get("DATE_OPENED"),
            "WORK_TYPE": work,
            "CATEGORY": category,
            "CREW": order.get("CREW"),
            "STATUS": order.get("STATUS"),
            "EST_HOURS": order.get("EST_HOURS"),
        },
    }]
    flag["work"] = {
        "summary": f"Reschedule {order.get('WORK_ORDER_ID')}: {work}",
        "keywords": work,
        "quantity": None,
        "unit": "",
        "existing_work_order": order.get("WORK_ORDER_ID"),
        "existing_crew": order.get("CREW"),
    }
    return _finish(flag, order.get("WORK_ORDER_ID"))


def severity_mismatch(report: dict) -> tuple[list[dict], list[dict]]:
    """Handbook section 4.6.4. Returns flags and non-flag notes where the coding matches."""
    flags = []
    notes = []
    for finding in report.get("findings") or []:
        decision = _handbook_decision(finding)
        if decision is None:
            continue
        grok = _grok_review(finding) if grok_configured() else None
        if decision["consistent"]:
            notes.append({
                "bdept": report.get("bdept"),
                "file": report.get("file"),
                "text": decision["reason"],
                "quote": finding.get("quote"),
                "page": finding.get("page"),
            })
            continue
        priority = 97 if "undermin" in decision["reason"].lower() else 86
        if finding.get("severity") == "Critical":
            priority = 92
        headline = (
            f"Flag for review: {finding.get('component')} / {finding.get('element')} — "
            f"\"{finding.get('description')}\" is coded {finding.get('severity')} / {finding.get('urgency')}. "
            f"{decision['reason']}"
        )
        flag = _base(report, "SEVERITY_MISMATCH", headline, priority)
        flag["evidence"] = [
            _report_evidence(
                report,
                finding.get("quote") or "",
                finding.get("page"),
                quantity=f"{finding.get('quantity')} {finding.get('unit')}",
                coded_severity=finding.get("severity"),
                coded_urgency=finding.get("urgency"),
                component=f"{finding.get('component')} / {finding.get('element')}",
            ),
            {"type": "handbook", "quote": decision["handbook_quote"], "citation": HANDBOOK_CITE},
        ]
        extra_quote = decision.get("contrast_quote")
        if extra_quote:
            flag["evidence"].append({"type": "handbook", "quote": extra_quote, "citation": HANDBOOK_CITE})
        channel_note = _channel_good_note(report, finding)
        if channel_note:
            flag["evidence"].append(channel_note)
        if grok:
            flag["evidence"].append({
                "type": "grok",
                "quote": grok.get("reason") or "",
                "consistent": grok.get("consistent"),
                "expected_severity": grok.get("expected_severity"),
            })
            flag["method"] = "handbook+grok"
        else:
            flag["method"] = "handbook-4.6.4"
        flag["expected_severity"] = decision["expected_severity"]
        flag["work"] = _finding_work(finding)
        flags.append(_finish(flag, finding.get("number"), decision["expected_severity"]))
    public_note = _public_severity_note(report)
    if public_note:
        notes.append(public_note)
    return flags, notes


def _handbook_decision(finding: dict) -> dict | None:
    text = f"{finding.get('element') or ''} {finding.get('description') or ''}".lower()
    severity = finding.get("severity") or ""
    urgency = finding.get("urgency") or ""
    if not severity:
        return None
    undermining = "undermin" in text
    considerable_scour = "scour" in text and any(
        token in text for token in ("footing", "considerable", "deep", "abutment")
    )
    try:
        quantity = float(finding.get("quantity") or 0)
    except (TypeError, ValueError):
        quantity = 0
    large_scour = "scour" in text and finding.get("unit") in {"LF", "FT"} and quantity >= 100
    exposed_rebar = "rebar" in text and ("exposed" in text or "section-lost" in text or "section lost" in text)
    section_loss = any(token in text for token in ("section loss", "section-lost", "loss of section", "rusted-through", "rusted through"))

    if severity == "Critical" and urgency != "Immediate":
        return {
            "consistent": False,
            "expected_severity": "Critical",
            "reason": "Handbook section 4.6.4 says a critical structural deficiency needs Immediate corrective action.",
            "handbook_quote": CRITICAL_QUOTE,
            "contrast_quote": None,
        }
    if urgency == "Immediate" and severity != "Critical":
        return {
            "consistent": False,
            "expected_severity": "Critical",
            "reason": "Handbook section 4.6.4 reserves the Immediate urgency code for critical structural or critical hazard deficiencies.",
            "handbook_quote": URGENCY_QUOTE,
            "contrast_quote": None,
        }
    if undermining or considerable_scour or large_scour:
        if RANK.get(severity, 0) < RANK["Severe"]:
            return {
                "consistent": False,
                "expected_severity": "Severe",
                "reason": "Handbook section 4.6.4 lists considerable scouring or undermining as a Severe deficiency. Minor scouring is the Minor example.",
                "handbook_quote": SEVERE_QUOTE,
                "contrast_quote": MINOR_QUOTE,
            }
        return {
            "consistent": True,
            "expected_severity": severity,
            "reason": f"Undermining or considerable scour is coded {severity}, which meets the Severe example in section 4.6.4.",
            "handbook_quote": SEVERE_QUOTE,
        }
    if exposed_rebar and RANK.get(severity, 0) < RANK["Severe"]:
        return {
            "consistent": False,
            "expected_severity": "Severe",
            "reason": "Handbook section 4.6.4 lists exposed and corroding rebars as a Severe example. This finding reports exposed rebar and is coded below Severe.",
            "handbook_quote": SEVERE_QUOTE,
            "contrast_quote": MINOR_QUOTE,
        }
    if section_loss and "paint system failed" not in text and RANK.get(severity, 0) < RANK["Severe"]:
        return {
            "consistent": False,
            "expected_severity": "Severe",
            "reason": "Handbook section 4.6.4 lists measurable loss of section as a Severe example. This finding describes section loss and is coded below Severe.",
            "handbook_quote": SEVERE_QUOTE,
            "contrast_quote": MINOR_QUOTE,
        }
    return None


def _channel_good_note(report: dict, finding: dict) -> dict | None:
    if "undermin" not in (finding.get("description") or "").lower() and finding.get("element") != "Scour":
        return None
    channel = (report.get("ratings") or {}).get("61") or {}
    rating = channel.get("rating")
    if rating is None or rating < 7:
        return None
    quote = ""
    page = None
    for note in report.get("remarks") or []:
        if "channel" in note.get("text", "").lower() and "good" in note.get("text", "").lower():
            for sentence in _sentences(note["text"]):
                if "channel" in sentence.lower():
                    quote = sentence
                    page = note.get("page")
                    break
    if not quote:
        quote = f"Item 61 channel rating on this report is {rating} ({channel.get('word')})."
        page = 1
    return _report_evidence(report, quote, page)


def _public_severity_note(report: dict) -> dict | None:
    if report.get("source") != "PUBLIC":
        return None
    blob = " ".join(note.get("text") or "" for note in report.get("remarks") or [])
    if "undermin" not in blob.lower():
        return None
    codes = report.get("deficiency_codes") or []
    severe_codes = [code for code in codes if code.startswith("S-") or code.startswith("C-")]
    sentence = ""
    page = None
    for note in report.get("remarks") or []:
        if "undermin" in (note.get("text") or "").lower():
            for item in _sentences(note["text"]):
                if "undermin" in item.lower():
                    sentence = item
                    page = note.get("page")
                    break
    if not sentence:
        return None
    if severe_codes:
        return {
            "bdept": report.get("bdept"),
            "file": report.get("file"),
            "page": page,
            "quote": sentence,
            "text": (
                f"The remarks describe undermining, and the form carries a severe or critical code "
                f"({', '.join(severe_codes[:6])}). That matches handbook section 4.6.4. No severity flag."
            ),
        }
    return None


def _grok_review(finding: dict) -> dict | None:
    system = (
        "You check one bridge-inspection finding against the MassDOT handbook excerpt. "
        "Return only JSON: {\"consistent\": bool, \"expected_severity\": \"Minor|Moderate|Severe|Critical\", "
        "\"reason\": str, \"handbook_quote\": str}. "
        "The handbook_quote must be copied from the excerpt. Do not invent a defect."
    )
    user = (
        f"Finding: {finding.get('description')}\n"
        f"Coded severity: {finding.get('severity')}\n"
        f"Coded urgency: {finding.get('urgency')}\n\n"
        f"Excerpt:\n{MINOR_QUOTE}\n{SEVERE_QUOTE}\n{CRITICAL_QUOTE}\n{URGENCY_QUOTE}"
    )
    result = ask_json(system, user)
    if not result or "consistent" not in result:
        return None
    quote = str(result.get("handbook_quote") or "")
    known = " ".join([MINOR_QUOTE, SEVERE_QUOTE, CRITICAL_QUOTE, URGENCY_QUOTE])
    if quote and quote[:80] not in known and quote[:40] not in known:
        result["handbook_quote"] = ""
    return result


def review_report(report: dict, peers: list[dict], bridge: dict | None, history: list[dict], orders: list[dict]) -> dict:
    """Checks that belong to a single report."""
    flags = []
    notes = []
    if bridge:
        flags.extend(rating_conflict(report, peers, history))
        flags.extend(asap_no_work_order(report, orders))
    severity_flags, severity_notes = severity_mismatch(report)
    flags.extend(severity_flags)
    notes.extend(severity_notes)
    return {"flags": flags, "notes": notes}
