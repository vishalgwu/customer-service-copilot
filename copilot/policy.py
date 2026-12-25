"""Local PDF citation drafts only. No publication or executable eligibility rules."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from pypdf import PdfReader

from .ingest import now


def clean(text: str) -> str:
    return " ".join(text.split())


def pages_from(path: Path, expected_hash: str) -> list[str]:
    if path.stat().st_size > 3_000_000:
        raise ValueError("pdf_size_cap")
    body = path.read_bytes()
    if hashlib.sha256(body).hexdigest() != expected_hash:
        raise ValueError("source_hash_mismatch")
    if not body.startswith(b"%PDF-"):
        raise ValueError("pdf_required")
    reader = PdfReader(path)
    if reader.is_encrypted or not 1 <= len(reader.pages) <= 30:
        raise ValueError("unsupported_pdf")
    pages = [clean(page.extract_text() or "") for page in reader.pages]
    if any(len(page) > 40000 for page in pages):
        raise ValueError("text_cap")
    if any(len(page) < 30 for page in pages):
        raise ValueError("needs_ocr_or_review")
    return pages


def validate(package: dict, pages: list[str], source_hash: str) -> None:
    if (
        package.get("source_hash") != source_hash
        or package.get("status") != "draft"
        or package.get("executable") is not False
    ):
        raise ValueError("draft_source_binding_invalid")
    for rule in package["candidates"] + package.get("document_pages", []):
        page, start, end = rule["page"], rule["start"], rule["end"]
        if type(page) is not int or not 1 <= page <= len(pages):
            raise ValueError("citation_page_invalid")
        if (
            type(start) is not int
            or type(end) is not int
            or not 0 <= start < end <= len(pages[page - 1])
        ):
            raise ValueError("citation_span_invalid")
        if pages[page - 1][start:end] != rule["quote"]:
            raise ValueError("citation_quote_mismatch")


def ingest(path: Path, manifest: dict) -> dict:
    pages = pages_from(path, manifest["sha256"])
    candidates = []
    patterns = {
        "window": "within 365 days",
        "proof": "proof of purchase",
        "condition": "saleable condition",
        "refund_method": "original payment method",
        "return_evidence": "evidence that you have returned",
    }
    for number, page in enumerate(pages, 1):
        for kind, phrase in patterns.items():
            match = re.search(re.escape(phrase), page, re.IGNORECASE)
            if not match:
                continue
            start, end = 0, len(page)
            candidates.append(
                dict(
                    id=f"p{number}-{kind}",
                    rule_type=kind,
                    page=number,
                    start=start,
                    end=end,
                    quote=page[start:end],
                    interpretation=None,
                    review_status="draft",
                    applicability="unverified",
                    context_pages=list(range(1, len(pages) + 1)),
                    qualifier_review="Full document required: exclusions/statutory rights p1; restaurant exclusion and mattress exchange p2; delivery/collection/refund exceptions p3; identity/return evidence/cancellation p4; fabrication cancellation continuation p5",
                )
            )
    package = dict(
        schema_version=1,
        source_hash=manifest["sha256"],
        source_url=manifest["url"],
        extracted_at=now(),
        page_count=len(pages),
        status="draft",
        executable=False,
        publisher="IKEA" if "IKEA" in pages[0] else None,
        region="Australia" if any("Australia" in p for p in pages) else None,
        effective_date=None,
        coverage="complete cited page context plus all-page continuation; candidate interpretations remain partial and unreviewed",
        document_pages=[
            dict(page=i, start=0, end=len(p), quote=p) for i, p in enumerate(pages, 1)
        ],
        candidates=candidates,
    )
    validate(package, pages, manifest["sha256"])
    return package


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("ingest", "inspect", "gaps"))
    args = parser.parse_args()
    root = Path("runtime/sources")
    output = Path("runtime/policy/review.json")
    try:
        manifest = json.loads((root / "ikea-policy.manifest.json").read_text())
        path = root / manifest["file"]
        if args.command == "ingest":
            package = ingest(path, manifest)
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(package, indent=2))
            result = {k: v for k, v in package.items() if k != "candidates"}
            result["candidate_count"] = len(package["candidates"])
        else:
            package = json.loads(output.read_text())
            validate(package, pages_from(path, manifest["sha256"]), manifest["sha256"])
            if args.command == "inspect":
                result = package
            else:
                result = dict(
                    status="availability_only_not_eligibility",
                    policy_applicability="unverified_for_all_unrelated_public_cases",
                    publisher_requirements=[
                        dict(
                            origin="publisher_candidate",
                            requirement=r["rule_type"],
                            page=r["page"],
                            evidence="missing",
                        )
                        for r in package["candidates"]
                    ],
                    application_requirements=[
                        dict(
                            origin="application_safeguard",
                            requirement=k,
                            evidence="missing",
                        )
                        for k in (
                            "authenticated_ownership",
                            "settled_payment",
                            "requested_amount_currency",
                            "prior_refunds_reservations",
                            "risk_clearance",
                            "approved_applicable_policy",
                        )
                    ],
                    refund_approved=False,
                    executable=False,
                )
        print(json.dumps(result, indent=2))
    except (ValueError, KeyError, TypeError, OSError):
        print(json.dumps({"status": "blocked_source_or_citation_validation"}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
