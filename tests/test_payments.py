"""Negative security invariants only; no invented payment dataset."""

import os
import unittest
from unittest.mock import patch

from copilot.payments import Blocked, NoRedirect, Reader, inspect


class PaymentTests(unittest.TestCase):
    def test_missing_or_wrong_key(self):
        for value in ("", "sk_live_rejected", "rk_test_rejected"):
            with patch.dict(os.environ, {"STRIPE_READ_ONLY_API_KEY": value}):
                with self.assertRaises(Blocked):
                    Reader()

    def test_redirect_and_endpoint_denied(self):
        with self.assertRaises(Blocked):
            NoRedirect().redirect_request(
                None, None, 302, None, None, "https://other.invalid"
            )
        reader = object.__new__(Reader)
        with self.assertRaises(Blocked):
            reader.get("/v1/refunds/create")
        with self.assertRaises(Blocked):
            inspect(reader, {}, "")
