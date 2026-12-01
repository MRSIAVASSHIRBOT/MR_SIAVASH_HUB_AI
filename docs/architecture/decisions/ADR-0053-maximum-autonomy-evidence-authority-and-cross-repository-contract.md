# ADR-0053 — Maximum Autonomy evidence authority and cross-repository contract

- Status: Proposed
- Date: 2026-11-29
- Scope: MAF-L0..MAF-L8, Hub, EL_AI, EL_AGENT, public Website, EL_IR_BOT

## Context

MAF levels describe verified operating capability. They must not become an alternate authorization system. The ecosystem has distinct product and trust boundaries: Hub owns private workflow state, policy, permissions, approvals, tools and audit; EL_AI owns conversation and Telegram-facing task orchestration; EL_IR_BOT owns Telegram transport and signed delivery bridge; the public Website owns public presentation and its gateway; EL_AGENT owns local Windows/Android runtime and device policy.

Existing architecture explicitly rejects ambient trust, shared master credentials, implicit permission inheritance and cross-project database access (ADR-0046). Therefore no product may self-assert an ecosystem autonomy level.

## Decision

1. **Single authority:** Hub computes and publishes the canonical MAF assessment. No downstream product computes or upgrades a global level.
2. **Evidence, not claims:** Products may submit typed evidence references and outcome metadata. Hub verifies evidence against owner-scoped durable records and registered verifiers. Model-generated prose, client booleans and self-reported levels are never evidence.
3. **Capability is not permission:** MAF levels are descriptive maturity. They do not grant tool scopes, device scopes, approvals, secrets, deployments, network access, budget or data access.
4. **Trust boundaries:** Every cross-product call uses a distinct service identity, authenticated versioned contract, correlation ID, bounded payload, replay protection where relevant, and explicit owner/project binding. No shared database or master credential.
5. **Fail closed:** Unknown, stale, unverifiable, mismatched, expired or ownerless evidence cannot increase a level. A higher level requires all lower gates to pass.
6. **L2/L3:** Hub may mark single-step or bounded-workflow execution verified only from durable, owner-bound workflow records with terminal success and verified policy/approval path.
7. **L4:** Multi-step recovery requires durable checkpoint lineage, bounded retry semantics, lease fencing, idempotency/replay classification and successful reconciliation. A simple succeeded status is insufficient.
8. **L5:** Cross-project coordination requires evidence from at least two distinct authorized product identities from at least two distinct source project scopes, linked to one destination project and one correlation/work-order lineage, with owner/project grants verified at each boundary.
9. **L6:** Adaptive operations require persisted replanning decisions, resource/budget reservations and proof that each revised plan stayed within the same policy envelope.
10. **L7:** Research requires versioned source references, reproducible experiment configuration, artifact digests, evaluation criteria/results and human-review gates for consequential claims.
11. **L8:** Ecosystem evolution requires a linked chain from detected issue through work order, isolated implementation, tests, security review, authorized release, post-release health evidence, and rollback evidence or a verified healthy observation window.
12. **No self-modification of controls:** Agents may propose changes to policy or safety controls, but cannot approve, deploy or weaken the controls governing themselves.

## Versioned evidence envelope

The future inter-service evidence envelope must include:
- `contract_version` and `evidence_type`
- `producer_product` and authenticated service identity
- `owner_scope`, source `project_scope`, and destination `related_project_scope`
- `correlation_id`, `work_order_id`, and optional `workflow_id`
- `occurred_at` and `expires_at` where applicable
- immutable source reference and SHA-256 digest
- verifier identifier and verifier result
- no raw prompts, secrets, credentials, private payloads or unbounded tool output

The Hub resolves producer identity from authentication, not from a caller-controlled field.

## Implementation status

- MAF level model and fail-closed contiguous gate evaluator: implemented on the feature branch.
- Plan response exposes MAF assessment based on server-side planning completion: implemented on the feature branch.
- Owner-scoped durable workflow snapshot assessment for L2/L3: implemented on the feature branch, including policy-granted and successful tool lifecycle events bound to durable attempts.
- L4 checkpoint-chain and safe interrupted-step recovery verifier: implemented on the feature branch; non-replayable external reconciliation receipts remain a follow-up.
- Versioned cross-product evidence envelope and L5 evaluator: implemented on the feature branch, requiring two authenticated products from distinct source projects, one destination project, shared owner/correlation/work-order lineage, valid evidence windows, and a server-computed grant check. Authenticated service adapters and live grant-registry integration are not yet connected.
- Budget/replanning evidence for L6: foundations exist; MAF verifier integration remains.
- Reproducible research evidence for L7: model/research registry foundations exist; MAF verifier integration remains.
- Full release/monitor/rollback evidence chain for L8: not yet integrated.
- Downstream products must not report global MAF levels.

## Acceptance criteria

- No downstream client can set the canonical level.
- Hub verifies all evidence against owner-scoped records and authenticated producer identity.
- Evidence replay, expiry, cross-owner substitution, stale lineage and digest mismatch are rejected.
- MAF never changes the authorization result for any operation.
- Integration tests cover each product boundary and failure mode.
