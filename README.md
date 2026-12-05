# Bridge inspection QA

Checks every report in the MassDOT packet and puts the flags in one inbox. A person approves, dismisses, or sends each flag for re-inspection. Approved flags become draft work orders priced from the 2026 bid tabulation.

## Run

```bash
python3 -m agent.batch
streamlit run app/app.py
```

The batch writes `cache/flags.json`. The app reads that file, so the demo does not re-read the PDFs.

Data is the hackathon packet in `data/` (`bridges.sqlite` and the report PDFs). `pdftotext` from poppler is required for the batch.

## What is checked

Rules live in `agent/checks.py`.

- `RATING_CONFLICT` — report rating differs from the NBI rating for that year, or from another report within 18 months
- `FAST_DETERIORATION` — deck, superstructure, or substructure dropped 2 or more points within 5 years and is still down
- `FLOOD_NO_FOLLOWUP` — most recent NOAA flood, flash flood, or coastal flood since 2021 within 15 km, with no post-flood special inspection and no scour work order afterward
- `ASAP_NO_WORK_ORDER` — Immediate or ASAP deficiency with no matching work order opened on or after the report date
- `DEFERRED_URGENT` — Repair or Emergency work order left in Deferred - winter
- `SEVERITY_MISMATCH` — coded severity compared with Bridge Inspection Handbook chapter 4, section 4.6.4

Set `GROK_API_KEY` (see `.env.example`) to attach a Grok review to severity flags. The handbook rule still stands for a person to accept or dismiss.

## Demo

1. Becket B-03-052 — undermining coded Minor. Handbook lists considerable undermining as Severe.
2. B-16-117 — special inspection rates substructure 4. The routine report and the 2023 NBI record say 6.
3. A-13-001 — post-flood special inspection is on file, so the nearby flood is not flagged.
4. A-13-020 Apple Valley — real public report. Substructure fell from 7 to 4.
5. A-13-024 Williamsburg Road — real public report. Undermining is coded Severe, so there is no severity flag.
