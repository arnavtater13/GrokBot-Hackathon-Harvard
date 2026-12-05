"""QA/QC checks. Each check returns a list of flags. A flag is a dict:

  id, check, bridge (structure no), br_dept_no, town, report, headline, detail,
  evidence: [ {kind: report|handbook|nbi|work_orders|noaa, text, ref} ],
  priority (0-100, higher = look first), suggested_action

No check ever says the inspector is wrong. Flags are for a human reviewer.
"""
import re
from datetime import date, datetime, timedelta

import pandas as pd

from agent import context as ctx
from agent.report_parser import COMPONENT_OF, NBI_ITEM

HANDBOOK = "MassDOT Bridge Inspection Handbook, ch. 4"
SEV_RANK = {"Minor": 1, "Moderate": 2, "Severe": 3, "Critical": 4}
URG_RANK = {"Schedule": 1, "Prioritize": 2, "ASAP": 3, "Immediate": 4}

# Handbook ch. 4 p.13 lists these as examples of a Severe/Major deficiency.
SEVERE_EXAMPLES = [
    (r"undermin|considerable scour", "Considerable scouring or undermining"),
    (r"exposed (and corroding |and section-lost )?rebar|exposed rebar", "Exposed and corroding rebars"),
    (r"section[- ]lost|section loss|loss of section", "Moderate to extensive corrosion to structural steel with measurable loss of section"),
    (r"settlement", "Considerable settlement"),
]


def _bd(sn):
    """B161173HFDOT634 -> B-16-117"""
    return f"{sn[0]}-{sn[1:3]}-{sn[3:6]}"


def _flag(check, rep, headline, detail, evidence, priority, action, **extra):
    h = rep["header"] if rep else {}
    return dict(
        id=f"{check}:{h.get('br_dept_no', extra.get('br_dept_no', ''))}:{rep['file'] if rep else extra.get('key', '')}:{extra.pop('n', '')}",
        check=check, bridge=h.get("structure_no", extra.pop("bridge", "")),
        br_dept_no=h.get("br_dept_no", extra.pop("br_dept_no", "")), town=h.get("town", extra.pop("town", "")),
        report=rep["file"] if rep else "", report_date=h.get("date", ""), headline=headline, detail=detail,
        evidence=evidence, priority=priority, suggested_action=action, **extra,
    )


def _ev_report(rep, d=None, text=None):
    if d:
        return dict(kind="report", text=f"#{d['n']} {d['component']} / {d['element']}: \"{d['description']}\" - {d['qty']}, "
                    f"{d['severity']} / {d['urgency']}", ref=f"{rep['file']}, page {d['page']}")
    return dict(kind="report", text=text, ref=f"{rep['file']}, page 1")


# ---------------------------------------------------------------- per report
def severity_vs_handbook(rep):
    """Finding described like a handbook 'Severe' example but rated lower."""
    flags = []
    for d in rep["deficiencies"]:
        if SEV_RANK.get(d["severity"], 0) >= 3:
            continue
        for pat, example in SEVERE_EXAMPLES:
            if re.search(pat, d["description"], re.I):
                flags.append(_flag(
                    "SEVERITY_BELOW_HANDBOOK", rep,
                    f"{d['element']}: \"{d['description']}\" rated {d['severity']}; handbook lists this as a Severe example",
                    f"The handbook gives \"{example}\" as an example of a Severe/Major deficiency. "
                    f"The report rates it {d['severity']} with urgency {d['urgency']}.",
                    [_ev_report(rep, d), dict(kind="handbook", text=f"S = Severe/Major Deficiency ... Examples: \"{example}\"",
                                              ref=f"{HANDBOOK}, p.13")],
                    85 if "undermin" in pat else 70,
                    "Reviewer confirms severity; if Severe, re-code urgency and open a repair work order.",
                    n=d["n"], deficiency=d,
                ))
                break
    return flags


def critical_not_immediate(rep):
    flags = []
    for d in rep["deficiencies"]:
        if d["severity"] == "Critical" and d["urgency"] != "Immediate":
            flags.append(_flag(
                "CRITICAL_NOT_IMMEDIATE", rep, f"{d['element']}: Critical deficiency coded {d['urgency']}, not Immediate",
                "The handbook says all Critical-Structural deficiencies need Immediate corrective action and verbal notification of the DBIE.",
                [_ev_report(rep, d), dict(kind="handbook", text="All Critical-Structural Deficiencies need Immediate corrective action.",
                                          ref=f"{HANDBOOK}, p.13")],
                98, "Notify District Bridge Inspection Engineer now; confirm CS/I procedure was followed.", n=d["n"], deficiency=d,
            ))
    return flags


def rating_vs_findings(rep):
    """Component rated Good (7+) while the report lists a Severe+ deficiency on it (or one the handbook calls Severe)."""
    flags = []
    for d in rep["deficiencies"]:
        comp = COMPONENT_OF.get(d["component"])
        r = rep["ratings"].get(comp, "")
        if not r.isdigit() or int(r) < 7:
            continue
        hb_severe = any(re.search(p, d["description"], re.I) for p, _ in SEVERE_EXAMPLES)
        if SEV_RANK.get(d["severity"], 0) >= 3 or hb_severe:
            flags.append(_flag(
                "RATING_TOO_HIGH_FOR_FINDINGS", rep,
                f"{comp.title()} rated {r} (Good) but report lists: \"{d['description']}\"",
                "A Good rating (7) means only minor problems. This finding is Severe in the report or by the handbook's examples.",
                [_ev_report(rep, text=f"Item {NBI_ITEM.get(comp, '')[-3:]} {comp}: rating {r}"), _ev_report(rep, d)],
                75, "Reviewer checks whether the component rating should be lowered.", n=d["n"], deficiency=d,
            ))
    return flags


def rating_vs_nbi(rep, hist):
    """Report rating differs from the NBI record for that year by 2+ points, or crosses the Poor line (<=4)."""
    yr = int(rep["header"]["date"][:4])
    rows = hist[hist["NBI_YEAR"].astype(int).isin([yr, yr + 1])]
    if rows.empty:
        return []
    flags = []
    for comp, col in NBI_ITEM.items():
        r = rep["ratings"].get(comp, "")
        if not r.isdigit():
            continue
        nbi_vals = [v for v in rows[col].tolist() if str(v).isdigit()]
        if not nbi_vals:
            continue
        r = int(r)
        gaps = [(int(v), abs(int(v) - r)) for v in nbi_vals]
        v, gap = min(gaps, key=lambda x: x[1])  # closest NBI value in yr / yr+1
        poor_mismatch = (r <= 4) != (v <= 4)
        if gap >= 2 or poor_mismatch:
            flags.append(_flag(
                "RATING_CONFLICT_NBI", rep,
                f"{comp.title()}: report says {r}, NBI record says {v}" + (" (crosses the Poor line)" if poor_mismatch else ""),
                "The federal NBI record and this report disagree. A Poor rating (4 or less) changes the bridge's status and funding.",
                [_ev_report(rep, text=f"{comp}: rating {r}"),
                 dict(kind="nbi", text=f"NBI {col} = {', '.join(map(str, nbi_vals))} for {yr}-{yr + 1}", ref="derived_rating_history")],
                90 if poor_mismatch and r <= 4 else 65,
                "Reviewer reconciles the rating before the next NBI submission.", n=comp,
            ))
    return flags


def urgent_no_work_order(rep, wos):
    """Immediate/ASAP deficiency with no repair/emergency work order opened within 90 days after the report."""
    urgent = [d for d in rep["deficiencies"] if d["urgency"] in ("Immediate", "ASAP")]
    if not urgent:
        return []
    start = pd.Timestamp(rep["header"]["date"])
    w = wos.copy()
    w["opened"] = pd.to_datetime(w["DATE_OPENED"], errors="coerce")
    follow = w[(w["opened"] >= start) & (w["opened"] <= start + pd.Timedelta(days=90)) & (w["CATEGORY"].isin(["Repair", "Emergency"]))]
    if len(follow):
        return []
    return [_flag(
        "URGENT_NO_WORK_ORDER", rep,
        f"{len(urgent)} ASAP/Immediate item(s) and no repair work order within 90 days",
        "The handbook defines ASAP as: action/repair should be initiated by the District Bridge Engineer as soon as possible.",
        [_ev_report(rep, d) for d in urgent[:4]]
        + [dict(kind="work_orders", text=f"{len(w)} work orders on this bridge; 0 Repair/Emergency opened {start.date()} to {(start + pd.Timedelta(days=90)).date()}",
                ref="simulated_work_orders")],
        80 if any(d["urgency"] == "Immediate" for d in urgent) else 60,
        "Open repair work orders for the urgent items (drafted below), or record why not.", n="wo", deficiencies=urgent,
    )]


def special_vs_routine(rep, others):
    """Two reports on the same bridge within 180 days with different component ratings."""
    flags = []
    d0 = date.fromisoformat(rep["header"]["date"])
    for o in others:
        d1 = date.fromisoformat(o["header"]["date"])
        if not (0 < (d0 - d1).days <= 180):
            continue
        for comp in NBI_ITEM:
            a, b = rep["ratings"].get(comp, ""), o["ratings"].get(comp, "")
            if a.isdigit() and b.isdigit() and abs(int(a) - int(b)) >= 2:
                flags.append(_flag(
                    "REPORTS_DISAGREE", rep,
                    f"{comp.title()}: {rep['header']['inspection_type'].title()} says {a}, {o['header']['inspection_type'].title()} "
                    f"{(d0 - d1).days} days earlier said {b}",
                    "Two inspections of the same bridge a few weeks apart disagree by 2+ points.",
                    [_ev_report(rep, text=f"{comp}: {a} ({rep['header']['date']})"),
                     dict(kind="report", text=f"{comp}: {b} ({o['header']['date']})", ref=f"{o['file']}, page 1")]
                    + [_ev_report(rep, d) for d in rep["deficiencies"] if COMPONENT_OF.get(d["component"]) == comp][:2],
                    95, "Reviewer decides which rating goes to NBI; check whether the earlier routine inspection missed this.",
                    n=f"{comp}-{o['file']}",
                    deficiency=next((d for d in rep["deficiencies"] if COMPONENT_OF.get(d["component"]) == comp), None),
                ))
    return flags


# ---------------------------------------------------------------- portfolio-wide
def fast_deterioration(years=4, drop=2):
    """Any of deck/super/sub dropped by `drop`+ points within `years` in the NBI history."""
    h = ctx.q("""SELECT CURRENT_STRUCTURE_NUMBER_008 sn, NBI_YEAR y, DECK_COND_058 deck,
                        SUPERSTRUCTURE_COND_059 super, SUBSTRUCTURE_COND_060 sub FROM derived_rating_history""")
    b = ctx.q("SELECT STRUCTURE_NUMBER_008 sn, TOWN, FACILITY_CARRIED_007 fac FROM derived_bridges").set_index("sn")
    h["y"] = h["y"].astype(int)
    flags = []
    for sn, g in h.groupby("sn"):
        g = g.sort_values("y")
        for comp in ("deck", "super", "sub"):
            s = pd.to_numeric(g[comp], errors="coerce")
            ys = g["y"].tolist()
            best = None
            for i in range(len(ys)):
                for j in range(i + 1, len(ys)):
                    if ys[j] - ys[i] > years or pd.isna(s.iloc[i]) or pd.isna(s.iloc[j]):
                        continue
                    if s.iloc[i] - s.iloc[j] >= drop and ys[j] >= 2015:
                        best = (ys[i], int(s.iloc[i]), ys[j], int(s.iloc[j]))
            if best and sn in b.index:
                y0, r0, y1, r1 = best
                flags.append(_flag(
                    "FAST_DETERIORATION", None,
                    f"{comp.title()} dropped {r0}→{r1} between {y0} and {y1}",
                    "Fast deterioration usually means the next inspection interval and the repair plan need a second look.",
                    [dict(kind="nbi", text=f"{comp} rating {r0} in {y0}, {r1} in {y1}", ref="derived_rating_history")],
                    50 + 10 * (r0 - r1) + (10 if r1 <= 4 else 0), "Reviewer checks inspection interval and whether a repair is programmed.",
                    bridge=sn, br_dept_no=_bd(sn), town=b.loc[sn, "TOWN"], key=f"{comp}", n=comp,
                ))
    return flags


def flood_no_followup(window_days=60, radius_km=10, since="2021-01-01"):
    """Bridge over water had a NOAA Flood event nearby and nothing happened after: no special report, no work order."""
    br = ctx.q("""SELECT STRUCTURE_NUMBER_008 sn, TOWN, LAT_016, LONG_017, SCOUR_CRITICAL_113 scour
                  FROM derived_bridges WHERE CHANNEL_COND_061 != 'N'""")
    ev = ctx.q("""SELECT EVENT_ID, EVENT_TYPE, CZ_NAME, BEGIN_DATE_TIME, BEGIN_LAT, BEGIN_LON FROM public_storm_events
                  WHERE EVENT_TYPE IN ('Flood','Flash Flood') AND BEGIN_LAT != ''""")
    ev["d"] = pd.to_datetime(ev["BEGIN_DATE_TIME"], format="%d-%b-%y %H:%M:%S", errors="coerce")
    ev = ev[ev["d"] >= since]
    wo = ctx.q("SELECT STRUCTURE_NUMBER_008 sn, DATE_OPENED, WORK_TYPE, CATEGORY FROM simulated_work_orders")
    wo["d"] = pd.to_datetime(wo["DATE_OPENED"], errors="coerce")
    specials = {}
    for f in (ctx.DATA / "docs" / "SIMULATED_inspection_reports").glob("*special*.pdf"):
        m = ctx.parse_filename(f.name)
        specials.setdefault(m["prefix"], []).append(pd.Timestamp(m["date"]))
    flags = []
    for _, b in br.iterrows():
        here = ctx._nbi_latlon(b["LAT_016"], b["LONG_017"])
        near = ev[[ctx._km(here, (float(a), float(c))) <= radius_km for a, c in zip(ev["BEGIN_LAT"], ev["BEGIN_LON"])]]
        if near.empty:
            continue
        last = near.sort_values("d").iloc[-1]
        after = last["d"]
        w = wo[(wo["sn"] == b["sn"]) & (wo["d"] >= after) & (wo["d"] <= after + pd.Timedelta(days=window_days))]
        s = [d for d in specials.get(b["sn"][:9], []) if after <= d <= after + pd.Timedelta(days=window_days)]
        if len(w) or s:
            continue
        scour_crit = str(b["scour"]) in ("0", "1", "2", "3")
        flags.append(_flag(
            "FLOOD_NO_FOLLOWUP", None,
            f"{last['EVENT_TYPE']} nearby on {after.date()} ({len(near)} flood events since {since[:4]}); no inspection or work order in the {window_days} days after",
            "Floods drive scour. Bridges over water usually get a post-flood check (see A-13-001 Ashfield special post-flood inspection).",
            [dict(kind="noaa", text=f"{last['EVENT_TYPE']}, {last['CZ_NAME']} county, {after:%Y-%m-%d}, NOAA event {last['EVENT_ID']}", ref="public_storm_events"),
             dict(kind="work_orders", text=f"0 work orders and 0 special inspections {after.date()} to {(after + pd.Timedelta(days=window_days)).date()}",
                  ref="simulated_work_orders"),
             dict(kind="nbi", text=f"Item 113 scour critical code: {b['scour']}", ref="derived_bridges")],
            (70 if scour_crit else 45) + min(len(near), 10), "Reviewer decides whether a post-flood / scour inspection is needed.",
            bridge=b["sn"], br_dept_no=_bd(b["sn"]), town=b["TOWN"], key=str(last["EVENT_ID"]), n="flood",
        ))
    return flags


def deferred_urgent():
    w = ctx.q("""SELECT w.*, b.TOWN FROM simulated_work_orders w JOIN derived_bridges b USING (STRUCTURE_NUMBER_008)
                 WHERE STATUS = 'Deferred - winter' AND CATEGORY IN ('Repair','Emergency')""")
    return [_flag(
        "URGENT_WORK_DEFERRED", None, f"{r['CATEGORY']} work deferred for winter: {r['WORK_TYPE']}",
        "Repair/Emergency work pushed past winter. Reviewer confirms the bridge is safe to wait.",
        [dict(kind="work_orders", text=f"{r['WORK_ORDER_ID']} opened {r['DATE_OPENED']}, status {r['STATUS']}, crew {r['CREW']}",
              ref="simulated_work_orders")],
        55 if r["CATEGORY"] == "Emergency" else 35, "Confirm deferral or reassign to the on-call contractor (works in winter with cold-weather protection).",
        bridge=r["STRUCTURE_NUMBER_008"], br_dept_no=_bd(r["STRUCTURE_NUMBER_008"]), town=r["TOWN"], key=r["WORK_ORDER_ID"], n="",
    ) for _, r in w.iterrows()]
