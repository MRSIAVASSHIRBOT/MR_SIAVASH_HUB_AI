# Telegram Integration Operations

## Deterministic goal preflight

The paired read-only `POST /integrations/telegram/agent/work-orders/analyze` endpoint (scope: `tasks:create`) exposes HUB's bounded `analyze_goal()` heuristic to EL_AI before model-based GPI/AWI planning. It returns complexity and modality signals, research/tool indicators, clarification flags, information-gap codes and reason codes. The response is private and non-cacheable. The endpoint invokes no model, creates no Task, executes no tool and changes no permission. Audit records contain aggregate analysis metadata only; the raw goal is not recorded. Heuristic signals are advisory and must not be interpreted as capability grants, policy decisions or proof that a goal is safe or complete.

## Durable Telegram GPI/AWI TaskPlan integration

The existing `POST /integrations/telegram/agent/plan-preview` remains a backward-compatible, ephemeral `telegram_agent_plan.v1` response. It is planning-only and is not a durable WorkOrder record.

For EL_AI TaskPlans that need durable Hub evidence linkage, use the versioned persistence flow:

- `POST /integrations/telegram/agent/plans` (scope: `tasks:create`) creates a short-lived encrypted WorkOrder/AWI plan record. The response uses `telegram_persisted_agent_plan.v1` and returns the opaque `hub_plan_id`, plan digest, WorkOrder revision/digest, expiry and the validated v1 plan projection. It creates no Tasks and grants no execution authority.
- `POST /integrations/telegram/agent/plans/{plan_id}/bindings` (scope: `tasks:create`) binds one already-submitted Telegram Task to its exact AWI step. The request contains only `el_ai_plan_id`, `step_id` and `task_id`. HUB decrypts and validates its owner/client-bound plan, then derives the canonical description, capabilities and criterion IDs itself. Exact retries are idempotent; rebinding a step or task differently returns a conflict.
- `GET /integrations/telegram/agent/plans/{plan_id}/bindings?el_ai_plan_id=...` (scope: `tasks:result`) provides a bounded reconciliation view for the exact paired client and EL_AI TaskPlan after an ambiguous network response. It returns the immutable HUB plan digest plus each bound task's description digest and criterion IDs; EL_AI must match these against its local TaskPlan before reading task results.
- `GET /integrations/telegram/agent/plans/{plan_id}/evidence?el_ai_plan_id=...` (scope: `tasks:result`) returns the server-derived execution-evidence snapshot for every persisted plan step. HUB revalidates the active encrypted plan, exact paired-client binding, task submission ownership, step/capability/criterion digest, task type and description digest before reading the WorkerEngine result. The response includes only terminal state, bounded attempt/timestamp metadata and a server-computed result digest; raw task output is never returned. EL_AI must validate the complete step set and exact local TaskPlan identity before using it.

A persisted binding proves only which task was submitted for which reviewed plan step. The execution-evidence endpoint can establish whether the exact WorkerEngine result envelope reached a verified terminal state; its digest provides traceability, not semantic validation of the result. Neither a successful Task nor complete step-execution coverage proves that the WorkOrder acceptance criteria or overall goal were satisfied. The contract therefore keeps `goal_satisfaction=not_evaluated`; semantic completion requires separate criterion-specific trusted verifiers. Plans that need clarification or research cannot accept task bindings.

The new flow uses the existing owner-scoped plan encryption key and Telegram client scope controls. Existing `plan-preview` consumers remain compatible; deployments must configure the existing workflow payload encryption key before enabling persistent plan creation.

## Local topology and trust boundary

Keep MR_SIAVASH_HUB_AI bound to loopback (default 127.0.0.1). A Telegram client, if intentionally enabled, must use an outbound connection to the local Hub. Do not expose the Hub port publicly, create a public tunnel, or route private Hub credentials through the public MR_SIAVASH_AI Gateway.

## Configuration and opt-in

- Keep HUB_INTEGRATION_ENABLED=false until the local Hub and a trusted OS credential-store backend are ready.
- Keep TELEGRAM_PUBLIC_ENABLED=false until public access is intentionally enabled.
- Keep HUB_API_BASE_URL=http://127.0.0.1:8000 for local operation.
- Keep HUB_ALLOW_REMOTE=false. Remote Hub hosting is a separate security decision and requires HTTPS plus explicit opt-in.
- Supply TELEGRAM_BOT_TOKEN and TELEGRAM_OWNER_IDS only through the local runtime environment or an approved secret manager. Never commit them or paste tokens into chat.
- The initial bot accepts private Telegram chats only; group and supergroup messages are rejected.
- EL_AI stores access and refresh credentials through the OS Keyring backend. If a trusted backend is unavailable, integration fails closed; do not replace it with plaintext files.

## Owner pairing and least privilege

1. Start the Hub locally and authenticate to its owner UI.
2. Start EL_AI with its local runtime configuration.
3. In the bot's private chat, run /pairinfo to obtain the Telegram numeric ID and stable EL_AI client UUID.
4. In the authenticated Hub UI, create a pairing challenge for those exact values.
5. Keep the default status:read scope unless another capability is needed.
6. Grant models:read only when the owner explicitly wants this paired bot to inspect configured model/provider descriptors. This is a separate read-only scope; it does not probe provider health, run inference, select a model, or grant tools:read/tasks:create.
7. Grant agents:read only when the owner explicitly wants this paired bot to inspect specialist metadata; grant agents:run separately only when bounded local-only Agent inference is required. Neither is included by default.
8. Grant tools:read only when the owner explicitly wants this paired bot to inspect the non-secret tool catalog. Consider tasks:read, tasks:create, memory:search, memory:write and video scopes separately based on the data/action each exposes. tools:read is catalog-only: it reveals registered tool names, descriptions, risk classes and permission requirements, but does not authorize or invoke a tool. memory:write is limited to explicit approval of one active memory entry; it does not permit deletion or content edits. Grant video:render only when the bot should submit bounded local FFmpeg renders from prepared owner-owned drafts. Grant video:cancel separately when render or pending-generation cancellation is needed.
9. Transfer the one-time code only to the intended private client channel. The code expires after five minutes and can be used once.
10. Review the paired-client list and revoke any client that is lost, replaced or no longer trusted.

The Hub API defaults to status-only access when the scopes field is omitted. Client-provided claims do not override Hub-side scope checks.

## Credential lifecycle

- Access tokens expire after 15 minutes.
- Refresh tokens expire after 30 days and are bound to the paired client and Telegram numeric ID.
- The Hub stores only SHA-256 token hashes.
- Owner revocation invalidates the paired client's access and refresh credentials.
- Raw tokens and pairing codes must never be logged, pasted into public channels or committed.

## Agent registry and bounded E7 execution

- `agents:read`: read the frozen server-defined specialist catalogue, profile digests and reviewed tool names. Internal instructions are never exposed; this does not authorize an Agent run.
- `agents:run`: run one bounded local-only Agent workflow, capped at 3 turns, 30 seconds, 1,536 total output tokens and one call to the pure `text.echo` helper. Memory and knowledge retrieval are disabled by default. A request that explicitly enables either requires the independently granted `context:assemble` scope; this route does not inherit it from `agents:run`. No external side effects, arbitrary tools, tasks, device control, publishing or remote provider fallback are available. The result is not persisted as a resumable task; only non-sensitive execution metadata is audited.

## API capabilities

- status:read: read minimal authenticated client status.
- tools:read: read a versioned, non-secret catalog of tools registered for the paired owner's Hub context. The response contains names, descriptions, risk classes, required permissions, external-side-effect classification and replay-safety metadata; it omits input/output schemas and does not authorize execution. Tool invocation remains a separate owner-authenticated operation with current permission grants and action-bound one-time approval where required.
- models:read: read a versioned catalog of configured model/provider descriptors, including provider/model IDs, declared capabilities, local/remote classification and priority. The response contains no API keys or secrets. It does not probe provider health, select or change a model, start inference, or grant tools:read/tasks:create.
- tasks:read: list only tasks attributed to the exact paired client; cross-client task history is not returned.
- tasks:create: submit bounded task requests through the Hub PolicyEngine. High-risk or unregistered task types remain waiting for owner approval.
- memory:search: search and inspect individual non-expired owner memory entries only when the owner explicitly grants this scope.
- memory:write: mark one explicitly selected, active owner memory entry as user-approved. This narrow write scope cannot create, rewrite or delete memory; existing clients do not gain it automatically.
- video:read: read the paired owner's bounded video-generation history, individual generation status, non-secret provider catalog, prepared storyboard-draft metadata and deterministic-render status. Provider job IDs, source paths, timeline bodies and private asset IDs are omitted.
- video:render: submit a saved, renderer-compatible owner-owned storyboard revision to the existing immutable-snapshot FFmpeg render queue. This is deterministic local rendering, not generative AI; it does not call a generation provider or transfer media to a remote service.
- video:cancel: cancel or request cancellation of owner-scoped local FFmpeg renders, and cancel only prepared or queued provider-generation jobs before provider submission. Active or ambiguous external provider work remains non-cancellable through this scope.

Agent execution is exposed only through the separate `agents:run` scope and is restricted to local inference, a 30-second/3-turn/1,536-token budget and the pure `text.echo` helper. Private memory/knowledge context is disabled by default and requires the additional `context:assemble` scope. The `agents:read` scope exposes frozen specialist metadata only. Neither scope grants task approval, device control, publishing, arbitrary tool invocation or access to the owner's general ToolRegistry. The new tools:read scope exposes catalog metadata only; it cannot call ToolRegistry.invoke or grant tasks:create, tool permissions or action approvals. The only write capability is the separately scoped, explicit approval marker on one active memory entry; it cannot edit or delete memory. Local render cancellation is limited to the paired owner's bounded FFmpeg job; external provider generation remains non-cancellable once active or ambiguous. Existing paired clients do not gain new memory or video scopes automatically; the owner must update the existing client scopes or issue a new pairing challenge with the exact scopes.

## Historical only — separate Cloudflare Edge + Local Bridge transport (inactive)

The dedicated `MR_SIAVASH_EL_IR_BOT` repository is developing a second transport path in [PR #2](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_IR_BOT/pull/2). Do not confuse this repository/transport with the older EL_AI client described above.

The proposed path is:

1. Telegram sends updates to the Cloudflare Worker webhook. The Worker validates Telegram's webhook secret and accepts private messages only from the configured owner ID.
2. The Worker stores bounded command jobs in D1. Command payloads are encrypted with AES-256-GCM; update IDs, replay nonces and job lease tokens are tracked separately.
3. A Local Bridge process on the owner's machine polls the Worker over outbound HTTPS. Requests are authenticated with HMAC-SHA256 over timestamp, nonce, method, path and body digest.
4. The Bridge calls only the loopback Hub API (`http://127.0.0.1:8000`) and stores Hub access/refresh credentials in the operating-system Keyring.
5. The Bridge submits a bounded reply to the Worker; the Worker validates the lease and sends the reply through Telegram.

The Worker must never call the local Hub directly. Do not create a public tunnel, expose the Hub port, or place Hub bearer credentials in D1, Worker variables, browser storage or Telegram messages. The historical Cloudflare Bridge compatibility transport does not authorize shell execution, arbitrary tools, Agent execution, task approval decisions, publishing or destructive operations. The canonical paired-client E7 API is separate and exposes only the bounded local-only Agent path described above through the explicit `agents:run` scope. Memory review is limited to read-only inspection unless the owner separately grants memory:write for one explicit approval marker.

### Historical provisioning notes — not an active rollout plan

- PR #2 is a separate, unmerged implementation under review; its CI status must be checked on the current head before merge.
- The Worker and D1 resources have been provisioned, but the absence of configured Worker secrets means the webhook path must fail closed.
- The bot PR #2 branch adds `GET /ready` to distinguish configuration readiness (HTTP 200/503) from the deployed Worker's existing `GET /health` liveness probe. The new readiness route is not live until that Worker revision is deployed; neither endpoint proves webhook registration, the local Bridge, Keyring, pairing or the full round trip.
- Telegram webhook registration, owner ID configuration, Worker secrets, Local Bridge OS Keyring verification, real Hub pairing and a full Telegram-to-Hub-to-Telegram round trip are still required.
- The webhook registration script refuses to replace a different existing webhook unless the operator explicitly confirms the migration. Preserve pending Telegram updates.
- Do not describe the bot as operational until the owner has completed provisioning and the end-to-end acceptance checks pass.

## Public website Gateway

EL_AI calls only the public MR_SIAVASH_AI assistant route. It sends the current public message only; it never forwards private Hub context, memory, task details, Telegram identifiers or Hub credentials. Public mode is disabled by default. The production Gateway currently has no Workers AI binding, so its assistant returns verified knowledge fallback rather than live model inference.

## Historical verification status — 2026-11-11 (superseded for portfolio scope by ADR-0051)

- Hub pairing API, owner-facing pairing/revocation controls, scoped authentication, task/memory routes and per-client task isolation are implemented on Hub main.
- Hub CI, Windows launcher validation, video integration and defensive scan passed on the commits associated with the pairing and task-isolation changes.
- EL_AI main contains the client-side Keyring credential store and explicit integration opt-in; its public Gateway client is implemented and CI-tested.
- The separate `MR_SIAVASH_EL_IR_BOT` PR #2 adds the Cloudflare Worker + encrypted D1 queue + outbound Local Bridge implementation; its latest CI and review status must be checked before merge.
- The new bot transport has not completed webhook registration, secret provisioning, owner-device Keyring verification, live Hub pairing or an end-to-end round trip. Worker deployment alone does not establish an operational Telegram bot.

Remote Hub hosting remains out of scope until its threat model, transport, access controls and deployment are separately reviewed.
