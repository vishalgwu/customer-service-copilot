"""GET-only Stripe inspection. No synthetic data, provider writes or cached trust."""

import argparse
import json
import os
import random
import re
import time
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .decisions import Evidence, route
from .ingest import now, retry_after


class Blocked(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Blocked("redirect_rejected")


class Reader:
    def __init__(self):
        self.key = os.getenv("STRIPE_READ_ONLY_API_KEY", "")
        if not self.key.startswith("rk_live_"):
            raise Blocked("restricted_live_read_credential_required")
        self.opener = build_opener(NoRedirect())

    def get(self, path, params=None):
        if not (
            path == "/v1/account"
            or re.fullmatch(r"/v1/charges/ch_[A-Za-z0-9]+", path)
            or path == "/v1/refunds"
        ):
            raise Blocked("endpoint_rejected")
        url = "https://api.stripe.com" + path
        if params:
            url += "?" + urlencode(params)
        for attempt in range(3):
            delay = 0
            try:
                request = Request(
                    url, headers={"Authorization": "Bearer " + self.key}, method="GET"
                )
                with self.opener.open(request, timeout=10) as response:
                    body = response.read(2_000_001)
                if len(body) > 2_000_000:
                    raise Blocked("response_cap")
                value = json.loads(body)
                if not isinstance(value, dict):
                    raise Blocked("invalid_response")
                return value
            except HTTPError as error:
                if error.code not in (429, 500, 502, 503, 504):
                    raise Blocked("provider_denied") from None
                delay = retry_after(error.headers.get("Retry-After"))
            except (URLError, TimeoutError, ConnectionError):
                pass
            except (ValueError, UnicodeError):
                raise Blocked("invalid_response") from None
            if attempt == 2 or delay > 5:
                raise Blocked("provider_unavailable")
            time.sleep(max(delay, 0.25 * 2**attempt + random.random() * 0.1))


def inspect(reader, binding, payment):
    """Binding is a trusted admin file, never a caller ownership declaration.

    This local prototype cannot authenticate file provenance; no ownership clearance
    is granted until an authenticated backend verifies it. Mapping consistency is
    still enforced before any payment lookup.
    """
    required = (
        "tenant",
        "customer_uuid",
        "account_id",
        "provider_customer_id",
        "payment_id",
        "environment",
    )
    if not isinstance(binding, dict) or any(
        not isinstance(binding.get(k), str) or not binding[k] for k in required
    ):
        raise Blocked("trusted_mapping_required")
    uuid.UUID(binding["customer_uuid"])
    if binding["environment"] != "live" or binding["payment_id"] != payment:
        raise Blocked("mapping_scope_mismatch")
    if reader.get("/v1/account").get("id") != binding["account_id"]:
        raise Blocked("account_mismatch")
    charge = reader.get("/v1/charges/" + payment)
    if (
        charge.get("id") != payment
        or charge.get("livemode") is not True
        or charge.get("customer") != binding["provider_customer_id"]
    ):
        raise Blocked("payment_mapping_mismatch")
    refunds, complete, cursor = [], False, None
    for _ in range(5):
        params = {"charge": payment, "limit": 20}
        if cursor:
            params["starting_after"] = cursor
        page = reader.get("/v1/refunds", params)
        rows = page.get("data")
        if (
            not isinstance(rows, list)
            or len(rows) > 20
            or type(page.get("has_more")) is not bool
        ):
            raise Blocked("invalid_refund_collection")
        for row in rows:
            if (
                not isinstance(row, dict)
                or row.get("charge") != payment
                or type(row.get("amount")) is not int
                or row["amount"] < 0
                or row.get("currency") != charge.get("currency")
                or row.get("livemode", True) is not True
            ):
                raise Blocked("refund_scope_invalid")
            refunds.append(row)
        if not page["has_more"]:
            complete = True
            break
        if (
            not rows
            or not isinstance(rows[-1].get("id"), str)
            or rows[-1]["id"] == cursor
        ):
            raise Blocked("invalid_refund_cursor")
        cursor = rows[-1]["id"]
    known = complete and all(
        r.get("status")
        in ("succeeded", "pending", "requires_action", "failed", "canceled")
        for r in refunds
    )
    # Captured amount is reported separately; never map success to financial settlement.
    evidence = Evidence(
        binding["tenant"],
        payment,
        currency=str(charge.get("currency", "")).upper(),
        prior_refunds_known=known,
        source_version="stripe-read-v1",
    )
    return {
        "mode": "live_read",
        "observed_at": now(),
        "refund_collection_complete": complete,
        "refund_statuses_known": known,
        "successful_refund_minor": sum(
            r["amount"] for r in refunds if r.get("status") == "succeeded"
        ),
        "provider_pending_minor": sum(
            r["amount"]
            for r in refunds
            if r.get("status") in ("pending", "requires_action")
        ),
        "captured_minor": charge.get("amount_captured")
        if type(charge.get("amount_captured")) is int
        else None,
        "mapping_consistent": True,
        "authenticated_ownership_verified": False,
        "decision": route(evidence),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("capabilities", "read"))
    parser.add_argument("--binding", type=Path)
    parser.add_argument("--payment")
    args = parser.parse_args()
    try:
        if args.command == "capabilities":
            result = {
                "methods": ["GET"],
                "writes": False,
                "credential_configured": bool(os.getenv("STRIPE_READ_ONLY_API_KEY")),
                "live_verified": False,
                "connected_accounts": "unsupported_fail_closed",
                "cache": False,
            }
        else:
            if (
                not args.binding
                or not args.payment
                or not re.fullmatch(r"ch_[A-Za-z0-9]+", args.payment)
            ):
                raise Blocked("binding_and_charge_id_required")
            if args.binding.stat().st_size > 4096:
                raise Blocked("mapping_size_cap")
            result = inspect(
                Reader(), json.loads(args.binding.read_text()), args.payment
            )
        print(json.dumps(result, indent=2))
    except (Blocked, ValueError, OSError):
        print(
            json.dumps(
                {
                    "mode": "blocked",
                    "reason": "credential_mapping_or_provider_validation_failed",
                    "money_moved": False,
                }
            )
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
