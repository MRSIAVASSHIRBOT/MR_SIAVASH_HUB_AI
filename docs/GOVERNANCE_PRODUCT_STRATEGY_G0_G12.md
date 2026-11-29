# Ecosystem Governance & Product Strategy — G0–G12

- **Baseline date:** 2026-11-29
- **Portfolio:** four canonical products
- **Canonical home:** `MR_SIAVASH_HUB_AI`
- **Status:** Maintained evidence-based governance baseline; G0–G12 are not collectively complete
- **Decision reference:** [ADR-0051 — Four-product ecosystem scope and Telegram ownership](architecture/decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md)

## 1. Purpose and authority

This document establishes the governance and product-strategy layer that must precede scalable execution across the MR_SIAVASH ecosystem. It consolidates the owner's current product model, the G0–G12 governance phases, repository evidence, cross-project risks and the next acceptance gates.

This is a living governance baseline, not a claim that every product requirement, legal condition, runtime integration or release gate is already satisfied. The dated [G0–G12 implementation and integration audit](governance/G0_G12_AUDIT_2026-11-29.md) records the phase-by-phase assessment. Repository source, exact-commit CI, contract tests, live operational evidence and owner decisions remain separate sources of truth. A plan, branch, open PR or green CI run is not proof of production readiness.

The active portfolio and Telegram ownership are governed by ADR-0051. ADR-0046 is retained as historical evidence and is superseded for current and future portfolio scope.

## 2. Canonical ecosystem vision

Build a coherent personal AI ecosystem in which:

- HUB provides shared intelligence, planning, decision-making, orchestration, workflows, policy, memory and evidence.
- EL_AI provides a personal conversational agent and the ecosystem's Telegram bot, with identity, personalization and user-facing delivery.
- EL_AGENT provides independent, local-first execution on Windows and Android, with bounded device capabilities.
- MR_SIAVASH_AI provides digital identity, public website, AI workspace, learning/development experiences and public services.

The ecosystem should remain modular, replaceable, observable, privacy-preserving and cost-aware. Prefer local-first execution where practical and explicit hybrid routing where needed. Preserve clear public/private and model/tool/device trust boundaries. Do not introduce distributed services merely because the architecture has multiple logical layers.

A proposed mission, principles, strategic outcomes, product positioning and metric definitions are now documented in [Product Strategy G0/G1](product/PRODUCT_STRATEGY_G0_G1.md). Numeric SLO targets and final priority trade-offs remain owner-review decisions; they are not invented from insufficient usage data.

## 3. Canonical product portfolio and ownership

| Product | Product role | Owns | Must not become |
|---|---|---|---|
| `MR_SIAVASH_HUB_AI` | Central intelligence and orchestration | GPI/AWI/CGI, decisions, workflows, orchestration, shared private memory/knowledge, policy, approvals, tools/skills registry, audit and cross-product task state | Telegram UI, public website, or platform-specific device implementation |
| `MR_SIAVASH_EL_AI` | Personal AI agent and Telegram bot | Identity, conversation, personalization, Telegram transport/update intake, command routing, message/media handling, user-facing delivery and channel lifecycle | A competing global policy authority, private-memory database, or duplicate cross-product workflow engine |
| `MR_SIAVASH_EL_AGENT` | Local and device execution runtime | Windows/Android local runtime, device-local state, local policy, scheduler, local models/providers and bounded platform actions | A mandatory HUB thin-client or Telegram transport owner |
| `MR_SIAVASH_AI` | Digital platform and AI workspace | Digital identity, public site, public modules, learning, development workspace, public content and public Gateway | A mirror of private HUB memory, credential store, task state or device-control surface |

### Explicit portfolio exclusion

`MR_SIAVASH_EL_IR_BOT` is outside the current architecture, portfolio, repository work and phase plan. The Telegram bot is developed inside EL_AI. No separate legacy Bridge repository, edge transport service or B0–B11 workstream is assumed. Historical records may remain available as historical records; they do not authorize work on that repository.

## 4. Logical ecosystem architecture

The following layers define responsibilities and contracts. They do not prescribe a one-layer/one-service or microservice deployment model.

### 4.1 Interaction & Experience

**Surfaces:** Telegram, Web, Desktop, Android and API.

Owns channel-specific presentation and interaction. Identity and permissions are resolved by the service responsible for the relevant actor and trust boundary; a presentation surface does not grant authority.

### 4.2 Personal Agent — EL_AI

**Responsibilities:** Identity, conversation, personalization and Telegram.

Owns the conversational turn, Telegram lifecycle, user-facing command and response experience. Delegates shared private state, durable workflows and privileged capabilities to HUB through scoped, authenticated, versioned interfaces.

### 4.3 Central Intelligence — HUB

**Responsibilities:** GPI, AWI, CGI, decisions, workflows and orchestration.

Coordinates goals, context gathering, planning, dependency/risk analysis, policy checks, capability selection, authorized execution, evaluation, recovery and evidence-backed completion. HUB is the authoritative shared intelligence/control plane, not an unrestricted execution shell.

### 4.4 AI Intelligence

**Responsibilities:** Models, prompts, retrieval-augmented generation (RAG), context construction and evaluation.

Provider/model adapters remain replaceable. Model output is untrusted input to deterministic application policy. Routing, privacy disclosure, cost limits and local/cloud preference must be explicit.

### 4.5 Capability

**Responsibilities:** Tools, skills, extensions and plugins.

Capabilities declare ownership, schemas, permissions, data classification, failure behavior, version, resource limits and evidence requirements. Registry discovery does not itself authorize execution.

### 4.6 Data & Knowledge

**Responsibilities:** Memory, knowledge, application data and events.

Data ownership remains with the owning product. Private owner memory, public website knowledge, device-local state, conversational session state and workflow history remain distinguishable. Cross-product access uses versioned APIs/events with explicit scopes and provenance, never shared database files.

### 4.7 Execution

**Responsibilities:** Workers, bounded sandboxes and EL_AGENT.

HUB workers execute durable cross-product jobs under HUB policy. Sandboxes constrain tools and workloads. EL_AGENT executes approved device-local actions and remains useful without HUB, internet or cloud availability. No layer grants arbitrary shell, filesystem, network or remote-control access.

### 4.8 Shared Infrastructure

**Responsibilities:** Identity, data governance, APIs, observability, reliability and cost.

Infrastructure contracts cover service identity, authentication, scopes, version compatibility, correlation, idempotency, bounded retries, health/readiness, secrets, backup/recovery and cost visibility. Each product remains accountable for its own deployment and data.

### 4.9 Independent Security Program

Security is an independent, cross-cutting assurance program across all four products and every layer:

- Security architecture and trust-boundary review.
- Defensive cyber assurance and threat modelling.
- AI safety and model/tool boundary validation.
- Auditability, provenance and security evidence.
- Dependency, workflow, configuration and release assurance.
- Incident readiness, recovery, rollback and revocation.

The program is an independent workstream, not a fifth product or repository. Security-sensitive changes require negative tests and evidence; a passing static scan is not a complete security assessment.

## 5. Governance phases G0–G12

Status values:

- **PARTIAL** — useful artifacts or implementation exist, but material acceptance gaps remain.
- **IN_PROGRESS** — a specific change is being prepared; it is not merged or accepted yet.
- **OWNER ACTION REQUIRED** — an account, legal, financial, physical-device or operational decision cannot be inferred from source code or CI.
- **DONE** — all phase acceptance criteria and evidence are met. No G phase is declared DONE by this initial baseline.

| Phase | Title | Current status | Evidence already present | Next acceptance gate |
|---|---|---|---|---|
| G0 | Vision & Mission | IN_PROGRESS | Draft vision, mission, principles, outcomes and measurement definitions in [Product Strategy G0/G1](product/PRODUCT_STRATEGY_G0_G1.md) | Owner review of mission/values and numeric targets after a representative baseline |
| G1 | Product Strategy | IN_PROGRESS | Draft positioning, primary actors, value propositions, non-goals and metric definitions in [Product Strategy G0/G1](product/PRODUCT_STRATEGY_G0_G1.md) | Owner approval of audience expansion, portfolio priorities and numeric success targets |
| G2 | Requirements Engineering | IN_PROGRESS | Post-merge [traceability map](traceability/REQUIREMENT_USECASE_TRACEABILITY.md) covers 44/44 distinct FR/NFR IDs and 303 root-relative source/test references; all references resolve against the four current main trees | Link each path to exact test IDs and current exact-SHA run results, link Work Orders, and keep live/device/production acceptance separate |
| G3 | Use Case Architecture | IN_PROGRESS | Twelve sequence diagrams UC-01–UC-12 and implementation endpoint anchors are present in [USE_CASE_SEQUENCE_DIAGRAMS.md](architecture/USE_CASE_SEQUENCE_DIAGRAMS.md); route/path references are reconciled to current product code | Product maintainers must verify schemas, state transitions, denial/recovery paths and exact executable test-run evidence for each relevant flow |
| G4 | Ecosystem Architecture | IN_PROGRESS | [Four-product Integration Matrix](architecture/FOUR_PRODUCT_INTEGRATION_MATRIX_G4.md) now reconciles ADR-0051/ADR-0011 with exact provider/consumer paths: EL_AI Telegram integration is implemented in source; Android EL_AGENT supports only foreground owner-approved app.launch; Windows remains heartbeat-only; Website private-HUB relay remains NOT IMPLEMENTED | Reconcile human contract v1.0.0 Approved vs machine manifest v1.1.0 proposed; verify HUB↔EL_AI live acceptance, Android physical-device task round-trip, and retain Windows/Website gaps as separate bounded Work Orders |
| G5 | Project Ownership | IN_PROGRESS | [Ownership RACI](governance/OWNERSHIP_RACI.md) records @MRSIAVASSHIRBOT as primary maintainer and CODEOWNERS is now present on all four main branches | Deputies and independent Security Assurance remain unassigned; verify environment-specific operators and enable/read back enforced branch rules; WO-GOV-013 tracks closure |
| G6 | Repository Baseline | PARTIAL | [G6 baseline](governance/REPOSITORY_BASELINE_G6.md) now contains post-merge recursive inventory, exact four-main SHAs, 8/4/4/8 workflow counts, post-merge tree counts, test/manifest/migration counts and CODEOWNERS read-back (EL_AGENT 92 blobs; Website 215) | Adopt reproducible dependency inputs, complete clean-install verification, finish current pending HUB/EL_AI CI, and obtain live deployment, backup/restore and device evidence; Website A0 control-plane readback now exists but Preview redaction, Worker source SHA and remote D1 ledger remain open under WO-GOV-015 |
| G7 | Engineering Standards | PARTIAL | [Four-product engineering standards matrix](governance/ENGINEERING_STANDARDS_MATRIX_G7.md) records immutable Action pins, `pip-audit`, Ruff, workflow-security, Scorecard, checkout-credential regression tests and CODEOWNERS across all four main branches | EL_AGENT main 2a7d0fc is 6/6 green after PR #39; Website main 1b91c67 is 9/9 green after PR #338; HUB has 10 success, 3 cancelled and 4 queued; EL_AI has 8 success and 2 queued. Website runtime readback still shows Preview redaction disabled and Worker source provenance/D1 ledger unverified. Configure enforced required checks/branch rules and independent review |
| G8 | Architecture Decisions | IN_PROGRESS | ADR-0051 is accepted on HUB main; [ADR index](architecture/ADR_INDEX.md) now records two true duplicate identifiers (0042/0046), exact PR/issue provenance, the unique 0047 metrics ADR and 0041 compact/dotted notation | Complete private/external citation review, decide a stable canonical namespace and backward-compatible alias/link plan under WO-GOV-009; preserve all historical decision files |
| G9 | Risk & Dependency Register | IN_PROGRESS | Initial actionable register with stable risk/dependency IDs, likelihood, impact, accountable roles, mitigations and closure evidence in [ECOSYSTEM_RISK_DEPENDENCY_REGISTER.md](governance/ECOSYSTEM_RISK_DEPENDENCY_REGISTER.md) | Reconcile owners and ratings against fresh evidence; maintain P0/P1 review and record explicit accept/close decisions |
| G10 | Product Portfolio | IN_PROGRESS | 76-phase four-product technical inventory in [FOUR_PRODUCT_TECHNICAL_PHASES.md](roadmap/FOUR_PRODUCT_TECHNICAL_PHASES.md) | Audit each technical phase against exact mainline code/tests and publish prioritized Work Orders |
| G11 | Delivery Management | IN_PROGRESS | [Delivery lifecycle](management/DELIVERY_MANAGEMENT_STANDARD.md), Work Order template/registry and milestone register are integrated; WO-GOV-013 tracks G5 account/deputy/release-role verification; WO-GOV-015 tracks Cloudflare A0 readback gaps | Adopt per-repository issue/milestone links, maintain exact-SHA evidence after every merge, and record release/post-release evidence under named operators |
| G12 | Legal & Operational Readiness | OWNER ACTION REQUIRED | [G12 legal/operational readiness checklist](governance/LEGAL_OPERATIONAL_READINESS_CHECKLIST.md), HUB copyright notice and operational runbooks are available; several deployment/live-acceptance gates remain separate from CI | Appropriate owner/legal review of IP, licenses, privacy/terms and data handling; confirm named operators, backup/incident plans, provider costs and live acceptance; close WO-GOV-015 with authorized Preview redaction readback, immutable Worker source provenance and read-only Production/Preview D1 ledger evidence before any A0 release claim |

### G-phase exit rule

A phase advances only when its deliverables are linked to source-of-truth artifacts, owners are assigned, dependencies are recorded, acceptance criteria are testable, and residual risks are explicit. A phase may contain parallel workstreams, but its acceptance gate remains evidence-based.

## 5.1 G0–G5 and G10–G11 deliverables

| Governance area | Canonical artefact | Purpose |
|---|---|---|
| G0/G1 | [Product Strategy](product/PRODUCT_STRATEGY_G0_G1.md) | Proposed mission, values, outcomes, product positioning and metric definitions |
| G2 | [Requirements Catalogue](requirements/ECOSYSTEM_REQUIREMENTS.md) and [Traceability Map](traceability/REQUIREMENT_USECASE_TRACEABILITY.md) | Cross-product FR/NFR IDs linked to technical phases, use cases and verification methods |
| G6 | [Repository Baseline](governance/REPOSITORY_BASELINE_G6.md) | Four-product source, manifest, workflow and release-boundary inventory with exact-head refresh |
| G7 | [Engineering Standards Matrix](governance/ENGINEERING_STANDARDS_MATRIX_G7.md) | Cross-repository coding, testing, review, CI, dependency, documentation and release standards |
| G3 | [Use-Case Sequence Diagrams](architecture/USE_CASE_SEQUENCE_DIAGRAMS.md) | Twelve logical actor/trust-boundary sequences now include verified route/adapter anchors; exact test and environment acceptance remains separate |
| G6 | [Repository Baseline](governance/REPOSITORY_BASELINE_G6.md) | Four-product runtime, manifest, CI and deployment inventory with explicit evidence gaps |
| G7 | [Engineering Standards Matrix](governance/ENGINEERING_STANDARDS_MATRIX_G7.md) | Cross-product CI, test/lint, dependency, supply-chain, review and release standards |
| G8 | [ADR Template](architecture/decisions/ADR_TEMPLATE.md) | Consistent architecture-decision context, options, owner approval, security/data-flow impact and verification record |
| G8 | [ADR Index](architecture/ADR_INDEX.md) | Cross-product decision register, status/supersession and documented historical identifier collisions |
| G4 | [Four-Product Integration Matrix](architecture/FOUR_PRODUCT_INTEGRATION_MATRIX_G4.md) | Current provider/consumer status, data ownership, API boundaries, contract-version reconciliation and environment acceptance gates |
| G3 | [Use-Case Catalogue](architecture/USE_CASE_CATALOG.md) and [Sequence Diagrams](architecture/USE_CASE_SEQUENCE_DIAGRAMS.md) | Actors, primary/exception flows, trust-boundary sequences and acceptance invariants |
| G5 | [Ownership RACI](governance/OWNERSHIP_RACI.md) | Product capability ownership, primary GitHub account assignments, reserved owner decisions, unassigned deputies and independent assurance gates |
| G9 | [Risk & Dependency Register](governance/ECOSYSTEM_RISK_DEPENDENCY_REGISTER.md) | Stable risk/dependency IDs, ratings, accountable roles, mitigations and closure gates |
| G10 | [Product Portfolio Catalogue](product/PRODUCT_PORTFOLIO_CATALOG_G10.md) and [Four-Product Technical Phase Inventory](roadmap/FOUR_PRODUCT_TECHNICAL_PHASES.md) | Product promises, capability ownership, priorities and technical phase traceability |
| G11 | [Delivery Management Standard](management/DELIVERY_MANAGEMENT_STANDARD.md) and [Portfolio Milestone Register](management/PORTFOLIO_MILESTONE_REGISTER_G11.md) | Work Orders, milestones, acceptance gates, release lifecycle and evidence tracking |
| G11 | [Work Order Template](management/WORK_ORDER_TEMPLATE.md) and [Work Order Registry](management/ECOSYSTEM_WORK_ORDERS.md) | Reusable Work Order schema, active G0–G12 delivery backlog and named governance gates WO-GOV-001–013 |
| G12 | [Legal & Operational Readiness Checklist](governance/LEGAL_OPERATIONAL_READINESS_CHECKLIST.md) | Track IP/licensing, privacy/data handling, operations, backup/recovery, cost and live acceptance owner gates |

The technical inventory contains 21 HUB phases (H0–H20), 15 EL_AI phases (E0–E14), 15 EL_AGENT phases (D0–D14), 15 Website phases (A0–A14) and 10 shared phases (X1–X10). Governance phases G0–G12 are separately tracked. The inventory deliberately declares no phase globally DONE until its specific acceptance criteria and exact-mainline evidence are reconciled.

## 6. Pre-merge repository and CI baseline — observed 2026-11-29

This is the historical exact-mainline source/tree/Actions snapshot for the four canonical products, collected before the governance PRs merged. It is retained for audit history only. The current post-merge source identities and Actions evidence are recorded in Section 6.1. Neither snapshot establishes live service, Telegram, Cloudflare Worker/D1, paid infrastructure or physical-device acceptance.

| Repository | Exact `main` SHA | Recursive tree blobs | Exact-head Actions |
|---|---|---:|---:|
| HUB | `317f7d8feb33f7628e003573b703bc1bc0bed78a` | 556 | 17 success; 1 duplicate scan cancelled |
| EL_AI | `e28c69f597dfa4a9ba3a080da16e187d0938c937` | 119 | 4/4 completed successfully |
| EL_AGENT | `d98aaff9593b7ffac996e0841c1232bae1dee4df` | 85 | 5/5 completed successfully |
| MR_SIAVASH_AI | `1bdd35afb2a538b4ac9d3129d627d2bbc051a8f0` | 193 | 8/8 completed successfully |

All four recursive trees were returned with `truncated=false`. Blob counts are repository file entries, not a line-by-line source audit. The observed workflow inventory is HUB 7 workflows, EL_AI 4, EL_AGENT 2 and Website 8.

- **HUB:** Python `pyproject.toml`; CI, backend CI, Bandit, Scorecard, workflow security, Windows launcher validation and video-render integration workflows. Exact-head test matrix, Windows wheel smoke, runtime/startup smoke, FFmpeg integration and security/supply-chain checks all passed.
- **EL_AI:** Python `pyproject.toml` and `cloudflare/telegram-edge/package.json`; CI, Telegram Edge workflow, Workflow Security and Scorecard checks all passed. Green CI is not live Telegram test-bot acceptance.
- **EL_AGENT:** Python `pyproject.toml`, root/Android Gradle build files; Linux/Windows Python matrix and Android debug build/unit tests all passed. No physical Windows or Android device acceptance was performed.
- **MR_SIAVASH_AI:** `cloudflare/gateway/package.json`; static-site/Pages, Gateway tests, Preview smoke, workflow security and supply-chain checks all passed. This does not prove current Cloudflare Production Worker or D1 state.

The complete recursive trees contained no common dependency lockfiles at the inspected names/locations (`uv.lock`, `poetry.lock`, `Pipfile.lock`, `requirements*.txt`, `package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, or `gradle.lockfile`). This does not select a dependency manager; each product needs a reproducible-install decision and clean-install evidence.

All four current `main` branches returned `protected=false`. Existing repository-owner/admin actions remain open: [HUB #304](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/issues/304), [EL_AI #5](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AI/issues/5), [EL_AGENT #27](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/issues/27), and [Website #70](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/issues/70). No branch-protection or ruleset settings were changed.

Exact workflow evidence is available from the [HUB](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/actions), [EL_AI](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AI/actions), [EL_AGENT](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/actions), and [Website](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/actions) Actions pages. Individual checks were read against the exact `main` SHAs listed above.

### Historical exact-main source/CI checkpoint — 2026-11-27

The earlier table below is retained as a dated historical record. It is not the current repository baseline and must not be used for release decisions.

## 6.1 Post-merge four-product source and CI read-back — 2026-11-29

All six G0–G12 / G7 / Trust & Provenance PRs in the current execution set are merged:

- HUB Trust & Provenance core: [#683](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/683) merged 2026-11-29 12:35:58Z.
- HUB G0–G12 governance and traceability: [#679](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/679) merged 2026-11-29 12:45:18Z.
- EL_AGENT G7 CI controls: [#36](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/pull/36) merged 2026-11-29 12:35:22Z.
- EL_AI Trust & Provenance consumer integration: [#164](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AI/pull/164) merged 2026-11-29 12:38:14Z.
- EL_AGENT Trust & Provenance consumer integration: [#35](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/pull/35) merged 2026-11-29 12:45:22Z.
- MR_SIAVASH_AI four-product dashboard and Trust & Provenance integration: [#323](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/pull/323) merged 2026-11-29 12:55:27Z.

| Product | Current main SHA | Recursive blobs | Exact-main Actions state at last read |
|---|---|---:|---|
| HUB | 479d5e26f4287638ddee349e2fff95c4bf0ad033 | 579 | 1 completed success; 9 queued (incomplete) |
| EL_AI | be5eb388cfca7da5ef0ada0b3177cd51e7fac406 | 122 | 7 completed success; 1 Python 3.12 job queued |
| EL_AGENT | 8c196cff7b1c4b696b81a3c5d578272f477b6401 | 91 | 6/6 completed success |
| MR_SIAVASH_AI | a0a859b92658c59dc11696cd2373f8636a5e5873 | 209 | 8/8 completed success |

A subsequent HUB change added the governed ML research metadata registry (PR #682, migration version 61). A later direct commit briefly added `backend/mrhub/security/autonomy_evidence.py` without a reviewable PR; a follow-up revert removed exactly that one file. The four-product governance documents and Trust & Provenance core remain present on current HUB main. The current HUB main CI was queued at the last read and must complete before the latest head is considered green.

All four current main branches contain `.github/CODEOWNERS` and route ownership to `@MRSIAVASSHIRBOT`. A fresh metadata read still returned `protected=false` for all four; branch rules/required checks have not been enforced. These post-merge source/CI observations do not close owner, legal, device, live Telegram, production, backup/restore or independent-security-assurance gates.

**G0–G12 are not collectively complete.** The phase table above remains evidence-based: G2/G3 have complete path-level catalogue coverage but still need exact test-run and product-owner acceptance; G5/G7 retain review-control gaps; G6 remains PARTIAL; G12 remains OWNER ACTION REQUIRED.

## 7. G9 risk summary — detailed register is authoritative

The canonical G9 record is the [Ecosystem Risk & Dependency Register](governance/ECOSYSTEM_RISK_DEPENDENCY_REGISTER.md). It owns stable risk IDs, likelihood/impact ratings, priorities, accountable roles, mitigation, cross-product dependencies and closure evidence. The summary below intentionally uses the same IDs and titles as that register; do not create a second competing risk ID space.

| ID | Risk summary | Priority / status | Next control |
|---|---|---|---|
| R-01 | Main-branch governance is not enforced across the four repositories | P1 / OWNER GATE | Owner/admin configures and independently verifies rulesets and exact required checks |
| R-02 | Historical Telegram Bridge language remains in downstream documents and unmerged proposal PR #670 | P1 / MITIGATING | Align operations, contracts and EL_AI catalogue with ADR-0051; keep #670 on HOLD |
| R-03 | CI evidence can be mistaken for live/runtime/production acceptance | P1 / OPEN | Keep source, CI, integration, device, external provider and deployment evidence distinct |
| R-04 | Cross-product identity, authorization or private-data boundaries can drift | P1 / OPEN | Maintain versioned least-privilege contracts and negative security tests |
| R-05 | Paid infrastructure may be provisioned before cost approval | P1 / OWNER GATE | Keep paid infrastructure draft/unprovisioned until explicit billing-owner approval |
| R-06 | Telegram end-to-end behavior remains short of live acceptance | P1 / OWNER GATE | Complete isolated E10 tests, then use a controlled non-production bot acceptance |
| R-07 | Windows/Android physical-device acceptance is not established by CI alone | P1 / OWNER GATE | Record supported device/OS matrix and physical acceptance evidence |
| R-08 | Legal/IP/privacy readiness is not independently approved | P1 / OWNER GATE | Obtain written owner/qualified-adviser review; do not claim legal compliance |
| R-09–R-14 | Workflow encryption-key recovery, reproducibility, evidence freshness, Work Order ownership, requirement traceability and ADR consistency | P1/P2 / OPEN or MITIGATING | Follow the detailed per-item mitigation and closure criteria in the canonical register |

The detailed register also defines dependencies D-01 through D-10. A mitigation PR or passing CI does not close a risk; closure requires its specified evidence and a dated review decision.



## 8. Delivery and change-control rules

The executable delivery workflow, milestone/release gates and Work Order fields are defined in the [G11 Delivery Management Standard](management/DELIVERY_MANAGEMENT_STANDARD.md), [Work Order Template](management/WORK_ORDER_TEMPLATE.md), and [Work Order Registry](management/ECOSYSTEM_WORK_ORDERS.md). These are the operational detail behind the concise rules below.

1. Read current repository instructions, mainline status, open PRs and relevant contracts before every change.
2. Make a focused change on a dedicated branch. Do not edit `main` directly.
3. Preserve user work and open PRs. Do not duplicate a feature already in progress.
4. State the owning product and the cross-product contract for each Work Order.
5. Add or update tests for behavior changes; use consumer-driven contract tests for cross-project APIs/events.
6. Report exact changed files, commit/PR identifiers, commands and test outcomes. Separate passed, failed, skipped and unavailable evidence.
7. Never treat an open PR, branch, generated document or passing CI as merged/accepted/released.
8. Keep production deployment, Telegram activation, device-side operations, secret changes, paid infrastructure, destructive actions and legal declarations behind their own owner authorization and operational preflight.
9. Reconcile roadmap status from current mainline evidence; preserve historical snapshots without presenting stale values as current.
10. Review the architecture at least every six months and after material changes to models, runtimes, providers, channels, data stores or deployment topology.

## 9. Immediate execution queue

1. **Resolve the remaining portfolio-scope drift:** align the EL_AI Telegram catalogue with accepted ADR-0051 and keep conflicting, unaccepted scope proposals on hold.
2. **Close G2/G3 traceability:** reconcile every requirement and use case to its owning product, concrete API/schema, Work Order, executable positive/negative test and current exact-SHA evidence.
3. **Complete G0/G1 and G5 owner review:** approve measurable outcome targets and portfolio priorities when representative baseline data exists; name accountable maintainers and release operators.
4. **Advance G6/G7:** finish module/config/dependency inventories, clean-install reproducibility, required-check mapping, immutable action pinning and branch-governance enforcement.
5. **Finish G8/G9 governance:** preserve historical ADR identities while completing backward-compatible aliases; refresh risk owners, ratings and dated closure decisions.
6. **Operate G10/G11:** review the capability catalogue and milestone exit gates, then link each active increment to a bounded Work Order and acceptance evidence.
7. **Close G12 only through owner/operator/legal evidence:** licensing, privacy, cost, backup/restore, incident/rollback and live/device acceptance remain explicit gates.

## 10. Evidence limitations

- The current repository snapshot and exact-head workflow conclusions above are based on GitHub metadata and Actions results observed on 2026-11-29; older snapshots are historical.
- No private environment values, credentials or secret contents were inspected.
- A successful workflow is evidence only for the checks that workflow performed.
- No live Telegram message flow, physical Windows/Android acceptance, remote database mutation, paid infrastructure provisioning or production deployment is claimed by this document.
- Legal ownership, license compatibility, privacy compliance and terms-of-service sufficiency have not been independently certified.
