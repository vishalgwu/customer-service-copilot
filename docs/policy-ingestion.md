# Policy ingestion: cited drafts, not executable policy

Implemented against the genuine locally downloaded IKEA Australia five-page publisher PDF. Hash verified against its download manifest. Eight partial candidates extracted; source page numbers are one-based. Page 1 was visually checked after rendering; all five pages were text-extracted. The PDF parser reported repaired object-offset warnings; extraction succeeded, but reviewer comparison against the original remains required. Copyright 2024 is not treated as an effective date, which remains unknown. Apple HTML is not ingested as a PDF and receives no invented page citations.

```powershell
python -m pip install --target work/policy-tools pypdf
$env:PYTHONPATH = 'work/policy-tools'
python -m copilot.policy ingest
python -m copilot.policy inspect
python -m copilot.policy gaps
python -m unittest discover -s tests -v
```

Output: ignored `runtime/policy/review.json`. Contains source URL/hash, extraction time, schema version, publisher/region inferred from actual document text, unknown effective date and candidate IDs/types. Every candidate has page, normalized-text start/end offsets and an exact quote validated against the cited source page. Changing the PDF invalidates hash-bound packages. Package editing cannot enable execution: inspection rejects anything except draft/nonexecutable status. There is no publish/approve command or authentication claim.

Visible candidates: page 1 change-of-mind window, proof of purchase and condition; page 2 mattress exchange window (not an ordinary refund); page 3 original payment method; page 4 return evidence. Heuristics match only selected phrases and retain surrounding text for review. They do not comprehensively capture exclusions, statutory rights, exceptions or product applicability. Interpretation stays null, review status draft. No USD50 application threshold is extracted as a merchant policy.

`gaps` reports availability only, not eligibility: cited publisher candidates are missing customer evidence, while ownership/payment/amount/refunds/risk requirements are separately labeled application safeguards. All unrelated UCI/CFPB/Treasury cases have unverified applicability; no company/customer relationship or negative refund decision is inferred. A future authorized policy owner must review full source, scope, dates, rules and exceptions before any executable policy exists.

Size limit 3 MB, 30 pages, 40,000 normalized characters per page. Empty/scanned pages fail with OCR/review required; OCR is not fabricated. No PDF scripts or links are executed. Whole source/extraction packages remain local and ignored because redistribution permission is unestablished. This registry-specific prototype is not a generic document uploader. No paid AI, generated dataset, payment action or provider access occurred.
