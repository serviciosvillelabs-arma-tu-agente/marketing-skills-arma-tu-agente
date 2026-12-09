from datetime import date
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import marketing_ops as ops
from prepare_snapshot import convert


class ReportingTests(unittest.TestCase):
    def test_channel_total_and_missing(self):
        rows = ops.validate_snapshots([
            {"day": "2026-12-07", "currency": "EUR", "meetings_booked": 3,
             "by_channel": {"paid_search": {"meetings_booked": 2}, "organic_social": {"meetings_booked": 1}}},
            {"day": "2026-12-08", "currency": "EUR", "meetings_booked": 4,
             "by_channel": {"paid_search": {"meetings_booked": 0}}},
        ], "EUR")
        report = ops.window(rows, [date(2026, 12, 7), date(2026, 12, 8)])
        self.assertEqual(report["totals"]["meetings_booked"], 7)
        self.assertEqual(report["by_channel"]["paid_search"]["totals"]["meetings_booked"], 2)
        self.assertIsNone(report["by_channel"]["organic_social"]["totals"]["meetings_booked"])
        self.assertIsNone(report["totals"]["meetings_held"])

    def test_csv_conversion_and_app_counts(self):
        rows = convert(ROOT / "export.example.csv", "EUR")
        totals = ops.window(ops.validate_snapshots(rows, "EUR"), [date(2026, 12, 8)])["totals"]
        self.assertEqual([totals[k] for k in ("signups", "first_activations", "first_returns")], [9, 5, 2])
        self.assertEqual(rows[0]["by_channel"]["paid_search"]["first_returns"], 0)

    def test_unknown_field_or_channel_or_excess(self):
        for invalid in ({"phone": "not-saved"},
                        {"by_channel": {"fake": {"meetings_booked": 2}}},
                        {"meetings_booked": 1, "by_channel": {"paid_search": {"meetings_booked": 2}}}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                ops.validate_snapshots([{"day":"2026-12-08","currency":"EUR", **invalid}], "EUR")

    def test_csv_does_not_invent_total(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "test.csv"
            p.write_text("day,currency,channel,meetings_booked\n2026-12-08,EUR,paid_search,2\n")
            rows = convert(p, "EUR")
            self.assertNotIn("meetings_booked", rows[0])

    def test_meeting_event_logged_not_alert_and_deduped(self):
        from datetime import datetime, timezone
        now = datetime(2026, 12, 8, tzinfo=timezone.utc)
        config, _ = ops.get_config(ROOT / "ops-config.example.json")
        e = {"event_id":"meeting_1","kind":"meeting_booked","entity":"item_1","occurred_at":now.isoformat(),
             "source":config["allowed_event_sources"][0]}
        with tempfile.TemporaryDirectory() as tmp:
            db = ops.database(Path(tmp) / "runner.db", config)
            self.addCleanup(db.close)
            self.assertEqual(ops.ingest(db, config, e, now)["status"], "logged")
            self.assertEqual(ops.ingest(db, config, e, now)["status"], "duplicate")

    def test_converter_cli(self):
        proc = subprocess.run([sys.executable, str(ROOT / "scripts/prepare_snapshot.py"),
                               "--config", str(ROOT / "ops-config.example.json"), str(ROOT / "export.example.csv")],
                              capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(proc.stdout)[0]["meetings_booked"], 4)
