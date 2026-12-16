# Implementation milestones and demonstration

## Current inventory

Implemented: project documentation plus bounded CFPB metadata client, normalization, SQLite upserts/snapshot fallback, CLI and mocked connector tests. See [ingestion](ingestion.md). Planned: refund runtime, operational sources, tool servers, UI, refund dataset/evaluator, containers, CI and deployment. VM is deferred. No refund executions or product performance benchmarks are claimed.

## Milestones

Prioritize the milestones in order below, starting with one connector per source (SQL Server, payment API, VM logs and policy PDFs/runbooks) and one company's policy. Add connectors or optional pgvector only against demonstrated retrieval needs; the plan evolves with reviewed requirements. No full application is implemented in this documentation turn.

1. **Contracts and fixtures:** approve payment semantics, evidence envelope, policy decisions and threat model; produce reviewed synthetic dataset with frozen split. Acceptance: every required scenario family has labels and evidence, no private data.
   Define policy applicability/effective dates, exclusions, approval roles and exception authority; dual-review executable rules. Preserve PDF hash/version/page references and OCR provenance.
2. **Deterministic backbone:** build API, authorized parallel readers, normalization, policy engine and durable state using mocks. Acceptance: exact arithmetic, isolation, missing-source and restart tests pass without a model.
3. **Bounded reasoning:** classification routing, minimized context, single investigation agent and grounded response validation. Acceptance: trajectory caps enforced and routed model compared with stronger-model baseline.
4. **Action gateway:** exact approval, stable intents, concurrency controls, provider simulation and reconciliation. Acceptance: success-then-timeout, duplicate worker and stale approval tests produce at most the intended effect in the simulator.
   Implement explicit pending/uncertain lifecycle, provider second approval only where verified available, signed durable webhook inbox, polling/backfill and DLQ ownership. Verify API-version/key-expiry behavior and revocable execution identities.
5. **Evaluation and operations:** CI gates, reproducible containers, replay, telemetry, deletion jobs and rollback drill. Acceptance: versioned report includes counts, uncertainty, costs and failure slices.
   Deliver writes-disabled policy simulator with changed eligibility/escalation, expected exposure/workload, dual-review publication and rollback. Validate proposed latency/model-budget targets separately from bank settlement and infrastructure cost.
6. **Staged pilot:** shadow, copilot and narrowly scoped autonomy only after reviewed promotion gates. Acceptance: named operational owners and explicit authorization for live integration.

## Planned demo script

1. Submit a synthetic complaint: charged twice, account says failed. Authenticate the operator and bind tenant/customer UUID.
2. Retrieve all four sources in parallel. Provider shows two settled charges for one order; SQL exposes a stale failed projection; logs show a webhook processing failure; reviewed policy permits refund of the duplicate settlement. Show timestamps and source IDs.
3. Explain the grounded diagnosis and show unresolved questions if any. Policy code calculates a USD 25 duplicate refund from settled/refunded balances.
   Before invoking the agent, show trusted structured evidence resolving the stale account projection and the deterministic USD 50 gate passing the USD 25 candidate with clear ownership and no risk flags. If trusted payment status remains conflicting, route directly to humans with zero agent calls instead. Show the distinct customer/case/payment/refund-intent IDs without raw PII.
4. Display the exact charge, amount, currency, policy version and evidence digest; obtain human approval.
5. Submit to the simulated provider, which applies the refund and then times out. Display outcome_unknown, not failure or automatic success.
6. Resume after a worker restart, reconcile by the original idempotency key, discover success, and finalize the ledger. A concurrent second case sees the existing refund and cannot issue another.
   Display canonical amount/currency, retained reservation, action-state/outbox transaction and linked audit attempts. Explain the proposed external/WORM anchor and why a hash chain alone is not immutable.
7. Replay the evidence with writes disabled. Repeat with stale provider evidence, equal legitimate purchases and an injected support note to demonstrate escalation and tool restrictions.

Acceptance is an auditable trace and simulator ledger showing one intended refund, valid approval, cited evidence and no PII exposure. This script is a specification until implemented.

## Architecture interview practice

Explain the customer problem and autonomy boundary first; draw the DAG; show the typed evidence envelope; walk the timeout-after-success failure; finish with evaluation and rollout evidence. Practice changing one constraint at a time: payment API outage, increased traffic, conflicting ledger, identity mismatch, policy change after approval or strict retention. State which control changes, the tradeoff and how it will be tested. Avoid claiming confidence from a diagram alone.
