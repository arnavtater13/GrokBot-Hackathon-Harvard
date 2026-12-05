# BridgeQA: an AI quality reviewer for bridge inspections

Grok Bot Hackathon · Bridges track (MassDOT)

**The problem.** Federal rules (23 CFR 650.313, NBIS) require every state to run quality control / quality assurance on bridge inspection reports. Reviewers can only sample a few reports by hand, and reports pile up faster than engineers can act on them.

**Our take.** Every other team reads the report. **We check it.** BridgeQA checks 100% of reports against MassDOT's own handbook, the federal NBI record, NOAA flood data and the work order system, then shows a reviewer a ranked inbox of what doesn't add up. A human approves, dismisses or sends every flag for re-inspection. Approved flags become draft work orders with a crew, a date and real 2026 MassDOT bid prices.

**First run on the organizers' data:** 90 reports + 200 bridges → 246 flags, including:
- 2 **Critical** deficiencies coded ASAP instead of Immediate (handbook p.13: all Critical-Structural deficiencies need Immediate action), at B-16-061 Boston and W-09-009 Washington
- **B-16-117 Boston**: special inspection rates the substructure 4 (Poor), while the routine report 49 days earlier and the NBI record say 6
- **11 reports (10 bridges)** rate "undermining at abutment footing" Minor or Moderate. The handbook lists "considerable scouring or undermining" as a Severe example. That's a pattern across inspectors, not a one-off.
- Floods near bridges over water with no post-flood inspection or work order afterward

## Setup

```bash
git clone https://github.com/arnavtater13/GrokBot-Hackathon-Harvard.git
cd GrokBot-Hackathon-Harvard
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
./scripts/get_data.sh             # organizers' bridges data -> ./data (gitignored)
python scripts/run_all.py         # runs all checks -> out/flags.json  (~15 s, no API key needed)
streamlit run app/app.py          # reviewer inbox
```

Optional Grok step (real town reports in other formats): `cp .env.example .env`, add the key and model, then `python scripts/run_all.py --llm`.

## How it works

```
agent/report_parser.py  reads MassDOT-format report PDFs exactly (tables -> header, ratings, deficiencies). No LLM = auditable.
agent/checks.py         the QA checks (below). Every flag carries its evidence: report page, handbook page, NBI row, work order, NOAA event.
agent/work_orders.py    approved flag -> draft work order: crew (skills, district, winter rules), earliest date, bid-price references
agent/context.py        sqlite lookups (bridge info, NBI history, floods, prices, crews, work orders)
agent/extract.py        Grok extractor for reports that aren't in MassDOT format (real Ashfield/Pittsfield/Plymouth reports)
agent/llm.py            Grok client (OpenAI-compatible)
scripts/run_all.py      run everything -> out/flags.json
app/app.py              Streamlit reviewer inbox: filter, evidence, Approve / Re-inspect / Dismiss, export work orders + audit log
```

| Check | What it catches | Source of truth |
|---|---|---|
| CRITICAL_NOT_IMMEDIATE | Critical deficiency not coded Immediate | Handbook ch.4 p.13 |
| REPORTS_DISAGREE | Two inspections of one bridge within 180 days differ by 2+ | the two reports |
| RATING_CONFLICT_NBI | Report rating vs NBI record differ by 2+ or cross the Poor line | derived_rating_history |
| SEVERITY_BELOW_HANDBOOK | Finding matches a handbook "Severe" example but is rated lower | Handbook ch.4 p.13 |
| RATING_TOO_HIGH_FOR_FINDINGS | Component rated Good (7+) with a Severe finding on it | the report itself |
| URGENT_NO_WORK_ORDER | ASAP/Immediate items, no repair work order within 90 days | simulated_work_orders |
| FLOOD_NO_FOLLOWUP | NOAA flood within 10 km of a bridge over water, then no inspection or work order | public_storm_events |
| FAST_DETERIORATION | NBI rating dropped 2+ points within 4 years | derived_rating_history |
| URGENT_WORK_DEFERRED | Repair/Emergency work order deferred for winter | simulated_work_orders |

**Government-ready by design:** flags say "for review", never "the inspector is wrong". Every flag cites its source, a human decides, and decisions export as an audit log. Runs locally, so no bridge data leaves the machine except the optional Grok step.

## Demo (3 min)

1. "90 reports, 200 bridges. Federal law requires a quality check. Reviewers sample. We checked everything." Show the metrics + patterns sidebar.
2. Top flag: B-16-061 Critical coded ASAP → Approve → emergency work order, on-call contractor, today.
3. B-16-117: special vs routine disagree, shown with the NBI chart.
4. Pattern: 11 undermining findings under-rated vs the handbook → open B-03-052 Becket.
5. Export the work orders + audit log. "A city or state team could use this next month."

## Timeline
11:00 check-in on the form · 2:30 feature freeze · 3:00 push + final form update

## Data notes
- Join key `STRUCTURE_NUMBER_008`. Reports use `B-16-117` + BIN `3HF` → first 9 chars `B161173HF`.
- `SIMULATED_*` = synthetic findings on real bridges. Real reports are in `docs/PUBLIC_inspection_reports/`.
