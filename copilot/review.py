"""Self-attributed local human review; never authenticated publication."""

import argparse
import hashlib
import json
import os
from datetime import date
from pathlib import Path

from .ingest import now
from .policy import pages_from, validate

ROOT = Path(__file__).resolve().parent.parent
PATH = ROOT / "runtime/policy/human-review.json"


def source():
    manifest = json.loads(
        (ROOT / "runtime/sources/ikea-policy.manifest.json").read_text()
    )
    package = json.loads((ROOT / "runtime/policy/review.json").read_text())
    pages = pages_from(ROOT / "runtime/sources/ikea-au-policy.pdf", manifest["sha256"])
    validate(package, pages, manifest["sha256"])
    return package, pages


def template(package):
    return dict(
        schema_version=1,
        revision=1,
        source_hash=package["source_hash"],
        state="draft",
        executable=False,
        scope={
            k: None
            for k in (
                "merchant_legal_entity",
                "region",
                "products",
                "channels",
                "policy_type",
            )
        },
        exception_review={
            r["id"]: {"reviewed": False, "rationale": None, "citations": []}
            for r in package["candidates"]
        },
        full_document_reviewed=False,
        unresolved=["Human review not performed"],
        source_effective_date=None,
        business_start=None,
        business_end=None,
        date_authority=None,
        reviewer_attribution=None,
        rationale=None,
        history=[],
    )


def blockers(review, package, pages):
    missing = []
    if review.get("schema_version") != 1 or type(review.get("revision")) is not int:
        missing.append("invalid_schema_revision")
    if review.get("source_hash") != package["source_hash"]:
        missing.append("source_changed_review_invalid")
    if review.get("executable") is not False:
        missing.append("execution_must_remain_disabled")
    for key in (
        "merchant_legal_entity",
        "region",
        "products",
        "channels",
        "policy_type",
    ):
        if not review.get("scope", {}).get(key):
            missing.append("scope:" + key)
    if not review.get("full_document_reviewed"):
        missing.append("full_document_review_required")
    for rule in package["candidates"]:
        item = review.get("exception_review", {}).get(rule["id"], {})
        if (
            item.get("reviewed") is not True
            or not item.get("rationale")
            or not item.get("citations")
        ):
            missing.append("exception_review:" + rule["id"])
        for citation in item.get("citations", []):
            try:
                validate(
                    dict(package, candidates=[citation], document_pages=[]),
                    pages,
                    package["source_hash"],
                )
            except (ValueError, KeyError, TypeError):
                missing.append("unsupported_citation:" + rule["id"])
    if review.get("unresolved"):
        missing.append("unresolved_items")
    for key in (
        "reviewer_attribution",
        "rationale",
        "date_authority",
        "business_start",
    ):
        if not review.get(key):
            missing.append("missing:" + key)
    try:
        start = date.fromisoformat(review["business_start"])
        if (
            review.get("business_end")
            and date.fromisoformat(review["business_end"]) < start
        ):
            missing.append("end_before_start")
        if review.get("source_effective_date"):
            missing.append(
                "source_date_requires_separate_cited_verification_not_supported"
            )
    except (ValueError, TypeError, KeyError):
        missing.append("invalid_or_unknown_business_date")
    return sorted(set(missing))


def history_valid(history):
    previous = "0" * 64
    for event in history:
        payload = {k: v for k, v in event.items() if k != "digest"}
        digest = hashlib.sha256(
            json.dumps(payload, sort_keys=True).encode()
        ).hexdigest()
        if payload.get("previous") != previous or event.get("digest") != digest:
            return False
        previous = digest
    return True


def save(review, action):
    if not history_valid(review["history"]):
        raise ValueError("history_invalid")
    event = dict(
        at=now(),
        action=action,
        revision=review["revision"],
        previous=review["history"][-1]["digest"] if review["history"] else "0" * 64,
        content_hash=hashlib.sha256(
            json.dumps(
                {k: v for k, v in review.items() if k != "history"}, sort_keys=True
            ).encode()
        ).hexdigest(),
    )
    event["digest"] = hashlib.sha256(
        json.dumps(event, sort_keys=True).encode()
    ).hexdigest()
    review["history"].append(event)
    PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary = PATH.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as output:
        json.dump(review, output, indent=2)
        output.flush()
        os.fsync(output.fileno())
    temporary.replace(PATH)


def status():
    package, pages = source()
    review = json.loads(PATH.read_text()) if PATH.exists() else template(package)
    return dict(
        state=review.get("state"),
        executable=False,
        source_effective_date=review.get("source_effective_date"),
        scope=review.get("scope"),
        source_scope=review.get("source_scope", {}),
        source_scope_authority="document_description_only_not_business_adoption",
        business_start=review.get("business_start"),
        business_end=review.get("business_end"),
        attribution_present=bool(review.get("reviewer_attribution")),
        authenticated=False,
        blockers=blockers(review, package, pages),
        history_valid=history_valid(review.get("history", [])),
        history_events=len(review.get("history", [])),
    )


def enrich_source(review, package, pages):
    """Populate only reproducible document observations, never human authority."""
    if review.get("source_hash") != package["source_hash"]:
        raise ValueError("source_changed_review_invalid")
    findings = {}
    specifications = {
        "region": ("Australia", 3, "Australia"),
        "policy_types": (
            "returns/change-of-mind; mattress exchange; cancellations; refund mechanics",
            1,
            "Return, exchange and cancellation policy",
        ),
        "product_conditions": (
            "unused or qualifying saleable-condition products; limitations and exclusions require review",
            1,
            "saleable condition",
        ),
        "channels": (
            "Australian stores and collection; order cancellation via website/App/phone context",
            3,
            "Return options",
        ),
    }
    for key, (summary, page, phrase) in specifications.items():
        if phrase not in pages[page - 1]:
            raise ValueError("source_assertion_not_found")
        findings[key] = dict(
            summary=summary,
            origin="source_description",
            verification="exact_page_context",
            source_hash=package["source_hash"],
            citations=[
                dict(page=i, start=0, end=len(pages[i - 1]), quote=pages[i - 1])
                for i in range(1, len(pages) + 1)
            ],
        )
    findings["merchant_legal_entity"] = dict(
        value=None, reason="branding_not_verified_legal_entity"
    )
    # Add source evidence alongside, without touching human rationale/flags/citations.
    result = json.loads(json.dumps(review))
    result["source_scope"] = findings
    for rule in package["candidates"]:
        result["exception_review"][rule["id"]]["source_evidence"] = dict(
            origin="assistant_source_enrichment_not_human_review",
            candidate_type=rule["rule_type"],
            review_warning=rule.get("qualifier_review"),
            citations=[
                dict(page=i, start=0, end=len(pages[i - 1]), quote=pages[i - 1])
                for i in range(1, len(pages) + 1)
            ],
            source_hash=package["source_hash"],
        )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=(
            "template",
            "validate",
            "status",
            "request-changes",
            "mark-reviewed",
            "populate-source",
        ),
    )
    args = parser.parse_args()
    try:
        package, pages = source()
        if args.command == "template":
            if PATH.exists():
                raise ValueError("template_exists")
            save(template(package), "template_created")
        elif args.command == "populate-source":
            review = json.loads(PATH.read_text())
            enriched = enrich_source(review, package, pages)
            if enriched != review:
                enriched["revision"] += 1
                save(enriched, "source_enrichment_not_human_approval")
        elif args.command in ("request-changes", "mark-reviewed"):
            review = json.loads(PATH.read_text())
            if args.command == "mark-reviewed" and blockers(review, package, pages):
                raise ValueError("review_incomplete")
            review["state"] = (
                "reviewed_local"
                if args.command == "mark-reviewed"
                else "changes_requested"
            )
            review["executable"] = False
            review["revision"] += 1
            save(review, args.command)
        print(json.dumps(status(), indent=2))
    except (ValueError, KeyError, TypeError, OSError):
        print(json.dumps({"state": "blocked", "executable": False}))
        return 2
    return 0


if __name__ == "__main__":
    main()
