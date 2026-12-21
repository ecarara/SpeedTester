# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edson Angelo Carara
"""Pure status derivations extracted from the desktop GUI."""
import unittest

from speedtester_protocol.desktop_status import plan_rows, status_state


class DesktopStatusTests(unittest.TestCase):
    def test_unknown_without_snapshot(self):
        self.assertEqual(
            status_state(None, False, False), ("status_unknown", "status_unknown_detail")
        )

    def test_service_unavailable_wins_over_configuration(self):
        snapshot = {"service": "unavailable", "configured": True}
        self.assertEqual(
            status_state(snapshot, True, True),
            ("service_unavailable", "service_unavailable_detail"),
        )

    def test_active_when_paired_and_enabled(self):
        snapshot = {"configured": True, "contribute": True}
        self.assertEqual(
            status_state(snapshot, True, True), ("tests_active", "tests_active_detail")
        )

    def test_plan_rows_format_contract_and_measured(self):
        comparison = {
            "download": {"contracted_bps": 100_000_000, "measured_bps": 80_000_000, "percent": 80.0},
            "upload": {"contracted_bps": 20_000_000, "measured_bps": None},
        }
        templates = {
            "plan_result": "{contracted}/{measured} ({percent}%)",
            "plan_waiting": "waiting {contracted}",
            "metric_download": "download",
            "metric_upload": "upload",
        }
        rows = plan_rows(comparison, templates.get, lambda bps: f"{bps / 1_000_000:g}")
        self.assertEqual(len(rows), 2)
        self.assertIn("download", rows[0])
        self.assertIn("80.0", rows[0])
        self.assertIn("upload", rows[1])
