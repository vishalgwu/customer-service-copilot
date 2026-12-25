# Readable dashboard and source explorer

Launch `python -m copilot.workspace --port 8767`, then visit `/quality`. Local styles, responsive source cards, missing-field tables, actual attempt history and draft-policy links replace the quality JSON dump. No source refresh occurs on view.

Routes: `/source/cfpb`, `/source/uci`, `/source/treasury`; details `/source/uci/0` (stable sorted position within the bounded current source list), pagination `/source/treasury?page=2`. Five rows per page, at most25 queried rows. These local positional links are not durable business/customer IDs. Unknown source/record, invalid pagination and traversal fail closed. Empty pages explain missing ingestion rather than inventing records. Source fields are escaped; SQLite is read-only. Data remains separate with distinct grain, provenance and trust labels. No financial clearance or joined cases.

UCI line values are integer GBP pence, not refunds; Treasury daily/MTD/FYTD columns are rounded USD millions, not customer payments. Missing local provenance displays Unknown rather than a live timestamp. Quality retrieval age uses proposed24hour threshold, not a SLA. Policy page anchors `/policy#page-1` through page5 retain complete local context; general policy references on record detail explicitly do not establish applicability. Policy context/review metadata remains a technical diagnostic view, not a published authorized policy.

No synthetic records, new ingestion attempts or business approvals are created by navigation. Current inventory remains CFPB2/UCI5/Treasury14. Existing local server must restart to load code changes. GET/HEAD only, loopback only; no enterprise authentication or remote sharing guarantee.
