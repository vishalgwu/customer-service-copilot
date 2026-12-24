# Iowa consumer-fraud fund source: live access blocked

Status: research verified; **zero real rows downloaded, schema unverified, no connector implemented**. Existing sources and routing are unchanged. No fabricated fallback sample was created.

The [official catalog](https://catalog-old.data.gov/dataset/state-of-iowa-consumer-fraud-refund-transactions) identifies State of Iowa Consumer Fraud Refund Transactions, publisher data.iowa.gov, dataset ID `b37c-2vmj`. It describes central-accounting payments for the Consumer Fraud Refunds fund and links [CC0](https://creativecommons.org/publicdomain/zero/1.0/legalcode). Catalog metadata updated March 28, 2026; reported data modification March 16, 2026. Those dates are not proof of current feed freshness.

## Actual checks

Public GET requests with 10–15 second timeouts were attempted outside sandbox network restrictions:

| Official endpoint | Observed result |
|---|---|
| `https://data.iowa.gov/api/views/b37c-2vmj.json` | HTTP 403; metadata not obtained |
| `https://data.iowa.gov/resource/b37c-2vmj.json?%24limit=5` | HTTP 403; no rows obtained |

The browsing service also could not open the [publisher landing page](https://data.iowa.gov/d/b37c-2vmj) or catalog-linked JSON download. No maintained replacement was established in this investigation. HTTP 403 does not prove retirement or reveal whether the origin, an intermediary or its access policy caused rejection. There was no observed redirect to a replacement, no authentication bypass and no retry of forbidden responses. A source schema, primary key, monetary fields, fiscal dates and row classifications therefore cannot be honestly specified yet.

## Next acceptance condition

Obtain a legitimate working publisher endpoint or a permitted publisher export with its metadata. Validate actual column types, stable identity, decimal money and classification before implementing namespace-isolated storage and bounded GET ingestion. Do not assume fund accounting entries are individual consumer refunds: reversals and other spending require classification. Neither this fund nor a future imported row establishes merchant payer ownership, card settlement or refund eligibility; never link it to CFPB/UCI identities or apply unrelated Apple/IKEA policy.

There is intentionally no Iowa fetch/import CLI command yet. Existing runnable sources remain documented in [public sources](public-sources.md); [queue preview](data-readiness.md) continues to evaluate only the existing UCI sample. No Iowa raw file, sensitive record or new dependency was committed.
