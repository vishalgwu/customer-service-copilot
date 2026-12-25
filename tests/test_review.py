import unittest

from copilot.review import blockers, history_valid, template


class ReviewTests(unittest.TestCase):
    def test_empty_review_fails_closed(self):
        package = {"source_hash": "source", "candidates": []}
        review = template(package)
        result = blockers(review, package, [])
        self.assertIn("scope:merchant_legal_entity", result)
        self.assertIn("unresolved_items", result)
        self.assertFalse(review["executable"])
        review["source_hash"] = "changed"
        self.assertIn("source_changed_review_invalid", blockers(review, package, []))
        review["business_start"] = "2026-12-24"
        review["business_end"] = "2025-01-01"
        self.assertIn("end_before_start", blockers(review, package, []))
        review["executable"] = True
        self.assertIn("execution_must_remain_disabled", blockers(review, package, []))
        self.assertTrue(history_valid([]))
        self.assertFalse(history_valid([{"digest": "bad", "previous": "bad"}]))
