# Requirements and Use-Case Traceability — G2/G3

- **Baseline:** 2026-11-27
- **Portfolio authority:** [ADR-0051](../architecture/decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md)
- **Requirements source:** [ECOSYSTEM_REQUIREMENTS.md](../requirements/ECOSYSTEM_REQUIREMENTS.md)
- **Use-case source:** [USE_CASE_CATALOG.md](../architecture/USE_CASE_CATALOG.md)
- **Technical phase source:** [FOUR_PRODUCT_TECHNICAL_PHASES.md](../roadmap/FOUR_PRODUCT_TECHNICAL_PHASES.md)
- **Ownership source:** [OWNERSHIP_RACI.md](../governance/OWNERSHIP_RACI.md)
- **Status:** Initial traceability map; implementation/test-path confirmation and product-owner approval remain in progress

## 1. Purpose and semantics

This matrix connects each cross-product requirement to the owning technical phase(s), representative use cases and the verification method already specified by the requirement catalogue. It is a traceability index, not proof that a requirement is implemented or accepted.

- **Mapped:** requirement has an owning product, phase and use-case association.
- **Verification pending:** the requirement's named verification method still needs an exact test path, current source SHA and observed result.
- **Owner gate:** acceptance depends on an account, live environment, legal decision or physical device.
- **Done:** allowed only after the exact implementation and acceptance evidence is linked; no row is marked Done by this initial mapping.

## 2. Functional requirement traceability

| Requirement | Owner | Technical phase(s) | Use case(s) | Required verification (from G2 catalogue) | Evidence state |
|---|---|---|---|---|---|
| FR-HUB-01 | HUB | H2, H3 | UC-01 | Work Order schema/API tests; malformed and ambiguous input cases | Mapped / verification pending |
| FR-HUB-02 | HUB | H1, H7, H8, H16 | UC-02 | Worker integration, restart/recovery and cancellation tests | Mapped / verification pending |
| FR-HUB-03 | HUB | H11, X2 | UC-01, UC-02, UC-07, UC-10 | Negative authorization matrix; expiry/revocation and replay tests | Mapped / verification pending |
| FR-HUB-04 | HUB | H9, H11, H16 | UC-02, UC-11 | Owner isolation, provenance, export/deletion and authorization tests | Mapped / verification pending |
| FR-HUB-05 | HUB | H14, X6 | UC-02, UC-11 | Adapter contract tests; prove no hidden local-to-cloud fallback | Mapped / verification pending |
| FR-HUB-06 | HUB | H10, H7, H8, H12 | UC-02, UC-12 | Merged evaluator contract tests: `tests/test_work_order_evidence_contract.py` (PR #640); merged owner-scoped API and tests: `backend/mrhub/api/routes/agent.py`, `tests/test_agent_work_order_evidence_api.py` (PR #641; merge `4f684b8a`) | Partial implementation evidence / verification pending; production verifiers and E8 consumer contract remain open |
| FR-HUB-07 | HUB | H15, H17, H18 | UC-12 | Schema/log redaction and operator authorization tests | Mapped / verification pending |
| FR-ELAI-01 | EL_AI | E2, E13, X8 | UC-03, UC-08 | Runtime routing tests proving private context never enters public requests/replies | Mapped / verification pending |
| FR-ELAI-02 | EL_AI | E10, E14 | UC-03 | Outbound invalid-Unicode regression tests in `tests/test_telegram_api.py` (PR #148 merged); full Telegram adapter integration and test-bot acceptance remain separate gates | Partial implementation evidence / owner gate |
| FR-ELAI-03 | EL_AI + HUB | E1, E5, E13, H11, X2 | UC-03, UC-07 | Pairing, expiry, scope, revocation, replay and client-isolation tests | Mapped / verification pending |
| FR-ELAI-04 | EL_AI | E10, H8, X9 | UC-04 | State-machine and failure-injection tests; unknown delivery distinct from confirmed delivery | Mapped / verification pending |
| FR-ELAI-05 | EL_AI | E10, E13 | UC-03 | Outbound text/caption Unicode validation in `tests/test_telegram_api.py` (PR #148 merged); input-envelope size/fuzz and media-bound tests remain open | Partial implementation evidence / verification pending |
| FR-ELAI-06 | EL_AI | E8, E12, H10 | UC-01, UC-03 | Command authorization and lifecycle integration tests | Mapped / verification pending |
| FR-ELAI-07 | EL_AI | E1, E2, E13 | UC-03 | Cross-actor negative tests; Business routes remain disabled until acceptance | Mapped / owner gate |
| FR-AGENT-01 | EL_AGENT | D0, D5, D7, D8 | UC-06 | Offline acceptance with adapters disabled and no network access | Mapped / device gate |
| FR-AGENT-02 | EL_AGENT | D3, D4 | UC-05 | Deny-by-default policy tests, invalid-action and timeout tests | Mapped / verification pending |
| FR-AGENT-03 | EL_AGENT | D3, D6 | UC-05 | Prompt-injection/action-boundary tests and forged proposal tests | Mapped / verification pending |
| FR-AGENT-04 | EL_AGENT | D4 | UC-05, UC-06 | Restart, duplicate-submission, lease/fencing and unknown-outcome tests | Mapped / verification pending |
| FR-AGENT-05 | EL_AGENT | D5, D9 | UC-06 | Provider contract tests; offline and consented remote tests | Mapped / verification pending |
| FR-AGENT-06 | EL_AGENT + HUB | D11, H11, X2, X9 | UC-07 | Pair/revoke/expiry/contract tests plus standalone-with-HUB-disabled test | Mapped / verification pending |
| FR-AGENT-07 | EL_AGENT | D3, D12 | UC-05 | Confirmation bypass and stale approval tests | Mapped / verification pending |
| FR-WEB-01 | MR_SIAVASH_AI | A0, A1, A2 | UC-09 | Browser journeys, viewport matrix, accessibility checks | Mapped / verification pending |
| FR-WEB-02 | MR_SIAVASH_AI | A3, A6, A13 | UC-08, UC-12 | Snapshot schema and UI contract tests; no private service inference | Mapped / verification pending |
| FR-WEB-03 | MR_SIAVASH_AI | A6, A7, X2, X8 | UC-08 | Data minimization, prompt-boundary and public/private isolation tests | Mapped / verification pending |
| FR-WEB-04 | MR_SIAVASH_AI | A4, A12 | UC-09 | Storage migration, corruption and recovery tests | Mapped / verification pending |
| FR-WEB-05 | MR_SIAVASH_AI | A8, A9, A12, H11 | UC-10 | Auth, consent, retention, audit and deletion tests | Mapped / verification pending |
| FR-WEB-06 | MR_SIAVASH_AI | A3, A10, A13 | UC-08, UC-09, UC-10 | Content/registry validation and UX acceptance | Mapped / verification pending |
| FR-X-01 | Shared / HUB | X1, X2, H11, H12 | UC-01, UC-03, UC-07, UC-08 | Producer/consumer contract CI, unsupported-version tests | Mapped / verification pending |
| FR-X-02 | All products | X1, X2, X8 | UC-02, UC-07, UC-08 | Architecture fitness tests and repository dependency scan | Mapped / verification pending |
| FR-X-03 | All products | X7, X9, H15 | UC-02, UC-03, UC-04, UC-07 | Contract tests and trace propagation tests | Mapped / verification pending |
| FR-X-04 | All products | X2, X8, X9 | UC-04, UC-06, UC-07 | Revocation, timeout and offline-mode tests | Mapped / verification pending |

## 3. Non-functional requirement traceability

| Requirement | Owning assurance area | Technical phase(s) | Verification / acceptance evidence | State |
|---|---|---|---|---|
| NFR-SEC-01 | All product owners + Security Assurance | H11, E13, D3, A6/A8, X2/X8 | Negative authorization suites across actor, scope and resource ownership | Mapped / verification pending |
| NFR-SEC-02 | All maintainers | H15, E13, D2/D13, A6/A8, X8 | EL_AGENT local token-file format/size/regular-file/symlink tests in `tests/test_security.py` (PR #33 merged); cross-product secret scan, redacted log fixtures and browser/static artifact scan remain | Partial implementation evidence / verification pending |
| NFR-SEC-03 | HUB + EL_AI + EL_AGENT | H11, H14, E3/E13, D3/D6, X8 | Prompt-injection and tool-boundary tests; deterministic authorization | Mapped / verification pending |
| NFR-PRIV-01 | Product data owners | H9/H11, E2/E13, D10, A5/A6, X3/X8 | Data-flow review, cross-actor negative tests and retention evidence | Mapped / verification pending |
| NFR-REL-01 | Runtime owners | H1/H7/H8, E10, D4, X9 | Fault injection, bounded retries, idempotency, restart and unknown-outcome tests | Mapped / verification pending |
| NFR-OBS-01 | Product operations owners | H15, E13, D13, A8, X7 | Correlation/health checks and redaction tests | Mapped / verification pending |
| NFR-COST-01 | Product owners + ecosystem owner | H14, E9, D5, A6, X6 | Opt-in configuration, quota/cost evidence and no silent paid fallback | Mapped / owner review |
| NFR-PORT-01 | Architecture owners | H6/H14, E9, D5, A6, X1/X6 | Adapter substitution and contract compatibility tests | Mapped / verification pending |
| NFR-PERF-01 | Runtime owners | H7/H18, E10, D4/D9, A6/A13 | Payload/concurrency/timeout/resource bounds and representative measurements | Mapped / verification pending |
| NFR-ACC-01 | Website owner | A1/A2/A13 | Keyboard, semantic, contrast and responsive manual/automated audit | Mapped / verification pending |
| NFR-I18N-01 | EL_AI + Website owners | E2/E3, A1/A2/A4 | Persian/RTL and mixed-script behavior tests | Mapped / verification pending |
| NFR-MAINT-01 | Maintainers across four products | H19, E14, D13/D14, A14, X10 | Reproducible dependency/build checks, ADR traceability and contribution/release audit | Mapped / verification pending |
| NFR-REC-01 | Operations owners | H8/H16/H19, E14, D4/D13/D14, A14, X10 | Isolated restore, rollback and recovery rehearsal evidence | Mapped / owner gate |

## 4. Use-case to phase and requirement coverage

| Use case | Primary technical phase(s) | Key requirement(s) | Main exception/negative gate |
|---|---|---|---|
| UC-01 Goal to Work Order | H2/H3, E3/E4, X1 | FR-HUB-01, FR-HUB-03, FR-ELAI-06, FR-X-01 | Ambiguous input, unsupported intent, no execution before approval |
| UC-02 Durable workflow execution | H1/H7/H8/H10/H11/H16 | FR-HUB-02/03/04/06, NFR-REL-01 | Restart, cancellation, revoked grant, stale/conflicting evidence |
| UC-03 Owner Telegram conversation | E1/E2/E3/E5/E10/E13, H11/H12 | FR-ELAI-01/02/03/05/07, FR-X-01 | Unknown Telegram identity, public/private leakage, rate limit, unknown send |
| UC-04 Ambiguous Telegram delivery | E10, H8, X9 | FR-ELAI-04, FR-X-03/04 | No blind replay; unknown stays unknown without trusted reconciliation |
| UC-05 Approved local device action | D3/D4/D6/D7/D8/D12 | FR-AGENT-02/03/04/07 | Invalid action, missing confirmation, timeout, untrusted proposal |
| UC-06 Standalone/offline EL_AGENT | D0/D5/D7/D8/D9 | FR-AGENT-01/04/05 | HUB/network/cloud disabled; no hidden fallback or data upload |
| UC-07 Optional HUB/EL_AGENT pairing | H11/H12, D11, X1/X2/X9 | FR-AGENT-06, FR-ELAI-03, FR-X-01/04 | Pairing expiry/revoke, device offline, local policy denial |
| UC-08 Public Website assistant | A5/A6/A7, X2/X8 | FR-WEB-02/03, FR-ELAI-01, NFR-PRIV-01 | Consent absent, private owner context requested, malformed source |
| UC-09 Learning/local workspace | A1/A2/A4/A12 | FR-WEB-01/04, NFR-ACC-01/NFR-I18N-01 | Corrupt local storage, invalid import, quota exhaustion |
| UC-10 Content/support/admin | A8/A9/A12, H11 | FR-WEB-05/06 | Missing consent, revoked role, duplicate publish, rollback failure |
| UC-11 Capability registration/invocation | H6/H11/H12/H14 | FR-HUB-04/05, NFR-SEC-01/03 | Unknown version, permission escalation, malformed output |
| UC-12 Portfolio/evidence review | H10/H15/H17/H19, X7/X10 | FR-HUB-06/07, FR-WEB-02 | Stale evidence, mismatched source SHA, CI/live/device/legal conflation |

## 5. Traceability gaps and required follow-up

1. **Test-path linkage:** the G2 catalogue currently names verification methods but does not consistently link each row to exact test file(s), test identifiers and exact-main result. Add those links only after source-level verification.
2. **Sequence diagrams:** G3 has primary and exception flows for 12 use cases, but detailed sequence diagrams and per-product state transitions remain implementation follow-ups.
3. **Owner confirmation:** actor/audience expansion, named requirement owners and numeric SLO targets require owner review; no values are invented here.
4. **Cross-repository coverage:** producer and consumer tests must both be linked for shared contracts X1–X10; provider-side tests alone do not complete consumer acceptance.
5. **Evidence freshness:** every verification link must state the commit SHA and run URL; older CI or runtime evidence is historical, not current acceptance.

## 5.1 Merged implementation evidence — 2026-11-27

| Requirement / slice | Owning product | Source commit / test path | Evidence boundary |
|---|---|---|---|
| D2 local API token file safety (subset of NFR-SEC-02) | EL_AGENT | PR #33 merge `de8007bd3a32e636a589d8afb7806725ac55d414`; `src/el_agent/security.py`, `tests/test_security.py` | Linux/Windows Python 3.11/3.12 exact-head tests passed; no Android Keystore or physical-device acceptance claimed |
| E10 outbound Unicode input validation (subset of FR-ELAI-02/05) | EL_AI | PR #148 merge `bb7239c46556f6fa68841e48740507f31ba58e6c`; `src/el_ai/telegram/api.py`, `tests/test_telegram_api.py` | Python 3.11/3.12 and post-merge security/supply-chain checks passed; no live Telegram E2E claimed |
| H10 deterministic evaluator contract (FR-HUB-06) | HUB | PR #640 merge `47a8e4fee206ef72e928fa3ce381a52ee4324921`; `tests/test_work_order_evidence_contract.py` | Exact PR-head checks passed; post-merge main validation was separately tracked |
| H10 owner-scoped API (FR-HUB-06) | HUB | PR #641 merged as `4f684b8a8494ffe263db6769b312f884cd6df311`; `backend/mrhub/api/routes/agent.py`, `tests/test_agent_work_order_evidence_api.py` | Exact PR-head checks passed; production registry intentionally has no verifier adapters yet, so untrusted evidence remains review_required |

These slices update evidence state only. They do not mark the parent requirement or phase Done.

## 6. G2/G3 exit rule

G2/G3 can advance only when each mandatory requirement/use case has:

- an accountable product/role and stable identifier;
- one or more owning technical phases and linked Work Orders;
- observable acceptance criteria and negative/failure cases;
- exact test file/test IDs or a documented manual acceptance protocol;
- exact commit SHA and verification run/result;
- explicit owner/environment gate where applicable.

This map completes an initial traceability layer; G2 and G3 remain IN_PROGRESS until the implementation and acceptance links are audited.

## 7. Implementation-path reconciliation — 2026-11-29

This section adds concrete source and test paths to the G2/G3 traceability baseline. It is a path-level source audit, not a claim that every listed test was executed successfully in this audit. A test file's presence is not test execution, and green repository CI is not live, device, legal, or production acceptance.

### 7.1 Exact source identities used

| Product | Audited main SHA | Source boundary inspected |
|---|---|---|
| HUB | 479d5e26f4287638ddee349e2fff95c4bf0ad033 | backend/mrhub/agents, backend/mrhub/security, backend/mrhub/api, backend/mrhub/memory, backend/mrhub/devices, backend/mrhub/jobs |
| EL_AI | be5eb388cfca7da5ef0ada0b3177cd51e7fac406 | src/el_ai/telegram, src/el_ai/integrations, src/el_ai/observability.py |
| EL_AGENT | 2a7d0fc80748e6bbb4d957aa8a1b787bc0d6fa86 | src/el_agent, android/src/main/java/ir/mrsiavash/elagent, app/src/main/java/com/mrsiavash/elagent |
| MR_SIAVASH_AI | 1b91c6737565d9b83f1905e0fbfb0bbebc0631db | app.js, cloudflare/gateway/src, schemas, modules.json |

Post-merge refresh completed on 2026-11-29: all four recursive Git trees returned truncated=false. Every source/test file token in the functional and non-functional implementation rows was resolved to exactly one existing repository path after product ownership context was applied; basename-only references were expanded to root-relative paths. These are the exact main SHAs used for the path audit.

### 7.2 Functional requirements — source and executable test paths

| Requirement | Implementation paths identified | Test paths identified | Separate acceptance still required |
|---|---|---|---|
| FR-HUB-01 | backend/mrhub/agents/work_order.py; backend/mrhub/api/routes/agent.py: /work-orders/analyze, /work-orders/plan, /work-orders/plans | tests/test_agent_work_order_planning_contract.py; backend/tests/test_work_order.py; backend/tests/test_work_order_assessment.py | Ambiguous/underspecified owner goals and accepted owner-facing workflow |
| FR-HUB-02 | backend/mrhub/agents/workflow_runner.py; backend/mrhub/agents/workflow_repository.py; backend/mrhub/jobs/workflow_dispatch.py; backend/mrhub/jobs/retry_policy.py | tests/test_agent_workflow_recovery_regressions.py; tests/test_workflow_worker_integration.py; tests/test_workflow_runner_lease.py; tests/test_worker_retry_policy.py | Deployed durable-worker restart, cancellation and recovery exercise |
| FR-HUB-03 | backend/mrhub/security/policy.py; backend/mrhub/security/auth.py; backend/mrhub/api/routes/approvals.py; backend/mrhub/security/tool_approvals.py | tests/test_policy_contract.py; tests/test_policy_api.py; tests/test_auth.py; tests/test_approvals.py; tests/test_tool_approval_api.py | Cross-product negative authorization, live revocation and independent security review |
| FR-HUB-04 | backend/mrhub/memory/repository.py; backend/mrhub/api/routes/memory.py; backend/mrhub/agents/work_order_evidence.py | tests/test_memory_api.py; backend/tests/test_memory_lifecycle.py; tests/test_memory_validation.py; tests/test_agent_work_order_evidence_api.py | Per-owner export/deletion, retention and redacted operational evidence |
| FR-HUB-05 | backend/mrhub/diagnostics/model_profiles.py; backend/mrhub/diagnostics/model_recommender.py; backend/mrhub/integrations | tests/test_model_profiles.py; tests/test_model_recommender.py; tests/test_local_integrations_api.py; backend/tests/test_prompt_integrations.py | Adapter substitution, budget enforcement and no unapproved cloud fallback |
| FR-HUB-06 | backend/mrhub/agents/work_order_evidence.py; backend/mrhub/api/routes/agent.py: /work-orders/plans/{plan_id}/evidence/evaluate; backend/mrhub/agents/workflow_evidence.py | tests/test_agent_work_order_evidence_api.py; tests/test_work_order_evidence_contract.py; tests/test_agent_workflow_evidence_verifier_api.py; backend/tests/test_work_order_workflow_evidence.py | Trusted verifier registry, stale/conflicting evidence and rejection of untrusted self-report |
| FR-HUB-07 | backend/mrhub/security/audit.py; backend/mrhub/api/routes/health.py; backend/mrhub/integrations/health_probe.py | tests/test_audit.py; tests/test_health_probe.py; tests/test_health_readiness_status.py; tests/test_api_error_contract.py | Operator authorization and production log/metric redaction |
| FR-ELAI-01 | src/el_ai/telegram/access.py; src/el_ai/telegram/router.py; src/el_ai/integrations/identity.py; src/el_ai/integrations/request_context.py | tests/test_privacy_boundary.py; tests/test_identity.py; tests/test_access.py; tests/test_request_context.py | Live owner/public/unknown/revoked actor-boundary acceptance |
| FR-ELAI-02 | src/el_ai/telegram/updates.py; src/el_ai/telegram/api.py; src/el_ai/telegram/router.py; src/el_ai/main.py | tests/test_updates.py; tests/test_telegram_api.py; tests/test_router.py; tests/test_main.py | Controlled Telegram test-bot round-trip and disable/rollback |
| FR-ELAI-03 | src/el_ai/integrations/hub.py; src/el_ai/integrations/identity.py; src/el_ai/integrations/secrets.py; HUB backend/mrhub/integrations/telegram_pairing.py | tests/test_hub_client.py; tests/test_hub_contract_compatibility.py; tests/test_credential_store.py; tests/test_identity.py; HUB tests/test_telegram_pairing.py | Real pairing, expiry, scope narrowing, revocation and replay-denial |
| FR-ELAI-04 | src/el_ai/telegram/delivery.py; src/el_ai/telegram/bridge.py; src/el_ai/telegram/cursor.py; src/el_ai/telegram/updates.py | tests/test_telegram_delivery.py; tests/test_telegram_bridge.py; tests/test_update_offset.py; tests/test_updates.py | Live failure injection; ambiguous sends stay UNKNOWN absent trusted evidence |
| FR-ELAI-05 | src/el_ai/telegram/api.py; src/el_ai/telegram/media.py; src/el_ai/telegram/updates.py | tests/test_telegram_api.py; tests/test_telegram_media.py; tests/test_updates.py; tests/test_telegram_edge_migration.py | Input/media size, timeout and fuzz bounds across active transports |
| FR-ELAI-06 | src/el_ai/telegram/task_plan.py; src/el_ai/telegram/task_plan_orchestrator.py; src/el_ai/telegram/task_watch.py | tests/test_task_plan.py; tests/test_task_plan_orchestrator.py; tests/test_task_watch.py | Authenticated end-to-end pause/cancel/recovery through running Telegram app |
| FR-ELAI-07 | src/el_ai/telegram/business_connections.py; src/el_ai/telegram/business_processor.py; src/el_ai/telegram/access.py | tests/test_business_connections.py; tests/test_business_processor.py; tests/test_telegram_business_contract.py; tests/test_access.py | Business/customer features remain disabled until owner-approved actor model and negative acceptance |
| FR-AGENT-01 | src/el_agent/service.py; src/el_agent/providers.py; src/el_agent/store.py; Android android/src/main/java/ir/mrsiavash/elagent/FreeProviderRouter.kt and android/src/main/java/ir/mrsiavash/elagent/OfflineModelCatalog.kt | tests/test_providers.py; tests/test_cli.py; Android android/src/test/java/ir/mrsiavash/elagent/FreeProviderRouterTest.kt; android/src/test/java/ir/mrsiavash/elagent/OfflineModelCatalogTest.kt | Physical Windows/Android offline acceptance with HUB/network disabled |
| FR-AGENT-02 | src/el_agent/actions.py; src/el_agent/security.py; Android android/src/main/java/ir/mrsiavash/elagent/CapabilityPolicy.kt and android/src/main/java/ir/mrsiavash/elagent/AndroidTaskPolicy.kt | tests/test_security.py; Android android/src/test/java/ir/mrsiavash/elagent/CapabilityCatalogTest.kt; android/src/test/java/ir/mrsiavash/elagent/AndroidTaskPolicyTest.kt; android/src/test/java/ir/mrsiavash/elagent/DocumentAccessPolicyTest.kt | Full allowlist, invalid-action and timeout matrix on real devices |
| FR-AGENT-03 | src/el_agent/intent.py; src/el_agent/actions.py; src/el_agent/security.py; Android android/src/main/java/ir/mrsiavash/elagent/AgentPlanExecution.kt and android/src/main/java/ir/mrsiavash/elagent/AndroidTaskPolicy.kt | tests/test_intent.py; tests/test_security.py; Android android/src/test/java/ir/mrsiavash/elagent/AgentPlanExecutionTest.kt; android/src/test/java/ir/mrsiavash/elagent/AndroidTaskPolicyTest.kt | Adversarial proposal tests and deterministic local-policy proof |
| FR-AGENT-04 | src/el_agent/store.py; src/el_agent/service.py; Android android/src/main/java/ir/mrsiavash/elagent/AgentPlanExecution.kt | tests/test_store_idempotency.py; tests/test_store_recovery.py; Android android/src/test/java/ir/mrsiavash/elagent/AgentPlanExecutionTest.kt | Device restart/lease/unknown-outcome tests; no ambiguous side-effect replay |
| FR-AGENT-05 | src/el_agent/providers.py; src/el_agent/voice.py; Android android/src/main/java/ir/mrsiavash/elagent/FreeProviderRouter.kt, android/src/main/java/ir/mrsiavash/elagent/OfflineModelStore.kt and android/src/main/java/ir/mrsiavash/elagent/OpenAiChatProvider.kt | tests/test_providers.py; tests/test_voice.py; Android android/src/test/java/ir/mrsiavash/elagent/FreeProviderRouterTest.kt; android/src/test/java/ir/mrsiavash/elagent/OfflineModelCatalogTest.kt; android/src/test/java/ir/mrsiavash/elagent/OpenAiChatProviderTest.kt | Offline model integrity/storage, remote consent and physical audio acceptance |
| FR-AGENT-06 | src/el_agent/hub.py; Android android/src/main/java/ir/mrsiavash/elagent/HubClient.kt and android/src/main/java/ir/mrsiavash/elagent/SecureStore.kt | tests/test_hub.py; Android android/src/test/java/ir/mrsiavash/elagent/HubClientTransportTest.kt; android/src/test/java/ir/mrsiavash/elagent/HubCredentialLockTest.kt | Pair/revoke/expiry on real Windows/Android; standalone operation with HUB disabled |
| FR-AGENT-07 | Android android/src/main/java/ir/mrsiavash/elagent/AgentPlanExecution.kt; app/src/main/java/com/mrsiavash/elagent/TaskConfirmActivity.kt; android/src/main/java/ir/mrsiavash/elagent/AndroidTaskPolicy.kt; Windows src/el_agent/actions.py | Android android/src/test/java/ir/mrsiavash/elagent/AgentPlanExecutionTest.kt; android/src/test/java/ir/mrsiavash/elagent/AndroidTaskPolicyTest.kt; tests/test_security.py | Real-device confirmation-bypass and stale-approval tests |
| FR-WEB-01 | index.html; app.js; styles.css; public Academy/Studio entry points | tests/digital-identity.test.mjs; tests/public-multipage-site.test.mjs; tests/site-accessibility.test.mjs; tests/site.test.mjs | Manual keyboard, screen-reader, zoom and real-device Persian/RTL review |
| FR-WEB-02 | modules.json; hub-status.json; app.js; cloudflare/gateway/src/index.js | tests/deployment-boundaries.test.mjs; tests/digital-identity.test.mjs; tests/hub-gateway-contract.test.mjs | Public build-time metadata remains distinct from private runtime health |
| FR-WEB-03 | cloudflare/gateway/src/assistant-provider.js; cloudflare/gateway/src/index.js; public knowledge modules | cloudflare/gateway/tests/assistant-provider.test.mjs; cloudflare/gateway/tests/gateway.test.mjs; tests/assistant-api-contract.test.mjs; tests/graphite-privacy-audit.test.mjs; tests/hub-gateway-contract.test.mjs | Production/Preview data-flow recheck; no private HUB memory, secrets or device context |
| FR-WEB-04 | app.js; academy.js; schemas/workspace-backup.schema.json | tests/app-storage.test.mjs; tests/academy-backup.test.mjs; tests/academy.test.mjs | Browser-local corruption, cross-tab conflicts, import/export and quota handling |
| FR-WEB-05 | cloudflare/gateway/src/index.js; cloudflare/gateway/migrations/0003_support_inbox.sql, cloudflare/gateway/migrations/0007_admin_audit_events.sql, cloudflare/gateway/migrations/0009_privacy_safe_analytics.sql | tests/support-ticket-history.test.mjs; tests/privacy-analytics.test.mjs; tests/content-library.test.mjs; cloudflare/gateway/tests/gateway.test.mjs | Current Cloudflare Access/Worker/D1 controls, retention and consent re-read |
| FR-WEB-06 | modules.json; hub-status.json; app.js; docs/RELEASE_STATUS.md | tests/deployment-boundaries.test.mjs; tests/public-multipage-site.test.mjs; tests/site.test.mjs | Each public module's lifecycle state and production claim must be tied to deployment evidence |
| FR-X-01 | HUB backend/mrhub/api; EL_AI src/el_ai/integrations/hub.py; EL_AGENT src/el_agent/hub.py and Android android/src/main/java/ir/mrsiavash/elagent/HubClient.kt; Website cloudflare/gateway/src | HUB tests/test_hybrid_integration_contract.py; EL_AI tests/test_hub_contract_compatibility.py; EL_AGENT tests/test_hub.py; Website tests/hub-gateway-contract.test.mjs | Provider and each enabled consumer verify exact contract revision, scopes, expiry and unsupported versions |
| FR-X-02 | HUB backend/mrhub/infrastructure/database.py; each product's own storage boundary; Website D1 migrations | HUB tests/test_hybrid_integration_contract.py; EL_AI tests/test_hub_contract_compatibility.py; EL_AGENT tests/test_hub.py; Website tests/deployment-boundaries.test.mjs | Architecture fitness/dependency scans and review proving no cross-product direct DB access |
| FR-X-03 | HUB backend/mrhub/security/audit.py and workflow trace modules; EL_AI src/el_ai/observability.py and src/el_ai/telegram/delivery.py; Website cloudflare/gateway/src/index.js | HUB tests/test_audit.py and tests/test_api_error_contract.py; EL_AI tests/test_observability.py; Website tests/assistant-api-contract.test.mjs | Exact trace/request ID propagation and idempotency across producer/consumer boundaries |
| FR-X-04 | HUB backend/mrhub/security/policy.py; EL_AI src/el_ai/telegram/access.py, src/el_ai/integrations/secrets.py and src/el_ai/telegram/delivery.py; EL_AGENT src/el_agent/security.py and src/el_agent/hub.py; Website cloudflare/gateway/src/index.js | HUB tests/test_policy_contract.py; EL_AI tests/test_access.py and tests/test_credential_store.py; EL_AGENT tests/test_security.py and tests/test_hub.py; Website tests/deployment-boundaries.test.mjs | Revocation, disable, offline and timeout tested for every active consumer; local device policy remains authoritative |

### 7.3 Non-functional assurance path reconciliation

| Requirement | Source paths | Test/evidence paths identified | Remaining acceptance |
|---|---|---|---|
| NFR-SEC-01 | HUB backend/mrhub/security/policy.py and backend/mrhub/security/auth.py; EL_AI src/el_ai/telegram/access.py; EL_AGENT src/el_agent/security.py and Android android/src/main/java/ir/mrsiavash/elagent/AndroidTaskPolicy.kt; Website Gateway cloudflare/gateway/src/index.js | HUB tests/test_policy_contract.py and tests/test_auth.py; EL_AI tests/test_access.py; EL_AGENT tests/test_security.py and Android android/src/test/java/ir/mrsiavash/elagent/AndroidTaskPolicyTest.kt; Website tests/deployment-boundaries.test.mjs | Cross-actor/scope negative matrix and independent security review |
| NFR-SEC-02 | HUB backend/mrhub/security/auth.py; EL_AI src/el_ai/integrations/secrets.py; EL_AGENT src/el_agent/security.py and Android android/src/main/java/ir/mrsiavash/elagent/SecureStore.kt; Website CSP/Gateway boundary | HUB tests/test_auth.py; EL_AI tests/test_credential_store.py; EL_AGENT tests/test_security.py and Android android/src/test/java/ir/mrsiavash/elagent/HubCredentialLockTest.kt; Website tests/graphite-privacy-audit.test.mjs | Secret scan, log fixtures, browser/static artifact scan, rotation and device-keystore review |
| NFR-SEC-03 | HUB agent/tool validation and policy; EL_AI task planner/router; EL_AGENT intent/action policy; Website assistant provider | HUB tests/test_agent_work_order_planning_contract.py; EL_AI tests/test_task_plan_evaluation.py and tests/test_privacy_boundary.py; EL_AGENT tests/test_intent.py and tests/test_security.py; Website tests/assistant-api-contract.test.mjs | Adversarial proposal suite and independent authorization-boundary review |
| NFR-PRIV-01 | HUB memory repository/policy; EL_AI actor resolver/context router; EL_AGENT local store/HUB adapter; Website Gateway | HUB backend/tests/test_memory_lifecycle.py; EL_AI tests/test_privacy_boundary.py; EL_AGENT tests/test_store_recovery.py; Website tests/graphite-privacy-audit.test.mjs and tests/privacy-analytics.test.mjs | Data-flow, retention/privacy notices and cross-actor negative tests |
| NFR-REL-01 | HUB workflow runner/retry policy; EL_AI delivery; EL_AGENT scheduler/store; Website Gateway | HUB tests/test_agent_workflow_recovery_regressions.py; EL_AI tests/test_telegram_delivery.py; EL_AGENT tests/test_store_idempotency.py and tests/test_store_recovery.py; Website cloudflare/gateway/tests/gateway.test.mjs | Fault injection and intended-environment recovery; no blind replay |
| NFR-OBS-01 | HUB backend/mrhub/security/audit.py and health probe; EL_AI observability; EL_AGENT state/service; Website Gateway telemetry | HUB tests/test_audit.py and tests/test_health_probe.py; EL_AI tests/test_observability.py; Website tests/privacy-analytics.test.mjs and tests/support-ticket-history.test.mjs | Redaction, operator access, monitoring and alert ownership |
| NFR-COST-01 | HUB model profiles/resource advisor; EL_AI provider config; EL_AGENT provider router; Website assistant provider | HUB tests/test_model_profiles.py; EL_AI tests/test_config.py; EL_AGENT tests/test_providers.py; Website cloudflare/gateway/tests/assistant-provider.test.mjs | Budget/cost evidence, opt-in remote providers and explicit owner approval |
| NFR-PORT-01 | HUB adapters/integrations; EL_AI src/el_ai/integrations/hub.py; EL_AGENT provider router; Website Gateway provider abstraction | HUB tests/test_local_integrations_api.py; EL_AI tests/test_hub_contract_compatibility.py; EL_AGENT tests/test_providers.py; Website tests/assistant-provider-stream.test.mjs | Adapter substitution and contract compatibility |
| NFR-PERF-01 | HUB workflow/payload bounds; EL_AI Telegram bounds; EL_AGENT task/provider limits; Website bounded JSON/Gateway | HUB tests/test_workflow_payload_envelope.py; EL_AI tests/test_telegram_api.py; EL_AGENT tests/test_store_recovery.py; Website tests/bounded-json.test.mjs | Representative load/concurrency/payload measurements before numeric SLO approval |
| NFR-ACC-01 | Website index.html, styles.css, public Academy/Studio routes | Website tests/site-accessibility.test.mjs and tests/public-multipage-site.test.mjs | Manual keyboard/screen-reader/zoom and device review; automated subset is not WCAG certification |
| NFR-I18N-01 | EL_AI localization/validation/router; Website Persian/RTL app/academy | EL_AI tests/test_iran_validation.py and tests/test_router.py; Website tests/digital-identity.test.mjs and tests/site-accessibility.test.mjs | Mixed-script/RTL and native device keyboard review |
| NFR-MAINT-01 | Four products' workflows, manifests, ADRs and release docs | Per-repository CI; HUB tests/test_ecosystem_73_phase_baseline.py; EL_AGENT tests/test_workflow_configuration.py; Website Gateway/site tests | Immutable action pins, reproducible installs, CODEOWNERS plus enforced branch rules, independent review |
| NFR-REC-01 | HUB backend/mrhub/operations/backup.py; EL_AGENT store/recovery; Website workspace/academy backup; EL_AI state/credential store | HUB tests/test_backup_restore.py; EL_AGENT tests/test_store_recovery.py; Website tests/app-storage.test.mjs and tests/academy-backup.test.mjs; EL_AI tests/test_credential_store.py | Isolated DB/key restore, local-data import/export, live backup integrity and rollback drill |

### 7.4 Evidence interpretation and refresh rules

1. Paths were confirmed in the exact recursive trees listed in Section 7.1. They establish source/test traceability candidates, not successful execution of every named test.
2. Repository-level exact-head CI is a separate evidence class. It does not prove that every named test function ran, that live Telegram/Cloudflare/HUB Staging succeeded, or that a physical device passed acceptance.
3. A test execution record must point to the exact workflow run and commit SHA that actually ran the test. A filename is not a run result.
4. Cross-product requirements remain open until both provider and every enabled consumer verify the same contract revision. Provider-side tests alone do not complete consumer acceptance.
5. Legal, paid, account, live-message, production, device and branch-protection decisions remain owner/environment gates, even when source and CI are green.
6. When a product main SHA changes, refresh that product's source identity and affected test-run evidence; do not silently rewrite earlier dated observations.

### 7.5 Post-merge path verification — 2026-11-29

| Product | Exact main SHA audited after merge | Complete recursive tree |
|---|---|---|
| HUB | `479d5e26f4287638ddee349e2fff95c4bf0ad033` | 579 blobs; truncated=false |
| EL_AI | `be5eb388cfca7da5ef0ada0b3177cd51e7fac406` | 122 blobs; truncated=false |
| EL_AGENT | `2a7d0fc80748e6bbb4d957aa8a1b787bc0d6fa86` | 92 blobs; truncated=false |
| MR_SIAVASH_AI | `1b91c6737565d9b83f1905e0fbfb0bbebc0631db` | 216 blobs; truncated=false |

**Path audit result:** 303 implementation/test file references across the 44 FR/NFR rows were compared with all four exact main trees. Every file reference resolved to an existing path in its designated product tree. Android/Kotlin references, Gateway paths, shared producer/consumer boundaries and similarly named files in different repositories are now root-relative and product-qualified where ambiguity existed. This proves path existence only, not that each referenced test was executed or passed.

**Requirement/Use Case catalog checks:** 44 distinct FR/NFR catalogue identifiers are represented in the traceability rows (44 expected, 44 mapped, no missing/extra IDs). All 12 sequence headings UC-01 through UC-12 are present. Exact test-run and live/device acceptance remains a separate gate.
