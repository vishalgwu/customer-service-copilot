import unittest

from copilot.investigation import analyze, digest, inputs


class InvestigationTests(unittest.TestCase):
    def test_actual_public_record(self):
        from copilot.workspace import records

        rows = records("cfpb")
        if not rows:
            self.skipTest("genuine source absent")
        identifier = rows[0][0]
        snapshot = inputs("cfpb", identifier)
        result = analyze("cfpb", identifier, snapshot)
        self.assertEqual(result, analyze("cfpb", identifier, snapshot))
        self.assertFalse(result["executable"])
        self.assertFalse(result["money_moved"])
        self.assertEqual(result["refund_eligibility"], "unknown")
        for claim in result["claims"]:
            self.assertEqual(claim["value"], snapshot[claim["field"]])
            self.assertEqual(claim["input_hash"], digest(snapshot))
        with self.assertRaises(ValueError):
            inputs("private", identifier)
