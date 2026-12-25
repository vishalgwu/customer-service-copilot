"""Separate public aggregate statistics connector; never merchant payment evidence."""

import argparse
import hashlib
import json
import random
import sqlite3
import time
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .ingest import now, retry_after, timestamp

ENDPOINT = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/income_tax_refunds_issued"
AMOUNTS = ("tax_refund_today_amt", "tax_refund_mtd_amt", "tax_refund_fytd_amt")
FIELDS = (
    "record_date",
    "tax_refund_type",
    "tax_refund_type_desc",
    "table_nbr",
    "table_nm",
    "sub_table_name",
    "src_line_nbr",
    "record_fiscal_year",
) + AMOUNTS


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("redirect_rejected")


def normalize(row):
    if not isinstance(row, dict) or any(k not in row for k in FIELDS):
        raise ValueError("schema_mismatch")
    result = {}
    for key in FIELDS:
        value = row[key]
        if not isinstance(value, str) or len(value) > 256:
            raise ValueError("invalid_field")
        result[key] = None if value == "null" else value
    date.fromisoformat(result["record_date"])
    for key in AMOUNTS:
        if result[key] is not None:
            amount = Decimal(result[key])
            if not amount.is_finite():
                raise ValueError("invalid_amount")
            result[key] = str(amount)
    result.update(
        source="treasury_dts_refund_aggregates",
        unit="USD millions rounded",
        grain="report date / source line / classification",
        schema_version=1,
    )
    return result


def query_url(limit):
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit_1_to_100")
    url = (
        ENDPOINT
        + "?"
        + urlencode(
            {
                "page[size]": limit,
                "sort": "-record_date,src_line_nbr,tax_refund_type,tax_refund_type_desc",
            }
        )
    )
    return url


def fetch(limit):
    url = query_url(limit)
    for attempt in range(3):
        delay = 0
        try:
            with build_opener(NoRedirect()).open(
                Request(url, method="GET"), timeout=15
            ) as response:
                body = response.read(1_000_001)
            if len(body) > 1_000_000:
                raise ValueError("response_cap")
            data = json.loads(body)
            if (
                not isinstance(data, dict)
                or not isinstance(data.get("data"), list)
                or len(data["data"]) > limit
            ):
                raise ValueError("invalid_envelope")
            for key in AMOUNTS:
                if data["meta"]["dataFormats"].get(key) != "$1,000,000":
                    raise ValueError("unit_changed")
            records = [normalize(row) for row in data["data"]]
            return body, records, url
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504):
                raise ValueError("http_rejected") from None
            delay = retry_after(error.headers.get("Retry-After"))
        except (URLError, TimeoutError, ConnectionError):
            pass
        if attempt == 2 or delay > 5:
            raise ValueError("source_unavailable")
        time.sleep(max(delay, 0.25 * 2**attempt + random.random() * 0.1))


def cached(root: Path, limit: int) -> dict:
    """Only a complete validated bounded snapshot for this exact query/version."""
    manifest = json.loads((root / "manifest.json").read_text())
    if (
        manifest.get("source_url") != query_url(limit)
        or manifest.get("cache_version") != 1
    ):
        raise ValueError("cache_scope_mismatch")
    timestamp(manifest.get("retrieved_at"), required=True)
    path = root / "sample.json"
    if path.stat().st_size > 1_000_000:
        raise ValueError("cache_cap")
    body = path.read_bytes()
    if hashlib.sha256(body).hexdigest() != manifest.get("sha256"):
        raise ValueError("cache_hash_mismatch")
    data = json.loads(body)
    if (
        not isinstance(data["data"], list)
        or len(data["data"]) != manifest["rows"]
        or len(data["data"]) > limit
    ):
        raise ValueError("incomplete_cache")
    for key in AMOUNTS:
        if data["meta"]["dataFormats"].get(key) != "$1,000,000":
            raise ValueError("cache_unit_mismatch")
    records = [normalize(row) for row in data["data"]]
    return dict(
        manifest,
        mode="stale_cache",
        stale=True,
        records=records,
        merchant_gate_compatible=False,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("fetch", "inspect", "status", "schema"))
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--simulate-failure", action="store_true")
    parser.add_argument("--root", type=Path, default=Path("runtime/treasury"))
    args = parser.parse_args()
    root = args.root
    root.mkdir(parents=True, exist_ok=True)
    try:
        if not 1 <= args.limit <= 100:
            raise ValueError("limit_1_to_100")
        if args.command == "schema":
            print(
                json.dumps(
                    {
                        "fields": FIELDS,
                        "unit": "USD millions rounded",
                        "merchant_gate_compatible": False,
                    }
                )
            )
            return
        db = sqlite3.connect(root / "aggregates.sqlite3")
        try:
            db.execute(
                "CREATE TABLE IF NOT EXISTS aggregates(identity TEXT PRIMARY KEY,payload TEXT NOT NULL)"
            )
            if args.command == "fetch":
                try:
                    if args.simulate_failure:
                        raise ValueError("simulated_failure")
                    body, records, url = fetch(args.limit)
                except (ValueError, KeyError, TypeError, InvalidOperation, OSError):
                    fallback = cached(root, args.limit)
                    fallback["simulated_failure"] = args.simulate_failure
                    print(json.dumps(fallback, indent=2))
                    return 0
                with db:
                    for record in records:
                        identity = json.dumps(
                            [
                                record[k]
                                for k in (
                                    "record_date",
                                    "table_nbr",
                                    "sub_table_name",
                                    "src_line_nbr",
                                    "tax_refund_type",
                                    "tax_refund_type_desc",
                                )
                            ]
                        )
                        payload = json.dumps(record, sort_keys=True)
                        old = db.execute(
                            "SELECT payload FROM aggregates WHERE identity=?",
                            (identity,),
                        ).fetchone()
                        if old and old[0] != payload:
                            raise ValueError("revision_conflict_requires_review")
                        db.execute(
                            "INSERT OR IGNORE INTO aggregates VALUES(?,?)",
                            (identity, payload),
                        )
                (root / "sample.json").write_bytes(body)
                manifest = dict(
                    source_url=url,
                    retrieved_at=now(),
                    sha256=hashlib.sha256(body).hexdigest(),
                    rows=len(records),
                    unit="USD millions rounded",
                    license="US Treasury public federal data; see official site policies",
                    source_kind="aggregate_statistics",
                    complete_dataset=False,
                    cache_version=1,
                    mode="live",
                    stale=False,
                )
                (root / "manifest.json").write_text(json.dumps(manifest, indent=2))
                from .quality import journal

                journal("treasury", "live")
                print(json.dumps(manifest, indent=2))
            elif args.command == "inspect":
                print(
                    json.dumps(
                        [
                            json.loads(r[0])
                            for r in db.execute(
                                "SELECT payload FROM aggregates ORDER BY json_extract(payload,'$.record_date') DESC, identity LIMIT ?",
                                (args.limit,),
                            )
                        ],
                        indent=2,
                    )
                )
            else:
                print(
                    json.dumps(
                        {
                            "stored_rows": db.execute(
                                "SELECT count(*) FROM aggregates"
                            ).fetchone()[0],
                            "cached_current_evidence": False,
                        }
                    )
                )
        finally:
            db.close()
    except (ValueError, KeyError, TypeError, InvalidOperation, OSError):
        if args.command == "fetch" and not args.simulate_failure:
            from .quality import journal

            journal("treasury", "unavailable")
        print(
            json.dumps(
                {"mode": "unavailable", "reason": "source_or_schema_validation_failed"}
            )
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
