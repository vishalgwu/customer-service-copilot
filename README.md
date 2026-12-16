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
    R --> I[One bounded investigation agent]
    I --> V[Evidence validation and deterministic policy engine]
    V --> E[Escalate or grounded diagnosis]
    V --> H[Exact-action human approval]
    H --> G[Revalidate and action gateway]
    G --> X[Payment API / simulated initially]
    X --> Q[Reconcile ambiguous outcome]
    Q --> T[Durable result and audit trail]
```

Readers run independently in parallel after access control. A fixed DAG guarantees required retrieval, validation, and approval steps. One investigation agent can choose an additional allowlisted read when evidence determines the next question. Unrestricted ReAct makes mandatory controls harder to guarantee; multiple agents add coordination, context duplication, latency, and cost without independent roles that justify them here.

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
