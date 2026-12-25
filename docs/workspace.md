# Local read-only source and policy workspace

```powershell
python -m copilot.policy ingest
python -m copilot.workspace --port 8765
```

Open http://127.0.0.1:8765 and `/policy`. Stop the foreground server with Ctrl+C. Runtime needs Python and pypdf (policy setup is in policy-ingestion.md). No paid services or remote requests occur on view.

The policy package now includes all five complete normalized-text pages rather than clipped excerpts; eight candidate anchors retain full-page context and explicit all-document qualifier review. Pages 1–5 were visually checked: page 5 continues page 4's fabrication cancellation clause. Page 1 exclusions/statutory rights, page 2 restaurant exclusion and mattress exchange, page 3 delivery/collection/payment exceptions and page 4 identity/return evidence/cancellations remain visible together. This preserves complete source context but is NOT a fully interpreted clause engine: headings/bullets are normalized text, not faithful layout, and exception associations are conservative document-wide review links. All eight interpretations remain null/draft/disabled. Effective date and applicability remain unknown. Original PDF repair warnings persist.

Source list/detail links show existing local records only, capped at 25 per namespace. CFPB complaints, UCI invoice lines and Treasury aggregate history remain separate, with no inferred identity links. Viewing creates no records, decisions or databases; missing sources display ingestion instructions. Timestamps shown are source fields, not assertions of freshness. Publisher evidence gaps and application safeguards are explicitly missing/unknown; Treasury customer-policy assessment is not applicable. A stored invoice price never becomes a captured payment/refund amount.

GET/HEAD only, loopback bound, fixed SQLite files opened read-only, HTML escaped, no arbitrary paths/uploads/URL fetches/PDF serving, no directory server and no mutations. Local-only prototype is not enterprise authentication; do not expose/forward the port. Source text remains untrusted; links/scripts are not executed. Full extracted third-party source stays in ignored runtime storage. No protected PDF/page content is published to GitHub.

Next: human policy-owner review of complete clauses, exceptions and scope, then authenticated ownership/evidence connectors. No approval/publication workflow or refund authorization is implied by this viewer.

Verified workspace inventory: 2 CFPB metadata rows, 5 UCI invoice rows, 10 Treasury aggregate-history rows (five historical plus five recent). These are not 17 joined customer cases. HTTP smoke verified source and policy routes return 200. Regression tests check GET/HEAD, mutation rejection, traversal rejection and HTML escaping. The complete page-context citations are validated along with candidate spans, so modified local package text fails inspection. Full-text inclusion preserves qualifiers but does not automatically turn them into structured executable exceptions.
