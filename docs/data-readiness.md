# Run routing and understand the evidence gap

From PowerShell at the repository root:

```powershell
python -m pip install --target work/source-tools openpyxl==3.1.5
$env:PYTHONPATH = 'work/source-tools'
python -m copilot.sources import --limit 5
python -m copilot.sources queue --limit 5
python -m copilot.sources queue --source-row sheet1-row2 --limit 1
python -m copilot.sources check
python -m copilot.sources audit
```

If raw sources are absent, first run `python -m copilot.sources download --source retail`. `queue` is read-only and evaluates imported source rows without creating intents. `check` persists/replays the first row's local decision intent; `audit` verifies its local hash chain. There is no executable merchant policy check here: downloaded policies remain unreviewed references. A missing reviewed policy is itself a blocker.

Verified sample: five genuine invoice rows, five human routes, zero investigation-eligible rows. Each of these seven blockers occurs five times: unknown/invalid amounts, unsupported/unknown currency (GBP), unresolved ownership, not verified settled, uncertain prior refunds, unknown/flagged risk and missing applicable reviewed policy. Counts overlap; 35 blocker occurrences are not 35 cases. This historical convenience sample cannot estimate production automation coverage. `sheet1-row2` through `sheet1-row6` are copyable local row identifiers, not customers or provider payments.

## Minimum genuine evidence for safe coverage

| Evidence | Trusted owner and fields needed |
|---|---|
| Ownership | Authenticated tenant/customer UUID mapped by company order/account records to original provider payment; authorization before reads. A provider customer ID alone does not authenticate the caller. Missing customers stay unresolved, never merged. |
| Payment | Merchant's authorized provider API: account/payment ID, currency, integer amount captured, normalized status, capture/settlement evidence and observed timestamp. Define settlement semantics explicitly; charge success is not proof of customer bank posting. |
| Prior effects | Complete successful/pending refunds, disputes, uncertain outcomes and app reservations; reconcile provider and app ledgers, including related cases. Missing pages or stale reads remain unknown. |
| Requested amount | Exact validated requested/candidate minor-unit amount tied to the original payment, within remaining balance. Invoice line price is insufficient. |
| Exposure | Cumulative related refunds/reservations plus candidate, scoped to the approved business relationship/window, to prevent request splitting across cases/payments. |
| Policy | Company's reviewed applicable version/effective-date rule, product/plan, purchase/receipt dates, exclusions, return evidence and exception authority. Apple's/IKEA's policy cannot authorize UCI refunds. |
| Risk and freshness | Authoritative dispute/fraud signals plus company risk rules, consistent source status, completeness/freshness markers and least-privilege access. Empty fraud metadata is not clearance. |

For a possible Stripe connector, the [Charge object](https://docs.stripe.com/api/charges/object) exposes IDs, currency, amount captured/refunded and payment-related fields; the [Refund object](https://docs.stripe.com/api/refunds/object) exposes amounts, charge links and statuses. Those fields must be interpreted with full pagination, current state and merchant ownership mapping, not copied into a generic settled flag. [API keys](https://docs.stripe.com/keys) support limited permissions and distinct sandbox/live environments. Checked December 16, 2026. Start only with the user's authorized merchant account and scoped read permissions; sandbox examples must remain labeled simulated. No account/key setup or provider access occurred in this step.

## Reduce avoidable escalation safely

Next increment: one read-only merchant payment/refund connector plus an authenticated order-to-payment mapping contract. First measure completeness, with no execution. Deterministic enrichment can resolve a missing payment link, refresh stale status, retrieve all refunds and load a reviewed policy before routing. Bound retries/time and preserve unresolved reasons. Public CFPB complaints and anonymous historical invoices cannot provide these private facts or be linked by inference.

Track eligible fraction, reason-level missingness, enrichment recovery rate, conflicting evidence, age and unauthorized-access failures on representative authorized cases. Review labels and report overlap/uncertainty. The aspirational ~10% pre-agent escalation rate is a goal to test against evidence coverage, not a promised result or permission to raise the USD 50 gate. Pre-agent routing to investigation and final refund execution are separate: **every MVP refund still requires human approval**, even if most cases eventually pass investigation routing.
