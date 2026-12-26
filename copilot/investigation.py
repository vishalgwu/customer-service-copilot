"""Deterministic public-source investigations; no agent, merchant case or writes to money."""

import argparse
import hashlib
import json
from pathlib import Path

from .ingest import now

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runtime/investigations"
FIELDS = {
    "cfpb": (
        "source_record_id",
        "date_received",
        "product",
        "issue",
        "company_response",
        "fetched_at",
        "as_of",
    ),
    "uci": (
        "source_row",
        "invoice_date",
        "line_value_minor",
        "currency",
        "cancellation_marker",
        "fetched_at",
        "source_version",
    ),
    "treasury": (
        "record_date",
        "tax_refund_type",
        "tax_refund_today_amt",
        "tax_refund_mtd_amt",
        "tax_refund_fytd_amt",
    ),
}
URLS = {
    "cfpb": "https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/",
    "uci": "https://archive.ics.uci.edu/dataset/502/online+retail+ii",
    "treasury": "https://fiscaldata.treasury.gov/datasets/daily-treasury-statement/income-tax-refunds-issued/",
}


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def inputs(source, identifier):
    from .workspace import records

    if (
        source not in FIELDS
        or not isinstance(identifier, str)
        or not 1 <= len(identifier) <= 500
    ):
        raise ValueError("invalid_reference")
    matches = [r for key, r in records(source) if key == identifier]
    if len(matches) != 1:
        raise ValueError("record_not_found")
    row = matches[0]
    expected = {
        "cfpb": "cfpb",
        "uci": "uci_online_retail_ii",
        "treasury": "treasury_dts_refund_aggregates",
    }[source]
    if row.get("source") != expected:
        raise ValueError("source_mismatch")
    return {k: row.get(k) for k in FIELDS[source]}


def analyze(source, identifier, snapshot):
    if source not in FIELDS or set(snapshot) != set(FIELDS[source]):
        raise ValueError("schema_mismatch")
    basis = dict(
        engine="deterministic-public-v1",
        source=source,
        record=identifier,
        snapshot=snapshot,
        policy="reference-only-unadopted",
    )
    key = digest(basis)
    claims = [
        dict(
            evidence_id=f"{source}:{k}",
            field=k,
            value=v,
            source_url=URLS[source],
            input_hash=digest(snapshot),
        )
        for k, v in snapshot.items()
        if v is not None
    ]
    aggregate = source == "treasury"
    gaps = (
        []
        if aggregate
        else [
            "authenticated_payer_ownership",
            "authoritative_settlement",
            "requested_refund_amount_currency",
            "complete_prior_refunds_and_reservations",
            "risk_clearance",
            "reviewed_applicable_business_policy",
        ]
    )
    observations = {
        "cfpb": "Complaint metadata and categorical company response are observed; neither proves a billing error or refund entitlement.",
        "uci": "Historical invoice-line amount in GBP pence is observed; not a captured payment or requested refund. Cancellation flag is not completed refund evidence.",
        "treasury": "Rounded USD million daily/MTD/FYTD tax statistics; individual billing investigation is unsupported.",
    }
    return dict(
        run_id=key,
        scope="public_source_analysis_not_tenant_case",
        engine_version=basis["engine"],
        source=source,
        record_reference=identifier,
        input_hash=digest(snapshot),
        inputs=basis,
        policy_applicability="unknown_not_adopted",
        policy_citation_status="historical_publisher_reference_currently_404",
        status="unsupported_grain" if aggregate else "missing_authorized_evidence",
        workflow_completed=True,
        refund_eligibility="unknown" if not aggregate else "not_applicable",
        money_moved=False,
        executable=False,
        observation=observations[source],
        claims=claims,
        missing_evidence=gaps,
        next_evidence_needed=[]
        if aggregate
        else [
            "Obtain authorized merchant order-to-payment ownership mapping.",
            "Retrieve fresh payment/refund/risk evidence with complete scope.",
            "Have policy owner establish applicability and review rules.",
        ],
        trajectory=[
            dict(step=i + 1, name=name, result=result)
            for i, (name, result) in enumerate(
                (
                    ("load_registered_source", "single namespace only"),
                    (
                        "validate_grain",
                        "aggregate unsupported"
                        if aggregate
                        else "public metadata only",
                    ),
                    ("cite_observations", str(len(claims)) + " field citations"),
                    (
                        "check_trusted_evidence",
                        "not applicable" if aggregate else "missing; no agent invoked",
                    ),
                    ("compose_brief", "completed does not mean eligible"),
                )
            )
        ],
    )


def run(source, identifier):
    report = analyze(source, identifier, inputs(source, identifier))
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / (report["run_id"] + ".json")
    if not path.exists():
        package = dict(created_at=now(), report=report, report_hash=digest(report))
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(package, indent=2))
        temp.replace(path)
    from .checkpoints import resume

    resume(report)
    return report


def saved(run_id):
    if len(run_id) != 64 or any(c not in "0123456789abcdef" for c in run_id):
        raise ValueError("invalid_run")
    package = json.loads((OUT / (run_id + ".json")).read_text())
    report = package["report"]
    if digest(report) != package["report_hash"] or report["run_id"] != run_id:
        raise ValueError("report_hash_invalid")
    replay = analyze(
        report["source"], report["record_reference"], report["inputs"]["snapshot"]
    )
    if replay != report:
        raise ValueError("replay_version_or_content_mismatch")
    return package


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=(
            "list",
            "run",
            "show",
            "replay",
            "resume",
            "status",
            "invalidate",
            "reattempt",
            "history",
        ),
    )
    parser.add_argument("--source", choices=FIELDS, default="cfpb")
    parser.add_argument("--record")
    parser.add_argument("--run-id")
    parser.add_argument("--checkpoint")
    parser.add_argument("--request-id")
    args = parser.parse_args()
    try:
        if args.command == "list":
            from .workspace import records

            result = {
                "source": args.source,
                "record_ids": [key for key, _ in records(args.source)],
            }
        elif args.command == "run":
            result = run(args.source, args.record)
        elif args.command in ("invalidate", "reattempt", "history"):
            from .revalidation import change, history

            result = (
                history(args.run_id)
                if args.command == "history"
                else change(args.run_id, args.checkpoint, args.command, args.request_id)
            )
        elif args.command in ("resume", "status"):
            from .checkpoints import resume, status

            result = (
                resume(saved(args.run_id)["report"])
                if args.command == "resume"
                else status(args.run_id)
            )
        else:
            result = saved(args.run_id)
        print(json.dumps(result, indent=2))
    except (ValueError, KeyError, TypeError, OSError):
        print(json.dumps({"status": "blocked_invalid_source_or_run"}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
