# Four-Product Live Integration Map

**Status:** implementation baseline and staged integration plan  
**Reviewed:** 2026-12-08  
**Scope:** `MR_SIAVASH_HUB_AI`, `MR_SIAVASH_AI`, `MR_SIAVASH_EL_AI`, and `MR_SIAVASH_EL_AGENT`.

This document separates verified repository implementation from proposed or production-unverified connections. A repository existing, a client class existing, or a contract being documented does not prove that two deployed runtimes are connected.

## 1. System topology

```mermaid
flowchart TB
  U[Owner] --> SITE[MR_SIAVASH_AI\nPublic website]
  U --> TG[MR_SIAVASH_EL_AI\nTelegram bot + Mini App]
  U --> DEVICE[MR_SIAVASH_EL_AGENT\nWindows / Android runtime]

  SITE -->|Public-only relay, explicit consent| HUB[MR_SIAVASH_HUB_AI\nCentral control plane]
  TG -->|Owner-paired Telegram API| HUB
  DEVICE -->|Paired device API, scoped polling| HUB

  HUB --> ID[Identity / Pairing / Scopes]
  HUB --> POLICY[Policy / Approvals / Audit]
  HUB --> MEM[Private memory / Knowledge]
  HUB --> PLAN[GPI / AWI / Planning]
  HUB --> TASK[Tasks / Jobs / Workflows]

  HUB -->|Leased, allow-listed device task| DEVICE
  DEVICE -->|Outcome + bounded evidence| HUB
  HUB -->|Authorized result only| TG
  HUB -->|Public response only| SITE
```

The Hub is the authority for private owner identity, private memory, shared tasks, policy, approvals, and execution audit. Each product remains authoritative for its own presentation and local operational state. No cross-project direct database access is allowed.

## 2. Verified implementation baseline

| Connection | Repository evidence | Current status |
|---|---|---|
| EL_AI Python runtime → Hub | `src/el_ai/integrations/hub.py`, Hub Telegram integration routes and client/contract tests | Implemented as a scoped client; live pairing and production availability must be verified per deployment |
| EL_AGENT → Hub | Hub `/devices` pairing, refresh, heartbeat and leased task APIs; EL_AGENT Hub client and remote task worker | Implemented in code with bounded scopes and allow-listed actions; real device pairing and end-to-end operation are deployment acceptance items |
| Website Gateway → Hub | `contracts/hybrid/website-gateway/v1/manifest.json` and website Gateway contract docs | Proposed only; relay and connector endpoints are explicitly not implemented |
| EL_AI Cloudflare Native Worker → Hub | Native Worker and Python Hub integration are separate runtime paths | No verified equivalent live Hub pairing path for the Native Worker; do not infer one from Python client support |
| Website → Telegram / EL_AGENT | No direct privileged service-to-service path is required | Must route owner operations through Hub; website's public surface must not gain private/device scopes |

The website Gateway's current public assistant remains a public-only service. The browser must never receive Hub credentials. The local Hub must not be exposed through a tunnel or inbound public port.

## 3. Ownership and data authority

- **Hub:** private owner identity, paired-client grants, private memory, canonical cross-product tasks, policy decisions, approvals, audit, workflow/job state.
- **EL_AI:** Telegram transport, Telegram user/session presentation, Mini App UI, Telegram-specific delivery state, and explicitly local-only data until migrated through an authorized Hub API.
- **EL_AGENT:** device identity, local credential vault, device-local configuration, capability enforcement, local execution, and outcome reporting.
- **MR_SIAVASH_AI:** public content, public learning progress, public Gateway rate limits/support data, and public assistant requests with explicit consent.

A local EL_AI note or task in Native D1 is not automatically Hub memory or a canonical Hub task. A browser workspace record is not a Hub task. Device-local state is not shared memory.

## 4. Required trust boundaries

1. All privileged connections use authenticated, versioned APIs with least-privilege scopes.
2. The Hub independently authorizes every action. Client authentication alone is never permission to execute.
3. Browser clients never hold Hub credentials, device tokens, or service secrets.
4. The Website Gateway may relay only explicitly consented public-assistant requests in its first integration milestone. It may not read private memory, owner conversation history, private files, tasks, approvals, or device capabilities.
5. The Hub initiates outbound connector polling for the public website relay. No public tunnel or inbound connection to a local Hub is allowed.
6. EL_AGENT accepts only paired device tasks whose action, device identity, lease, scope, owner confirmation, timeout, and allow-list checks pass locally.
7. Native Worker and local Python Runtime remain separate deployments. A shared Bot Token must not be polled by both while a webhook is active.
8. Correlation IDs, bounded error codes, idempotency, expiry, revocation, and safe audit events are required at every cross-service boundary.
9. Secrets remain in protected local storage or server-side secret bindings; never in browser bundles, public status JSON, source control, or logs.

## 5. Integration sequence

### Phase A — Stabilize existing Hub connections
- Verify Hub Telegram pairing, scope grants, refresh, revoke, and each required API from EL_AI Python.
- Verify device pairing, heartbeat, task claim, lease expiry, completion, revocation, and recovery from EL_AGENT on an actual paired device.
- Record deployment evidence separately from unit/contract tests.
- Keep the Native Worker Hub connection explicitly marked unavailable until a Worker-compatible authenticated connector is implemented and tested.

### Phase B — Complete EL_AI Native Worker → Hub
- Define a Worker-safe, server-to-server connector; do not copy the Python credential store or expose a long-lived Hub token to Telegram clients.
- Use a server-side credential binding, bounded signed requests, request IDs, idempotency, timeout/retry policy, and Hub-side revocation.
- Start with read-only capability/status and task/memory operations already supported by Hub scopes. Add writes and workflow execution only after policy/approval parity.
- Keep local Native D1 functionality available as a clearly labelled local fallback; never silently present it as shared Hub state.

### Phase C — Website public-only relay
- Implement the already-proposed Website Gateway relay v1 manifest on both Hub and Website repositories.
- Use owner-confirmed, exact-origin, environment-bound, single-use pairing and Ed25519 connector proof.
- Hub connector initiates outbound polling. Relay only public, consented user questions; no private context.
- Add Preview end-to-end tests, revocation/expiry/replay/lease/idempotency tests, then independent security review before Production enablement.

### Phase D — Unified user experience
- Website, Telegram and Mini App display canonical Hub task state only when retrieved from Hub.
- EL_AGENT reports bounded execution outcome and evidence to Hub; Hub publishes authorized status to the other interfaces.
- Keep each interface's own account/session authentication separate and map it to the Hub owner through explicit pairing. Never trust a client-supplied user ID.

## 6. Acceptance gates

A connection is **implemented** only when both sides have code and contract tests. It is **integrated** only when cross-repository tests pass. It is **production-connected** only after real deployment configuration, pairing, successful authenticated requests, revocation testing, and runtime evidence are recorded.

- [ ] EL_AI Python ↔ Hub production pairing and API smoke tests recorded.
- [ ] EL_AGENT ↔ Hub real-device pairing and task lifecycle recorded.
- [ ] EL_AI Native Worker ↔ Hub connector implemented and tested.
- [ ] Website Gateway ↔ Hub public relay implemented in both repositories.
- [ ] Cross-product identity mapping and canonical task status verified.
- [ ] Revocation, expiry, replay, timeout, retry, and failure isolation verified.
- [ ] No private data crosses the Website public boundary.
- [ ] Deployment evidence and release commits linked from each repository.

## 7. Source contracts and implementation entry points

- Hub Telegram integration routes: `backend/mrhub/api/routes/telegram_integration.py`
- Hub device routes: `backend/mrhub/api/routes/devices.py`
- EL_AI Hub client: `src/el_ai/integrations/hub.py`
- EL_AI Native Worker: `cloudflare/telegram-edge/src/native.js`
- EL_AGENT Hub client: `src/el_agent/hub.py`
- EL_AGENT remote task worker: `src/el_agent/remote_tasks.py`
- Website Gateway: `cloudflare/gateway/src/index.js`
- Website relay proposal: `contracts/hybrid/website-gateway/v1/manifest.json`

This map is an engineering control document, not a claim that every connection is already live.
