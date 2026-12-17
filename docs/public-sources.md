# Genuine public sources and local decision pilot

Implemented: genuine online source downloads, a five-row historical invoice import, deterministic routing, durable local intents/reservations, customer UUID uniqueness and tamper-evident audit. No payment provider writes, agent invocation, executable merchant policy or authenticated ownership connector exists.

## Sources and rights

* [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii), Chen, D. (2012), DOI 10.24432/C5CG6D, CC BY 4.0. Genuine 2009–2011 UK invoice lines in GBP, not a fresh card ledger. Publisher archive is 45,622,418 bytes; its single workbook packaging requires downloading the archive, but only five rows are imported by default. Customer IDs, descriptions and country are excluded from normalized storage. Cancellation markers do not prove refunds. No payer ownership, settlement, prior refund, fraud clearance or requested refund amount is available.
* [IKEA Australia publisher PDF](https://www.ikea.com/au/en/files/pdf/05/a5/05a5dcce/ikea-australia-return-exchange-and-cancellation-policy-2024-update.pdf): genuine PDF, 127,424 bytes, downloaded and signature checked; filename references 2024, applicability not reviewed. No redistribution permission established. Local reference only.
* [Apple U.S. Returns & Refunds](https://www.apple.com/shop/help/returns_refund): genuine HTML page, not a PDF; 225,585 bytes at download. No redistribution permission established. Local reference only.

Raw files and SQLite stay in ignored `runtime/`. Published `sources/inventory.json` contains URLs, rights, access timestamps, hashes and sizes only. No source customer identities or third-party full content are published. No merchant policy is applied to the unrelated UCI merchant; no CFPB/customer/payment linkage is inferred. IKEA Spain and New Zealand candidate PDF URLs returned 404 in direct downloads; the Australia file was successfully saved. All external policy text is untrusted reference; executable rules require company policy-owner review.

## PowerShell commands from repository root

```powershell
python -m pip install --target work/source-tools openpyxl==3.1.5
$env:PYTHONPATH = 'work/source-tools'
python -m copilot.sources download --source retail
python -m copilot.sources download --source ikea-policy
python -m copilot.sources download --source apple-policy
python -m copilot.sources import --limit 5
python -m copilot.sources check
python -m copilot.sources audit
python -m unittest discover -s tests -v
```

Downloads are fixed allowlisted URLs, bounded by size and per-request timeout; no bulk crawler or retry loop. PDF is publisher-issued, not HTML printed to PDF. Import validates archive hash, workbook member and columns, then stores source row IDs and provenance. Actual five-row import routed the first genuine row to `human_queue`: GBP unsupported, amount unknown, ownership unresolved, settlement/refunds/risk unknown, applicable reviewed policy absent. No happy-path genuine payment case was claimed. Boundary unit tests use tiny explicit test inputs, not an invented dataset.

## Deterministic boundary and limitations

USD integer minor units, proposed configurable threshold 5,000. All trusted checks must pass: verified ownership, settled payment, known previous refunds, explicit risk clearance, sufficient settled balance and reviewed applicable policy. Unknown or above-threshold facts route human with zero agent calls. Cumulative exposure means previous related refunds/reservations plus candidate; caller must supply trusted complete related-case exposure. Local payment reservations augment that value atomically. Public data cannot satisfy these requirements. The aspirational ~10% investigation escalation rate must be measured on suitable complete evidence; improve connectors/evidence recovery rather than bypass controls. Every eventual refund still requires human execution approval.

`DecisionStore` is an internal trusted-code boundary, not a public authorized API. Customer UUID primary keys are globally unique with tenant ownership; explicit provisioning reuses the ID, never source CustomerID. Missing public customers are not merged or provisioned. Payment references are labeled unverified invoices, not genuine provider IDs. Durable refund-intent UUIDs bind canonical tenant/payment/amount/currency, persist before any hypothetical dispatch, replay equivalent business requests and reject changed arguments. Transactional reservation protects cumulative balance and splitting; business reason keys require trusted upstream assignment. An eligible reservation is conservative and has no release workflow yet. New evidence cannot execute a replayed decision: future gateway must revalidate.

Hash-linked append-only audit events include attempt IDs, reasons, versions and sanitized references in the same local transaction. SQLite triggers deter ordinary mutation, not database-owner tampering; no external anchor or true immutability is claimed. Provider exactly-once guarantees, outbox dispatch, authentication/authorization service, secure production storage, policy evaluation and VM remain planned.
