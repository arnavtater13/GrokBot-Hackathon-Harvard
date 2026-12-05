"""Reviewer inbox. Reads cache/flags.json. A person approves every flag.

Run from the project root:
    python3 -m agent.batch
    streamlit run app/app.py
"""

from __future__ import annotations

import csv
import io
import json
import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent.context import BridgeDB, CONDITION_WORD, RATING_ITEMS, numeric_rating
from agent.workorders import draft_work_order

CACHE = ROOT / "cache"
FLAGS_PATH = CACHE / "flags.json"
DECISIONS_PATH = CACHE / "decisions.json"
ORDERS_PATH = CACHE / "work_orders.json"

CHECKS = [
    "SEVERITY_MISMATCH",
    "RATING_CONFLICT",
    "FAST_DETERIORATION",
    "FLOOD_NO_FOLLOWUP",
    "ASAP_NO_WORK_ORDER",
    "DEFERRED_URGENT",
]

st.set_page_config(page_title="Bridge inspection QA", layout="wide")
st.markdown(
    """
    <style>
      .qa-header { background:#0B3A5B; color:#fff; padding:16px 20px; border-radius:10px; margin-bottom:12px; }
      .qa-header h1 { margin:0; font-size:1.45rem; font-weight:650; }
      .qa-header p { margin:6px 0 0; color:#D5E3EF; font-size:0.95rem; }
      .banner-bad { background:#F8E8E8; border-left:4px solid #9B2335; padding:10px 12px; border-radius:6px; }
      .banner-ok { background:#E7F5EE; border-left:4px solid #1F7A4D; padding:10px 12px; border-radius:6px; }
      .quote { font-size:1.02rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text())


def save_json(path: Path, payload) -> None:
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(payload, indent=2))


@st.cache_data
def load_packet(mtime: float):
    return json.loads(FLAGS_PATH.read_text())


@st.cache_resource
def load_db():
    return BridgeDB()


def money(value) -> str:
    if value is None or value == "":
        return "—"
    return f"${float(value):,.0f}" if float(value) >= 100 else f"${float(value):,.2f}"


def find_flag(flags, bdept, check, needle):
    for flag in flags:
        if flag.get("bdept") == bdept and flag.get("check_type") == check and needle.lower() in json.dumps(flag).lower():
            return flag
    return None


def status_of(flag_id, decisions) -> str:
    return (decisions.get(flag_id) or {}).get("status") or "pending"


def next_order_id(orders: list[dict]) -> str:
    numbers = []
    for order in orders:
        try:
            numbers.append(int(str(order.get("id", "")).split("-")[-1]))
        except ValueError:
            continue
    return f"WO-QC-{(max(numbers) if numbers else 0) + 1:04d}"


def orders_csv(orders: list[dict]) -> str:
    columns = [
        "id", "action", "status", "bdept", "town", "structure_number", "check_type",
        "headline", "scope", "item_description", "quantity", "quantity_unit", "quantity_basis",
        "low_bid_unit", "office_estimate_unit", "extended_low_bid", "project_id", "bid_open_date",
        "source_pdf", "crew", "crew_reason", "suggested_start", "winter_restriction",
        "existing_work_order", "report_file", "report_date", "source", "reviewer_note", "created_on",
    ]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(orders)
    return buffer.getvalue()


def decide(flag, action, note, db):
    decisions = load_json(DECISIONS_PATH, {})
    orders = load_json(ORDERS_PATH, [])
    orders = [order for order in orders if order.get("flag_id") != flag["id"]]
    record = {
        "status": action,
        "note": note,
        "at": datetime.now().isoformat(timespec="seconds"),
    }
    if action in {"approved", "reinspect"}:
        draft = draft_work_order(
            flag, db, note=note, action="reinspect" if action == "reinspect" else "repair"
        )
        draft["id"] = next_order_id(orders)
        draft["status"] = "draft"
        orders.append(draft)
        record["work_order_id"] = draft["id"]
    decisions[flag["id"]] = record
    save_json(DECISIONS_PATH, decisions)
    save_json(ORDERS_PATH, orders)


def reset_decision(flag_id):
    decisions = load_json(DECISIONS_PATH, {})
    orders = [order for order in load_json(ORDERS_PATH, []) if order.get("flag_id") != flag_id]
    decisions.pop(flag_id, None)
    save_json(DECISIONS_PATH, decisions)
    save_json(ORDERS_PATH, orders)


def jump_flag(flag_id):
    st.session_state.view = "flag"
    st.session_state.flag_pick = flag_id
    st.session_state.source_filter = "All"
    st.session_state.status_filter = "All"
    st.session_state.check_filter = []
    st.session_state.search = ""


def jump_cleared(cleared_id):
    st.session_state.view = "cleared"
    st.session_state.cleared_pick = cleared_id


def jump_report(filename):
    st.session_state.view = "report"
    st.session_state.report_pick = filename


def render_evidence(items: list[dict]):
    for item in items:
        kind = item.get("type")
        if kind == "report":
            page = f"page {item['page']}" if item.get("page") else "report"
            coding = ""
            if item.get("coded_severity"):
                coding = f" · coded {item['coded_severity']} / {item.get('coded_urgency')}"
            qty = f" · {item['quantity']}" if item.get("quantity") else ""
            st.markdown(f"**Report quote** · {page}{qty}{coding}")
            st.markdown(f"> {item.get('quote') or ''}")
            if item.get("file"):
                st.caption(item["file"])
        elif kind == "handbook":
            st.markdown(f"**Handbook** · {item.get('citation')}")
            st.markdown(f"> {item.get('quote')}")
        elif kind == "data":
            st.markdown(f"**{item.get('table')}** · {item.get('label')}")
            row = item.get("row") or {}
            bits = []
            for key, value in row.items():
                if value in (None, "", [], {}):
                    bits.append(f"{key}: none")
                elif isinstance(value, list):
                    shown = ", ".join(json.dumps(entry) if isinstance(entry, dict) else str(entry) for entry in value[:6])
                    bits.append(f"{key}: {shown or 'none'}")
                else:
                    bits.append(f"{key}: {value}")
            st.caption(" · ".join(bits))
        elif kind == "grok":
            verdict = "consistent" if item.get("consistent") else "not consistent"
            st.markdown(f"**Grok review** · {verdict}")
            st.markdown(item.get("quote") or "")


def render_work_order(order: dict, title: str):
    st.subheader(title)
    if order.get("id"):
        st.caption(order["id"])
    st.write(order.get("scope") or "")
    cols = st.columns(3)
    extended = order.get("extended_low_bid")
    cols[0].metric("Low-bid total", money(extended) if extended is not None else "Unit price only")
    cols[1].metric("Crew", order.get("crew") or "—")
    cols[2].metric("Suggested start", order.get("suggested_start") or "—")
    if order.get("item_description"):
        st.write(
            f"**{order['item_description']}** · {money(order.get('low_bid_unit'))} per {order.get('item_unit') or 'unit'}"
            f" low bid · office estimate {money(order.get('office_estimate_unit'))}"
        )
        st.caption(
            f"Project {order.get('project_id')} · bid opening {order.get('bid_open_date')} · {order.get('source_pdf')}"
        )
    if order.get("quantity") is not None:
        st.write(f"Planning quantity {order['quantity']:g} {order.get('quantity_unit') or ''}")
    if order.get("quantity_basis"):
        st.caption(order["quantity_basis"])
    if order.get("reviewer_note"):
        st.write(f"Note: {order['reviewer_note']}")
    if order.get("crew_reason"):
        st.write(order["crew_reason"])
    if order.get("winter_restriction"):
        st.caption(f"Winter restriction: {order['winter_restriction']}")
    if order.get("existing_work_order"):
        st.caption(f"Existing order {order['existing_work_order']}")


def render_history(db, structure_number: str):
    rows = []
    for row in db.history_for(structure_number)[-12:]:
        record = {"Year": row.get("NBI_YEAR")}
        blank = True
        for _item, (column, name) in RATING_ITEMS.items():
            if name == "culvert":
                continue
            value = numeric_rating(row.get(column))
            record[name] = "" if value is None else str(value)
            if value is not None:
                blank = False
        if not blank:
            rows.append(record)
    if rows:
        st.markdown("**NBI rating history**")
        st.dataframe(rows, hide_index=True, width="stretch")


def render_flag(flag, decisions, orders, db):
    st.markdown(f"<div class='banner-bad'><strong>Flag for review.</strong> {flag['headline']}</div>", unsafe_allow_html=True)
    meta = (
        f"{flag.get('bdept')} · {flag.get('town')} · {flag.get('facility') or 'facility not on the inventory row'}"
        f" · district {flag.get('district') or '—'} · {flag.get('report_kind') or 'report'} {flag.get('report_date') or ''}"
        f" · {flag.get('source')} · priority {flag.get('priority')}"
    )
    st.caption(meta)
    if flag.get("source") == "PUBLIC":
        st.info("Real public inspection report. The bridge, the NBI history, and the file are published records.")
    else:
        st.caption("Simulated report: the findings are synthetic. The bridge identity and the NBI ratings are real.")
    if flag.get("method"):
        st.caption(f"Severity rule: {flag['method']}. Expected severity: {flag.get('expected_severity') or '—'}.")
    render_evidence(flag.get("evidence") or [])
    if flag.get("bridge_id"):
        render_history(db, flag["bridge_id"])
    siblings = []
    if flag.get("check_type") == "FLOOD_NO_FOLLOWUP" and flag.get("storm_event_id"):
        siblings = [
            other for other in st.session_state.get("_flags", [])
            if other.get("storm_event_id") == flag.get("storm_event_id") and other["id"] != flag["id"]
        ]
    if siblings:
        st.markdown("**Same storm, other bridges with no follow-up**")
        st.write(", ".join(sorted({item["bdept"] for item in siblings})))

    decision = decisions.get(flag["id"])
    saved = next((order for order in orders if order.get("flag_id") == flag["id"]), None)
    if decision and decision.get("status") == "dismissed" and not saved:
        st.info("Dismissed. No work order was written.")
        if decision.get("note"):
            st.write(decision["note"])
        if st.button("Reset this decision", key=f"reset-{flag['id']}"):
            reset_decision(flag["id"])
            st.rerun()
        return
    if saved:
        render_work_order(saved, "Draft on the review list" if decision and decision.get("status") == "approved" else "Re-inspection draft")
        st.caption(f"Recorded {decision.get('at')} · {decision.get('status')}")
        if st.button("Reset this decision", key=f"reset-{flag['id']}"):
            reset_decision(flag["id"])
            st.rerun()
        return

    proposal = draft_work_order(flag, db, action="repair")
    render_work_order(proposal, "Proposed work order — not issued until you approve")
    note = st.text_input("Note for the file", key=f"note-{flag['id']}")
    approve, dismiss, reinspect = st.columns(3)
    if approve.button("Approve", type="primary", key=f"ok-{flag['id']}"):
        decide(flag, "approved", note, db)
        st.rerun()
    if dismiss.button("Dismiss", key=f"no-{flag['id']}"):
        decide(flag, "dismissed", note, db)
        st.rerun()
    if reinspect.button("Send for re-inspection", key=f"re-{flag['id']}"):
        decide(flag, "reinspect", note, db)
        st.rerun()


def render_cleared(item, flags):
    st.markdown(f"<div class='banner-ok'><strong>No flood flag.</strong> {item['headline']}</div>", unsafe_allow_html=True)
    st.caption(f"{item.get('bdept')} · {item.get('town')} · {item.get('facility')} · {item.get('source')}")
    render_evidence(item.get("evidence") or [])
    same = [flag for flag in flags if flag.get("storm_event_id") == item.get("storm_event_id")]
    if same:
        st.markdown("**Bridges within 15 km of this storm that have no follow-up**")
        for flag in same:
            st.write(f"{flag['bdept']} · {flag['town']} · {flag['source']} · {flag['headline']}")


def render_report(report, flags, notes, db):
    st.subheader(f"{report.get('bdept') or report.get('filename')} · {report.get('town') or 'public file'}")
    st.caption(
        f"{report.get('source')} · {report.get('inspection_type')} · {report.get('inspection_date') or 'date not read'} · {report.get('filename')}"
    )
    if report.get("parse_notes"):
        for note in report["parse_notes"]:
            st.warning(note)
    if report.get("structure_number"):
        st.write(f"Structure {report['structure_number']} · {report.get('facility')}")
        render_history(db, report["structure_number"])
    bridge_flags = [flag for flag in flags if flag.get("bridge_id") and flag.get("bridge_id") == report.get("structure_number")]
    if bridge_flags:
        st.markdown("**Flags on this bridge**")
        for flag in bridge_flags:
            st.write(f"{flag['priority']} · {flag['check_type']} · {flag['headline']}")
    else:
        st.info("No flag on this file. Inventory checks still ran where the bridge is in the NBI extract.")
    file_notes = [note for note in notes if note.get("file") == report.get("file")]
    for note in file_notes:
        st.markdown("<div class='banner-ok'><strong>Checked against the handbook. No severity flag.</strong></div>", unsafe_allow_html=True)
        if note.get("quote"):
            st.markdown(f"> {note['quote']}")
            st.caption(f"page {note.get('page')}" if note.get("page") else "")
        st.write(note.get("text"))
    remarks = report.get("remarks") or []
    if remarks:
        with st.expander("Remarks read from the PDF"):
            for note in remarks[:4]:
                st.caption(f"page {note.get('page')}")
                st.write(note.get("text"))


def main():
    st.markdown(
        """
        <div class="qa-header">
          <h1>Bridge inspection QA</h1>
          <p>Every report is checked. A person approves every flag. Nothing is issued on its own.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if not FLAGS_PATH.exists():
        st.error("No cache yet. From the project folder run: python3 -m agent.batch")
        return

    packet = load_packet(FLAGS_PATH.stat().st_mtime)
    db = load_db()
    flags = packet["flags"]
    cleared = packet["cleared"]
    notes = packet["notes"]
    reports = packet["reports"]
    summary = packet["summary"]
    decisions = load_json(DECISIONS_PATH, {})
    orders = load_json(ORDERS_PATH, [])
    st.session_state._flags = flags

    counts = {"pending": 0, "approved": 0, "dismissed": 0, "reinspect": 0}
    for flag in flags:
        counts[status_of(flag["id"], decisions)] = counts.get(status_of(flag["id"], decisions), 0) + 1
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Reports checked", summary["primary_reports"])
    c2.metric("Flags", summary["flags"])
    c3.metric("Pending", counts["pending"])
    c4.metric("Approved", counts["approved"])
    c5.metric("Re-inspect", counts["reinspect"])
    st.caption(
        f"{summary['simulated_reports']} simulated reports and {summary['public_reports']} public files. "
        f"{summary['prior_reports']} prior-cycle reports were used only for comparison. "
        "Simulated findings are synthetic. NBI ratings, NOAA storms, 2026 bid prices, and the public Ashfield reports are published records. "
        f"Generated {packet.get('generated_on')}."
    )

    becket = find_flag(flags, "B-03-052", "SEVERITY_MISMATCH", "undermining at abutment footing")
    bellevue = find_flag(flags, "B-16-117", "RATING_CONFLICT", "substructure")
    apple = find_flag(flags, "A-13-020", "FAST_DETERIORATION", "substructure")
    ashfield = next((item for item in cleared if item.get("bdept") == "A-13-001"), None)
    williamsburg = next((report for report in reports if report.get("bdept") == "A-13-024" and report.get("source") == "PUBLIC"), None)

    st.markdown("**Demo path**")
    d1, d2, d3, d4, d5 = st.columns(5)
    if becket and d1.button("1 · Becket scour", width="stretch"):
        jump_flag(becket["id"])
        st.rerun()
    if bellevue and d2.button("2 · Bellevue rating", width="stretch"):
        jump_flag(bellevue["id"])
        st.rerun()
    if ashfield and d3.button("3 · Ashfield follow-up", width="stretch"):
        jump_cleared(ashfield["id"])
        st.rerun()
    if apple and d4.button("4 · Real Apple Valley", width="stretch"):
        jump_flag(apple["id"])
        st.rerun()
    if williamsburg and d5.button("5 · Real Williamsburg Rd", width="stretch"):
        jump_report(williamsburg["filename"])
        st.rerun()

    with st.sidebar:
        st.header("Export")
        st.write(f"{len(orders)} draft work order(s) on the list. {counts['dismissed']} flag(s) dismissed.")
        st.download_button(
            "Download work orders CSV",
            orders_csv(orders),
            file_name="draft_work_orders.csv",
            mime="text/csv",
            disabled=not orders,
        )
        st.caption("Approve writes a draft. Dismiss writes nothing. Re-inspect writes an inspection task with no bid price.")
        if summary.get("unparsed"):
            st.markdown("**Files that are not inspection reports**")
            for item in summary["unparsed"]:
                st.caption(f"{item['file']}: {'; '.join(item['notes'])}")

    for key, default in {
        "view": "flag",
        "min_pri": 90,
        "source_filter": "All",
        "status_filter": "All",
        "check_filter": [],
        "search": "",
    }.items():
        if key not in st.session_state:
            st.session_state[key] = default

    f1, f2, f3, f4 = st.columns([1.2, 1.4, 1, 1.4])
    f1.slider("Minimum priority", 0, 100, key="min_pri")
    f2.multiselect("Check", CHECKS, key="check_filter", placeholder="All checks")
    f3.selectbox("Source", ["All", "PUBLIC", "SIMULATED"], key="source_filter")
    f4.selectbox("Decision", ["All", "pending", "approved", "dismissed", "reinspect"], key="status_filter")
    st.text_input("Search bridge, town, or wording", key="search")

    query = st.session_state.search.strip().lower()
    filtered = []
    for flag in flags:
        if flag["priority"] < st.session_state.min_pri:
            continue
        if st.session_state.check_filter and flag["check_type"] not in st.session_state.check_filter:
            continue
        if st.session_state.source_filter != "All" and flag.get("source") != st.session_state.source_filter:
            continue
        if st.session_state.status_filter != "All" and status_of(flag["id"], decisions) != st.session_state.status_filter:
            continue
        if query and query not in json.dumps(flag).lower():
            continue
        filtered.append(flag)

    st.caption(f"{len(filtered)} flags in this view, worst first. {counts['pending']} still pending across the full set.")
    st.dataframe(
        [
            {
                "priority": flag["priority"],
                "decision": status_of(flag["id"], decisions),
                "source": flag.get("source"),
                "bridge": flag.get("bdept"),
                "town": flag.get("town"),
                "check": flag["check_type"],
                "headline": flag["headline"][:140],
            }
            for flag in filtered[:80]
        ],
        hide_index=True,
        height=280,
        width="stretch",
    )

    ids = [flag["id"] for flag in filtered]
    labels = {
        flag["id"]: f"{flag['priority']} · {status_of(flag['id'], decisions)} · {flag.get('bdept')} {flag.get('town')} · {flag['check_type']} · {flag['headline'][:90]}"
        for flag in filtered
    }
    if ids and st.session_state.get("flag_pick") not in ids:
        st.session_state.flag_pick = ids[0]
    if ids:
        st.selectbox(
            "Open a flag",
            ids,
            format_func=lambda flag_id: labels[flag_id],
            key="flag_pick",
            on_change=lambda: st.session_state.update(view="flag"),
        )

    st.divider()
    view = st.session_state.view
    if view != "flag":
        st.caption("The panel below is the demo selection. The Open a flag list is unchanged, and the priority filter stays where you set it.")
    if view == "cleared" and ashfield:
        render_cleared(ashfield, flags)
    elif view == "report":
        chosen = next((report for report in reports if report.get("filename") == st.session_state.get("report_pick")), None)
        if chosen:
            render_report(chosen, flags, notes, db)
        else:
            st.info("Pick a report.")
    elif ids:
        selected = next(flag for flag in filtered if flag["id"] == st.session_state.flag_pick)
        render_flag(selected, decisions, orders, db)
    else:
        st.info("No flags match these filters.")


main()
