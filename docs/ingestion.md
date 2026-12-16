# Implemented slice: public CFPB metadata

Python 3.10+ standard library only, SQLite on the local machine, no credentials or paid services. Run from the repository root:

```powershell
python -m copilot fetch --limit 5 --page-size 5
python -m copilot fetch --limit 5 --product "Credit card" --date-received-min 2026-01-01
python -m copilot status
python -m unittest discover -s tests -v
```

The default database is ignored `runtime/cfpb.sqlite3`. `--db` selects another local database. Fetch output is status/count/provenance only, never complaint content. Unavailable without a cache exits 2; stale fallback is explicitly labeled. Status shows last run mode/reason and stored unique record count. No `.env` is needed. Delete the runtime directory to remove local data when no process is using it; local data is not a production encrypted/access-controlled store.

## Verified source contract

Checked December 16, 2026: the [official API page](https://cfpb.github.io/api/ccdb/api.html) embeds the [Swagger UI](https://cfpb.github.io/ccdb5-api/documentation/), configured with the [CFPB OpenAPI schema](https://github.com/cfpb/ccdb5-api/blob/main/swagger-config.yaml). Endpoint: `https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/`. Public GET without authentication. Omit export `format` because export ignores pagination. Use `frm`, `size`, `no_aggs`, `no_highlight`, `created_date_desc`, optional company/product and received-date bounds. The client caps total raw records at 100, defaults to 10 and spaces page reads. This is a small changing search snapshot, not an exhaustive or point-in-time-consistent export.

Live two-record verification found `_source` fields: product, sub_product, issue, sub_issue, company, company_response, company_public_response, timely, complaint_id, date_received, date_sent_to_company, zip_code, tags, submitted_via and state. Complaint IDs were strings although the schema describes integers; received/sent dates were ISO timestamps. The retained subset is the first eleven fields excluding demographics, plus provenance; ZIP, tags, state and submitted_via are dropped. Missing/null optional fields remain null; unknown category strings are preserved as untrusted bounded data. Required IDs and populated dates/types are validated. No narrative field was returned or promised by the [field reference](https://cfpb.github.io/api/ccdb/fields.html). An external narrative archive would be a separate reviewed connector, never an automatic bulk download.

Company responses/public responses are categorical descriptions, not verified refund outcomes. Complaint IDs are source record identities, not customer UUIDs, cases with authenticated ownership, payment IDs or refund intents. No amount, eligibility or customer linkage is inferred.

## Flow and failure behavior

```mermaid
flowchart LR
    CLI[Bounded CLI filters] --> API[CFPB public read API]
    API --> VAL[Envelope and record validation / allowlist]
    VAL --> DB[SQLite transaction: source-ID upsert + query snapshot + run]
    API -->|Unavailable / malformed| CACHE[Same-query last-known-good snapshot]
    CACHE --> STALE[Explicit stale mode / original fetched and as-of times]
    CACHE -->|Absent or corrupt| UNAVAILABLE[Typed unavailable status / no fabricated records]
```

GET timeout 10 seconds per attempt, at most three attempts per page. Retry only network/timeouts, 429 and 500/502/503/504 with bounded exponential backoff plus jitter. Honor Retry-After seconds/date up to five seconds; longer waits return unavailable rather than retry early. Maximum 100 pages at page size one; no unbounded pagination or retries. Responses are capped at 2 MB. Malformed records quarantine the whole fetched batch: retain only a sanitized failure count in the run log, no raw payload, and do not replace the good snapshot. Partial multi-page retrieval failures similarly leave prior durable data intact. Provider stale/data-issue flags propagate even on live fetches.

SQLite commits normalized upserts and the bounded query-keyed snapshot together; complaint source ID prevents duplicate rows. Snapshot fallback preserves original timestamps and marks stale. Corrupt snapshot validation fails closed. No incremental checkpoint is claimed or implemented; repeat fetches are idempotent upserts over a bounded window. Search results can change between pages. Snapshots accumulate by query until local deletion; this is a developer pilot, not production retention automation.

## Boundaries and next work

Verification on December 16, 2026: six mocked unit tests pass. Implemented CLI live smoke fetched three records across two capped pages, reported `mode=live`, `stale=false`, source as-of `2026-12-16T12:00:00-05:00`; source-ID deduplication stored two unique records. This illustrates changing/overlapping offset pages rather than a consistent snapshot. A custom request-header configuration initially received HTTP 403; default Python request headers succeeded. No 403 bypass/retry is attempted in the client, and future availability is not guaranteed. The local database/corpus is excluded from Git.

Implemented: client, validation/normalization, minimized durable local store, stale fallback, status CLI and mocked tests. Live smoke evidence is reported separately from offline tests. Planned: authenticated company/customer sources, SQL Server, PDFs, policies, agents, payment gateway, Supabase/cloud, production privacy/retention and operational controls. VM integration is explicitly deferred. CFPB is a public research-data connector, not a replacement for the four authoritative operational sources in the future refund workflow. A future connector can supply normalized records to a durable store without exposing source credentials to reasoning code.
