# Infrastructure Program — INF0 to INF16

- **Program ID:** INFRASTRUCTURE_PROGRAM
- **Version:** 1.0.0
- **Baseline inspected:** 2026-11-29
- **Source baseline:** HUB main commit 479d5e26f4287638ddee349e2fff95c4bf0ad033
- **Owner:** MR_SIAVASH_HUB_AI for shared control-plane infrastructure; each product retains ownership of its deployable runtime.
- **Status:** Operational program definition; implementation and environment acceptance are tracked phase by phase.
- **Authority:** Operational refinement of the INF horizontal workstream proposed in Ecosystem Blueprint V6.1. This document supplements, and does not silently replace, accepted ADRs, product boundaries, release policy, or the compact technical roadmap.

> **Completion rule:** A phase is not complete because a document, configuration file, source module, or green CI run exists. Completion requires the stated implementation, tests, dependent-consumer checks, operational evidence, owner approval where required, and a recorded acceptance decision. No live cloud, GPU, training, distributed-compute, or production environment is claimed by this baseline.

## 1. Executive strategy

Infrastructure must grow in response to measured workloads and explicit service requirements. The initial target is a dependable local-first system with reproducible development, isolated tests, verified backups, bounded compute, observable workers, and an optional hybrid path. The system must not buy hardware, provision paid services, introduce distributed-system complexity, or expose a private control plane merely to make an architecture diagram look impressive.

The program has four horizons:

1. **Reliable single-host foundation:** local development, CI, local inference, durable storage, recovery, and operator visibility.
2. **Controlled hybrid operation:** isolated staging, explicitly selected remote providers, protected ingress, measured capacity, and cost controls.
3. **Evidence-led production:** tested availability objectives, backup and restore exercises, security review, incident procedures, and an approved operating budget.
4. **Scale-out and research capacity:** additional workers, accelerators, training clusters, object storage, regions, and high availability only after measured bottlenecks and an accountable operating model justify them.

The product is currently a single-owner, local-first modular monolith. Its API, worker, SQLite database, asset store, model adapters, and operator UI are separate logical responsibilities, not a mandate to deploy every component as a separate service.

## 2. Non-negotiable architecture principles

- **Measure before buying:** collect workload shape, queue depth, latency percentiles, memory/CPU use, storage growth, provider usage, and availability needs before selecting hardware or cloud capacity.
- **Local-first, hybrid by explicit choice:** a local request remains local. Provider failure must never trigger silent cloud fallback or transmit private data to a new provider.
- **Modular monolith before microservices:** preserve module contracts and the database-backed worker model while the single-host topology is sufficient.
- **No SQLite multi-writer scaling:** do not run horizontally scaled API/worker replicas against one SQLite file. A scale-out transition requires a separately designed transactional database, queue/lease coordination, migration, and recovery plan.
- **Secrets are not data backups:** database, media, workflow-encryption keys, provider credentials, and signing keys have distinct storage, access, rotation, and recovery procedures.
- **Failure is explicit:** timeouts, retries, concurrency, resource budgets, cancellation, leases, and unknown external outcomes remain bounded and visible.
- **No public control-plane exposure by accident:** keep local services loopback-bound. Public access requires an independently reviewed authenticated gateway, ingress controls, TLS, rate limits, and an explicit data-flow policy.
- **Free tier is not a reliability contract:** quotas, suspension, egress, retention, and pricing must be verified at the time of use. A free service is not a guaranteed backup or 24/7 host.
- **Reversible before irreversible:** infrastructure changes need a rollback path, a tested backup, and a stop condition. Production database migrations remain forward-only unless a specific migration supplies a verified safe rollback.
- **Evidence over labels:** statuses distinguish source evidence from live environment acceptance.

## 3. Current topology and target deployment profiles

### 3.1 Current logical topology

| Plane | Current responsibility | Current implementation direction |
|---|---|---|
| Control plane | Authentication, policy, configuration, API, provider registry, task lifecycle | FastAPI modular monolith |
| Execution plane | Durable jobs, workflows, model calls, registered tools, bounded media processing | Separate pull-driven worker and explicit adapters |
| Data plane | Relational state, memory/knowledge, audit, media assets, encrypted workflow payloads | SQLite, local asset storage, FTS5, explicit manifests |
| Presentation plane | Owner operator console and optional public presentation | Self-hosted local UI; public website/Gateway remains separate |

The Hub owns private state, policy, approvals, audit, and canonical shared contracts. EL_AI owns its Telegram-facing conversational runtime and consumes scoped Hub APIs. EL_AGENT owns local device execution. MR_SIAVASH_AI owns public website and public Gateway responsibilities. These products must not share a database or inherit ambient trust.

### 3.2 Deployment profiles

| Profile | Purpose | State and trust boundary | Current disposition |
|---|---|---|---|
| Local development | Build and debug on the owner's machine | Local database, local secrets file, loopback API; separate API and worker processes | Available; clean-install reproducibility remains to be accepted |
| Automated test / CI | Deterministic unit, integration, security, and platform checks | Ephemeral test data, test-only keys, mocked external services; no production credentials | Available in repository workflows; exact-head CI evidence is required per change |
| Staging | Validate integrated deployment topology using synthetic or sanitized data | Separate account/resources/secrets from production; no production data by default | Not established as a currently accepted live environment |
| Production candidate | Controlled owner-approved service for external availability | Durable storage, protected secrets, ingress review, tested backup/restore, monitoring, budget and rollback | A paid Render blueprint exists; provisioning and production acceptance are not authorized or claimed |
| Distributed / accelerator / training | Scale-out execution or research workloads | Independently isolated compute, data governance, workload identity, quotas, and reproducibility | Future gated topology; no measured need has been established |

### 3.3 Deployment gates

A deployment profile may advance only when all prerequisites for the next profile are met.

- Local to CI requires deterministic tests and isolation from real external accounts.
- CI to Staging requires an isolated environment, sanitized data, deployment/rollback instructions, protected secrets, and a repeatable smoke test.
- Staging to Production requires owner approval, current cost review, threat-model review, backup plus restore evidence, measured capacity, operational ownership, incident response, and exact-release CI evidence.
- Single-host to distributed requires measured saturation or availability constraints that cannot reasonably be solved by tuning the current architecture, plus a database/queue migration design and a concurrency/recovery test plan.
- Any purchase or paid provisioning requires a separate explicit cost decision. This program does not authorize it.

## 4. INF0–INF16 phase inventory

The machine-readable companion registry is the file INFRASTRUCTURE_ACCEPTANCE_MATRIX.json. It is the consistency-checked phase inventory for this program.

### INF0 — Infrastructure Strategy

**Purpose:** define the operating model, deployment horizons, workloads, service objectives, trust boundaries, and decision authority.

**Existing foundation:** local-first architecture, four-product ownership, cost-aware principles, and the proposed V6.1 infrastructure workstream.

**Remaining work:** approve measurable workload profiles and service objectives; name operational ownership; distinguish personal development, test, staging, production, and future research capacity.

**Exit criteria:** an owner-reviewed infrastructure strategy records workload classes, data classification, availability and recovery objectives, capacity assumptions with confidence levels, risk acceptance, financing boundaries, decision records, and review triggers.

**Dependencies:** none. Feeds every INF phase.

### INF1 — Development Infrastructure

**Purpose:** make local development reproducible, inspectable, and safe.

**Existing foundation:** Python 3.11+, Windows local launch scripts, separate API and worker processes, local settings, hardware diagnostics, pytest, Ruff, and a deterministic provider for tests.

**Remaining work:** introduce reviewed dependency locks or an equivalent reproducible installation process; test clean Windows/Linux environments; define supported toolchain versions and local developer-state reset procedures.

**Exit criteria:** a clean machine can install the pinned dependency set, run unit tests, start API and worker separately, pass readiness, and follow documented reset/recovery steps without a developer-specific hidden prerequisite.

**Dependencies:** INF0.

### INF2 — Testing and Staging Infrastructure

**Purpose:** separate deterministic verification from integrated deployment acceptance.

**Existing foundation:** automated test suites, Python version/platform CI, security scanning, integration tests, and test fixtures.

**Remaining work:** define and provision an isolated staging topology only when needed; separate its credentials and database from production; use synthetic or sanitized fixtures; add deployment smoke, migration, rollback, and worker-restart acceptance.

**Exit criteria:** CI remains deterministic; staging is independently addressable and isolated; deployment, smoke test, migration, backup, restore, and rollback evidence is attached to an exact commit.

**Dependencies:** INF1, INF10, INF13, INF14.

### INF3 — Production Infrastructure

**Purpose:** provide a controlled and supportable production runtime when the product has a real availability requirement.

**Existing foundation:** optional single-instance Render blueprint with persistent storage, a combined API/worker process model, readiness checks, and explicit secret configuration.

**Remaining work:** owner cost approval; live account configuration review; ingress and secret review; operational runbook; backup/restore proof; capacity and monitoring acceptance; a tested rollback path.

**Exit criteria:** an owner-approved release runs the exact reviewed commit in the intended environment; API, worker, data, and external integrations pass the acceptance plan; spending, service ownership, incident response, and rollback are documented.

**Dependencies:** INF0, INF2, INF10, INF11, INF13, INF14, INF15. This phase has an owner/environment gate and cannot be closed by source changes alone.

### INF4 — Local Compute Infrastructure

**Purpose:** operate local CPU, memory, disk, optional GPU, and local inference without destabilizing the host.

**Existing foundation:** read-only hardware diagnostics, RAM-fit resource advisor, model-profile registry, optional Ollama adapter, finite request timeouts, output budgets, and explicit local-only routing.

**Remaining work:** capture representative CPU/RAM/disk measurements during real approved workloads; expose trustworthy GPU VRAM and compute capability where the host supports it; define thermal and concurrency guardrails; validate model profiles against exact model versions and quantizations.

**Exit criteria:** documented host inventory and workload measurements exist; local model selection uses verified resource data; missing GPU data fails closed; inference never silently starts, downloads models, or switches to a remote provider.

**Dependencies:** INF0, INF1, INF9, INF14, INF15.

### INF5 — Cloud and Hybrid Infrastructure

**Purpose:** make remote compute and public edge services explicit, isolated, observable, and cost-aware.

**Existing foundation:** separate local and remote provider adapters, opt-in remote inference, no silent local-to-cloud fallback, and optional external deployment/presentation profiles.

**Remaining work:** decide which workloads may leave the local environment; record data categories, provider terms, retention, region, cost, and fallback behavior; verify ingress, egress, private networking, service identity, and secret isolation before using live resources.

**Exit criteria:** every remote route has an explicit owner-approved use case, data classification, provider/model allow-list, bounded request and spend policy, timeout, sanitized failure behavior, and a tested opt-out path.

**Dependencies:** INF0, INF2, INF9, INF11, INF14, INF15.

### INF6 — GPU and Accelerator Strategy

**Purpose:** select accelerators from validated workload needs rather than marketing specifications.

**Existing foundation:** safe diagnostics can identify some adapter names; current reporting does not establish reliable dedicated VRAM or compute capability on every host.

**Remaining work:** implement and validate platform-specific read-only probes; build exact device/driver/runtime compatibility evidence; benchmark the target model, precision, batch, and context settings; compare owned hardware, rental, and hosted alternatives including total cost.

**Exit criteria:** workload-specific benchmark and compatibility evidence demonstrate a GPU/accelerator bottleneck and a measurable benefit. Driver, VRAM, thermal, power, security, utilization, and failure recovery are documented before purchase or provisioning.

**Dependencies:** INF0, INF4, INF9, INF12, INF15. No GPU purchase or paid accelerator provisioning is authorized by this phase definition.

### INF7 — Distributed Compute

**Purpose:** distribute independent jobs across hosts only when there is a demonstrated throughput, isolation, or availability need.

**Existing foundation:** durable database-backed jobs, a pull-driven worker, bounded concurrency, leases, fencing, idempotency, checkpoints, retries, cancellation, and recovery.

**Remaining work:** establish saturation evidence; select a shared transactional database and broker/queue contract; define worker identity, leases, fencing, poison-job handling, backpressure, fairness, network partitions, and recovery; test duplicate delivery and worker loss.

**Exit criteria:** multi-worker tests prove no unsafe duplicate side effects, lease/fencing correctness, bounded retries, fairness, recovery, and operational visibility under failure. Migration and data consistency are tested before any horizontal scale-out.

**Dependencies:** INF2, INF3, INF10, INF11, INF13, INF14, INF15. Until then, keep the modular monolith and single-host SQLite topology.

### INF8 — Model Training Infrastructure

**Purpose:** establish reproducible training or fine-tuning capacity only when a concrete research workload justifies it.

**Existing foundation:** model-provider and local inference abstractions; no accepted dedicated training cluster or training pipeline is established by the inspected baseline.

**Remaining work:** define research hypotheses, dataset rights and provenance, privacy/retention, data preparation, experiment tracking, deterministic configurations, checkpoint storage, evaluation sets, accelerator needs, and cost limits.

**Exit criteria:** an approved experiment has lawful data provenance, reproducible code/configuration, a bounded compute budget, isolated execution, checkpoint recovery, evaluation against a fixed baseline, and a model release/provenance path.

**Dependencies:** INF0, INF6, INF10, INF12, INF13, INF14, INF15, plus approved research governance. Training is not a prerequisite for using existing models.

### INF9 — Inference Infrastructure

**Purpose:** serve local and remote model requests with predictable latency, resource use, privacy, and failure handling.

**Existing foundation:** typed model registry and adapters, deterministic test provider, optional Ollama, separate explicit remote adapter, local-only no-fallback enforcement, provider quotas, output limits, and shared agent execution budgets.

**Remaining work:** benchmark end-to-end time-to-first-token and completion latency for representative prompts; measure tokens/second, peak RAM/VRAM, queue time, errors, and per-provider usage; compare routing behavior under contention; document model warm/cold start and context effects.

**Exit criteria:** provider/model capability is versioned; resource requirements are based on measurements; per-request and aggregate quotas are enforced; private/local requests remain local; outages and quota exhaustion return stable safe errors; no unapproved provider is contacted.

**Dependencies:** INF4, INF5, INF6 when GPU workloads are involved, INF10, INF14, INF15.

### INF10 — Storage and Data Infrastructure

**Purpose:** keep application state, media, logs, model artifacts, and backups durable, bounded, private, and recoverable.

**Existing foundation:** SQLite with versioned migrations and checksums, local asset storage, owner-scoped memory/knowledge, and separate database/media backup and verification commands.

**Remaining work:** measure database and asset growth; define retention and deletion policies per data class; set explicit storage quotas and warning thresholds; verify filesystem permissions and encryption-at-rest requirements for each deployment; evaluate object storage or PostgreSQL only from measured need.

**Exit criteria:** every data class has an owner, location, access model, retention period, size bound, backup coverage, restore method, and deletion proof. Migration and storage-capacity tests cover expected growth.

**Dependencies:** INF0, INF1, INF13, INF14, INF15.

### INF11 — Networking and Connectivity

**Purpose:** keep internal services, product-to-product calls, provider traffic, and public ingress separated and authenticated.

**Existing foundation:** loopback-first local runtime, typed HTTP adapters, explicit outbound provider configuration, scoped Hub contracts, request/correlation identifiers, and a separate public website Gateway boundary.

**Remaining work:** document ingress/egress flows and allowed destinations; define TLS and certificate handling for every remote hop; define DNS, firewall, proxy, trusted-header, rate-limit, and network timeout policy; validate private-network service identity and prevent credential forwarding to untrusted hosts.

**Exit criteria:** network/data-flow diagrams and allow-lists are reviewed; every service authenticates its peer; public traffic cannot reach private Hub routes or credentials; failure, timeout, redirect, DNS, and proxy behavior are covered by tests.

**Dependencies:** INF0, INF2, INF3, INF5, INF7 when distributed, INF14.

### INF12 — Energy and Capacity Efficiency

**Purpose:** control energy, heat, and idle resource waste without weakening reliability or safety.

**Existing foundation:** bounded requests, concurrency, output budgets, optional local inference, and cost-aware provider selection.

**Remaining work:** define the measurements available on supported hosts; measure idle versus active power where hardware and tools expose reliable data; track thermal throttling and utilization; identify workloads suitable for batching, scheduling, or lower-cost execution.

**Exit criteria:** efficiency changes are supported by repeatable measurements and do not violate latency, reliability, data residency, or quality requirements. Unknown power/thermal metrics are reported as unknown, never estimated as facts.

**Dependencies:** INF4, INF6, INF9, INF14, INF15. No energy-related hardware purchase is implied.

### INF13 — Backup and Disaster Recovery

**Purpose:** recover a coherent application state after data corruption, host loss, key loss, or deployment failure.

**Existing foundation:** explicit SQLite backup/restore, checksum and quick-check verification, separate registered-media backup/restore, and documented separation of database, media, and secret/key material. A disposable end-to-end regression exercises the SQLite and media backup/restore helpers together, then verifies application startup, owner login, asset listing, and byte-for-byte authenticated download.

**Remaining work:** define recovery point and recovery time objectives; schedule protected and isolated copies; verify workflow-key decryption and required configuration during recovery; verify worker readiness and measure recovery time; run the drill on the target host; define incident ownership and recovery evidence.

**Exit criteria:** a documented drill restores a consistent database and media snapshot, decrypts an expected queued workflow payload with the restored key, starts API and worker, passes integrity/readiness checks, and records measured recovery time. A backup that has not been restored is not an accepted recovery capability.

**Dependencies:** INF0, INF2, INF10, INF11, INF14.

### INF14 — Infrastructure Observability

**Purpose:** let an operator understand availability, resource pressure, queue health, provider health, and failures across the full request path.

**Existing foundation:** health/readiness endpoints, worker heartbeat/readiness, request metrics, structured audit events, job status, provider health probes, and operator UI.

**Remaining work:** propagate a trace/correlation context across API, worker, workflow steps, providers, and external adapters; establish log redaction review; define service-level indicators and thresholds from measured behavior; add alert routing and incident runbooks; prove that metrics do not leak secrets or private payloads.

**Exit criteria:** a representative request can be followed end-to-end without exposing prompts, credentials, or sensitive payloads; queue stalls, worker loss, provider failure, storage pressure, and readiness failure are detectable and actionable; alert tests prove delivery to the designated operator.

**Dependencies:** INF1, INF2, INF3, INF5, INF7, INF9, INF10, INF11, INF13.

### INF15 — Capacity Planning and Cost

**Purpose:** forecast and govern compute, storage, provider, network, and operational costs using measurements and explicit budgets.

**Existing foundation:** conservative model resource advisor, model profile registry with verification labels, shared agent execution budgets, owner-scoped provider request quotas, and optional paid deployment warnings.

**Remaining work:** define representative workload classes; capture arrival rate, concurrency, queue time, p50/p95/p99 latency, failure rate, resource peaks, storage growth, and provider consumption; attach actual price/usage evidence to the selected provider and region; define budget alerts and hard stops.

**Exit criteria:** a capacity report uses measured workload and current verified rates, records uncertainty, explains headroom, and compares local/cloud/hybrid options. Limits are enforced before expensive provider calls and before resource exhaustion. No unknown price or quota is silently treated as zero.

**Dependencies:** INF0, INF4, INF5, INF6, INF7, INF9, INF10, INF12, INF14.

### INF16 — Infrastructure Evolution

**Purpose:** evolve the topology from local to hybrid, production, distributed, accelerator-backed, or regional infrastructure without premature complexity.

**Existing foundation:** modular architecture, versioned contracts, documented local and optional cloud profiles, and the broader four-product roadmap.

**Remaining work:** establish objective transition triggers, architecture decision records, migration plans, compatibility and rollback tests, deprecation policy, operating ownership, budget approval, and security/data-residency review for every topology change.

**Exit criteria:** each evolution proposal cites a measured bottleneck or requirement; includes current-versus-target topology, alternatives, cost, failure modes, security and privacy review, migration/rollback, acceptance tests, and accountable approval. Unneeded infrastructure remains unbuilt.

**Dependencies:** INF0–INF15 as applicable to the proposed transition.

## 5. Capacity and topology decision rules

Do not use guessed user counts or generic vendor sizing charts as a deployment plan. Collect a representative workload first:

- Request profile: task type, request size, model/provider, context/output size, arrival rate, concurrency, and external side effects.
- Latency: queue wait, provider time, end-to-end duration, and p50/p95/p99 by workload class.
- Compute: CPU time/utilization, available and peak RAM, GPU identity/VRAM/compute where reliably exposed, thermal throttling, and process restarts.
- Storage: database bytes, media bytes, growth rate, backup size, retention and restore duration.
- Reliability: success rate, retry rate, unknown outcomes, worker heartbeat gaps, queue age, recovery time, and incident frequency.
- Cost: exact provider/service, region, unit, measured consumption, current price source/date, and budget owner.

### 5.1 Evidence triggers for architectural change

| Proposed change | Evidence required before adoption |
|---|---|
| More local RAM/CPU or disk | Repeated host measurements show resource pressure during representative workloads; optimization and retention were reviewed first |
| Dedicated GPU | Exact target model and workload benchmark shows a meaningful GPU bottleneck; compatible VRAM/runtime/driver and total cost are known |
| Remote inference | Local capacity or quality requirement cannot be met; provider data terms, region, cost, quotas and explicit user consent are acceptable |
| PostgreSQL | SQLite concurrency, operational or multi-instance constraints are measured and a migration/restore plan is tested |
| External queue/broker | Job throughput, coordination, latency, or isolation requires it; delivery semantics, idempotency and recovery are specified |
| Multiple worker hosts | A shared DB/queue and distributed lease/fencing/recovery tests pass; no shared SQLite file is used across hosts |
| Object storage | Asset volume, durability, access or lifecycle requirements exceed the local store; private access and deletion are verified |
| Multiple regions | User/service requirements, legal data-residency constraints, failure-domain objectives, and regional operations justify the complexity |
| Model training cluster | A reviewed research program has lawful data, reproducible evaluation, and an approved compute/cost budget |

### 5.2 Capacity report format

Every capacity review should contain: report date and source commit; workload sample window; host and provider identity; test methodology; raw measurements; p50/p95/p99; peak memory and storage; error and retry rates; cost source/date; uncertainty and missing measurements; recommended headroom; alternatives; decision owner; and the next review trigger.

A capacity estimate is not a benchmark. A benchmark is not a production SLO. A production SLO is not an availability guarantee unless the intended environment has been observed over the stated window.

## 6. Security, data, and operational controls

- Secrets must be supplied through the appropriate local secret store or deployment secret manager. Never put secret values in JSON registries, logs, issue comments, CI artifacts, or backup manifests.
- Development, CI, staging, and production credentials must be separate. Staging must not inherit production permissions.
- Do not upload local hardware reports, prompts, memory, database dumps, or media to an external provider unless the data flow is explicitly approved.
- Provider selection, model downloads, public ingress, and remote execution must be explicit and observable.
- Backups must be private and isolated from the source host where feasible. Protect manifests independently; a checksum is not encryption or a digital signature.
- Restores must target a new or disposable destination first. Do not overwrite live state as an experiment.
- Alerting and diagnostic output must avoid tokens, keys, raw prompts, memory content, and signed URLs.
- Incident response must include containment, credential revocation, service stop, evidence preservation, recovery verification, and post-incident review.
- Production changes must record source SHA, configuration version (excluding secrets), schema version, backup identifier, operator, approval, smoke results, and rollback target.

## 7. Integration with existing ecosystem programs

The infrastructure program is horizontal. It supplies common capabilities; it does not create duplicate product services.

| Existing program / phase | INF integration |
|---|---|
| G0–G12 governance | Strategy, risk, delivery, legal/operations, and cost approval |
| HUB H0 / H1 / H7 / H8 / H11 / H12 | Runtime, persistence, worker execution, recovery, policy, API contracts |
| HUB H14 / H15 / H16 / H18 / H23 / H25 / H28 | Model routing, observability, data, performance, budgets, operations and scaling |
| X1 / X6 / X7 / X8 | Versioned integration, model-provider boundaries, correlation/tracing, security contracts |
| ML0–ML17 | Model evaluation and research capacity; training resources remain gated |
| I0–I15 | Innovation experiments use isolated, budgeted, reproducible infrastructure |
| N0–N22 / W0–W15 | National/global work is a future strategic horizon requiring legal authority, partners, financing and independent oversight |

Cross-program ownership:
- HUB owns shared infrastructure contracts, policy, private data and canonical operations.
- Each product owns its deployable runtime and must implement the shared contracts without receiving ambient privileges.
- Website public Gateway must not become a path to Hub private routes or credentials.
- EL_AI and EL_AGENT consume Hub-owned services through scoped, versioned interfaces.
- No cross-product shared database is introduced by this program.

## 8. Delivery sequence and Work Orders

The implementation sequence is dependency-aware rather than a requirement to build all infrastructure in parallel.

| Work Order | Scope | Priority | Acceptance dependency |
|---|---|---|---|
| INF-WO-01 | Baseline and verify current local/dev topology, dependency reproducibility, and host diagnostics | P0 | INF0, INF1, INF4 |
| INF-WO-02 | Complete backup/restore recovery-set drill for database, media, key and app startup | P0 | INF10, INF13 |
| INF-WO-03 | End-to-end request/worker/provider observability and redaction/alert contract | P1 | INF14 |
| INF-WO-04 | Representative inference, worker, storage and latency benchmark suite | P1 | INF4, INF9, INF10, INF14 |
| INF-WO-05 | Isolated Staging design and acceptance package; provisioning remains separately approved | P1 / gated | INF2, INF11, INF13, INF14, INF15 |
| INF-WO-06 | GPU diagnostics and workload-specific accelerator comparison | P2 / gated | INF6, INF12, INF15 |
| INF-WO-07 | Production readiness and paid-service cost review | P2 / owner gate | INF3, INF5, INF11, INF13, INF14, INF15 |
| INF-WO-08 | Distributed compute architecture only after evidence of saturation | P3 / gated | INF7, INF10, INF11, INF13, INF14, INF15 |
| INF-WO-09 | Training infrastructure proposal only for an approved research hypothesis | P3 / gated | INF8 and research/data approvals |
| INF-WO-10 | Periodic infrastructure evolution review | Continuous | INF16 |

## 9. Release and acceptance checklist

A change to infrastructure is not accepted until applicable checks pass:

- [ ] Exact source commit and configuration are recorded.
- [ ] Local clean-install and supported-platform tests pass.
- [ ] Tests use isolated databases, test keys, and mocked external services unless a live test is explicitly approved.
- [ ] Health, readiness, worker heartbeat, queue processing, and operator controls are checked.
- [ ] Storage migration, integrity, backup and restore implications are reviewed.
- [ ] Secrets, private data, outbound providers, ingress, egress, and proxy behavior are reviewed.
- [ ] CPU/RAM/GPU/storage/network budgets and timeouts are bounded.
- [ ] Failure-injection covers the relevant retry, lease, cancellation, worker-loss, and unknown-outcome paths.
- [ ] Observability captures the relevant path and redacts sensitive data.
- [ ] Cost and quota evidence is current; paid actions have explicit approval.
- [ ] Rollback, stop conditions, operator ownership, and incident steps are documented.
- [ ] Dependent products pass their compatibility tests.
- [ ] The phase registry and project status are updated with links to exact evidence.

## 10. Current baseline disposition

At the inspected source baseline, INF1, INF2, INF4, INF5, INF9, INF10, INF11, INF13, INF14 and INF15 have meaningful source foundations but remain partial because one or more operational or acceptance conditions are missing. INF0 is defined at the strategic level but requires approved workload objectives. INF3 has an owner/cost/environment gate. INF6, INF7, INF8 and INF12 are gated by missing workload evidence or missing measurements. INF16 is a future evolution process, not a current deployment.

This status is intentionally conservative. A later audit may promote a phase only when the exact criteria and evidence are attached. No production capacity, GPU availability, model-training environment, distributed cluster, staging deployment, or national/global infrastructure is claimed.

## 11. Source references

- System architecture: docs/architecture/overview.md
- Module boundaries: docs/architecture/module-boundaries.md
- Ecosystem risk and dependencies: docs/governance/ECOSYSTEM_RISK_DEPENDENCY_REGISTER.md
- Operational readiness: docs/operations/release-readiness.md
- Backup and restore: docs/operations/backup-restore.md
- Hardware diagnostics: docs/operations/hardware-diagnostics.md
- Model resource advisor: docs/operations/model-resource-advisor.md
- Model profiles and providers: docs/operations/model-profiles.md
- H23 execution budgets: docs/operations/h23-shared-execution-budget.md
- Extended phase crosswalk: docs/roadmap/EXTENDED_PHASE_CROSSWALK.md
- Four-product technical phases: docs/roadmap/FOUR_PRODUCT_TECHNICAL_PHASES.md
- Master Blueprint V6.1 proposal: its active architecture proposal PR; it remains proposed until review and adoption.
