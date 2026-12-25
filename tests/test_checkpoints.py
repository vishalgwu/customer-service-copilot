import tempfile
import unittest
from pathlib import Path

from copilot.checkpoints import connect, resume
from copilot.investigation import analyze, inputs


class CheckpointTests(unittest.TestCase):
    def test_real_record_resume_integrity(self):
        from copilot.workspace import records

        rows = records("cfpb")
        if not rows:
            self.skipTest("genuine source absent")
        key = rows[0][0]
        report = analyze("cfpb", key, inputs("cfpb", key))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.db"
            self.assertEqual(resume(report, path)["reused_steps"], 0)
            self.assertEqual(resume(report, path)["reused_steps"], 7)
            db = connect(path)
            with db:
                db.execute("UPDATE steps SET hash='corrupt'")
            db.close()
            with self.assertRaises(ValueError):
                resume(report, path)
