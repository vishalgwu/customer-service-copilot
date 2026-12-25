import unittest
from datetime import datetime, timezone

from copilot.quality import age, report


class QualityTests(unittest.TestCase):
    def test_time_unknown_future(self):
        clock = datetime(2026, 1, 1, tzinfo=timezone.utc)
        for value in (None, "bad", "2026-01-01", "2027-01-01T00:00:00Z"):
            self.assertIsNone(age(value, clock))
        self.assertEqual(age("2026-01-01T00:00:00Z", clock), 0)

    def test_separate_sources(self):
        result = report()
        self.assertEqual(
            [s["source"] for s in result["sources"]], ["cfpb", "uci", "treasury"]
        )
        self.assertTrue(result["sources"][1]["historical_by_design"])
        self.assertIn("not verified", result["trust_warning"])
