# Local human policy review — never executable

Source enrichment: run `python -m copilot.review populate-source`. This idempotently adds source_scope descriptions for Australia, policy types, product conditions/exclusions and channels, with complete page citations/hash. Legal entity remains unverified. Evidence is attached alongside each exception review without changing human reviewed flags, rationale, adopted scope or dates. Source descriptions are NOT business adoption. All five pages accompany qualifiers: mattress exchange is distinct; delivery/collection, cancellation/custom-worktop and statutory-rights contexts remain necessary. History labels this source enrichment, not approval. Actual result remains draft with the original 20 authority/review blockers; source discovery alone cannot legitimately remove them.

```powershell
python -m copilot.review template
python -m copilot.review validate
python -m copilot.review status
# Human edits runtime/policy/human-review.json locally, not the source PDF.
python -m copilot.review request-changes
# Only after genuine complete review:
python -m copilot.review mark-reviewed
python -m copilot.workspace --port 8765
```

Template refuses to overwrite existing work. Actual template remains draft/incomplete, with no invented reviewer, dates or scope. Human fills merchant/legal entity, region, products, channels and policy type; reviews each anchor's full document context, exceptions and conditions with exact page/start/end/quote citations; records unresolved items, rationale and self-declared attribution. Full-document review is separately required. Citation format is the same as the source package. Source hash changes invalidate review.

Unknown source effective date stays null. Business start/end are a separate applicability decision requiring date_authority explaining the real business approval provenance; copyright is not an effective date. This prototype blocks asserted source-effective-date changes until separately cited verification is implemented. End before start is invalid. Unresolved items and missing scope/exception/date/reviewer evidence block reviewed_local.

`reviewed_local` is self-attributed review, NOT authenticated authorization. All rules remain executable=false before AND after review. There is no publish/refund action. Local review cannot make IKEA policy apply to unrelated CFPB/UCI/Treasury records. Enterprise authenticated policy-owner publication, tenant enforcement and applicability engine remain unimplemented.

Atomic replace/fsync persists CLI changes, with revisioned hash-linked local history and content digests. This is not immutable or protected against a database/file owner rewriting history; no external anchor or concurrent-review locking exists. Use one local reviewer process. Manual edits are drafts until a CLI transition records a snapshot; history_valid verifies event-chain consistency, not authenticated identity. Runtime review content is ignored by Git. The GET-only `/policy` workspace shows scope/date/blockers and history counts, with reviewer attribution presence only (not private personal details).
