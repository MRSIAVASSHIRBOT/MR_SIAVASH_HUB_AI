# MR_SIAVASH_HUB_AI

> **Original project and author attribution: `MR_SIAVASH_IR_BOT`**  
> Copyright © 2026 MR_SIAVASH_IR_BOT. See [COPYRIGHT.md](COPYRIGHT.md) for attribution and license status. Preserve this attribution and do not misrepresent the original authorship when redistributing modified copies.


An integrated, modular AI workspace designed for local-first and hybrid execution.

## Product direction

**Governance audit:** [G0–G12 Implementation & Integration Audit](docs/governance/G0_G12_AUDIT_2026-11-29.md) · **Governance & portfolio:** [G0–G12 baseline](docs/GOVERNANCE_PRODUCT_STRATEGY_G0_G12.md) · [G10 Product Portfolio Catalogue](docs/product/PRODUCT_PORTFOLIO_CATALOG_G10.md) · [G11 Milestone Register](docs/management/PORTFOLIO_MILESTONE_REGISTER_G11.md) · [G6 Repository Baseline](docs/governance/REPOSITORY_BASELINE_G6.md) · [G7 Engineering Standards](docs/governance/ENGINEERING_STANDARDS_MATRIX_G7.md) · [G8 ADR Index](docs/architecture/ADR_INDEX.md) · [G9 Risk Register](docs/governance/ECOSYSTEM_RISK_DEPENDENCY_REGISTER.md)

**Pre-merge coordinated source/CI snapshot:** [2026-11-29 repository status and integration gates](docs/PROJECT_STATUS.md).
MR_SIAVASH_HUB_AI combines a shared intelligence core with specialist capabilities for agents, memory, workflows, developer assistance, content production, integrations, and defensive security.

The initial release is designed for one primary user while keeping clean boundaries for future multi-user support.
**Ecosystem goals:** [Canonical four-product goals and integration boundaries](docs/PROJECT_GOALS_ECOSYSTEM.md).

**Governance & delivery:** [G0–G12 baseline](docs/GOVERNANCE_PRODUCT_STRATEGY_G0_G12.md) · [ADR-0051](docs/architecture/decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md) · [ADR index](docs/architecture/ADR_INDEX.md) · [ADR template](docs/architecture/decisions/ADR_TEMPLATE.md) · [G12 readiness checklist](docs/governance/LEGAL_OPERATIONAL_READINESS_CHECKLIST.md) · [G9 risk register](docs/governance/ECOSYSTEM_RISK_DEPENDENCY_REGISTER.md) · [G11 delivery standard](docs/management/DELIVERY_MANAGEMENT_STANDARD.md) · [Work Order registry](docs/management/ECOSYSTEM_WORK_ORDERS.md) · [Work Order template](docs/management/WORK_ORDER_TEMPLATE.md).

**Product & requirements:** [G0/G1 product strategy](docs/product/PRODUCT_STRATEGY_G0_G1.md) · [FR/NFR requirements](docs/requirements/ECOSYSTEM_REQUIREMENTS.md) · [Use cases](docs/architecture/USE_CASE_CATALOG.md) · [Ownership RACI](docs/governance/OWNERSHIP_RACI.md).

**Technical roadmap:** [76-phase four-product inventory](docs/roadmap/FOUR_PRODUCT_TECHNICAL_PHASES.md).

**Foundation Model & AI Research Lab:** [ML0–ML17 research strategy](docs/research/FOUNDATION_MODEL_RESEARCH_STRATEGY_2026_2030.md) · [2026-11-29 implementation audit](docs/operations/ML0_ML17_IMPLEMENTATION_AUDIT_2026-11-29.md) · authenticated metadata API at `/ml-lab` (no training/download execution).



**Operational capabilities:** [AWI, GPI, CGI, PAIOS, gap detection, planning, self-evaluation, quality and security requirements](docs/OPERATIONAL_CAPABILITIES.md).

## Engineering principles
- **Local-first, hybrid-capable:** run feasible workloads locally and route heavier tasks to explicitly configured providers.
- **Modular monolith first:** maintain clear module contracts without introducing distributed-system overhead prematurely.
- **Secure by default:** least privilege, explicit tool grants, secret isolation, audit trails, and approval gates for sensitive actions.
- **Observable and recoverable:** jobs expose status, logs, cancellation, bounded retries, and recoverable checkpoints where appropriate.
- **Cost-aware:** prefer free and open-source components; external paid services remain opt-in.
- **Testable:** unit, integration, end-to-end, and security checks are part of the delivery process.

## Quick start
Requires Python 3.11 or newer.

On Windows, the recommended local launch path starts both the API and its separate pull-driven worker, creates a persistent local workflow-encryption key, and checks readiness:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\start-local.ps1
```

Open the operator UI at `http://127.0.0.1:8000/ui/` or the API docs at `http://127.0.0.1:8000/docs`. Stop the processes with `.\scripts\stop-local.ps1`. See [Windows local quick start](docs/operations/windows-quickstart.md) for requirements, security boundaries, and troubleshooting.

For manual development setup, create and activate a Python 3.11 virtual environment, run `python -m pip install -e ".[dev]"`, then start the API with `uvicorn mrhub.main:app --host 127.0.0.1 --port 8000`. Start the worker separately with `python -m mrhub.worker_service` when processing queued jobs. Durable agent workflows also require the same persistent `MRH_WORKFLOW_PAYLOAD_KEY` in both process environments; see the worker runbook.

OpenAPI documentation is available at `http://127.0.0.1:8000/docs`.

On first launch, initialize the local owner account from the same machine using `POST /auth/setup` with a unique password of at least 14 characters. Then call `POST /auth/login`; send the returned bearer token in the `Authorization` header for protected endpoints. Sessions expire after 12 hours by default and can be revoked with `POST /auth/logout`. Login attempts are throttled after five failed attempts per client address within five minutes; successful login clears that address's failure counter. Authentication responses are marked non-cacheable. This in-process throttle is suitable for the single-process local runtime; multi-worker deployments need a shared limiter and correctly configured trusted proxy handling. The setup endpoint is loopback-only and becomes permanently unavailable after the owner account is created.

`GET /health`, `POST /auth/setup`, and `POST /auth/login` are public (setup is restricted to loopback). Task, job, policy, and model endpoints require a valid session. `POST /tasks/{task_id}/approval` records a one-time owner-authenticated approval or rejection bound to a SHA-256 fingerprint of task identity, type, risk class, and description; the decision and task transition are persisted together. `GET /tasks/{task_id}/approval` retrieves the decision. Rejected tasks enter a terminal state. Initial protected endpoints also include `POST /tasks`, `GET /tasks`, `GET /tasks/{task_id}`, `POST /jobs/{task_id}/cancel`, `POST /policy/evaluate`, `GET /models`, and `POST /models/select`.

## Zero-cost operating mode

The supported zero-monthly-cost deployment is the local-first runtime. Run the API and pull worker on an owned computer using the Windows quick-start scripts above. Keep the SQLite database, workflow-encryption key, media, and backups on local storage. Back up the database and encryption key together; losing the key makes encrypted queued workflow payloads unrecoverable.

The Render blueprint in `render.yaml` is an optional paid deployment profile, not part of the zero-cost mode. It deliberately requests a Starter instance and a persistent disk because the current SQLite-first runtime requires durable storage. Do not deploy that blueprint when the budget is zero. Do not replace its persistent disk with ephemeral storage or move the production SQLite database to `/tmp`: doing so would risk losing workflow state and user data on restart or redeploy.

For a zero-cost setup:
- Use the local Windows runtime as the authoritative control plane and data store.
- Keep Ollama optional and use only models that fit the available hardware; the application must remain usable with the deterministic test provider when no local model is configured.
- Treat GitHub Pages and Cloudflare free services as optional public presentation or edge entry points only, subject to their current free-tier limits. Never make them the sole copy of user data, secrets, workflow state, or backups.
- Disable paid model providers and automatic cloud fallback. A provider outage must not cause credentials or data to be sent to another provider.
- Keep external publishing, device-control actions, destructive operations, and other high-impact tasks behind explicit policy and owner approval.
- Verify actual quotas and account eligibility before enabling any external free-tier integration. A free tier is not a guarantee of permanent availability or zero overage.

The zero-cost mode does not claim 24/7 public availability: the local control plane is reachable only while the host is running and network access is configured. Public remote access requires a separately reviewed, free-tier-compatible edge design and must not expose the local API directly.

## Model provider interface

Provider adapters implement a typed contract for model metadata, request/response validation, health status, and generation. A registry resolves the selected provider/model pair; the router performs capability matching and refuses silent local-to-cloud fallback. Provider errors expose stable reason codes rather than request contents or credentials.

The deterministic `stub-text-v1` remains available for tests. A real local Ollama adapter is available but disabled by default. To opt in, install Ollama and a model separately, then set `MRH_LOCAL_INFERENCE_ENABLED=true`, `MRH_LOCAL_INFERENCE_MODEL=<installed-model-name>`, and optionally `MRH_LOCAL_INFERENCE_BASE_URL=http://127.0.0.1:11434`. The adapter accepts only plain HTTP loopback URLs, disables redirects and environment proxies, applies a finite timeout, bounds output tokens, and returns sanitized errors. The authenticated `POST /models/generate` endpoint is unavailable until local inference is explicitly enabled and a model is configured. A failed local request never falls back to cloud. No model is downloaded and no process is launched automatically. Moonshot Kimi K3.1 Pro remains a separate, disabled-by-default remote adapter with explicit invocation and no implicit fallback. Kimi currently exposes bounded single-turn text and one-image analysis endpoints; full 1M-token context, video input, multi-turn preserved reasoning, and tool execution remain unimplemented. See `docs/operations/kimi-k31-pro.md`.

The authenticated GPI/AWI planning endpoint converts a goal into a validated work order and dependency-aware plan without executing tools or changing permissions. See [GPI/AWI planning API](docs/operations/gpi-awi-planning.md) for its request contract, safety boundaries, provider behavior, and error responses.

Run tests:

```powershell
pytest
```

## Local hardware diagnostics

A read-only, standard-library host report is available for local model planning. From the repository root, run `python -m mrhub.diagnostics.hardware` in the configured project environment. See `docs/operations/hardware-diagnostics.md` for scope and limitations. The report is printed locally and is not uploaded.

## Initial capability domains
1. AI Core and Model Router
2. Agent Orchestrator
3. Memory and Retrieval
4. Workflow and Job Engine
5. Tool and Plugin Registry
6. NEXUS Developer Agent
7. Social Automation and Telegram Integration
8. Video Engine
9. Discovery and Research
10. Defensive Cybersecurity Lab
11. Developer Console

These are product domains, not separate competing backends. Shared infrastructure is implemented once and exposed through stable interfaces.

## Safety and trust boundaries
The platform is intended for legitimate personal productivity, software development, content creation, and defensive/authorized security work. It will not include credential theft, phishing kits, covert tracking, malware or payload generation, unauthorized access, or evasion features.

External publishing, spending, destructive operations, access to sensitive data, and other high-impact actions require explicit policy checks and, where configured, user approval.

## Current status
The repository now contains a modular FastAPI/SQLite control plane, owner authentication, policy and approval gates, structured audit events, a typed model registry, local memory and source-backed knowledge APIs, content drafts, and owner-scoped local media assets with bounded FFmpeg processing. The Job and Workflow Engine supports durable task state, idempotency, checkpoints, lease/fencing checks, interrupted-step recovery, safe resume, cancellation, and a separate pull-driven worker. Both initial workflow execution and resume execution are worker-owned; HTTP requests validate and enqueue rather than executing workflow steps.

The deterministic stub is available for tests. Ollama local inference and Moonshot Kimi inference remain separate opt-in providers and are disabled by default; neither silently falls back to another provider. The worker is started explicitly as a separate process. This is not yet a claim of production-grade distributed-worker high availability or forced interruption of synchronous handlers. Arbitrary shell execution, arbitrary code execution, and external social publishing remain disabled.


## Durable agent workflow execution

Workflow submission is asynchronous. POST /agent/workflows validates the request, stores only a digest plus a separately encrypted execution envelope, and returns the queued workflow/job identifiers. The worker decrypts the envelope only when the canonical worker lease is held; authentication failure, an absent key, or a mismatched owner/resource binding fails closed.

1. Install the project and dependencies: `python -m pip install -e .`
2. On Windows, create the local settings file once: `Copy-Item .env.example .env`. Generate a fresh workflow key and append it without printing it to the console:
   ```powershell
   $payloadKey = py -3.11 -c "import secrets,base64; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"
   Add-Content -Path .env -Value "MRH_WORKFLOW_PAYLOAD_KEY=$payloadKey"
   Remove-Variable payloadKey
   ```
   `MRH_WORKFLOW_PAYLOAD_KEY` is loaded through the same settings system as the other `MRH_` values, so both the API and worker read the same `.env` file. The file is git-ignored. For non-Windows deployments, use the deployment secret manager or process environment instead.
3. Keep the key stable across API/worker restarts and back it up securely. Do not commit it, reuse the test key, or rotate it without a migration plan for queued payloads. Losing the key makes encrypted queued requests/results unreadable.
4. Start the API process as usual, then start a worker in a separate process from the repository root:
   `python -m mrhub.worker_service`
5. Poll GET /agent/workflows/{workflow_id} for durable state. The API does not silently start a worker; the separate process is an explicit operational choice.
6. Open `http://127.0.0.1:8000/ui/` for the authenticated operator console. It displays queue metrics and owner-scoped workflow history, and provides explicit cancellation, safe-resume enqueueing, and externally verified outcome reconciliation.

Workflow resume is asynchronous too: POST /agent/workflows/{workflow_id}/resume validates the original request and enqueues the existing job. Only the pull worker executes resumed steps under its lease and fencing token. The original request must be supplied again because plaintext inputs are not stored in workflow history. A resume request never runs tools inside the HTTP process. The console can inspect the resume decision before enqueueing.

The encrypted envelope is bound with authenticated associated data to the workflow ID, task ID, and owner ID. Raw request/tool inputs are not written to workflow history or logs. External-side-effect steps must not be blindly replayed after an ambiguous outcome.


## Documentation
- `docs/architecture/overview.md` — system architecture
- `docs/architecture/module-boundaries.md` — module ownership and contracts
- `docs/security/threat-model.md` — trust boundaries and security controls
- `docs/roadmap/implementation-plan.md` — staged delivery plan

## License
License selection is pending. No license grant should be inferred until a license file is added.


## Model resource planning

A conservative RAM-fit estimator is available in `mrhub.diagnostics.resource_advisor`. It consumes the read-only hardware report and an explicit model profile, reserves system memory, reports uncertainty, and never starts inference. See `docs/operations/model-resource-advisor.md`.


A static, local model-profile registry is available through the authenticated `GET /models/profiles` endpoint. Its sample entries are explicitly unverified estimates, not model compatibility guarantees. See `docs/operations/model-profiles.md`.

The initial owner-scoped memory API supports explicit private notes, SQLite FTS5 lexical search, update/delete, expiry, and owner-only JSON export. It is not automatically injected into agent context. See `docs/operations/memory.md`.

The source-backed knowledge API accepts bounded user-submitted text, stores source provenance, chunks documents for SQLite FTS5 retrieval, and returns citation references. It never fetches supplied URLs and is not automatically injected into agent context. See `docs/operations/knowledge.md`.


The self-hosted RTL operator dashboard is served at `/ui/`; it provides status, task and Job Engine metrics, owner-scoped Workflow history, step inspection, cancellation, safe-resume enqueueing, external-outcome reconciliation, provider, memory, knowledge, content-draft, and explicit model-inference controls without external web assets. See `docs/operations/operator-ui.md`.

The content draft API provides owner-scoped draft/version management, deduplication, explicit approval/revocation, archive/restore, and audit events. It does not publish externally. See `docs/operations/content-drafts.md`.


## Verified integration status — 2026-11-02

- Instagram Graph API image publishing is implemented as an explicit opt-in adapter.
- Approved Instagram drafts can reference owner-scoped JPEG/PNG assets. The pull-driven dispatcher generates a short-lived HMAC-signed HTTPS media URL instead of passing a local filesystem path.
- Public media delivery is disabled until `MRH_PUBLIC_MEDIA_BASE_URL` and `MRH_PUBLIC_MEDIA_SIGNING_KEY` are configured. Instagram publishing additionally requires valid professional-account credentials and permissions.
- CI verifies the signed URL generation, expiry/signature handling, and scheduled dispatcher handoff using test doubles. It does not verify public network reachability or publish to a real Instagram account.
- External reachability, edge rate limiting, and a controlled live-account acceptance test remain deployment gates. Production publishing must not be described as end-to-end verified until those gates pass.


## Defensive Python static analysis

Bandit runs a report-only scan of the application package on pull requests, pushes to `main`, and a weekly schedule. It complements (and does not replace) NEXUS static checks, Ruff, tests, and dependency auditing. See `docs/security/bandit.md` for scope and operational guidance.


## Optional MCP tool interoperability

The optional MCP bridge exposes the canonical Hub tool registry to compatible MCP hosts through a separate, loopback-only Streamable HTTP process. It is disabled by default and does not start with the API or worker.

Install and run it with:

```powershell
python -m pip install -e ".[mcp]"
$env:MRH_MCP_ENABLED = "true"
$env:MRH_MCP_HOST = "127.0.0.1"
$env:MRH_MCP_PORT = "8765"
mrhub-mcp
```

The endpoint is `http://127.0.0.1:8765/mcp`. The bridge exposes `hub.list_tools` and `hub.invoke_tool`; every invocation goes through the existing Hub registry and policy engine without implicit permission grants. It currently exposes only registered built-in tools (initially the deterministic `text.echo`). It does not launch stdio subprocesses or connect to arbitrary MCP servers. See [MCP Tool Bridge](docs/integrations/mcp-tool-bridge.md) for security boundaries and validation.

## Engineering governance

The repository's continuous execution, evidence-based reporting, pull-request integration, quality gates, and owner-controlled action standard is documented in [Continuous Execution and Engineering Governance](docs/management/CONTINUOUS_EXECUTION_STANDARD.md).

## Personal device task dispatch — merged Hub API; companion acceptance pending

The Hub-owned device-task API on `main` provides a narrow task contract for paired devices. It supports only allow-listed application launch and explicitly owner-confirmed near-term screenshot capture (maximum five-minute scheduling horizon and 300-second TTL). Every request is owner-scoped, bound to a paired device and exact granted scope, idempotent, scheduled with a bounded expiry/runtime, and recorded in the audit log.

- Owner API: `POST /devices/{device_id}/tasks`, `GET /devices/{device_id}/tasks`, `GET /devices/{device_id}/tasks/{task_id}`, and `DELETE /devices/{device_id}/tasks/{task_id}`.
- Device API: `POST /devices/tasks/claim` and `POST /devices/tasks/{task_id}/complete`.
- The device receives one short-lived claim lease. Only a hash is persisted; an expired lease becomes `unknown_outcome` and is never replayed automatically.
- Completion is recorded as a device-reported result, not independent proof: `reported_succeeded` / `reported_failed`, with `outcome_verified=false`.
- Queue size is bounded per device. Queued work can be cancelled; claimed work cannot be represented as safely cancelled. Device revocation cancels queued tasks and fences claimed tasks as unknown outcome.
- Arbitrary shell commands, caller-provided executable paths, URLs, unrestricted file access, keystroke capture, and model-authored executable payloads are not supported.

The base Hub device-task API and owner-authorized Agent tool registry are on `main`. EL_AGENT's Windows companion includes the supervised task consumer and bounded claim/complete flow; pairing remains heartbeat-only by default, while `app.launch` and `screen.capture` require separate owner grants. Source-level tests and CI do not establish live acceptance: HUB Staging pairing, scope grant/revocation/expiry checks, task outcome reconciliation, and physical Windows/Android acceptance remain open. No production device-control deployment is claimed.

## Model-driven device tools — owner-authorized, time-limited

The Agent tool registry exposes two device tools only inside an authenticated owner's context:

- `device.registry.list` requires the owner's `device.registry.read` grant. It returns that owner's paired-device metadata and granted scopes, never access or refresh credentials.
- `device.app_launch.submit` requires both `device.registry.read` and `device.app_launch` owner grants, plus the selected paired device's exact `app.launch` scope. It queues only an allow-listed app alias; it does not claim that an app was opened.
- Owner grants use the existing grant API: `PUT /tools/grants/device.registry.read` and `PUT /tools/grants/device.app_launch`, each with `expires_in_seconds` from 60 to 86,400. Use `GET /tools/grants` to inspect and `DELETE /tools/grants/{permission}` to revoke.
- Device-side scope is separate from the owner's Hub permission. The device must have been paired with `app.launch`; an owner grant cannot manufacture a missing device scope.
- The tool applies platform-specific aliases: Windows supports the five existing fixed aliases; Android supports only ChatGPT and browser. No arbitrary commands, executable paths, URLs, screenshots, file access, shell or browser form submission are exposed to the model.
- Direct and durable Agent runs both read the active owner grants at each tool decision, so expiry or revocation during inference is enforced before action dispatch.

The owner-authorized Agent tool integration is merged into Hub `main` as PR #465 (`4d737b2`). This confirms source integration only: the Hub Staging Worker has not been verified as deployed, and no physical device has completed a live task round-trip.

## Cloud deployment

A single-instance Render deployment blueprint is available in `render.yaml`. It uses a persistent disk because the current runtime stores state in SQLite and runs the API and pull worker together. Review the plan and disk charges before deployment; see [Render deployment](docs/operations/render-deployment.md) for the one-time remote owner bootstrap and operational constraints.


## Infrastructure Program (INF0-INF16)

The INF0-INF16 program defines the infrastructure strategy, local/cloud/hybrid compute, deployment, data, networking, resilience, observability, capacity and evolution gates. See [the execution program](docs/infrastructure/INFRASTRUCTURE_PROGRAM_INF0_INF16.md) and its [machine-readable acceptance matrix](docs/infrastructure/INFRASTRUCTURE_ACCEPTANCE_MATRIX.json).


## Website Gateway integration

See [the public-query connector runbook](docs/integrations/website-gateway-public-query-connector.md). This integration is disabled by default, outbound-only, and limited to explicit-consent public questions. It never exposes HUB or reads private memory, files, tasks, conversations, approvals, or tools.
