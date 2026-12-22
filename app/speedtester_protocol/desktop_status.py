# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edson Angelo Carara

"""Pure status derivations for the desktop GUI (no Tk dependency)."""


def status_state(snapshot, paired, enabled):
    """Map a status snapshot to (state_key, detail_key) for localization."""
    if not snapshot:
        state, detail = "status_unknown", "status_unknown_detail"
    elif snapshot.get("service") == "unavailable":
        state, detail = "service_unavailable", "service_unavailable_detail"
    elif not snapshot.get("configured"):
        state, detail = "setup_needed", "setup_needed_detail"
    elif not snapshot.get("contribute"):
        state, detail = "local_ready", "local_ready_detail"
    elif not paired:
        state, detail = "pair_needed", "pair_needed_detail"
    elif enabled:
        state, detail = "tests_active", "tests_active_detail"
    else:
        state, detail = "setup_complete", "setup_complete_detail"
    return state, detail


def plan_rows(comparison, translate, format_mbps):
    """Localized plan-vs-measured rows for download/upload."""
    rows = []
    for metric in ("download", "upload"):
        item = comparison.get(metric) or {}
        if item.get("contracted_bps"):
            measured = item.get("measured_bps")
            value = (
                translate("plan_result").format(
                    contracted=format_mbps(item["contracted_bps"]),
                    measured=format_mbps(measured),
                    percent=format(item["percent"], ".1f"),
                )
                if measured is not None
                else translate("plan_waiting").format(
                    contracted=format_mbps(item["contracted_bps"])
                )
            )
            rows.append(translate("metric_" + metric) + ": " + value)
    return rows
