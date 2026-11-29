# Future Intelligence & Capability Research Portfolio — F0–F18

- **Program owner:** `MR_SIAVASH_HUB_AI` (portfolio research and governance)
- **Portfolio authority:** ADR-0051 and the four-product technical phase crosswalk
- **Status:** Research taxonomy and acceptance framework; no F-phase is production-accepted by this document.
- **Created:** 2026-11-29
- **Core-release rule:** F0–F18 are long-horizon research tracks. None is a prerequisite for publishing or operating the stable Core.

## 1. Purpose and non-goals

F0–F18 describe future capability research across the four-product ecosystem. They are a portfolio overlay, not 19 new services, agents, repositories, or independent permission domains.

HUB is the authoritative owner of private research metadata, Work Orders, evidence, policy gates, shared evaluation records and cross-product coordination. Product teams retain implementation ownership:

- **HUB:** private research registry, evidence lineage, experiment governance, orchestration and adoption decisions.
- **EL_AI:** Telegram interaction and user-facing workflows; consumes versioned HUB contracts.
- **EL_AGENT:** Windows/Android device-local execution and device authority.
- **MR_SIAVASH_AI:** public identity, learning content and public-safe research communication.

No shared database or ambient trust is introduced. Consumers use authenticated, versioned contracts and maintain their own compatibility and privacy tests.

This portfolio does not authorize autonomous policy changes, unrestricted tool use, self-deployment, collection of personal data, model training, dataset downloads, paid compute, external publication, or production rollout.

## 2. Mandatory research lifecycle

Every F-phase proposal must pass these gates in order. A phase may stop at any gate; rejection or deferral is a valid result.

| Gate | Name | Required evidence | Permitted outcome |
|---|---|---|---|
| R0 | Research brief | Problem statement, intended users, falsifiable hypothesis, scope, owner, baseline and measurable success criteria | Accept for feasibility review, defer or reject |
| R1 | Feasibility | Prior-art review, architecture sketch, data/license plan, dependency map, compute/cost estimate and known limitations | Approve a bounded prototype, request redesign, defer or reject |
| R2 | Isolated prototype | Reproducible prototype, pinned code/configuration, synthetic or approved inputs, resource limits and experiment record | Continue to evaluation, revise or stop |
| R3 | Independent evaluation | Baseline comparison, task-specific metrics, failure analysis, uncertainty, security/privacy tests and reproducibility evidence | Approve limited pilot, request more evidence, defer or reject |
| R4 | Controlled adoption | Owner-approved Work Order, security/privacy review, consumer contract tests, operational owner, monitoring, rollback and explicit rollout scope | Pilot, production adoption, defer or reject |

### Universal acceptance conditions

A phase can advance only when all three proof classes are present:

1. **Value proof:** measurable improvement on a real, defined problem against an appropriate baseline. Novelty, complexity, benchmark marketing or a successful demo alone is insufficient.
2. **Feasibility proof:** reproducible operation within declared quality, latency, memory, compute, cost, staffing, maintainability and dependency constraints.
3. **Risk-control proof:** documented threat model, data rights/provenance, least privilege, bounded execution, audit trail, human control where consequential, failure recovery and rollback.

Each experiment must record: phase ID, Work Order ID, owner, hypothesis, baseline, acceptance criteria, code revision, model/dataset references and digests where applicable, configuration digest, seed where applicable, environment metadata without secrets, resource budget, evaluator/version, results, failures, evidence references, risk disposition and decision.

Never store raw personal conversations, credentials, access tokens, private URLs or dataset contents in research metadata. Keep failed and inconclusive runs; do not rewrite results. A manually entered metric is reported evidence, not independent verification.

## 3. F0–F18 capability crosswalk

The mappings below reuse existing portfolio capabilities. They are dependency pointers, not claims that the F-phase is complete. Status is deliberately **PLANNED / GATED** until a phase-specific Work Order and acceptance evidence exist.

| Phase | Research scope | Existing capability mapping | Initial owner | Primary value proof |
|---|---|---|---|---|
| F0 | Advanced Reasoning Systems | HUB H6 GPI, H8 decision intelligence, H18 evaluation, H19 replanning; I5/I7 | HUB | Better task success and calibrated uncertainty than a fixed baseline on held-out tasks |
| F1 | Autonomous Scientific Research | HUB I1/I2/I5/I7/I8/I12/I13/I14; ML0/ML1/ML12/ML17; H15/H18 | HUB | Reproducible, source-grounded research outputs that reduce research effort without increasing unsupported claims |
| F2 | Personal Digital Twin | HUB H3/H16/H17/H18; EL_AI E2/E5/E17/E21; shared X2/X3/X8 | HUB, with product consumers | User-approved improvements in preference/task prediction, with explicit correction and deletion controls |
| F3 | Agent Society | HUB H20/H21/H22/H23/H18/H19; X1/X2/X4/X9/X20 | HUB | Multi-agent coordination improves outcome quality or cost over the strongest single-agent baseline |
| F4 | Knowledge Evolution | HUB H15/H16/H17/H18/H19; X3/X8/X10 | HUB | Better freshness, retrieval quality and contradiction handling with provenance-preserving updates |
| F5 | Advanced Desktop Intelligence | EL_AGENT D7/D12/D13/D14 and L4/L6/L7/L8/L9; HUB H11/H12/X1/X2/X8 | EL_AGENT | Reliable completion of explicitly authorized desktop workflows with fewer errors than manual/script baseline |
| F6 | Simulation & Digital Twins | HUB H28/H29, I7, ML12; EL_AGENT device telemetry only under explicit consent | HUB | Predictive accuracy and decision utility against observed outcomes, including uncertainty calibration |
| F7 | Novel Model Architectures | HUB ML1/ML4/ML5/ML12/ML13/ML17; I2/I5/I7/I12 | HUB | Repeated quality/efficiency improvement over a matched baseline at comparable compute and data budgets |
| F8 | Multimodal Intelligence | EL_AI E11/E12; EL_AGENT D9; HUB ML11/ML12/ML13 and X1/X8 | HUB for model research; products own interfaces | Measured gains on defined cross-modal tasks, including modality-specific failure and privacy tests |
| F9 | Continual & Adaptive Learning | HUB H17/H18/H19/H31; ML1/ML12/ML13; I9 | HUB | Adaptation improves future task performance without unacceptable regression, drift or poisoning susceptibility |
| F10 | Neuro-symbolic Systems | HUB H6/H8/H18; ML5/ML12/ML13; I5/I12 | HUB | More reliable constraint satisfaction and explainable rule checking than neural-only and symbolic-only baselines |
| F11 | Advanced Planning & Control | HUB H7/H8/H9/H10/H11/H12/H18/H19/H23; EL_AI E4/E6/E18 | HUB | Higher plan completion and recovery quality under bounded resources, injected failures and changing constraints |
| F12 | Distributed Intelligence | HUB H21/H22/H23/H24/H25/H27/H28; X1/X5/X7/X15/X20/X21 | HUB | Demonstrable availability, throughput or latency improvement after network and coordination overhead |
| F13 | Autonomous Software Engineering | HUB H5/H6/H7/H8/H11/H12/H18/H19/H29; EL_AGENT only for separately authorized local workflows | HUB | Better verified change quality and cycle time than baseline, with no increase in escaped defects or security findings |
| F14 | AI Research Acceleration | HUB I1–I15; ML0/ML1/ML12/ML17; H15/H18 | HUB | Measured reduction in time-to-reproducible-result while preserving citation quality and independent verification |
| F15 | Adaptive Computing & Optimization | HUB H23/H28; ML4/ML14/ML15; EL_AGENT D5 | HUB | Lower cost/latency/resource use at a statistically and operationally acceptable quality level |
| F16 | Advanced Human-AI Collaboration | HUB H6/H7/H8/H18/H19; EL_AI E1/E2/E3/E4/E6/E17; MR_SIAVASH_AI A5 | HUB coordinates; products own UX | Better shared task outcomes, user comprehension and correction rates without reducing user control |
| F17 | Scientific Discovery Systems | HUB I2/I5/I7/I12/I13/I14; ML12/ML13/ML17; H18 | HUB | Independently replicated discoveries or useful hypotheses that survive expert review and preregistered tests |
| F18 | Future Intelligence Research | HUB H30/H31/H32; I12/I13/I14; ML17 | HUB | New, falsifiable research results with reproducible evidence, explicit limitations and independent review |

## 4. Phase-specific feasibility and risk gates

The universal R0–R4 lifecycle applies to every phase. The additional controls below are mandatory specializations, not optional suggestions.

| Phase | Feasibility questions | Mandatory risk controls / stop conditions |
|---|---|---|
| F0 | Can reasoning gains be measured on held-out tasks and compared with a fixed baseline? | Detect unsupported certainty, preserve uncertainty, test adversarial inputs; stop if gains disappear under independent evaluation |
| F1 | Are sources accessible, current, citable and sufficient to reproduce experiments? | No autonomous real-world experiments with safety impact; human review of methods, claims and citations; stop on unverifiable evidence |
| F2 | Is personalization useful with the minimum necessary data? | Explicit consent, inspect/correct/export/delete, purpose limitation, no identity impersonation or consequential action on the user's behalf |
| F3 | Can agent roles, handoffs, budgets and failure compensation be bounded? | Isolated identities, per-agent scopes, delegation ceilings, immutable audit and global kill switch; no privilege inheritance by delegation |
| F4 | Can new knowledge be provenance-tracked, versioned and rolled back? | No silent overwrites; conflict retention, source trust labels, expiry and reversible consolidation |
| F5 | Are supported OS/app APIs stable and testable on real target devices? | Allowlisted actions, visible execution, least privilege, confirmation for consequential actions, no unrestricted shell or stealth control |
| F6 | Does the simulator match observed reality within declared error bounds? | Clearly label simulated vs observed values; never use an unvalidated simulation as sole authority for safety-critical decisions |
| F7 | Can architecture comparisons be reproduced at matched data/compute budgets? | License review, bounded compute, isolated prototypes, no automatic replacement of production models |
| F8 | Can modalities be evaluated independently and jointly with consented data? | Minimize media retention, protect biometric/sensitive content, enforce content and size limits, preserve modality provenance |
| F9 | Can learning avoid catastrophic forgetting and data poisoning? | Approved data only, held-out regression suite, drift monitoring, immutable model versions and immediate rollback |
| F10 | Can symbolic rules be audited and neural outputs be checked against them? | Versioned rules, conflict handling and proof checking; generated proofs are not trusted without independent verification |
| F11 | Can plans recover safely from unknown outcomes and partial completion? | Hard budgets/deadlines, idempotency, checkpoints, pause/cancel/kill switch and reauthorization at every privileged boundary |
| F12 | Does distribution outperform a simpler single-node design after overhead? | Mutual authentication, encryption, tenant isolation, bounded message queues, replay protection and node revocation |
| F13 | Can generated changes pass independent tests and security review? | Sandboxed builds, no production secrets, protected branches, human review for high-impact changes and no direct self-merge/deploy |
| F14 | Can research acceleration be measured without lowering evidence quality? | Citation provenance, reproducibility, source-date checks and human approval before external disclosure |
| F15 | Are optimization gains stable across representative workloads and hardware? | Resource ceilings, fairness, thermal/memory limits, quality floors and rollback to known-good profiles |
| F16 | Does collaboration improve outcomes and preserve user understanding? | Clear responsibility, override and correction controls, no manipulative dependence, preserve user decision authority |
| F17 | Are discoveries falsifiable, ethically testable and independently replicable? | Expert review, lawful data, approved laboratory protocols and no unreviewed real-world experimentation |
| F18 | Is the question scientifically meaningful and safely bounded? | No self-authorized capability escalation, policy rewriting or deployment; stop if independent oversight or reproducibility is absent |

## 5. Shared evaluation protocol

Every F-phase evaluation must define a phase-specific benchmark before observing the result. At minimum:

- **Baseline:** strongest practical existing method, not an intentionally weak strawman.
- **Task set:** representative, held-out and versioned; document exclusions and known bias.
- **Metrics:** task outcome, error categories, uncertainty/calibration where relevant, latency, memory/compute, cost and human review burden.
- **Reproducibility:** code revision, configuration digest, seed where applicable, evaluator version and dataset snapshot.
- **Negative tests:** malformed inputs, adversarial prompts, permission denial, unavailable dependencies, timeouts, partial failure and recovery.
- **Independent review:** reviewer must not be the sole author of the implementation or the only source of the claimed result for high-impact adoption.
- **Decision record:** pass/fail/inconclusive, residual risk, limitations, next action and evidence references.

Do not collapse all dimensions into one score. A quality gain cannot compensate for a failed privacy, safety, legal or authorization gate.

## 6. Portfolio status vocabulary

Use these exact phase statuses:

- `PROPOSED`: idea recorded; no accepted research brief.
- `RESEARCHING`: R0 accepted; feasibility work underway.
- `PROTOTYPE`: R1 passed; isolated prototype is being built.
- `VALIDATING`: prototype exists; R3 evaluation is underway.
- `PILOT`: R3 passed; limited, reversible R4 deployment is approved.
- `PRODUCTION_APPROVED`: all phase-specific adoption gates passed and rollout scope is explicitly approved.
- `DEFERRED`: useful candidate, but dependencies/resources/risks make current execution unjustified.
- `REJECTED`: evidence shows insufficient value, infeasibility or unacceptable residual risk.

A phase status is separate from code status, CI status, deployment status and live acceptance. Never infer one from another.

## 7. Core independence and integration policy

1. Core release is independent of F0–F18. A missing F-phase must never block Core release unless a specific, documented Core requirement depends on it.
2. Research prototypes live in isolated branches, test environments or explicitly provisioned sandboxes. They do not modify production policy, persistent memory, provider routing or user data by default.
3. Promotion to a product requires a versioned contract, owner, security/privacy review, consumer compatibility tests, operational monitoring and rollback.
4. F-phase research must reuse HUB's existing Work Order, ML Lab, Innovation Engine, dataset governance, evaluation, budget and audit foundations. Do not create a parallel registry, database, evaluator or agent control plane.
5. Product ownership remains with the relevant repository. A research program does not grant HUB permission to execute desktop actions owned by EL_AGENT or expose private data through the public website.
6. External publishing, model distribution, paid compute, dataset acquisition, production rollout and irreversible data changes remain separate approval-gated operations.

## 8. Initial execution order

The first bounded candidate has a draft research brief: [F0 Advanced Reasoning Systems — Research Brief v0.1](F0_ADVANCED_REASONING_RESEARCH_BRIEF.md). It is **R0 draft / NOT APPROVED TO EXECUTE**; it does not authorize benchmark execution, paid compute, training or external actions.



Do not implement all 19 tracks in parallel. First close the shared governance and evidence foundation, then run small experiments with the highest reuse and lowest dependency cost.

1. **Portfolio mapping:** keep this document aligned with the compact H/I/ML/D/E/A/X phase inventories and ADR-0051.
2. **Research record reuse:** use the existing HUB ML Lab registry for dataset metadata, reproducibility records, benchmark evidence and artifact lineage; extend it only through reviewed, additive changes.
3. **Work Order integration:** every active F-phase experiment must have a bounded Work Order with acceptance criteria, budget, owner and rollback/stop condition.
4. **Evaluation integration:** reuse H18 and ML12/ML13; add phase-specific evaluators only when the existing evaluator contract cannot express the requirement.
5. **First pilot candidates:** F0, F4, F11 and F16 may be explored as small, read-only/advisory prototypes after their R0/R1 briefs are approved. This is a priority proposal, not authorization for autonomous execution.
6. **Long-horizon tracks:** F7, F9, F17 and F18 remain research-only until data, compute, staffing and independent review gates are satisfied.
7. **Periodic audit:** publish an evidence-dated status update; stale evidence must be marked stale, and no phase may be promoted from a roadmap entry alone.

## 9. Definition of Done for an F-phase

An F-phase is DONE only when:

- its problem, hypothesis, intended user and acceptance criteria are traceable to an approved Work Order;
- the correct owning repository contains the implementation;
- value, feasibility and risk-control evidence are independently reviewable;
- positive, negative, authorization, bounds, failure and recovery tests pass;
- data/model/code lineage and resource usage are recorded where applicable;
- dependent products pass versioned contract and privacy tests;
- security, legal and human-oversight requirements are satisfied;
- exact-head CI and current-main checks pass before and after merge;
- pilot/production acceptance, monitoring, rollback and residual risks are recorded separately where applicable.

A proposal, prototype, green CI, merged PR or successful demo alone cannot close an F-phase.
