# Use-Case Sequence Diagrams — G3

- **Baseline:** 2026-11-27
- **Use-case source:** [USE_CASE_CATALOG.md](USE_CASE_CATALOG.md)
- **Requirements traceability:** [REQUIREMENT_USECASE_TRACEABILITY.md](../traceability/REQUIREMENT_USECASE_TRACEABILITY.md)
- **Portfolio authority:** [ADR-0051](decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md)
- **Status:** Logical sequence baseline; exact API operation names, message schemas and state diagrams must be reconciled with owning implementations before contract acceptance

These diagrams describe responsibility and trust boundaries, not an assertion that every arrow is currently implemented or enabled. A dashed arrow is an optional/conditional interaction. The owning product remains responsible for implementation and tests.

## UC-01 — Goal to Work Order preview

```mermaid
sequenceDiagram
    actor Owner
    participant EL as EL_AI
    participant HUB as HUB API
    participant WO as WorkOrder Service
    participant Policy as HUB Policy
    participant Model as Selected Model Provider

    Owner->>EL: State goal and constraints
    EL->>EL: Resolve intent and Telegram actor context
    EL->>HUB: POST /integrations/telegram/agent/plan-preview + request/correlation IDs
    HUB->>Policy: Enforce tasks:create scope and deterministic risk policy
    Policy-->>HUB: Permit / deny
    alt Permitted
        HUB->>Model: Generate WorkOrder and bounded execution-plan proposal
        Model-->>HUB: WorkOrder + plan output
        HUB->>HUB: Validate criteria, dependencies and TelegramAgentPlanContract
        HUB-->>EL: planning_only contract; execution_started=false; tasks_created=0
        EL-->>Owner: Preview + assumptions + risks; request review
        Owner->>EL: Accept, edit or reject preview
    else Denied, unavailable or invalid
        HUB-->>EL: Safe denial / provider-unavailable / validation error
        EL-->>Owner: Explain safely; no task or tool execution
    end
```

**Safety invariant:** Planning a Work Order does not execute its steps. A consequential operation needs its own current authorization and approval.

## UC-02 — Durable workflow execution and evidence

```mermaid
sequenceDiagram
    actor Owner
    participant HUB as HUB Orchestrator
    participant Policy as Policy / Grants
    participant Queue as Durable Queue
    participant Worker
    participant Adapter as Capability Adapter
    participant Verify as Evidence Evaluator

    Owner->>HUB: Approve a specific WorkOrder revision
    HUB->>Policy: Revalidate actor, scope, grant and approval
    Policy-->>HUB: Allow or deny
    alt Authorized
        HUB->>Queue: Persist bounded job and idempotency key
        Queue-->>Worker: Lease eligible step
        Worker->>Policy: Recheck current grant and budget
        Policy-->>Worker: Permit / deny
        Worker->>Adapter: Execute typed bounded operation
        Adapter-->>Worker: Result or explicit unknown outcome
        Worker->>Queue: Persist attempt, checkpoint and result
        Queue-->>Verify: Trusted evidence reference
        Verify->>Verify: Check verifier trust, freshness and WorkOrder digest
        Verify-->>HUB: Accept / reject / review required
        HUB-->>Owner: Outcome with evidence and residual risks
    else Denied
        HUB-->>Owner: Denial; no job dispatch
    end
```

**Safety invariant:** Model output and worker self-report are not sufficient proof of completion. Revoked authority blocks subsequent steps.

## UC-03 — Owner Telegram conversation

```mermaid
sequenceDiagram
    actor Owner
    participant TG as Telegram
    participant Adapter as EL_AI Telegram Adapter
    participant Identity as EL_AI Actor Resolver
    participant Router as EL_AI Context Router
    participant HUB as Scoped HUB API

    Owner->>TG: Send message
    TG->>Adapter: Update
    Adapter->>Adapter: Validate envelope and deduplicate update
    Adapter->>Identity: Resolve bound Telegram identity
    Identity-->>Adapter: Owner / public / unknown
    Adapter->>Router: Pass bounded message and actor context
    alt Paired owner + private capability
        Router->>HUB: Scoped request with current credentials
        HUB-->>Router: Authorized bounded result
    else Public or unpaired actor
        Router->>Router: Use public-only route; never attach private HUB context
    end
    Router-->>Adapter: Bounded response
    Adapter->>TG: Send response
    alt Confirmed
        TG-->>Adapter: Acknowledgement
        Adapter->>Adapter: Record sent state
    else Ambiguous timeout
        Adapter->>Adapter: Record unknown state; do not claim delivered
    end
```

**Safety invariant:** Telegram username/text is not proof of owner identity. Public actors never receive owner-private context.

## UC-04 — Ambiguous Telegram delivery recovery

```mermaid
sequenceDiagram
    participant EL as EL_AI Delivery State
    participant TG as Telegram API
    participant Evidence as Supported Reconciliation Evidence
    participant Owner

    EL->>TG: Send with bounded request
    TG--xEL: Timeout / acknowledgement unavailable
    EL->>EL: Persist attempt as UNKNOWN
    EL->>Evidence: Query only supported message/update evidence
    alt Trusted evidence confirms delivery
        Evidence-->>EL: Confirmed
        EL->>EL: Mark SENT with evidence
    else Contract proves retry is safe
        Evidence-->>EL: Not delivered + safe idempotent retry allowed
        EL->>TG: Bounded retry
    else Outcome remains ambiguous
        Evidence-->>EL: Unresolved
        EL-->>Owner: Surface UNKNOWN; no blind replay
    end
```

**Safety invariant:** A transport timeout is not proof of non-delivery. Do not blindly replay an ambiguous non-idempotent send.

## UC-05 — Approved local device action

```mermaid
sequenceDiagram
    actor Owner
    participant Planner as EL_AGENT Planner
    participant Validator as Typed Schema Validator
    participant Policy as Local Policy
    participant Confirm as Owner Confirmation
    participant Adapter as Allowlisted Device Adapter
    participant State as Local State / Audit

    Owner->>Planner: Request bounded local task
    Planner-->>Validator: Typed proposal (untrusted)
    Validator->>Policy: Validated action + resource bounds
    Policy->>Policy: Check allowlist, grant, target and timeout
    alt Sensitive action requires confirmation
        Policy->>Confirm: Request explicit confirmation
        Confirm-->>Policy: Confirm / reject / expired
    end
    alt Permitted and confirmed
        Policy-->>Adapter: Scoped one-action grant
        Adapter-->>State: Observed result or unknown outcome
        State-->>Owner: Record actual result
    else Invalid, denied or unconfirmed
        Policy-->>Owner: Reject; no adapter invocation
    end
```

**Safety invariant:** Planner/model output cannot widen local permissions or bypass deterministic policy.

## UC-07 — Optional HUB / EL_AGENT pairing and revocation

```mermaid
sequenceDiagram
    actor Owner
    participant HUB
    participant Pair as Pairing / Grant Service
    participant Agent as EL_AGENT
    participant Device as Local Device Policy

    Owner->>HUB: Initiate device pairing
    HUB->>Pair: Validate owner and requested narrow scopes
    Pair-->>HUB: Short-lived pairing grant
    HUB-->>Agent: Pairing challenge / scoped credential
    Agent->>Device: Store credential through protected local storage
    Agent-->>HUB: Paired identity + bounded heartbeat metadata
    Owner->>HUB: Submit approved device task
    HUB->>Pair: Validate grant, expiry and task scope
    Pair-->>HUB: Allow / deny
    HUB-->>Agent: Typed task with expiry and idempotency reference
    Agent->>Device: Recheck local policy and required confirmation
    Device-->>Agent: Permit / deny / expired
    Agent-->>HUB: Structured result or explicit failure
    Owner->>HUB: Revoke device grant
    HUB->>Pair: Revoke credential and scopes
    Pair-->>Agent: Revocation state / next-call denial
```

**Safety invariant:** HUB authorization cannot override stricter local device policy; EL_AGENT remains independently usable when HUB is unavailable.

## UC-08 — Public Website assistant

```mermaid
sequenceDiagram
    actor Visitor
    participant Web as MR_SIAVASH_AI Browser
    participant Gateway as Public Gateway
    participant Source as Approved Public Sources

    Visitor->>Web: Submit question
    Web->>Web: Show disclosure and obtain required consent
    alt Consent granted
        Web->>Gateway: Current question + permitted public context only
        Gateway->>Gateway: Validate method, headers, size and rate limit
        Gateway->>Source: Retrieve approved public information
        Source-->>Gateway: Public evidence
        Gateway-->>Web: Bounded answer and validated references
        Web-->>Visitor: Render answer
    else Consent absent or private context requested
        Web->>Web: Use local/public-only fallback
        Web-->>Visitor: Explain limitation; do not forward private data
    end
```

**Safety invariant:** Browser code never receives HUB credentials or private owner memory. Public Gateway is not a proxy into private HUB routes.

## UC-10 — Content, support and admin operation

```mermaid
sequenceDiagram
    actor Operator
    participant UI as Authorized Product UI
    participant Auth as Identity / Policy
    participant Store as Content / Support Store
    participant SideEffect as Publish / External Adapter
    participant Audit as Audit Record

    Operator->>UI: Prepare content or support action
    UI->>Auth: Validate identity, role, consent and scope
    Auth-->>UI: Permit / deny / approval required
    UI-->>Operator: Show preview and impact
    Operator->>UI: Confirm specific operation
    UI->>Auth: Revalidate current approval and policy
    alt Authorized
        UI->>Store: Persist bounded change
        Store-->>UI: Draft / saved state
        UI->>SideEffect: Publish only if separately enabled and approved
        SideEffect-->>UI: Confirmed / failed / unknown
        UI->>Audit: Record actor, action and evidence reference
        UI-->>Operator: Report true resulting state
    else Denied or no approval
        UI-->>Operator: No external side effect
    end
```

**Safety invariant:** Drafting content is not publishing it; spend, publication, data disclosure and production mutations keep independent owner-approval gates.

## UC-06 — Standalone/offline EL_AGENT

Precondition: HUB, internet and remote providers may be unavailable or explicitly disabled.

\`\`\`mermaid
sequenceDiagram
    actor Owner
    participant UI as Windows / Android Local UI
    participant Planner as Local Intent / Planner
    participant Policy as Device-local Policy
    participant Provider as Local / Offline Provider
    participant Store as Device-local Store

    Owner->>UI: Request a local task
    UI->>Planner: Pass bounded request
    Planner->>Policy: Submit typed proposal
    Policy->>Policy: Validate schema, grant, capability and bounds
    alt Local action allowed
        Policy->>Provider: Use configured local provider only
        Provider-->>Planner: Bounded proposal/result
        Planner->>Policy: Validate any proposed action again
        opt Sensitive or external-visible action
            Policy-->>Owner: Request explicit confirmation
            Owner->>Policy: Confirm or reject
        end
        Policy->>Store: Persist task state and audit reference
        Store-->>UI: Local outcome
        UI-->>Owner: Show actual resulting state
    else Local action denied or provider unavailable
        Policy-->>UI: Denial / unavailable; no cloud fallback
        UI-->>Owner: Explain limitation
    end
\`\`\`

**Safety invariant:** In explicit `LOCAL` mode, core local tasks do not depend on HUB or network availability and the Windows provider router never calls the online provider. Explicit `ONLINE`/`HYBRID` modes are separate choices, not silent fallback. Android has a native Llama runtime and owner-imported offline model store, but direct inference and physical-device offline acceptance remain unverified.

## UC-09 — Learning and browser-local workspace

\`\`\`mermaid
sequenceDiagram
    actor Learner
    participant Browser as MR_SIAVASH_AI Browser App
    participant Shell as Static App / Service Worker
    participant Workspace as Browser-local Workspace
    participant Export as Validated Backup Import / Export

    Learner->>Browser: Open a course or local tool
    Browser->>Shell: Load same-origin app shell and module metadata
    Shell-->>Browser: Render local learning/workspace UI
    Learner->>Browser: Complete lesson or update local task
    Browser->>Workspace: Validate and persist browser-local progress
    Workspace-->>Browser: Saved / recovery-required / unavailable
    alt Valid local snapshot
        Browser-->>Learner: Show current progress
        opt Learner requests export
            Learner->>Export: Export supported local data
            Export-->>Learner: Validated backup file
        end
    else Corrupt, repaired or locked snapshot
        Browser->>Workspace: Enter non-destructive recovery state
        Workspace-->>Browser: Require explicit validated backup import
        Browser-->>Learner: Explain recovery; do not silently overwrite
    end
\`\`\`

**Safety invariant:** Course progress and workspace data remain browser-local unless a separately approved feature explicitly changes that boundary. Invalid imports or repaired snapshots must not silently overwrite recoverable data.

**Scope note:** This sequence covers the A4 Learning/Knowledge Center and browser-local Personal Workspace. The evidence file `A5_LEARNING_INTERACTIVE_LABS_AUDIT_2026-11-29.md` is named with an A5 prefix, but the canonical technical-phase inventory defines A5 as public assistant UX and A4 as learning/knowledge center. The separate `A6_AI_WORKSPACE_AUDIT_2026-11-29.md` describes an unimplemented private AI Workspace, but canonical A6 is Secure Public Gateway; treat that workspace as an unnumbered future capability until an owner-approved mapping/ADR exists. See the [expanded-audit to canonical-phase crosswalk](../roadmap/WEBSITE_EXPANDED_AUDIT_TO_TECHNICAL_PHASE_CROSSWALK_2026-11-29.md). This sequence does not claim cross-device conversation history, arbitrary learner-code execution, or remote lab runtime.

## UC-11 — Capability registration and controlled tool invocation

\`\`\`mermaid
sequenceDiagram
    actor Maintainer
    actor Owner
    participant API as HUB Capability / Tool API
    participant Registry as Capability Registry
    participant Policy as HUB Policy / Permission Service
    participant Approval as Tool Approval Store
    participant Tool as Allowlisted Tool Adapter
    participant Audit as Audit Logger

    Maintainer->>API: Submit capability candidate
    API->>Registry: Validate source, schema, license metadata and candidate fields
    Registry-->>API: Candidate ID and review state
    API-->>Maintainer: Candidate is discoverable, not executable
    Owner->>API: Review candidate and transition state
    API->>Registry: Persist owner-authorized review transition
    Owner->>API: Grant or revoke a narrow tool permission
    API->>Policy: Persist scoped permission with expiry
    Owner->>API: Request tool approval for a specific payload
    API->>Approval: Bind approval to tool definition and canonical payload
    Approval-->>Owner: Pending approval identity
    Owner->>API: Approve or reject that exact invocation
    API->>Policy: Revalidate owner, scope, expiry and current tool definition
    alt Approved and authorized
        Policy->>Tool: Invoke typed bounded payload
        Tool-->>Policy: Result / explicit unknown outcome
        Policy->>Audit: Record attempt, actor and evidence reference
        API-->>Owner: Return validated outcome
    else Denied, expired or stale
        API->>Audit: Record denial
        API-->>Owner: No tool side effect
    end
\`\`\`

**Safety invariant:** Capability discovery or registration does not grant execution authority. An approval is bound to the exact tool definition and payload; tool output cannot grant itself additional permissions.

## UC-12 — Portfolio and evidence review

\`\`\`mermaid
sequenceDiagram
    actor Owner
    participant Control as HUB Evidence / Portfolio Control
    participant Source as Product Repositories
    participant CI as GitHub Actions Evidence
    participant Runtime as Optional Live / Device Evidence
    participant Evaluator as Evidence Freshness and Acceptance Evaluator

    Owner->>Control: Select product, phase or Work Order
    Control->>Source: Read exact repository and commit identities
    Source-->>Control: Source SHA and changed-path references
    Control->>CI: Read check-run identities for those SHAs
    CI-->>Control: Success / failure / pending / skipped
    opt Live, Telegram, cloud or physical-device evidence is applicable
        Control->>Runtime: Read only authorized environment evidence
        Runtime-->>Control: Environment, version, time and observed result
    end
    Control->>Evaluator: Compare evidence class, SHA, freshness and acceptance criteria
    Evaluator-->>Control: Accepted / blocked / stale / unknown with reasons
    Control-->>Owner: Present evidence, risks and unresolved owner gates
    Owner->>Control: Record accept, defer or reject decision
\`\`\`

**Safety invariant:** Source, CI, live runtime, physical-device, legal and production evidence are different classes. Missing or stale evidence is never interpreted as success. This logical target does not claim that every live-environment collector or portfolio UI is already deployed.

## 3. Implementation and test-path reconciliation — verified 2026-11-29

The following operation names and paths were read from the current product source. These are concrete implementation anchors for the logical sequences, not a claim that each environment is deployed or each operation has passed end-to-end acceptance.

| Use case | Verified operation / adapter | Owning product |
|---|---|---|
| UC-01 goal analysis and planning | EL_AI `HubClient.preview_agent_plan()` calls POST `/integrations/telegram/agent/plan-preview` with a bounded goal/provider mode and propagated correlation header (HUB `preview_telegram_agent_plan`, requires `tasks:create`, returns a non-persisted `telegram_agent_plan.v1` planning-only contract); direct HUB WorkOrder API: POST `/agent/work-orders/analyze`, POST `/agent/work-orders/plan`, POST `/agent/work-orders/plans`, GET `/agent/work-orders/plans/{plan_id}`; `tests/test_telegram_pairing.py` cover paired-owner scope and non-execution; `backend/tests/test_gpi_awi_api.py` cover prohibited-goal precheck, remote-provider quota, invalid generated plans and response schema | EL_AI + HUB |
| UC-02 durable workflow | HUB `agent.py`: POST `/agent/workflows` durably enqueues; GET `/agent/workflows/{workflow_id}` reads owner-scoped state; POST `/agent/workflows/{workflow_id}/cancel` requests cancellation; POST `/agent/workflows/{workflow_id}/reconciliation` records externally verified outcome only (`execution_started=false`); POST `/agent/workflows/{workflow_id}/resume-check` evaluates resumability without replay; POST `/agent/workflows/{workflow_id}/resume` re-plans and queues a validated resume. Tests: `tests/test_workflow_worker_integration.py` (14), `tests/test_agent_workflow_recovery_regressions.py` (6), `tests/test_workflow_runner_lease.py` (4), `tests/test_worker_retry_policy.py` (9) | HUB |
| UC-03 Telegram pairing and owner-scoped requests | EL_AI `src/el_ai/integrations/hub.py`, `src/el_ai/telegram/access.py`, `src/el_ai/telegram/api.py`; HUB `backend/mrhub/api/routes/telegram_integration.py`: POST `/integrations/telegram/exchange`, POST `/integrations/telegram/refresh`, GET `/integrations/telegram/status`; tests `tests/test_hub_client.py`, EL_AI `tests/test_telegram_api.py`, HUB `tests/test_telegram_pairing.py` cover pairing, owner/scope boundaries, token refresh, safe errors and bounded Telegram requests | EL_AI + HUB |
| UC-04 delivery recovery | EL_AI `src/el_ai/telegram/delivery.py`, `cursor.py`, `bridge_worker.py`; tests `tests/test_telegram_delivery.py` and `tests/test_telegram_bridge_worker.py` cover UNKNOWN/no-replay, partial-delivery quarantine, safe resume only for known-unsent chunks, lease/ack behavior and bounded retry/backoff | EL_AI |
| UC-05/UC-07 device pairing and task relay | HUB `backend/mrhub/api/routes/devices.py`, `backend/mrhub/devices/pairing.py`, `backend/mrhub/devices/tasks.py`; tests `tests/test_device_pairing.py`, `tests/test_device_tasks.py`, `tests/test_device_contracts.py` cover owner pairing, hashed single-use credentials, scope/action allowlists, task lease fencing, UNKNOWN/no-replay, explicit screen-capture confirmation and revocation. EL_AGENT Android consumer merged via PR #25; Windows consumer remains Draft PR #37 pending sync, Staging and device acceptance | HUB + EL_AGENT |
| UC-06 standalone/offline EL_AGENT | Windows `ProviderRouter.chat(..., mode=LOCAL)` uses loopback-only `OllamaChatProvider`; `tests/test_providers.py` proves LOCAL mode never calls the online provider. Android source includes `NativeLlamaRuntime`, `OfflineModelStore` and `OfflineModelCatalog`; `OfflineModelCatalogTest` validates catalog bounds, but no direct native inference test or physical-device offline acceptance is evidenced. The Android `FreeProviderRouter` is a separate online-provider path, not offline inference | EL_AGENT |
| UC-08 public Website assistant | Website Worker `cloudflare/gateway/src/index.js` and `assistant-provider.js`: GET `/v1/health/live`, GET `/v1/health/ready`, GET `/v1/modules`, POST `/v1/assistant/chat`, POST `/v1/assistant/chat/stream`, GET `/v1/content`; tests `tests/assistant-api-contract.test.mjs`, `tests/assistant-provider-stream.test.mjs`, `tests/hub-gateway-contract.test.mjs` cover bounded public contracts, streaming and the public/private Hub boundary | MR_SIAVASH_AI |
| UC-09 Learning Academy and browser-local workspace | `academy.html`, `academy.js`, `academy-progress.mjs`, `academy-assessments.mjs`, `academy-practice.mjs`, `academy-backup.mjs`; Personal Workspace uses browser-local storage in `app.js`. Tests: `tests/academy.test.mjs`, `academy-progress.test.mjs`, `academy-assessments.test.mjs`, `academy-practice.test.mjs`, `academy-backup.test.mjs`, `app-storage.test.mjs`, `service-worker.test.mjs`. the learning audit file `A5_LEARNING_INTERACTIVE_LABS_AUDIT_2026-11-29.md` confirms six courses/30 chapters and browser-local progress, but its A5 prefix conflicts with canonical A4 learning; `A6_AI_WORKSPACE_AUDIT_2026-11-29.md` describes an unimplemented private workspace but canonical A6 is Secure Public Gateway | MR_SIAVASH_AI |
| UC-10 public support/content/admin | Website `support-tickets.mjs`, `support.js`, `admin-support.html` and Worker `/v1/support/*`, `/v1/admin/*`; tests `tests/support-ticket-history.test.mjs`, `tests/assistant-api-contract.test.mjs`, `scripts/gateway-admin-smoke.test.mjs` cover consent/retention UI, bounded status history, Access-protected admin contract and smoke checks. A12 audit still requires authenticated Preview browser acceptance | MR_SIAVASH_AI |
| UC-11 capability review and tool control | HUB `backend/mrhub/api/routes/capabilities.py`, `tools.py`, `approvals.py`, `backend/mrhub/security/tool_approvals.py`; tests `tests/test_capability_api.py`, `tests/test_tool_approval_api.py`, `tests/test_tools_api.py`, `tests/test_tool_permissions.py` cover authenticated candidate review, owner grants, exact single-use approvals, revocation and audit behavior | HUB |
| UC-12 workflow/evidence inspection | HUB `backend/mrhub/api/routes/agent.py`, `backend/mrhub/agents/workflow_evidence.py`, `work_order_evidence.py`, `backend/mrhub/integrations/github_status.py`; tests `tests/test_agent_workflow_evidence_verifier_api.py`, `backend/tests/test_work_order_workflow_evidence_api.py`, `tests/test_workflow_runtime_smoke.py`, `tests/test_workflow_worker_integration.py` cover owner/plan/step binding, unknown semantic outcomes, non-executable evidence evaluation and workflow inspection | HUB |

EL_AGENT's current Hub pairing client calls POST /devices/pair, /devices/refresh and /devices/heartbeat. Hub-side owner creation of the pairing challenge is a distinct step. Do not collapse local unpairing with Hub-side revocation.

## 3. Implementation reconciliation checklist

For each diagram, the owning product must record:

- Actual API/adapter names, schema/version and source paths.
- Current actor and scope validation points.
- State transitions and idempotency/unknown-outcome behavior.
- Negative tests for denial, expiry, revocation, malformed data and timeout.
- Exact implementation SHA and test-run URL.
- Any deviation from the logical sequence, with an ADR or explicit rationale.

Do not use this logical diagram as proof that an integration, Telegram bot, cloud service or device path is live.
