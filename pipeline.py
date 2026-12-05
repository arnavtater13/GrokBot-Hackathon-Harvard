"""Run the checks for one parsed report. Batching lives in agent.batch."""

from __future__ import annotations

from .checks import review_report


def run_report(report: dict, peers: list[dict], bridge: dict | None, history: list[dict], orders: list[dict]) -> dict:
    reviewed = review_report(report, peers, bridge, history, orders)
    reviewed["report"] = {
        "file": report.get("file"),
        "filename": report.get("filename"),
        "source": report.get("source"),
        "bdept": report.get("bdept"),
        "town": report.get("town"),
        "inspection_date": report.get("inspection_date"),
        "inspection_type": report.get("inspection_type"),
        "structure_number": report.get("structure_number"),
    }
    return reviewed
