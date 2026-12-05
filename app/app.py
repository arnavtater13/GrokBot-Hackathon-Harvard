"""BridgeQA reviewer inbox.  Run:  streamlit run app/app.py
Needs out/flags.json  ->  python scripts/run_all.py
"""
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent import context as ctx  # noqa: E402
from agent.work_orders import draft  # noqa: E402

st.set_page_config(page_title="BridgeQA", layout="wide")

CHECK_NAMES = {
    "CRITICAL_NOT_IMMEDIATE": "Critical not coded Immediate",
    "REPORTS_DISAGREE": "Two reports disagree",
    "RATING_CONFLICT_NBI": "Report vs NBI rating conflict",
    "FAST_DETERIORATION": "Fast deterioration (NBI history)",
    "SEVERITY_BELOW_HANDBOOK": "Severity below handbook",
    "RATING_TOO_HIGH_FOR_FINDINGS": "Rating too high for findings",
    "URGENT_NO_WORK_ORDER": "Urgent item, no work order",
    "FLOOD_NO_FOLLOWUP": "Flood, no follow-up",
    "URGENT_WORK_DEFERRED": "Urgent work deferred for winter",
}
ICON = {"report": "📄", "handbook": "📘", "nbi": "🏛️", "work_orders": "🛠️", "noaa": "🌧️"}

path = ROOT / "out" / "flags.json"
if not path.exists():
    st.error("Run `python scripts/run_all.py` first.")
    st.stop()
data = json.loads(path.read_text())
flags = data["flags"]
st.session_state.setdefault("decisions", {})
dec = st.session_state.decisions

# ---------------- header
st.title("BridgeQA")
st.caption("Federal rules (23 CFR 650.313) require states to quality-check bridge inspections. Reviewers sample a few. "
           "BridgeQA checks every report against MassDOT's handbook, the NBI record, NOAA floods and work orders, "
           "and flags what doesn't add up. A human decides every flag.")
m = st.columns(5)
m[0].metric("Reports checked", data["reports_checked"])
m[1].metric("Bridges scanned", data["bridges"])
m[2].metric("Flags", len(flags))
m[3].metric("Approved", sum(v["decision"] == "Approve" for v in dec.values()))
m[4].metric("Dismissed", sum(v["decision"] == "Dismiss" for v in dec.values()))

# ---------------- filters
with st.sidebar:
    st.header("Filter")
    checks = st.multiselect("Check", list(CHECK_NAMES), default=list(CHECK_NAMES), format_func=CHECK_NAMES.get)
    min_p = st.slider("Minimum priority", 0, 100, 60)
    town = st.text_input("Town or BR. DEPT. NO. contains")
    hide_done = st.checkbox("Hide decided flags", True)
    st.divider()
    st.subheader("Patterns across all reports")
    counts = pd.Series([CHECK_NAMES[f["check"]] for f in flags]).value_counts()
    st.dataframe(counts.rename("flags"), width="stretch")

view = [f for f in flags if f["check"] in checks and f["priority"] >= min_p
        and (not town or town.lower() in (f["town"] + f["br_dept_no"]).lower())
        and not (hide_done and f["id"] in dec)]

left, right = st.columns([2, 3])
with left:
    st.subheader(f"Inbox ({len(view)})")
    if not view:
        st.info("Nothing left at this filter.")
        st.stop()
    labels = [f"[{f['priority']}] {f['br_dept_no']} {f['town']} · {CHECK_NAMES[f['check']]}" for f in view]
    i = st.radio("flags", range(len(view)), format_func=lambda k: labels[k], label_visibility="collapsed")
f = view[i]

with right:
    st.subheader(f"{f['br_dept_no']} · {f['town']}")
    st.markdown(f"**{CHECK_NAMES[f['check']]}** · priority {f['priority']}")
    st.warning(f["headline"])
    st.write(f["detail"])
    st.markdown("**Evidence**")
    for e in f["evidence"]:
        st.markdown(f"{ICON.get(e['kind'], '•')} {e['text']}  \n<small>_{e['ref']}_</small>", unsafe_allow_html=True)

    if f["bridge"]:
        b = ctx.bridge_info(f["bridge"])
        h = ctx.rating_history(f["bridge"])
        if len(h):
            with st.expander("NBI rating history (0-9, 4 or less = Poor)", expanded=f["check"] in ("FAST_DETERIORATION", "RATING_CONFLICT_NBI")):
                st.line_chart(h.set_index("NBI_YEAR").apply(pd.to_numeric, errors="coerce"))
        if b:
            st.caption(f"{b.get('FACILITY_CARRIED_007', '').strip()} over {b.get('FEATURES_DESC_006A', '').strip()} · built {b.get('YEAR_BUILT_027')} · "
                       f"{b.get('ADT_029')} vehicles/day · structure no. {f['bridge']}")

    st.markdown(f"**Suggested action:** {f['suggested_action']}")
    note = st.text_input("Reviewer note", key=f"note-{f['id']}")
    c = st.columns(3)
    for col, label in zip(c, ["Approve", "Re-inspect", "Dismiss"]):
        if col.button(label, key=f"{label}-{f['id']}", type="primary" if label == "Approve" else "secondary", width="stretch"):
            dec[f["id"]] = {"decision": label, "note": note, "flag": f, "work_order": draft(f) if label == "Approve" else None}
            st.rerun()

# ---------------- approved -> work orders
wos = [v["work_order"] | {"reviewer_note": v["note"]} for v in dec.values() if v["work_order"]]
if wos:
    st.divider()
    st.subheader("Draft work orders (approved flags)")
    for w in wos:
        with st.container(border=True):
            st.markdown(f"**{w['work_order_id']}** · {w['br_dept_no']} {w['town']} · {w['work_type']} · {w['category']}")
            st.write(w["description"], f"({w['qty']})" if w["qty"] else "")
            cost = w["cost_estimate"]
            st.write(f"Crew: **{w['crew']}** · earliest start **{w['earliest_start'] or 'TBD'}** · {w['scheduling_note']}")
            if cost:
                st.write(f"Estimate: {cost['qty']:g} {cost['unit']} × ${cost['unit_price']:,.0f} = **${cost['total']:,.0f}** "
                         f"(low bid, {cost['item']})")
            if w["price_references"]:
                st.caption("Reference prices from 2026 MassDOT bid tabs")
                st.dataframe(pd.DataFrame(w["price_references"]), hide_index=True)
            st.caption(w["status"])
    log = pd.DataFrame([{"flag": v["flag"]["id"], "check": v["flag"]["check"], "decision": v["decision"], "note": v["note"]} for v in dec.values()])
    c1, c2 = st.columns(2)
    c1.download_button("Export work orders (CSV)", pd.DataFrame(wos).drop(columns=["price_references"]).to_csv(index=False),
                       "bridgeqa_work_orders.csv")
    c2.download_button("Export review log (CSV, audit trail)", log.to_csv(index=False), "bridgeqa_review_log.csv")
