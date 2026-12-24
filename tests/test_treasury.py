"""Validation invariants only; no invented transaction records."""

import unittest

from copilot.treasury import NoRedirect, fetch, normalize


class TreasuryTests(unittest.TestCase):
    def test_invalid_inputs_before_network(self):
        for limit in (0, 101, True):
            with self.assertRaises(ValueError):
                fetch(limit)
        for record in (None, {}, []):
            with self.assertRaises(ValueError):
                normalize(record)

    def test_no_redirect(self):
        with self.assertRaises(ValueError):
            NoRedirect().redirect_request()
