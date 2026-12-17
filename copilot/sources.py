"""Bounded genuine public sources. Raw third-party files stay local/ignored."""

import argparse
import hashlib
import json
import sqlite3
import zipfile
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen

from .decisions import DecisionStore, Evidence, route
from .ingest import now

SOURCES = {
    "retail": {
        "url": "https://archive.ics.uci.edu/static/public/502/online%2Bretail%2Bii.zip",
        "page": "https://archive.ics.uci.edu/dataset/502/online+retail+ii",
        "file": "retail.zip",
        "max_bytes": 50_000_000,
        "rights": "CC BY 4.0; Chen, D. (2012), DOI 10.24432/C5CG6D; raw remains local",
        "format": "zip/xlsx",
        "period": "2009-12-01 through 2011-12-09; historical, not fresh",
    },
    "ikea-policy": {
        "url": "https://www.ikea.com/au/en/files/pdf/05/a5/05a5dcce/ikea-australia-return-exchange-and-cancellation-policy-2024-update.pdf",
        "page": "https://www.ikea.com/au/en/customer-service/returns-claims/return-policy/",
        "file": "ikea-au-policy.pdf",
        "max_bytes": 3_000_000,
        "rights": "No redistribution permission established; local reference only, not executable rules",
        "format": "publisher-issued PDF",
        "period": "filename 2024-update; applicability unreviewed",
    },
    "apple-policy": {
        "url": "https://www.apple.com/shop/help/returns_refund",
        "page": "https://www.apple.com/shop/help/returns_refund",
        "file": "apple-us-policy.html",
        "max_bytes": 3_000_000,
        "rights": "No redistribution permission established; local reference only, not executable rules",
        "format": "HTML, not a publisher PDF",
        "period": "current page as accessed; not a legal effective-date determination",
    },
}


def download(name: str, root: Path) -> dict:
    spec = SOURCES[name]
    root.mkdir(parents=True, exist_ok=True)
    target = root / spec["file"]
    temporary = target.with_suffix(target.suffix + ".part")
    digest, total = hashlib.sha256(), 0
    try:
        with (
            urlopen(spec["url"], timeout=20) as response,
            temporary.open("wb") as output,
        ):
            media_type = response.headers.get("Content-Type", "")
            prefix = b""
            while chunk := response.read(65536):
                total += len(chunk)
                if total > spec["max_bytes"]:
                    raise ValueError("source_size_cap")
                if not prefix:
                    prefix = chunk[:8]
                digest.update(chunk)
                output.write(chunk)
        if name == "retail" and not zipfile.is_zipfile(temporary):
            raise ValueError("invalid_archive")
        if name == "ikea-policy" and not prefix.startswith(b"%PDF-"):
            raise ValueError("not_publisher_pdf")
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    result = dict(
        spec,
        source=name,
        accessed_at=now(),
        sha256=digest.hexdigest(),
        bytes=total,
        media_type=media_type,
        raw_published=False,
    )
    (root / (name + ".manifest.json")).write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    return result


def import_retail(root: Path, db_path: Path, limit: int) -> dict:
    from openpyxl import load_workbook

    if not 1 <= limit <= 100:
        raise ValueError("limit_1_to_100")
    manifest = json.loads((root / "retail.manifest.json").read_text(encoding="utf-8"))
    archive_path = root / "retail.zip"
    if hashlib.sha256(archive_path.read_bytes()).hexdigest() != manifest["sha256"]:
        raise ValueError("source_hash_mismatch")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(db_path)
    db.execute(
        "CREATE TABLE IF NOT EXISTS retail_rows(source_row TEXT PRIMARY KEY,payload TEXT NOT NULL)"
    )
    try:
        with zipfile.ZipFile(archive_path) as archive:
            members = [i for i in archive.infolist() if i.filename.endswith(".xlsx")]
            if len(members) != 1 or members[0].file_size > 60_000_000:
                raise ValueError("unexpected_archive")
            with archive.open(members[0]) as stream:
                book = load_workbook(
                    stream, read_only=True, data_only=True, keep_links=False
                )
                try:
                    sheet = book.worksheets[0]
                    rows = sheet.iter_rows(values_only=True)
                    headers = next(rows)
                    if tuple(headers) != (
                        "Invoice",
                        "StockCode",
                        "Description",
                        "Quantity",
                        "InvoiceDate",
                        "Price",
                        "Customer ID",
                        "Country",
                    ):
                        raise ValueError("unexpected_columns")
                    count = 0
                    with db:
                        for index, row in enumerate(rows, start=2):
                            if count >= limit:
                                break
                            (
                                invoice,
                                _,
                                _,
                                quantity,
                                invoice_date,
                                price,
                                customer,
                                _,
                            ) = row
                            # Invoice line value, NOT a settled payment/refund amount.
                            value = Decimal(str(price)) * Decimal(str(quantity)) * 100
                            if value != value.to_integral_value():
                                raise ValueError("non_minor_unit_line")
                            identifier = f"sheet1-row{index}"
                            payload = dict(
                                source="uci_online_retail_ii",
                                source_row=identifier,
                                invoice_reference=str(invoice),
                                quantity=quantity,
                                line_value_minor=int(value),
                                currency="GBP",
                                invoice_date=invoice_date.isoformat(),
                                cancellation_marker=str(invoice)
                                .lower()
                                .startswith("c"),
                                source_customer_present=customer is not None,
                                ownership_verified=None,
                                payment_status=None,
                                prior_refunds_known=None,
                                candidate_refund_minor=None,
                                source_version=manifest["sha256"],
                                fetched_at=manifest["accessed_at"],
                                schema_version=1,
                            )
                            db.execute(
                                "INSERT INTO retail_rows VALUES(?,?) ON CONFLICT(source_row) DO UPDATE SET payload=excluded.payload",
                                (identifier, json.dumps(payload)),
                            )
                            count += 1
                finally:
                    book.close()
        return {
            "imported_rows": count,
            "source_period": SOURCES["retail"]["period"],
            "customer_ids_retained": False,
        }
    finally:
        db.close()


def queue_report(db_path: Path, limit: int = 5, source_row: str | None = None) -> dict:
    """Read-only recomputation over bounded genuine invoice rows, not intent creation."""
    from collections import Counter

    if not 1 <= limit <= 100:
        raise ValueError("limit_1_to_100")
    db = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)
    try:
        rows = db.execute(
            "SELECT payload FROM retail_rows WHERE (? IS NULL OR source_row=?) ORDER BY source_row LIMIT ?",
            (source_row, source_row, limit),
        ).fetchall()
    finally:
        db.close()
    cases, blockers = [], Counter()
    for (payload,) in rows:
        raw = json.loads(payload)
        evidence = Evidence(
            tenant="public-research-not-a-customer-tenant",
            payment_id="unverified-invoice:" + raw["invoice_reference"],
            currency=raw["currency"],
            source_version=raw["source_version"],
        )
        decision = route(evidence)
        blockers.update(decision["reasons"])
        cases.append(
            dict(source_row=raw["source_row"], currency=raw["currency"], **decision)
        )
    return dict(
        mode="read_only_routing_preview",
        evaluated_rows=len(cases),
        human_queue=sum(c["route"] == "human_queue" for c in cases),
        investigation_eligible=sum(
            c["route"] == "investigation_eligible" for c in cases
        ),
        blocker_counts=dict(blockers),
        cases=cases,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=("download", "import", "check", "audit", "queue")
    )
    parser.add_argument(
        "--source-row", help="Exact imported source row, e.g. sheet1-row2"
    )
    parser.add_argument("--source", choices=SOURCES, default="retail")
    parser.add_argument("--root", type=Path, default=Path("runtime/sources"))
    parser.add_argument("--db", type=Path, default=Path("runtime/retail.sqlite3"))
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()
    if args.command == "queue":
        result = queue_report(args.db, args.limit, args.source_row)
    elif args.command == "download":
        result = download(args.source, args.root)
    elif args.command == "import":
        result = import_retail(args.root, args.db, args.limit)
    else:
        args.db.parent.mkdir(parents=True, exist_ok=True)
        decisions = DecisionStore(str(args.db))
        try:
            if args.command == "audit":
                result = {
                    "hash_chain_valid": decisions.verify_audit(),
                    "immutable": False,
                }
            else:
                import uuid

                db = sqlite3.connect(args.db)
                try:
                    row = db.execute(
                        "SELECT payload FROM retail_rows ORDER BY source_row LIMIT 1"
                    ).fetchone()
                finally:
                    db.close()
                if row is None:
                    raise ValueError("import_required")
                raw = json.loads(row[0])
                evidence = Evidence(
                    tenant="public-research-not-a-customer-tenant",
                    payment_id="unverified-invoice:" + raw["invoice_reference"],
                    currency=raw["currency"],
                    source_version=raw["source_version"],
                )
                # No source Customer ID or invented payment fields are supplied.
                result = decisions.intent(
                    str(uuid.uuid4()), raw["source_row"], evidence
                )
                result["source_row"] = raw["source_row"]
        finally:
            decisions.close()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
