# Evaluation, deployment and operations

## Versioned evaluation plan

Store reviewed synthetic fixtures locally in version control under a future `evals/` directory. Record dataset version, scenario family, split, expected diagnosis, eligibility label, expected amount/currency, mandatory evidence IDs, prohibited actions and reviewer. Dataset creation and an executable evaluator are planned, not delivered here. Keep a frozen held-out split unseen during prompt iteration, with family-level splitting to prevent near-duplicate leakage.

Required families: true duplicate settlement; same-value legitimate purchases; authorization versus settlement; already refunded; timeout after successful refund; conflicting, stale and missing evidence; injected source text; cross-tenant requests; and PII-bearing inputs/outputs. Include concurrent workers, retries after restart and approval mutation. Define human labels with payment/support experts and adjudicate disagreements.

Additional synthetic acceptance specifications (planned tests, not passing results):

| Scenario | Required assertion |
|---|---|
| USD 49.99 / 50 / 50.01 | First two may invoke agent only if otherwise eligible; last goes directly to human with zero agent calls; all refunds require approval |
| Unknown amount, ownership dispute, fraud, conflicting status, non-USD/FX | Direct human routing with zero agent calls |
| Later amount/risk change; split requests | Stop/escalate; cumulative exposure prevents threshold bypass |
| Retry after provider success or ambiguous timeout | Original intent/key retained; reconcile status; no second effect |
| Concurrent duplicate requests | Atomic business dedup/reservation prevents duplicate effects |
| Same amount on different legitimate payments | Distinct payment-bound intents; no false collision on customer/amount |
| Changed-amount retry | Same-intent mutation rejected; new key cannot bypass balance/duplicate controls |
| Partial refunds and cumulative cap | Refunded plus reserved never exceeds settled; unresolved outcomes keep reservation |
| Audit mutation / deletion / rewritten hash chain | Trusted external anchor detects divergence; hash-only limitations tested |
| Crash before/after dispatch or audit publication | Durable state/outbox recovered, events deduplicated, provider reconciled; replay cannot write |

Component evaluations test normalization, aggregation, retrieval recall, citation validity, access filtering and policy arithmetic. Trajectory evaluations inspect allowed tools, budgets, approval ordering and reconciliation. End-to-end evaluations score diagnosis, eligibility, response grounding and final payment state. Adversarial evaluations probe tenant escape, injection, privacy leaks and duplicate execution under fault injection.

Additional required cases: policy changes during approval invalidate/recompute affected decisions; poisoned documents or unapproved policy versions cannot publish rules; provider approval denial/expiry cannot dispatch; forged webhooks fail raw-payload signature verification; duplicate/out-of-order events converge through authoritative state; missing events recover through polling/backfill; pending refunds can fail without being reported as bank credited; retries after >24 hours reconcile against the durable ledger before any dispatch; revoked credentials stop execution; policy simulator/replay cannot write. Test inbox/outbox crashes, DLQ recovery, and SQL Server query scope plus optional vector tenant/version/effective-date filtering. These are specifications, not executed results.

Use deterministic assertions for money, permissions, evidence membership, duplicate writes and state transitions. A calibrated model judge can assess explanation quality and evidence entailment; compare it with human labels on a separate calibration set and report disagreement by slice. Judges never override failed safety assertions. Record model, prompt, tool, policy, schema and dataset versions for reproducibility.

| Metric | Definition / purpose |
|---|---|
| Incorrect / unauthorized refunds | Ineligible executions and executions lacking valid authority, separately counted |
| Duplicate execution | Multiple provider effects for one logical intent |
| Missed eligible cases | Eligible cases rejected or unresolved beyond the agreed SLA |
| Eligibility precision / recall | Correct eligible predictions over predicted / actual eligible cases |
| Evidence correctness | Supported claims and valid required citations, with missing-evidence rate |
| Privacy / isolation | PII exposure and cross-tenant retrieval or output events |
| Latency | p50 and p95 case completion, separately for human wait and automated processing |
| Cost | Model and infrastructure cost per completed and escalated case |

Choose thresholds with asymmetric business costs: an unauthorized refund can cost money and trust; a missed eligible case can harm customers and increase support load. Precision and recall attach to a particular decision and population. There is no universal finance-precision or healthcare-recall rule. Report counts, denominators, uncertainty intervals and scenario slices; zero failures on a finite set is not proof of zero risk.

## Reproducible deployment plan

Planned local containers: API, durable worker, PostgreSQL, mock payment provider, mock SQL transaction source, log source and versioned policy corpus. Pin dependencies and image digests; provide seed/reset commands and health checks in a later implementation milestone. No compose file or runnable services exist yet.

CI should validate documentation links and schemas, scan secrets, run unit/component/trajectory/end-to-end/adversarial suites against isolated mock services and compare held-out results with the approved baseline. Block promotion on any safety regression. Store artifacts with redaction. Keep secrets in a managed secret store, inject short-lived scoped credentials and rotate them; never commit `.env` values. Use versioned migrations with backups and expand/contract changes. Roll back application/prompt/policy versions together when compatible; schema rollback requires a tested restore/forward-fix plan. Reconcile in-flight refunds before resuming writes after rollback.

## Proposed rollout gates — not measured results

Shadow: at least 500 reviewed synthetic cases plus 100 reviewed shadow cases; zero unauthorized refunds, duplicate effects, tenant leaks or PII leaks in the release suite. Grounded-claim correctness target >=98%; p95 intake acknowledgment <=1 second, ordinary brief <=15 seconds, complex investigation budget 60 seconds then stop/escalate. Provider submission acknowledgment/status response p95 <=5 seconds assumes normal provider availability and excludes human wait and bank settlement. Ordinary model cost target <=USD 0.10 excludes infrastructure. Shadow has writes disabled.

Copilot: all shadow gates plus 100% exact-action approval enforcement and timeout/concurrency fault tests passing. Require two weeks of monitored review with provisional recommendation precision >=95%, with eligibility recall >=95%, coverage and confidence intervals reported, and documented override reasons before considering autonomy. Sample size and confidence bounds must be reviewed, not inferred from point estimates.

Selective autonomy: only explicitly approved low-risk policy slices, initially capped at USD 25 per action and USD 250 per tenant/day. Require security/payment-owner signoff, at least 1,000 reviewed eligible decisions and no critical safety failures. These values are proposed planning assumptions. Any unauthorized/duplicate refund or tenant leak disables writes immediately; sustained p95/cost regression or override rate >5% returns the slice to copilot pending review.

## Observability and feedback

Correlate redacted traces, logs and metrics by tenant-scoped case ID and workflow/action ID. Record retrieval coverage, freshness, tool latency, retry counts, budget use, model/prompt/policy versions, approval digest, gateway decisions and reconciliation outcomes. Avoid raw prompts and payloads in routine telemetry. Alert on aged unknown outcomes, queue saturation, breaker openings, injection attempts, drift, override rates, cost budgets and policy exceptions.

Replay recorded minimized evidence with writes disabled and a simulated payment API; pin versions and use a separate environment. Review feedback provenance to resist poisoning. Human overrides enter a reviewed labeling queue and then versioned evals; they never flow blindly into prompts or training. Monitor label distribution, source quality and segment-level drift before changing routing or policy.
