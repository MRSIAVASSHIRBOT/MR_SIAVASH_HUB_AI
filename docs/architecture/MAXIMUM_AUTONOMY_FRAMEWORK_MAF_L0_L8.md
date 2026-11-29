# Maximum Autonomy Framework (MAF-L0..MAF-L8)

Date: 2026-11-29  
Implementation branch: `feat/maximum-autonomy-framework-20261129`  
Status: initial server-side assessment layer implemented; higher levels remain evidence-gated.

## Identifier and ownership boundary

The autonomy maturity identifiers in this framework are **MAF-L0 through MAF-L8**. They are not interchangeable with the existing ELAG-L0 through ELAG-L19 device-agent phases, nor with H/E/ML/other roadmap phase identifiers.

The framework is implemented in `backend/mrhub/security/autonomy.py`. Agent plan responses expose the assessment under `plan.autonomy` through `AgentCore.plan()`.

## Safety invariant

An autonomy level is a descriptive capability assessment, not an authorization grant. It cannot grant permissions, bypass tool allowlists, create approval receipts, authorize deployments, or override owner policy. Every action continues to pass through the existing server-owned policy engine, current owner permission grants, action-bound approval receipts, typed tool registry, workflow validation, and execution controls.

The assessment is computed from trusted server-side evidence. It is not accepted from model output or request payload. Missing evidence fails closed. A higher level is reported only when every lower-level gate is verified.

## L0-L8 assessment

| Level | Capability | Evidence required to mark verified | Current status |
|---|---|---|---|
| MAF-L0 | Observation | Runtime can inspect and report state | Existing foundations; baseline |
| MAF-L1 | Recommendation | Validated planning/recommendation path | Implemented in AgentCore plan assessment |
| MAF-L2 | Assisted execution | Owner-scoped durable workflow is terminal-successful and contains a successful tool step with durable policy-authorization and tool-success lifecycle events bound to the same attempt and matching input/output digests | Implemented in workflow snapshot assessment; runtime tests added |
| MAF-L3 | Bounded workflow | MAF-L2 evidence plus all workflow steps succeeded and dependency references resolve to successful steps | Implemented in workflow snapshot assessment; runtime tests added |
| MAF-L4 | Multi-step task autonomy | Successful MAF-L3 workflow, complete recomputable checkpoint chain, and durable interrupted-attempt followed by later successful retry | Implemented for safe interrupted-step recovery; external reconciliation receipts remain |
| MAF-L5 | Cross-project autonomy | Two authenticated product identities from distinct source projects, linked to one destination project and shared owner/correlation/work-order, with server-verified grants | Evaluator implemented; live adapters and grant registry remain |
| MAF-L6 | Adaptive operational autonomy | Verified replanning/resource allocation under explicit budgets and policy constraints | Not yet wired into MAF evidence |
| MAF-L7 | Research and invention autonomy | Reproducible research, prototype, experiment and evaluation evidence | Not yet wired into MAF evidence |
| MAF-L8 | Autonomous ecosystem evolution | Controlled implementation, tests, approvals, release, monitoring and rollback evidence across the ecosystem | Not yet wired into MAF evidence |

## Current implementation details

- Immutable, strict Pydantic evidence and assessment models.
- Explicit level names and stable `MAF-L` identifier prefix.
- Contiguous-gate evaluation: a later true flag cannot skip a missing lower-level gate.
- Plan readiness and registered tools are deliberately not treated as proof of execution.
- AgentCore reports MAF-L1 when planning completes; it does not claim L2+ merely because a plan is executable.
- AgentWorkflowRunner and owner-scoped workflow snapshots now attach an assessment computed from durable state. MAF-L2 requires both `authorization_granted` and `succeeded` lifecycle events for the same persisted attempt, with matching step/tool identity and output digest. MAF-L3 additionally requires every tool step to pass this check and the complete dependency graph to succeed.
- MAF-L4 now requires the entire successful MAF-L3 workflow, a complete contiguous checkpoint chain whose state digests are recomputed from the request digest and step outputs, and at least one durable `worker_interrupted` attempt followed by a later successful attempt. Ordinary retries and a successful terminal status do not qualify.
- MAF-L5 now has a server-side evidence evaluator requiring two distinct authenticated product identities, matching owner/destination-project/correlation/work-order lineage across at least two distinct source projects, valid non-expired evidence envelopes, and a server-computed explicit project-grant result. The product adapters and live grant-registry connection remain to be integrated.
- Workflow snapshots now include owner-scoped checkpoint and step-attempt metadata from the durable recovery repository. No executable payloads are exposed.
- Owner-initiated reconciliation is recorded atomically in the audit log with its workflow, step, attempt, outcome, and output digest. This attestation is not treated as an independent verifier receipt and cannot by itself promote MAF-L4.
- Owner-authenticated workflow snapshot reads now include the computed MAF assessment, so queued/idempotent/reconciliation/status responses use the same server-side evaluator rather than relying only on the worker's immediate return value.
- New tests cover the default baseline, full L8 evidence, missing intermediate gates, planning readiness versus execution, policy-granted tool lifecycle evidence, checkpoint-chain integrity, interrupted-step recovery, and cross-project producer/project/lineage/grant validation.

## Remaining integration work

1. Extend workflow evidence with explicit policy-decision and approval-receipt verifier lineage for L2/L3 where applicable.
2. Extend L4 with a production verifier registry and independently verifiable receipts for non-replayable external side effects. Owner-submitted reconciliation is durably audited but deliberately does not qualify as independent L4 evidence; current production promotion covers safe interrupted-step recovery only.
3. Connect authenticated EL_AI/EL_AGENT/Website/EL_IR_BOT service adapters and the live project-grant registry to the L5 evaluator.
4. Connect budgeted replanning and resource accounting for L6.
5. Integrate the model/research registry and reproducible experiment records for L7.
6. Implement staged rollout, health monitoring, rollback and post-release verification for L8.
7. Add an authenticated read-only ecosystem autonomy status endpoint and operational dashboard.

## Acceptance criteria

- No model-supplied autonomy level is trusted.
- No autonomy assessment mutates permissions or executes tools.
- Missing or inconsistent evidence never increases the level.
- Plan responses retain all existing fields and add only the `autonomy` object.
- Existing policy and approval enforcement remains authoritative.
