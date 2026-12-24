# Genuine Treasury aggregate refund connector

Latest-first update: `fetch` now explicitly sorts by `-record_date,src_line_nbr,tax_refund_type,tax_refund_type_desc`, following [Treasury sorting documentation](https://fiscaldata.treasury.gov/api-documentation/). Verified newest five-row sample spans **December 21–22, 2026**. The earlier October 2005 sample below is historical verification, not the current default. Records remain rounded USD millions. Raw sample/manifest are refreshed locally; older stored rows remain in the database.

Iowa's official CSV route `https://data.iowa.gov/api/views/b37c-2vmj/rows.csv?accessType=DOWNLOAD` returned HTTP 403, independently of its JSON failures. No access-control bypass or replacement claim was made.

The accessible alternative is the [U.S. Treasury Daily Treasury Statement: Income Tax Refunds Issued](https://fiscaldata.treasury.gov/datasets/daily-treasury-statement/income-tax-refunds-issued/). The [official API](https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/income_tax_refunds_issued?page%5Bsize%5D=5) returned five genuine rows. Sample dates: October 3–5, 2005, because the unfiltered API starts historically; this is not a current-day sample. Treasury explains that figures are rounded to the nearest million. Data is public U.S. federal data; no separate CC0 grant is asserted. No credentials, paid services or money operations were used.

Verified API fields (string-encoded values): record_date (date), tax_refund_type and tax_refund_type_desc (categories, literal `null` normalized to null), tax_refund_today_amt, tax_refund_mtd_amt, tax_refund_fytd_amt (decimal amounts in USD millions), table_nbr/table_nm/sub_table_name, src_line_nbr and fiscal/calendar year/quarter/month/day fields. Normalization retains the report date, classifications, source line, table, fiscal year and three exact Decimal strings; it never converts rounded millions into purported exact customer cents.

Example genuine observation: October 3, 2005, Individual classification, today amount `5` million. Grain is reporting date/source line/classification, not an individual recipient. Month/fiscal-year-to-date measures are cumulative and must not be summed as independent daily flows.

```powershell
python -m copilot.treasury fetch --limit 5
python -m copilot.treasury schema
python -m copilot.treasury inspect --limit 5
python -m copilot.treasury status
python -m unittest discover -s tests -v
```

Actual files: `runtime/treasury/sample.json`, `manifest.json`, `aggregates.sqlite3`, all gitignored. Five records stored. Manifest records retrieval timestamp/hash/URL/unit/grain limitations; a metadata-only copy is published in `sources/treasury-manifest.json`. Source date and retrieval date remain distinct. The first successful connector fetch recorded UTC December 24, 2026; no inference is made about publication timing from that access time.

Fixed official endpoint, GET only, redirects rejected, 15-second socket timeout, at most three safe transient retries, Retry-After respected within five-second wait cap, one page at most 100 rows and 1 MB. API unit metadata is validated. Composite date/table/subtable/line/classification identity is a conservative local key, not a claimed publisher primary key. Identical repeats deduplicate; changed payload under the same identity rolls back for review rather than overwriting. No automatic paging/full export or stale-as-current fallback exists. `status` counts local rows, not live freshness.

This connector is isolated from CFPB, UCI and merchant decisions. It cannot prove payer identity, original payment settlement, remaining refundable balance or applicable merchant policy. No customer UUID linkage, policy application, refund eligibility or automation coverage is inferred. Unit tests cover invalid inputs and redirect blocking without invented payments; live five-row fetch and idempotent repeat are separately verified.
