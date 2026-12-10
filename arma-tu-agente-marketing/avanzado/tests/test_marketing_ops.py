from contextlib import closing
from datetime import date, datetime, timedelta, timezone
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ops", ROOT / "scripts/marketing_ops.py")
ops = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ops)
NOW = datetime(2026, 12, 9, 1, tzinfo=timezone.utc)
CONFIG = {"project": "test", "timezone": "America/New_York", "currency": "EUR",
          "event_cooldown_minutes": 120, "allowed_event_sources": ["web", "crm"]}


class OpsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        self.db = ops.database(self.path / "state.db", CONFIG)
        self.addCleanup(self.db.close)

    @staticmethod
    def event(**change):
        event = {"event_id": "e1", "kind": "form_save_failed", "entity": "landing",
                 "occurred_at": NOW.isoformat(), "source": "web"}
        return event | change

    def test_first_and_duplicate(self):
        self.assertEqual(ops.ingest(self.db, CONFIG, self.event(), NOW)["status"], "alert")
        self.assertEqual(ops.ingest(self.db, CONFIG, self.event(), NOW)["status"], "duplicate")

    def test_conflicting_retry(self):
        ops.ingest(self.db, CONFIG, self.event(), NOW)
        with self.assertRaises(ValueError):
            ops.ingest(self.db, CONFIG, self.event(entity="other"), NOW)

    def test_cooldown_and_expiry(self):
        ops.ingest(self.db, CONFIG, self.event(), NOW)
        self.assertEqual(ops.ingest(self.db, CONFIG, self.event(event_id="e2"), NOW)["status"], "cooled_down")
        later = NOW + timedelta(hours=2)
        self.assertEqual(ops.ingest(self.db, CONFIG, self.event(event_id="e3"), later)["status"], "alert")

    def test_cooldown_is_per_type_source_entity(self):
        ops.ingest(self.db, CONFIG, self.event(), NOW)
        variants = [{"source":"crm"}, {"entity":"other"}, {"kind":"tracking_failed"}]
        for i, changes in enumerate(variants):
            self.assertEqual(ops.ingest(self.db, CONFIG, self.event(event_id=f"t{i}", **changes), NOW)["status"], "alert")

    def test_reject_unknown_field_or_source(self):
        for invalid in (self.event(comment="untrusted"), self.event(source="unknown"),
                        self.event(kind="unknown"), self.event(entity="someone@example.com")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                ops.ingest(self.db, CONFIG, invalid, NOW)

    def test_info_only(self):
        self.assertEqual(ops.ingest(self.db, CONFIG, self.event(kind="payment_received"), NOW)["status"], "logged")

    def test_naive_and_future_timestamp(self):
        for ts in ("2026-12-08T19:00:00", (NOW + timedelta(hours=1)).isoformat()):
            with self.assertRaises(ValueError):
                ops.ingest(self.db, CONFIG, self.event(occurred_at=ts), NOW)

    def test_project_isolation(self):
        with self.assertRaises(ValueError):
            with closing(ops.database(self.path / "state.db", CONFIG | {"project":"other"})):
                pass

    def test_reporting_in_business_timezone(self):
        now = datetime(2026, 12, 9, 1, tzinfo=timezone.utc)
        rows = {date(2026, 12, 7): {"visits":0, "qualified": 2}}
        r = ops.report(self.db, CONFIG, ZoneInfo(CONFIG["timezone"]), "daily", now, rows)
        self.assertEqual(r["complete_period"]["through"], "2026-12-07")
        self.assertEqual(r["complete_period"]["totals"]["visits"], 0)
        self.assertIsNone(r["complete_period"]["totals"]["leads_saved"])

    def test_weekly_full_weeks_not_partial_total(self):
        now = datetime(2026, 12, 7, 15, tzinfo=timezone.utc)
        rows = {date(2026, 11, 30) + timedelta(days=i): {"visits":i} for i in range(7)}
        r = ops.report(self.db, CONFIG, ZoneInfo(CONFIG["timezone"]), "weekly", now, rows)
        self.assertEqual(r["complete_period"]["totals"]["visits"], 21)
        self.assertEqual(r["previous_period"]["through"], "2026-11-29")
        self.assertIsNone(r["previous_period"]["totals"]["visits"])

    def test_snapshots_currency_and_duplicate(self):
        f = self.path / "bad.json"
        row = {"day":"2026-12-08", "currency":"EUR", "visits":1}
        for rows in ([row, row], [row | {"currency":"USD"}], [row | {"visits":True}]):
            f.write_text(json.dumps(rows))
            with self.assertRaises(ValueError):
                ops.snapshots(f, "EUR")

    def test_scan_archives_and_quarantines(self):
        inbox = self.path / "inbox"
        inbox.mkdir()
        for name in ("one", "again"):
            (inbox / (name + ".json")).write_text(json.dumps(self.event()))
        (inbox / "bad.json").write_text("{")
        first = ops.scan(self.db, CONFIG, inbox, NOW)
        self.assertEqual((first["alert"], first["duplicate"], first["invalid"]), (1,1,1))
        self.assertEqual(len(list((inbox/"processed").glob("*"))), 2)
        self.assertEqual(len(list((inbox/"rejected").glob("*"))), 1)
        self.assertEqual(ops.scan(self.db, CONFIG, inbox, NOW)["scanned"], 0)


if __name__ == "__main__":
    unittest.main()
