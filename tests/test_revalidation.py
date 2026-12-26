import tempfile
import unittest
from pathlib import Path

from copilot.investigation import run
from copilot.revalidation import change, history


class RevisionTests(unittest.TestCase):
    def test_real_invalidation_and_reattempt(self):
        from copilot.workspace import records

        rows = records("cfpb")
        if not rows:
            self.skipTest("genuine source absent")
        report = run("cfpb", rows[0][0])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "revision.db"
            r = change(
                report["run_id"], "recorded_public_evidence", "invalidate", path=path
            )
            self.assertEqual(
                {k for k, v in r["steps"].items() if v["state"] == "invalidated"},
                {"recorded_public_evidence", "source_grain", "public_brief"},
            )
            r = change(
                report["run_id"],
                "recorded_public_evidence",
                "reattempt",
                "test-request",
                path,
            )
            self.assertEqual(
                r["steps"]["recorded_public_evidence"]["state"], "succeeded"
            )
            self.assertEqual(
                change(
                    report["run_id"],
                    "recorded_public_evidence",
                    "reattempt",
                    "test-request",
                    path,
                ),
                r,
            )
            self.assertEqual(len(history(report["run_id"], path)), 2)
            with self.assertRaises(ValueError):
                change(report["run_id"], "applicable_policy", "reattempt", "no", path)
