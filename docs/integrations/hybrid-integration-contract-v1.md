# Hybrid Integration Contract v1

**Contract ID:** `mr-siavash-hybrid-integration`  
**Version:** `1.4.0`  
**Canonical manifest:** [`contracts/hybrid/v1/manifest.json`](../../contracts/hybrid/v1/manifest.json)  
**Status:** Approved baseline; describes implemented interfaces only.

## 1. Service ownership

| Component | Owns | Must not own |
|---|---|---|
| MR_SIAVASH_HUB_AI | Private memory, tasks, agents, approvals, policy decisions, audit events, scoped integration API | Telegram transport identity or public website sessions |
| MR_SIAVASH_EL_AI | Telegram transport, Telegram identity, command routing, local credential storage, Hub API client | Hub database, policy engine, private memory store |
| MR_SIAVASH_AI public Gateway | Public website knowledge and public support workflows | Private Hub credentials, private Hub memory, owner-only operations |

The services remain independently deployable. No shared database is permitted by this contract.

## 2. Private Hub ↔ EL_AI contract

The Hub API is rooted at `/integrations/telegram`. The exact methods, paths, authentication modes, and required scopes are defined in the JSON manifest and regression-tested against the generated Hub OpenAPI schema.

### Authentication

- Owner-initiated pairing creates a five-minute challenge bound to the Telegram user ID and EL_AI client ID.
- The exchange operation consumes the one-time pairing code and issues a 15-minute access token and a 30-day refresh token.
- Authenticated client calls send `Authorization: Bearer <scoped_access_token>` and `X-Telegram-User-Id`.
- Default pairing scope is `status:read`; additional scopes must be explicitly granted. The independent `context:assemble` scope is opt-in and is not implied by either memory scope.
- The authenticated owner can replace scopes on an active paired client through `PUT /integrations/telegram/clients/{client_id}/scopes`; the update is audited and applies to the next request. `memory:write` is never granted by default and is required only for the explicit one-entry approval endpoint. Revoked or foreign clients cannot be updated.
- The Hub remains authoritative for client ownership, scope enforcement, task ownership, policy evaluation, and revocation. `agents:read`, `agents:run`, `devices:read` and `devices:run` are independent opt-in scopes and are not included in the default grant. Device scopes additionally require separate owner grants and the selected device's own capability scope.
- EL_AI stores credentials in the operating-system credential store and must not place credentials in URLs, logs, source control, or browser storage.

### Scope map

| Scope | Permitted capability |
|---|---|
| `agents:read` | Read the frozen, server-defined specialist catalogue and profile digests; no prompt/instruction disclosure or execution authorization |
| `agents:run` | Execute a bounded local-only specialist run (maximum 3 turns, 30 seconds, 1,536 output tokens) with only `text.echo`; no private memory/knowledge retrieval unless `context:assemble` is separately granted |
| `models:read` | Read the bounded configured model/provider catalogue only; no health checks, model selection, inference or tool/task authority |
| `devices:read` | Read owner device metadata only when the owner separately grants `device.registry.read`; no credential exposure |
| `devices:run` | Queue one allow-listed app launch only when the owner separately grants `device.registry.read` and `device.app_launch`, and the selected device has `app.launch` |
| `status:read` | Read paired client status |
| `tools:read` | Read the non-secret registered tool catalogue; does not authorize or invoke tools |
| `tasks:read` | Read own tasks and cursor-paginated task event history |
| `tasks:result` | Read own bounded terminal task result |
| `tasks:create` | Submit tasks subject to Hub policy and idempotency; generate a bounded 2–8 step AI plan preview that creates or executes no task until the separate submission flow |
| `tasks:cancel` | Cancel own queued or approval-waiting task |
| `memory:search` | Search and inspect active owner-scoped memory entries |
| `memory:write` | Explicitly approve one selected active memory entry; no content edits or deletion |
| `context:assemble` | Retrieve bounded owner-private memory and knowledge evidence through the paired API; results are untrusted evidence only, not instructions or execution authority |
| `video:read` | Read the non-secret provider catalog, own bounded generation/render history, up to five storyboard-draft summaries, individual generation/render status, and verified private MP4 downloads |
| `video:render` | Submit a saved owner-owned renderer-compatible draft to the deterministic local FFmpeg queue |
| `video:cancel` | Cancel own local FFmpeg renders or prepared/queued provider generations before provider submission |

### Bounded operations

- GET `/integrations/telegram/models` requires the independent opt-in `models:read` scope; returns at most 50 configured descriptors with provider/model IDs, declared capabilities, local/remote classification, priority and configured availability. The response is private and non-cacheable; it contains no credentials and performs no health probes, model selection or inference.
- GET `/integrations/telegram/devices` returns at most 100 metadata-only devices after `devices:read` plus the owner's independent `device.registry.read` grant. No device or refresh credentials are serialized.
- POST `/integrations/telegram/devices/{device_id}/app-launch` queues only a fixed app alias under `devices:run`, the owner's `device.registry.read` and `device.app_launch` grants, and the device's own `app.launch` scope. It is idempotent and asynchronous; HTTP acceptance is not execution evidence.
- GET `/integrations/telegram/devices/{device_id}/tasks/{task_id}` returns bounded status metadata only. Expired or uncertain leases are never replayed and reported outcomes are not described as independently verified.

- Task listing: 1–50 records per page; cursor maximum 512 characters.
- Task history: 1–50 events per page; cursor maximum 512 characters.
- Terminal task result: maximum 32 KiB encoded response.
- Task creation requires the `Idempotency-Key` header.
- AI plan preview accepts a goal of at most 1,000 characters and returns 2–8 validated steps; it invokes no tools and creates no tasks. Local inference is the default; remote Kimi is explicit and rate-limited.
- Private context assembly accepts a query of 1–200 non-whitespace characters, up to four memory types, and strict memory/knowledge inclusion flags. HUB returns at most four memory and four knowledge passages within a 6,000-character serialized budget; retrieved text is untrusted evidence and carries no instruction, tool, or side-effect authority. Responses are `private, no-store`; query text and passage bodies are excluded from audit metadata.
- A task result is unavailable until the task reaches a terminal state.
- Task cancellation is limited to tasks that remain queued or waiting for owner approval.
- Video-generation history is limited to 1–20 records per page; its cursor is limited to 512 characters. Responses omit provider job IDs and private asset IDs.
- Telegram render-draft listing is capped at five summaries and omits source asset IDs, renderer timeline bodies, and filesystem paths.
- Telegram render history is limited to 1–20 owner-scoped records per page; the cursor is limited to 512 characters.
- Local FFmpeg render submission requires a saved immutable draft revision and an `Idempotency-Key`; it does not call a generative provider or transfer media remotely.
- A completed MP4 can be streamed to the paired owner through the `video:read` route only after owner-scoped asset lookup, recorded-size validation, MP4 signature validation, and SHA-256 verification. Telegram delivery is capped at 48,000,000 bytes; larger files remain available through the authenticated Hub dashboard.
- `video:cancel` is a separate scope: local FFmpeg render cancellation may signal a running local job, while active or ambiguous external provider generation remains non-cancellable and returns HTTP 409.

## 3. Public website Gateway boundary

The MR_SIAVASH_AI Cloudflare Gateway is a public surface. It may serve public knowledge and public support workflows. It must not call private Hub endpoints, receive Hub bearer credentials, or expose private Hub context to browser clients.

A future authenticated owner console would require a separately designed server-side trust path; it must not reuse the public assistant route as a shortcut.

## 4. Error handling and observability

The Hub currently uses FastAPI's `detail` error envelope for HTTP exceptions. Consumers should map status codes to safe user-facing messages and must not expose internal exception text or credential material.

The private EL_AI ↔ Hub observability contract distinguishes a per-operation request ID from a stable EL_AI task/job correlation ID:

- EL_AI generates a canonical lowercase UUIDv4 for each logical Hub operation. If an authorized operation receives HTTP 401, EL_AI performs one bounded recovery: it refreshes credentials through a separate request with its own request ID, then replays the original operation at most once with the original request ID. A second 401 is surfaced to the caller; no generic retries or backoff are performed.
- Hub accepts canonical lowercase UUID versions 1–8. Missing, malformed, noncanonical, or unsupported values are replaced with a server-generated UUIDv4.
- Hub stores the canonical per-operation value at `request.state.request_id` and returns it in the response `X-Request-ID` header for handled HTTP responses.
- Hub stores the validated EL_AI task-job context separately at `request.state.correlation_id`; it is diagnostic metadata only and is not echoed in the response.
- Hub completion logs contain only `request_id`, `correlation_id`, HTTP `method`, route template, `status_code`, monotonic `duration_ms`, and the bounded `outcome` label.
- EL_AI emits `hub_request_completed` with `request_id`, `correlation_id`, HTTP `method`, route template, `status_code`, monotonic `duration_ms`, and an `outcome` label. Dynamic task IDs are replaced by a route placeholder.
- Neither side logs raw paths, query strings, request bodies, Telegram identities, task/client identifiers, or credentials.
- The EL_AI internal task consumer may send `X-Correlation-ID` from its task-local task-local job UUID context. Hub accepts only canonical lowercase UUID versions 1–8, stores it at `request.state.correlation_id`, and records it in structured completion logs. Missing or invalid values fall back to that operation's `request_id`; invalid raw input is never logged or echoed.
- The stable `correlation_id` is separate from `request_id`: multiple Hub calls made for one Bridge job may share the former while each HTTP operation keeps its own request ID. Requests without a valid EL_AI task correlation ID use their own request ID as the local diagnostic correlation value.
- Correlation metadata is diagnostic only. It does not identify an owner, authenticate a caller, grant a scope, change idempotency behavior, or authorize task/tool execution.

The public website Gateway remains a separate public-only path. Its outbound requests may carry an independently generated request ID, but this does not create a route to the private Hub or imply shared request context.

## 5. Compatibility and versioning

- Additive fields or endpoints may be added within v1 only if existing semantics remain unchanged.
- Changes to authentication, ownership, scope meaning, token lifetimes, or existing request/response semantics are breaking and require a new major contract version.
- The manifest is the machine-readable source of truth; this document explains the security and operational intent.
- Consumer repositories should pin their compatibility tests to the published v1 manifest; this approved v1 baseline is now merged to the Hub default branch.

## 6. Operational status

This contract does not assert that a Telegram bot is deployed or connected. Pairing code, scoped Hub routes, and the EL_AI Hub client exist in source; live bot activation and production pairing remain separate operational tasks.

## 7. Verification

The Hub regression test checks:
1. Every manifest endpoint method/path exists in the generated OpenAPI schema.
2. Manifest scopes and default scopes match the Python implementation.
3. Token and pairing challenge lifetimes match the repository constants.
4. The public/private trust boundaries remain explicit.


## 8. X8 shared security boundary contract

The machine-readable `security_model` block in the v1 manifest records the implemented private identity, authorization, diagnostics, public-gateway, and credential boundaries.

- Hub pairing is authoritative for the owner, Telegram identity, and paired client. The default grant remains `status:read`; each private route enforces its declared scope and owner pairing.
- The Hub policy engine fails closed for prohibited risk and missing required permissions. High-risk or external-side-effect actions require explicit approval; a capability name or diagnostic identifier does not grant authority.
- Request IDs and EL_AI task correlation IDs are diagnostic metadata only. They do not establish ownership, authorization, or idempotency.
- The Website Gateway remains public-only. It cannot call private Hub APIs, receive Hub credentials, or receive private owner context; the browser cannot hold Hub credentials.
- Hub credentials must not appear in URLs or logs. EL_AI uses an explicitly trusted OS keyring or an AES-256-GCM encrypted file with a secret-manager-injected key; plaintext fallback is disabled.

This is a contract and regression-test slice for X8, not a full ecosystem security certification. Consumer-side alignment in EL_AI and the public Website, live secret-store verification, and the complete security acceptance matrix remain separate Definition-of-Done requirements. EL_IR_BOT is outside the active portfolio and is not a contract consumer.

## Agent registry and bounded execution (E7)

- `GET /integrations/telegram/agents` requires `agents:read`. It returns only the frozen registry's reviewed names, versions, descriptions, allowlisted tool names, maximum turns and profile digests. Internal specialist instructions are never serialized.
- `POST /integrations/telegram/agents/run` requires the separate `agents:run` scope. The first paired-client implementation is local-only, bounded to 3 turns, 30 seconds, 1,536 total output tokens and one tool call. Memory and knowledge context are disabled by default; explicitly requesting either requires the additional, independently granted `context:assemble` scope.
- The paired route gives the orchestrator a registry containing only `text.echo`, a pure formatting helper with no external side effect. It does not expose the owner's general ToolRegistry, device tools, network tools, task creation, publishing, file access or arbitrary tool invocation.
- The run uses owner-scoped HUB memory/knowledge retrieval as untrusted evidence. The response includes source metadata but omits prompt traces, raw context passages and tool payloads. Audit records include only operation metadata and the paired client identity; the goal and retrieved content are not recorded.
- Local inference is required. There is no remote-provider fallback or implicit paid-provider selection on this route. Missing local inference fails closed.
- The owner must explicitly grant `agents:read` and/or `agents:run` through the authenticated HUB control plane. Existing paired clients do not inherit either scope automatically.


## Telegram ↔ EL_AGENT device bridge (E8)

- The existing EL_AGENT device identity, one-time pairing, heartbeat and leased-task protocol remain authoritative. EL_AI is only a scoped requester and never receives device bearer or refresh credentials.
- The new Telegram device routes are owner-scoped projections over the canonical HUB device registry and queue. They do not create a second device registry or a second execution worker.
- Device visibility requires both the paired Telegram client's `devices:read` scope and the owner's active `device.registry.read` grant. App-launch admission additionally requires `devices:run`, `device.app_launch`, and the selected device's exact `app.launch` scope.
- The first Telegram mutation is limited to fixed application aliases supported by the selected platform. No shell, arbitrary executable path, URL, screenshot, file access, keyboard/mouse control, or unrestricted device execution is exposed.
- Queue status is not proof of device execution. The device reports an outcome through its existing lease-fenced task API; an expired or ambiguous outcome remains unknown and is never automatically replayed.
- Existing pairings retain their current scopes. An owner must explicitly update the paired Telegram client's scopes and issue the separate HUB owner grants; no automatic privilege upgrade occurs.
