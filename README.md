# Customer Service Copilot

An evidence-first design for resolving payment complaints across disconnected operational systems.

**Status: documentation and architecture plan. No application, integrations, evaluation results, or production deployment are implemented.** All numerical gates below are proposed targets, not measured achievements.

## The case

A customer says, “I was charged twice,” while the account screen says payment failed. Neither statement alone proves a duplicate settlement. The copilot gathers payment-provider facts, SQL transactions and aggregates, VM service/event logs, and local refund policies, runbooks, and unstructured support notes. It distinguishes authorization holds, successful settlements, retries, already-refunded charges, and genuinely separate purchases before proposing a response.

The intended result is a cited diagnosis and, when appropriate, an exact refund proposal for a human to approve. Deterministic services own arithmetic, eligibility, permissions, and execution. The model never becomes the payment authority.

## Architecture

```mermaid
flowchart TD
    A[Complaint and authenticated operator] --> B[Validate input / tenant and role authorization]
    B --> C[Durable workflow: mandatory DAG]
    C --> P[Payment API reader]
    C --> S[SQL reader and aggregates]
    C --> L[VM event and service log reader]
    C --> D[Policy / runbook / notes reader]
    P --> N[Normalize / deduplicate / provenance / freshness]
    S --> N
    L --> N
    D --> N
    N --> R[PII minimization and bounded evidence context]
    R --> F{Deterministic pre-agent gate}
    F -->|Above USD 50 / unknown / ownership or risk flags| J[Human queue: no agent invocation]
    F -->|USD 50 or less and eligible| I[One bounded investigation agent]
    I -->|New threshold or risk flag| J
    I --> V[Evidence validation and deterministic policy engine]
    V --> E[Escalate or grounded diagnosis]
    V --> H[Exact-action human approval]
    H --> G[Revalidate and action gateway]
    G --> X[Payment API / simulated initially]
    X --> Q[Reconcile ambiguous outcome]
    Q --> T[Durable result and transactional audit outbox]
    T --> U[Append-only tamper-evident audit / proposed WORM anchor]
```

Readers run independently in parallel after access control. A fixed DAG guarantees required retrieval, validation, and approval steps. One investigation agent can choose an additional allowlisted read when evidence determines the next question. Unrestricted ReAct makes mandatory controls harder to guarantee; multiple agents add coordination, context duplication, latency, and cost without independent roles that justify them here.

Before invoking the investigation agent, trusted structured payment, amount and ownership records feed a deterministic gate. The proposed company-configurable threshold is USD 50 (5,000 minor units): above it, unknown amounts, disputed/unclear ownership, suspected fraud or conflicting payment status go directly to a human queue without agent invocation. Non-USD/FX ambiguity also escalates until explicit policy exists. The gate checks trusted requested/candidate refund amounts and cumulative exposure to prevent splitting. Later risk or threshold changes stop the agent and escalate. **Every MVP refund still requires exact-action human approval.** This gate is planned, not implemented or validated.

Customer UUID, case UUID, original payment ID, durable refund-intent UUID and attempt/trace IDs serve different purposes. A stable provider idempotency key follows the persisted refund intent across retries; it is never keyed solely on customer UUID plus amount. Canonical amount/currency arguments, atomic reservations and cumulative balance limits protect execution. See the [refund and audit protocol](docs/safety.md) for reconciliation and append-only audit guarantees and limitations.

## Read the design

| Document | Purpose |
|---|---|
| [Architecture and contracts](docs/architecture.md) | Boundaries, evidence schema, state, routing and decisions |
| [Safety and reliability](docs/safety.md) | Refund protocol, failure matrix, privacy and threats |
| [Evaluation and operations](docs/evaluation-operations.md) | Dataset, metrics, deployment, rollout and monitoring |
| [Roadmap and demo](docs/roadmap-demo.md) | Implementation milestones and reviewable acceptance criteria |

## Scope and assumptions

Start with one tenant, one currency per action, one payment provider, and synthetic cases. Multi-tenant isolation remains mandatory in the design and test plan. Initial mode is read-only shadow, then human-approved copilot. Selective autonomy requires separately reviewed scope and evidence. Chargebacks, fraud adjudication, currency conversion and ambiguous customer identity escalate. Provider semantics, legal retention duties, traffic and business refund limits require stakeholder confirmation before implementation.

## Design provenance

Original synthesis informed by a privately supplied decomposition guide: foundational workflow design, support/incident patterns, and production/evaluation checklists. The source PDF, personal interview details and chat transcript are deliberately excluded. This repository documents engineering choices; it does not reproduce the guide or claim empirical results.
