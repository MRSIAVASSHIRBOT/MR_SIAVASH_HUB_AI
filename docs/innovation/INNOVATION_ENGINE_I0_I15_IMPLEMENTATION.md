# Innovation Engine I0–I15: implementation and acceptance record

**Implementation branch:** `feat/innovation-engine-i0-i15-20261129`  
**Schema:** migration 62, `owner_scoped_innovation_engine`  
**Runtime owner:** MR_SIAVASH_HUB_AI  
**Status:** first integrated vertical slice; not a claim that all I0–I15 acceptance gates are closed.

## Architecture and safety boundary

The Innovation Engine is hosted by HUB and reuses the existing research opportunity/evidence registry, platform authentication, SQLite migration system and delivery governance. It does not create a new product, shared database, autonomous code execution environment or legal patent-review service.

The new `mrhub.innovation` repository owns six owner-scoped records: ideas, experiments, prototypes, benchmarks, adoption decisions and invention/provenance records. API routes are mounted under `/innovation` and require the existing authenticated-user dependency. Every read/write query is owner-scoped. Cross-owner identifiers return not-found rather than exposing resource existence.

Prototype records store a relative artifact reference, SHA-256 digest and isolation notes. They do not execute artifacts, install packages, load plugins or deploy code. Artifact references reject absolute paths and path traversal. An experiment is a recorded protocol/result; this service does not schedule or execute arbitrary experiments. A benchmark is initially reported; the owner must attach a separate verification evidence reference before it can be marked verified. That state is an owner attestation, not an independent third-party certification.

Prototype acceptance requires a verified benchmark linked to that prototype. Adoption proposals require a validated idea, accepted prototype, verified benchmark, ADR reference, acceptance evidence and rollback plan. Approval is recorded as an owner decision. It does not automatically modify production architecture or merge/deploy code. Production adoption still requires the normal review, CI, release and environment gates.

## Phase-by-phase evidence and remaining gates

| Phase | Current status | Implemented evidence | Remaining acceptance |
|---|---|---|---|
| I0 Governance | PARTIAL | Authenticated routes, owner scope, immutable migration 62, explicit lifecycle and adoption gates | Named phase owner, risk/cost/legal/privacy review, policy approval and operating metrics |
| I1 Opportunity discovery | PARTIAL | Reuses `/research/opportunities`, evidence and feedback lifecycle; innovation idea records can link to an owned opportunity | Automated opportunity discovery, deduplication, source quality scoring and triage workflow |
| I2 Research/prior art | PARTIAL | Evidence-gated prior-art status requires a typed review record with an evidence reference before closure | Source search, citations, publication dates, license/IP review and independently reviewed search protocol |
| I3 Idea generation | PARTIAL | Structured owner-authored ideas capture problem, concept, domain tags and explicitly unverified novelty claim | Controlled AI-assisted generation, diversity scoring, provenance and evaluation against constraints |
| I4 Cross-domain synthesis | PARTIAL | Ideas can carry multiple normalized domain tags; existing specialist/disagreement records remain upstream dependencies | Actual synthesis workflow with source provenance, conflict retention and reviewer assessment |
| I5 Hypothesis/experiment design | PARTIAL | Experiment records require hypothesis, protocol, acceptance criteria, configuration digest and bounded random seed | Versioned protocol templates, independent reproducibility and automated evaluator |
| I6 Prototype engineering | PARTIAL | Owner-scoped prototype registry, artifact digest, relative reference and isolation metadata | Provisioned sandbox/branch, dependency lock, resource quotas, SBOM and artifact scanning |
| I7 Simulation/benchmarking | PARTIAL | Baseline/observed metrics, units, sample size, evaluator version, config digest and verification evidence | Executable benchmark harness, baseline datasets, repeat runs, statistical uncertainty and independent verification |
| I8 Experiment management | PARTIAL | Durable planned/completed/failed lifecycle and result evidence | Queue/worker integration, cancellation, retries, budget enforcement and automated experiment scheduling |
| I9 Adaptive architecture | PLANNED / GATED | Adoption record captures ADR and rollback plan | Architecture-diff proposal, staged rollout, canary, health gates and tested rollback automation |
| I10 Advanced customization | PARTIAL | Existing versioned prompt/profile and model configuration capabilities are mapped as dependencies | Unified innovation profile catalog, compatibility matrix and profile evaluation suite |
| I11 Plugin/extension innovation | PARTIAL | Existing tool/plugin manifest, trust and grant boundaries are reused; adoption does not grant execution | Extension SDK, isolated test harness, signing, permission review and lifecycle automation |
| I12 Algorithm/model research | PLANNED / GATED | Existing ML Lab dataset/experiment/artifact/benchmark registry is the intended owner | Explicit link contracts, reproducible algorithm experiments, compute budgets and independent benchmark verification |
| I13 Invention documentation | PARTIAL | Typed invention records store content, optional evidence reference and content SHA-256 | Immutable event history, trusted timestamps/signatures, disclosure workflow, authorship review and legal counsel |
| I14 Controlled adoption | PARTIAL | Proposal requires validated idea, accepted prototype, verified benchmark, ADR, acceptance evidence and rollback plan; explicit decision is persisted | Independent reviewer separation, CI/release gates, deployment controls, canary and operational rollback evidence |
| I15 Portfolio management | PARTIAL | Authenticated `/innovation/portfolio` endpoints persist owner-scoped review history, weighted 0–100 priority scores, effort/risk adjustments and dependency references; current view ranks each idea by its latest review | Capacity planning, validated dependency graph, strategic portfolio targets, quarterly governance, archive policy and independent review |

## I15 portfolio prioritization (migration 63)

The portfolio review API records five 0–5 dimensions (strategic fit, expected impact, feasibility, confidence and urgency), effort points (0–100), risk points (0–5), rationale and dependency references. The score is a transparent decision-support heuristic: weighted dimensions (30%, 25%, 20%, 15%, 10%) are normalized to 0–100, then adjusted by effort and risk multipliers. Review history is retained; the portfolio view uses the latest review per idea. This is not an objective measure, does not automatically approve work, and does not yet validate dependency references against a project graph or perform capacity planning.

New endpoints:
- `GET /innovation/portfolio`
- `POST /innovation/portfolio/reviews`

## API surface

- `GET /innovation/ideas`
- `POST /innovation/ideas`
- `POST /innovation/experiments`
- `POST /innovation/experiments/{experiment_id}/complete`
- `POST /innovation/prototypes`
- `POST /innovation/benchmarks`
- `POST /innovation/benchmarks/{benchmark_id}/verify`
- `POST /innovation/prototypes/{prototype_id}/accept`
- `POST /innovation/adoptions`
- `POST /innovation/adoptions/{decision_id}/decide`
- `POST /innovation/records`\n- `PATCH /innovation/ideas/{idea_id}/prior-art`

## Verification plan

The branch adds API tests for the complete experiment → prototype → benchmark → acceptance → adoption flow, rejection of unsafe artifact paths, rejection of adoption without verified evidence, authentication and schema migration 62. CI must execute these tests against the branch before the work can be considered merge-ready.

## Explicit non-claims

- No legal claim of invention, patentability, novelty or freedom to operate is made.
- No external prior-art search is performed by this module.
- No arbitrary code, prototype, plugin or extension is executed.
- No production architecture, deployment, public account or external service is changed by recording an adoption decision.
- A successful CI run does not establish live deployment, production acceptance or independent scientific reproducibility.
