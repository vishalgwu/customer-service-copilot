# Customer Service Copilot: master plan

**Current status: local CFPB metadata ingestion implemented.** See [runnable ingestion slice](ingestion.md). Refund agents, operational connectors, policy simulator and deployment remain planned; VM is deferred. Synthetic mocked connector tests are implemented, not the refund golden dataset. Numerical product thresholds/budgets/gates remain proposed and unmeasured.

## Goal and scope

Resolve the duplicate-charge complaint through authorized evidence and a grounded diagnosis, with every MVP refund approved by a human. Pilot one company's policy and one connector per source. Preserve stable unique customer identity while keeping case, payment, refund-intent and attempt identities distinct. Extend the reviewed design as requirements emerge.

## Whole workflow

1. Authenticate the operator, validate input and enforce tenant/role access before retrieval.
2. Independently retrieve trusted payment API records, SQL Server aggregates, bounded VM logs and versioned policy PDFs/runbooks/notes. Normalize, minimize PII, retain provenance and identify stale/conflicting records.
3. Apply the deterministic proposed USD 50 pre-agent gate. Above threshold, unknown amount, unclear ownership, fraud, conflicting trusted status or unsupported currency/FX goes directly to humans without investigation-agent invocation. Check cumulative exposure to prevent splitting.
4. For eligible cases, run one bounded read-only investigation agent. Stop/escalate on new risk, missing evidence or budget expiry. Validate cited evidence and use company-approved executable policy rules for eligibility and arithmetic.
5. Present a diagnosis and exact action. Bind human approval to canonical arguments, evidence and applicable policy version. Revalidate before dispatch; require provider-side approval additionally where verified supported.
6. Persist payment-bound refund intent/reservation and transactional audit/outbox state. Submit with a stable provider key. Follow explicit submitted/pending/succeeded/failed/uncertain states; acknowledgment is not bank credit.
7. Reconcile through signed durable webhook inbox, authoritative status reads and polling/backfill. Retain the application ledger beyond provider key expiry; never blindly create a replacement refund.
8. Record restricted tamper-evident audit history, monitor safety/cost/latency and process reviewed feedback into versioned evaluations. Replay and policy simulation always disable writes.

## Documentation map

| Document | Decisions and review audience |
|---|---|
| [Architecture and data sources](architecture.md) | Engineers: diagrams, SQL Server/PDF/API/log flow, optional pgvector, typed evidence, state and routing |
| [Safety and reliability](safety.md) | Security/payments: identity, intent deduplication, cumulative limits, audit/outbox, privacy and failure matrix |
| [Policy and provider lifecycle](policy-provider.md) | Policy owner/payments: eligibility governance, simulator, approval, execution states, reconciliation, credentials and sourced provider constraints |
| [Evaluation and operations](evaluation-operations.md) | Quality/operations: synthetic scenarios, metrics, proposed targets, CI, deployment, retention, rollback and monitoring |
| [Implementation roadmap and demo](roadmap-demo.md) | Delivery team: ordered milestones, acceptance criteria, synthetic demonstration and interview practice |

The policy/provider document is canonical for execution-state terminology; the evaluation document owns proposed measurement gates. The USD 50 gate governs investigation routing, not refund eligibility or approval. Optional pgvector is an interpretation of ambiguous “PJ vectors,” not a fixed commitment, and never determines money or policy applicability.

## Priorities and completion evidence

First approve contracts, company policy and fixtures; then build the deterministic read-only backbone; add bounded reasoning; implement the simulated gateway/reconciliation; establish evaluation, policy simulation and operations; finally run a reviewed staged pilot. Each milestone must supply the acceptance evidence in the roadmap before promotion. Production provider availability, account permissions, business limits, legal retention and actual performance remain to be validated. No unrelated project or global account/MCP configuration is part of this scope.
