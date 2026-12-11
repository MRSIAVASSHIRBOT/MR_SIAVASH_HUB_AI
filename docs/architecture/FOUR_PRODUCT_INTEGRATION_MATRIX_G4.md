# Four-Product Integration Matrix — G4

- **Audit date:** 2026-11-29
- **Portfolio authority:** [ADR-0051](decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md)
- **Device control-plane authority:** [ADR-0011](decisions/0011-personal-device-agent-control-plane.md)
- **Scope:** HUB, EL_AI, EL_AGENT and MR_SIAVASH_AI only
- **Interpretation:** A source/API path proves implementation presence, not that a live environment, paired account, physical device or end-to-end flow has passed acceptance.

## 1. Current source identities

| Product | Exact `main` SHA audited | Recursive tree |
|---|---|---|
| MR_SIAVASH_HUB_AI | `479d5e26f4287638ddee349e2fff95c4bf0ad033` | Complete |
| MR_SIAVASH_EL_AI | `be5eb388cfca7da5ef0ada0b3177cd51e7fac406` | Complete |
| MR_SIAVASH_EL_AGENT | `d3262894ce51e52d34c04b18090a2e3c3e1c9dd2` | Complete |
| MRSIAVASSHIRBOT/MR_SIAVASH_AI | `1b91c6737565d9b83f1905e0fbfb0bbebc0631db` | Complete |

| Product | Post-merge Actions at last read | Additional mainline change since prior snapshot |
|---|---|---|
| HUB | 10 success, 3 duplicate cancellations, 4 queued | PR #682 governed ML metadata registry merged; metadata only, not a training runtime. Direct autonomy-evidence prototype was reverted from main. |
| EL_AI | 8 success, 2 Python checks queued | PR #164 consumer boundary merged; live Telegram activation remains unaccepted. |
| EL_AGENT | 2 completed success, 4 queued, 1 in progress | PR #39 scheduler-log redaction and PR #40 Android/Windows documentation reconciliation merged; exact-main CI on the new SHA is still running. |
| MR_SIAVASSHIRBOT/MR_SIAVASH_AI | 9/9 success | PR #337 added semantic design tokens; PR #338 merged read-only Cloudflare A0 runtime evidence; Pages, Gateway health and Preview API checks passed, but the evidence has explicit provenance/D1/privacy gaps. |

## 2. Product ownership and data boundaries

| Product | Authoritative responsibility | Data / authority owned | Must not become |
|---|---|---|---|
| MR_SIAVASH_HUB_AI | Private control plane and orchestration | Owner identity, private memory, durable tasks, policy, approvals, tool/device grants, audit and integration credentials | A public website Gateway, Telegram transport or an unrestricted device executor |
| MR_SIAVASH_EL_AI | Telegram-facing personal agent | Telegram transport and actor identity, command routing, conversation/update state and outbound Telegram delivery | A second Hub database, global policy authority or device-execution runtime |
| MR_SIAVASH_EL_AGENT | Independent local/device companion | Local device identity, local task store, platform capabilities, OS permissions and local execution policy; Hub pairing credentials only when explicitly paired | A second reasoning/control-plane authority or a mandatory dependency for local operation |
| MR_SIAVASH_AI | Public website, learning workspace and public Gateway | Public site content, browser-local user workspace, public knowledge context and consent-gated public support | A private Hub client, shared identity provider, device control plane or owner-memory proxy |

**Storage boundary:** No shared database is authorized by the accepted architecture. Consumers call documented provider APIs; they do not read another product's SQLite/D1/Hub database directly. Browser-local workspace state remains distinct from Hub private memory and device-local task state.

## 3. Provider/consumer integration status

| Integration | Provider implementation | Consumer implementation | Status | Remaining acceptance |
|---|---|---|---|---|
| HUB ↔ EL_AI Telegram client | HUB `backend/mrhub/integrations/telegram_pairing.py` and Telegram API routes under `backend/mrhub/api/routes/telegram_integration.py`; owner-scoped credentials and task/memory/tool/video operations | EL_AI `src/el_ai/integrations/hub.py`, request context, identity/access and Telegram routes | **IMPLEMENTED IN SOURCE** | Exact contract-version compatibility on both sides, live test-bot pair/revoke, update/delivery round-trip, failure injection and operator disable/rollback remain separate gates |
| HUB ↔ EL_AGENT Windows companion | HUB `backend/mrhub/api/routes/devices.py`, `backend/mrhub/devices/contracts.py`, `backend/mrhub/devices/pairing.py`, `backend/mrhub/devices/tasks.py` | Windows `src/el_agent/hub.py` pairs/refreshes/heartbeats; `src/el_agent/remote_tasks.py` implements bounded claim/execute/complete for `app.launch` and explicitly owner-confirmed `screen.capture`; the supervised API runtime starts the task consumer. Pairing defaults to `device.heartbeat` only; executable scopes require a separate owner grant. | **TASK CONSUMER IMPLEMENTED IN SOURCE; STAGING/DEVICE ACCEPTANCE PENDING** | Exact-head CI and contract tests do not replace live HUB Staging pairing, scope-grant/revocation/expiry checks, task outcome reconciliation, or physical Windows acceptance. Telegram does not receive HUB owner credentials and must not invoke the owner ToolRegistry with a bot credential. |
| HUB ↔ EL_AGENT Android companion | Same HUB device registry, scope, task queue, lease and outcome API | Android `android/src/main/java/ir/mrsiavash/elagent/HubClient.kt` implements pair/refresh/heartbeat, manual `claimTask()` and `completeTask()`; `MainActivity.kt` provides foreground **Check Hub tasks** and a separate approve/reject dialog | **LIMITED CONSUMER IMPLEMENTED; PREVIEW** | Only `app.launch` for `chatgpt` and `browser` aliases is supported; manual foreground claim and explicit owner approval are required. `screen.capture`, background task execution and unrestricted interaction are not supported. Live Hub Staging, revocation/expiry and physical-device acceptance remain open |
| MR_SIAVASH_AI ↔ HUB private relay | HUB does not expose a Website-specific private-session relay as a production contract | Website `cloudflare/gateway/src/index.js` is a public Gateway; no private-HUB client/credential path is part of the active public route contract | **NOT IMPLEMENTED** | `docs/integrations/website-hub-relay-v1.md` is explicitly proposed/not implemented. Any future private relay requires a separate owner-approved ADR/Work Order, authenticated server-to-server boundary, narrow public-safe response schema, consent/privacy review and Preview E2E tests. No Hub bearer credential may reach browser code or the public Gateway |
| EL_AI ↔ EL_AGENT direct control | No direct peer control contract is accepted | No direct EL_AI-to-device control client is accepted | **NOT AN AUTHORITY PATH** | Telegram commands must go through Hub-owned identity, policy and task APIs; never let a Telegram actor call a device directly |
| MR_SIAVASH_AI ↔ EL_AGENT direct control | No public device-control endpoint is accepted | Public Website is limited to public content and browser-local workspace | **NOT AN AUTHORITY PATH** | No public Gateway route may pair, schedule or execute a private device action |

## 4. Device task protocol — precise implementation boundary

### HUB side

The current HUB device API exposes:

- Owner session: `POST /devices/pairing-challenges`, `GET /devices`, `DELETE /devices/{device_id}`.
- Pairing lifecycle: `POST /devices/pair`, `POST /devices/refresh`, `POST /devices/heartbeat`.
- Owner task lifecycle: `POST /devices/{device_id}/tasks`, `GET /devices/{device_id}/tasks`, `GET /devices/{device_id}/tasks/{task_id}`, `DELETE /devices/{device_id}/tasks/{task_id}`.
- Device claim/result: `POST /devices/tasks/claim`, `POST /devices/tasks/{task_id}/complete`.

The task repository in `backend/mrhub/devices/tasks.py` enforces owner/device binding, a narrow action allowlist, idempotency-key conflict detection, bounded expiry/timeouts, scoped claims, short leases and hashed lease tokens. Expired claimed work becomes `unknown_outcome`; it is not blindly replayed. A reported device outcome is not treated as independent verification of the real-world side effect.

### EL_AGENT Windows

The Windows Hub client in `src/el_agent/hub.py` performs owner-initiated pairing, refresh and bounded heartbeat. The supervised consumer in `src/el_agent/remote_tasks.py` claims and completes only the bounded `app.launch` and explicitly owner-confirmed `screen.capture` actions through the Hub task API. Pairing still requests only `device.heartbeat` by default; executable scopes require a separate owner grant. The local scheduler in `src/el_agent/service.py` remains a separate device-local task system.

### EL_AGENT Android

The Android consumer is present on current main and originated in [EL_AGENT PR #25](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/pull/25), merged 2026-11-23.

- `HubClient.claimTask()` checks the granted scopes, calls `POST /devices/tasks/claim`, binds the response to the exact paired device ID and validates the task ID, lease, deadline and timeout.
- `AndroidTaskPolicy` only allows `app.launch` with the `app.launch` grant and the fixed `chatgpt` / `browser` aliases.
- `MainActivity` exposes a manual foreground-only **Check Hub tasks** action and a separate owner approve/reject dialog before opening an app.
- `HubClient.completeTask()` submits the lease-bound outcome and validates that HUB recorded the matching task as `reported_succeeded` or `reported_failed`, with `outcome_verified=false`.
- Android explicitly rejects `screen.capture`; it does not perform background UI execution, arbitrary shell execution or hidden monitoring.

Unit evidence includes `android/src/test/java/ir/mrsiavash/elagent/AndroidTaskPolicyTest.kt`, `android/src/test/java/ir/mrsiavash/elagent/HubClientTransportTest.kt` and `android/src/test/java/ir/mrsiavash/elagent/HubCredentialLockTest.kt`. These tests do not replace a live Hub Staging round-trip or physical Android acceptance. The current EL_AGENT main SHA `2a7d0fc80748e6bbb4d957aa8a1b787bc0d6fa86` includes PR #39 scheduler-log redaction tests and has 6/6 completed successful Actions checks; no claim of physical-device acceptance is made.

## 5. Contract version/status inconsistency

Two current HUB artifacts disagree:

| Artifact | Declared version | Declared status |
|---|---|---|
| `docs/integrations/hybrid-integration-contract-v1.md` | `1.0.0` | “Approved baseline; describes implemented interfaces only” |
| `contracts/hybrid/v1/manifest.json` | `1.1.0` | `proposed` |

The human-readable contract also lists only HUB, EL_AI and the public Website Gateway as owners; the machine manifest does the same and has no device-integration section, despite accepted ADR-0011 and current HUB device APIs/Android consumer.

This audit does **not** choose which version/status is authoritative or silently promote the proposed manifest. WO-GOV-014 records the required reconciliation: decide the canonical version and approval state, map device-control-plane routes to their own versioned contract (or deliberately extend the hybrid contract after review), add consumer/provider compatibility tests and publish an explicit compatibility policy. Until then, use the exact source/API paths and ADR-0011 as evidence; do not cite the proposed manifest as an approved device contract.

## 6. G4 acceptance gates

G4 remains **IN_PROGRESS**. Closure requires all of the following evidence, not merely a target diagram:

1. A canonical four-product context/data-flow diagram and a versioned provider/consumer matrix with one accountable owner per interface.
2. Resolution of the hybrid contract human-doc vs machine-manifest version/status mismatch without breaking existing consumers.
3. A current exact-version contract check for HUB↔EL_AI on both provider and consumer sides, plus a live Telegram test-bot pairing/delivery/revocation exercise.
4. Windows Hub task consumption is implemented in source for the bounded actions listed above; pairing remains heartbeat-only by default and executable scopes require a separate owner grant. Live Staging grant/revocation/expiry and physical Windows acceptance remain pending; local Windows operation must remain independent.
5. Android app.launch consumer passes a controlled Hub Staging round-trip, credential revocation/expiry and no-replay tests on a physical supported device. Screen capture stays disabled unless a separate Android consent/foreground-service design is approved and accepted.
6. Website private-HUB relay remains NOT IMPLEMENTED until a separate approved design, threat review, consent/privacy boundary and Preview E2E test are delivered. Public Gateway must never inherit private Hub credentials or device authority.
7. No cross-product direct database access; every consumer observes the provider's versioned API and handles expiry, revocation, timeout and unknown outcomes explicitly.

## 7. Audit interpretation

- **Implemented in source** means source paths and unit/regression tests exist in the exact audited `main`; it does not prove a live service or physical device passed.
- **Limited consumer implemented** means only the explicitly listed operations and scopes are supported. It must not be represented as full remote control or unrestricted task execution.
- **Proposed / not implemented** is not an available feature, endpoint or deployment.
- A device-reported success remains an unverified report until an independent evidence/verifier policy evaluates it.


## 8. Website A0 live runtime readback — 2026-11-29

The separate [Cloudflare live readback](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/CLOUDFLARE_LIVE_READBACK_2026-11-29.md), merged to Website main by PR #338, records control-plane GET operations only. It does not change the G4 ownership boundary or authorize runtime mutations.

| Control-plane evidence | Production Gateway | Preview Gateway |
|---|---|---|
| Worker | \`mr-siavash-ai-gateway\` | \`mr-siavash-ai-gateway-preview\` |
| Active deployment version | \`62e8a337-d804-4748-8bb2-d5e0180ee2f8\` | \`5c02fb2b-6d7a-4aed-a3ff-2b0cfeb05f9c\` |
| Traffic allocation | 100% | 100% |
| D1 binding | \`mr-siavash-ai-prod\` | \`mr-siavash-ai-preview\` |
| Query-string redaction | Enabled | **Disabled** |
| Traces | Enabled/persistent; 10% head sampling | Disabled |
| Repository source SHA in active deployment metadata | Not supplied | Not supplied |

**Confirmed A0 gaps:**
- Preview reports \`redact_query_string=false\`; Production reports true. Query strings must not carry prompts, credentials, support content or private data. Changing Preview observability requires the reviewed configuration/release procedure and explicit account-owner authorization, followed by fresh readback.
- Neither active Worker deployment record identifies a repository commit SHA. Current GitHub main is not claimed to be the source currently running in either Worker.
- Production and Preview D1 bindings are separate, but neither remote migration ledger was queried. No schema state, application data or support record was inspected.
- The readback was read-only; no Worker upload, traffic change, observability setting change, D1 migration, DNS change, secret/Access mutation or deployment was performed.

The readback improves operational evidence, but A0 remains **EVIDENCE / ACCEPTANCE PENDING**. Keep these gates under WO-GOV-015; do not infer live state from CI or merge status.
