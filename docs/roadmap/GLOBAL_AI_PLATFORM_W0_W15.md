# Global AI Platform — W0–W15

- Program ID: GLOBAL-PLATFORM-W0-W15
- Canonical repository: MR_SIAVASH_HUB_AI
- Coordinator: HUB architecture and governance
- Portfolio authority: ADR-0051
- Governance authority: G0–G12
- V6.1 namespace / milestone authority: https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/676
- National-program cross-reference: N0–N22
- Status: Initial implementation baseline; no W phase is declared complete

## 1. Purpose and authority

W0–W15 define the international product and platform horizon after product quality, operational reliability, and accountable governance have been demonstrated. They form a capability program, not sixteen independent services, a fifth product, or permission to launch in any country.

The V6.1 execution overlay remains authoritative for identifier arithmetic, milestone relationships, status vocabulary, and registry rules. The compact four-product technical phase inventory remains authoritative for executable product ownership. This document must not create a second phase database, a second Work Order lifecycle, or a shared cross-product database.

A global codebase does not imply globally uniform data handling, legal compliance, support, identity federation, or model availability. Each target market is a separately governed release target.

## 2. Program-level rules

1. Global Core, Regional Sovereignty: shared logical capabilities with separately governed regional processing and data boundaries.
2. Provider Independence: replaceable provider adapters and explicit routing. No silent local-to-cloud or provider-to-provider fallback.
3. Compliance by Design: identify applicable obligations before market launch and map them to technical and operational controls.
4. Security and Safety by Default: threat modelling, privacy, AI safety, resilience, and independent assurance span every phase.
5. Evidence-Based Expansion: market entry depends on measured evidence and accountable approvals, not roadmap presence.
6. No Ambient Trust: no shared databases, implicit identity federation, inherited permissions, or unrestricted transfer of private context.
7. Fail Closed: unknown regions, missing policies, expired reviews, unsupported providers/models, and unreviewed transfers are not treated as permitted.

Market discovery and non-production research may begin when a stable product, a bounded use case, and an accountable owner exist. Production expansion additionally requires product acceptance, a named market, legal and data review, security assurance, service ownership, support, cost approval, rollback, and a market-specific release decision. Approval in one market never approves another.

## 3. Canonical W0–W15 phase inventory

| Phase | Canonical title | Primary owner / contributors | Main deliverables | Initial status |
|---|---|---|---|---|
| W0 | Global Product Strategy | HUB, ecosystem owner, product owners | Market hypotheses, target segments, use cases, value proposition, entry criteria, market risk and prioritization | PLANNED |
| W1 | International Architecture | HUB architecture, all product owners | Provider-neutral contracts, control-plane boundaries, regional execution model, portability and isolation decisions | IN_PROGRESS |
| W2 | Global Localization | Product owners, language and accessibility reviewers | Locale catalog, language/RTL support, cultural review, localized UX/content, locale-aware tests | PLANNED |
| W3 | Regional Data Governance | HUB coordination, data owners, qualified regional reviewers | Region profiles, data classification, residency/retention rules, transfer matrix, processor/model allow-lists | IN_PROGRESS |
| W4 | Global Identity & Federation | HUB identity coordination, EL_AI, EL_AGENT, Website | Federated identity contracts, tenant/org boundaries, issuer/audience/scope mapping, lifecycle and revocation controls | PLANNED |
| W5 | International API Platform | HUB API governance, Website public Gateway, product API owners | Versioned APIs, developer portal, SDK policy, quotas, regional routing and compatibility lifecycle | PLANNED |
| W6 | Global Model Portfolio | HUB model platform, product model consumers | Model/provider registry, regional availability, language capability records, routing constraints and fallback policy | PLANNED |
| W7 | Multilingual Benchmarking | HUB evaluation, product owners, independent language/domain reviewers | Reproducible language/domain benchmarks, cultural evaluation, safety tests and quality summaries | PLANNED |
| W8 | Global Infrastructure | HUB infrastructure coordination, accountable deployment owners | Region capacity plan, deployment templates, storage/compute boundaries, disaster recovery and provider exit design | PLANNED |
| W9 | International Compatibility | HUB contract governance, all product owners | Protocol/schema compatibility, conformance suite, version negotiation and deprecation policy | PLANNED |
| W10 | Global Security Assurance | Independent Security Assurance, all product owners | Regional threat models, independent security review, AI safety, incident readiness, user redress, transparency and regional release assurance | IN_PROGRESS |
| W11 | International Compliance | Ecosystem owner, qualified legal/privacy advisers, product owners | Jurisdiction register, obligations matrix, control mapping, evidence, review expiry and market approval record | IN_PROGRESS |
| W12 | Global Support & Operations | Product operations owners, regional support partners | Support coverage, service ownership, SLO baselines, incident escalation, runbooks and service continuity | PLANNED |
| W13 | International Research Collaboration | HUB research coordination, participating institutions | Collaboration agreements, research ethics, data/IP controls, reproducibility and publication review | PLANNED |
| W14 | Global Transparency & Accountability | Ecosystem owner, independent reviewers, product owners | Transparency reporting, system/model documentation, appeal and complaint handling, accountability process | PLANNED |
| W15 | Global Ecosystem Expansion | Ecosystem owner, product/market owners | Market rollout decision, partner ecosystem, localization release, operational handover and post-entry review | PLANNED |

### W10 identifier history

V6.0 already defines W10 as Global Security Assurance. The V6.1 execution overlay audit records that the missing-W10 finding was not reproduced and directs the program to retain W10 and audit its dependencies and acceptance criteria. This plan preserves the existing canonical ID and title. Its acceptance scope includes AI safety, transparency, accountability, incident readiness, user redress and regional release assurance; these responsibilities do not create a second phase or rename the existing one.

## 4. Phase scope, dependencies and exit criteria

### W0 — Global Product Strategy
Scope: market research, customer/problem discovery, product positioning, target-segment selection, competitive and delivery constraints, pricing hypotheses, partner requirements, and a market-entry decision record.
Dependencies: G0–G3, G5–G6, evidence from the owning compact product phases, and relevant N-program findings.
Exit: each proposed market has a named product/use case, evidence source, customer segment, value hypothesis, known assumptions, risk owner, delivery constraints, and explicit go/no-go criteria. Unsupported market-size and revenue claims are excluded.

### W1 — International Architecture
Scope: Global Core and Regional Cell contracts, region-aware routing, portable identity/provider adapters, data-plane isolation, control-plane boundaries, and product ownership. Preserve the modular-monolith/small-process approach until measured operations justify service separation.
Dependencies: ADR-0051, X0–X2, X4, X6, X8, X19, X21, W3, W10 and W11.
Exit: reviewed architecture and data-flow diagrams identify data owners, processing locations, trust boundaries, identity audiences, providers, failure modes, transfer paths, audit events and rollback routes. No implicit shared database or global administrator bypass.

### W2 — Global Localization
Scope: locale negotiation, language/region tags, Unicode, RTL/LTR, pluralization, dates/calendars, number/currency/unit formatting, accessibility, language-specific model quality and cultural review. Translation alone is insufficient.
Dependencies: W0/W1, Website A17, EL_AI locale/session boundaries, EL_AGENT platform locale capabilities.
Exit: each released locale passes automated formatting, RTL and accessibility checks plus human language/cultural review for critical journeys. Unsupported locales fail clearly rather than silently mixing languages.

### W3 — Regional Data Governance
Scope: data classification, purpose limitation, residency, retention, deletion, encryption/key ownership, processor restrictions, approved storage locations and explicit cross-region transfer rules. The owning product remains accountable for its records.
Dependencies: G9/G12, X7/X8, IP provenance, W1, W10 and W11.
Exit: every processing path identifies data class, purpose, source/destination, provider/model, retention, owner, review evidence and transfer decision. Unknown or expired policies block transfer. Include backups, support access, telemetry, subprocessors and disaster recovery in data-flow inventories.

### W4 — Global Identity & Federation
Scope: human, agent, service and device principals; issuer/audience/scope mapping; tenant and organization isolation; session lifecycle, consent, revocation, federation and account recovery.
Dependencies: X2/X3/X21, HUB H11, EL_AI identity, EL_AGENT device identity and Website public identity.
Exit: cross-organization access requires verified trust and least-privilege scopes. Issuer/audience mismatch, expired/revoked identity, unknown organization and cross-tenant access are denied and audited.

### W5 — International API Platform
Scope: versioned APIs, OpenAPI/schema contracts, developer portal, SDK lifecycle, regional quotas, usage metering, workload identity, webhook security, support and deprecation.
Dependencies: HUB H12, X1/X4/X18/X22, W1, W3, W4 and W9.
Exit: a developer can use documented supported APIs in an approved market. Contract tests cover authentication, authorization, quotas, idempotency, error envelopes, disclosure and backwards compatibility.

### W6 — Global Model Portfolio
Scope: model/provider registry, language/domain capability metadata, provider location, allowed use, model license/provenance, regional eligibility, cost/latency/reliability and explicit routing/fallback policy.
Dependencies: HUB H14, X11, ML0–ML17, IP model/data provenance, W3, W7 and W10.
Exit: every model has versioned provenance, license/use review, benchmark evidence and region-specific availability. Routing cannot select an unapproved provider/model or silently move data to another region/provider.

### W7 — Multilingual Benchmarking
Scope: reproducible evaluation sets and protocols across supported languages, dialects, domains and user groups; reasoning, translation, retrieval, factuality, bias, safety, robustness and accessibility.
Dependencies: HUB H10, ML evaluation, IP data provenance, W2, W6 and W10.
Exit: benchmark reports include dataset/license, model/configuration versions, sample limitations, metrics, uncertainty, failure cases and human-review methodology. Aggregate scores cannot hide a weak language or high-risk failure class.

### W8 — Global Infrastructure
Scope: regional capacity, compute/storage/network planning, deployment templates, data-plane isolation, observability, backup, disaster recovery, availability, cost ceilings and provider exit.
Dependencies: INF0–INF16, HUB H15/H16/H18/H19, W1, W3, W10 and W12.
Exit: each approved region has a measured workload model, tested recovery procedure, data-residency evidence, cost owner, quota/limit record, rollback path and dependency failure test. No paid provisioning without explicit cost-owner approval.

### W9 — International Compatibility
Scope: standard protocols, API/data/identity schemas, model interfaces, version negotiation, conformance suites, interoperability and deprecation policy.
Dependencies: X1/X4/X19/X21/X23, W1, W4, W5 and W6.
Exit: producer/consumer compatibility is tested across supported versions; malformed, unsupported and downgraded protocols fail safely. Evidence is tied to exact versions and source commits.

### W10 — Global Security Assurance
Scope: independent security and AI safety assurance across products, regions, models, supply chain, operations and user-impacting workflows. Separate implementation owners from independent assurance reviewers.
Dependencies: G7–G9/G12, X8, IP4–IP6, existing security controls, W1/W3/W6/W7/W8/W11.
Exit: market-specific threat models, safety evaluations, security test evidence, independent findings/remediation, incident response, revocation and recovery drills exist. High-impact use cases include meaningful human oversight, user notice, complaint/appeal and remedies as applicable.

### W11 — International Compliance
Scope: maintain a versioned jurisdiction register; identify applicable obligations for each product/use case/data category; map obligations to controls, owners, tests, contracts, evidence and review dates. Qualified legal/privacy reviewers own legal interpretations and approvals.
Dependencies: G12, N-program legal work, W0/W1/W3/W10 and target-market decision.
Exit: each proposed market has an applicability record, control matrix, accountable owner, evidence links, open gaps, review/expiry date and documented launch decision. Generated analysis is not legal advice or certification.
Boundary with W3: W11 determines and records which obligations apply. W3 implements the technical/data-governance controls selected to address those obligations. Neither substitutes for the other.

### W12 — Global Support & Operations
Scope: service ownership, regional support language/time coverage, incident severity/escalation, runbooks, SLA/SLO definitions, status communication, continuity and customer success.
Dependencies: HUB H15/H19, W2, W8, W10, W11 and W14.
Exit: each launched market has a named operator, support process, incident handoff, tested runbooks, status communication and measured service baseline. Numeric SLOs require workload evidence and owner approval.

### W13 — International Research Collaboration
Scope: university/industry collaboration, research ethics, data access agreements, publication workflow, IP ownership, reproducibility, security and cross-border research constraints.
Dependencies: I0–I15, ML0–ML17, IP0–IP12, W3, W10 and W11.
Exit: each collaboration has institutional contacts, approved protocol, lawful data basis, access scopes, IP/publication terms, reproducibility package and independent review where applicable.

### W14 — Global Transparency & Accountability
Scope: system/model documentation, transparency reports, public performance/limitations, material incident disclosure, complaint and appeal paths, accessibility and external accountability.
Dependencies: G8/G12, IP0–IP12, W7, W10, W11 and W12.
Exit: public claims are traceable to measured evidence; limitations/gaps are disclosed; complaints have an accountable owner and auditable outcome; disclosures respect privacy, security and law.

### W15 — Global Ecosystem Expansion
Scope: controlled market rollout, partnerships, developer ecosystem, distribution, localized support, integration lifecycle and post-entry review.
Dependencies: W0–W14 as applicable, national/global entry gates and product-specific release evidence.
Exit: every launch has a market-specific decision record, approved product/use case, legal/data/security review, service owner, support path, cost ceiling, rollback/exit plan and post-launch review. Approval in one jurisdiction never propagates to another.

## 5. Cross-product ownership and integration

| Product / role | W responsibilities | Boundary |
|---|---|---|
| HUB | Program registry, architecture, policy contracts, regional policy evaluation, model/provider metadata, cross-product audit and coordination | Does not own Telegram UX, public identity, device-local execution or legal interpretation |
| EL_AI | Telegram/conversation localization, channel identity, user notice, regional user-facing delivery and support handoff | Does not become a second global policy engine or shared private-data store |
| EL_AGENT | Device-local locale, identity, policy and offline-safe local execution where supported | Device state stays local; federation does not grant remote control |
| MR_SIAVASH_AI | Public localization, public API/Gateway, developer experience, privacy notices and public status/transparency surfaces | Public Gateway never receives private HUB memory, credentials or task authority |
| Independent Security Assurance | Independent threat/safety review, security assessment, audit and closure verification | Must not self-approve implementation findings |
| Qualified regional legal/privacy advisers | Jurisdictional applicability and legal/privacy review | Legal approval cannot be inferred from code, model output or repository ownership |

Cross-product integration uses authenticated, scoped, versioned contracts and consumer acceptance tests. Products do not share database files or secrets. The active portfolio remains four products under ADR-0051; MR_SIAVASH_EL_IR_BOT and Gshop are out of scope.

## 6. Initial technical implementation: regional policy foundation

The first executable slice is the deterministic RegionalPolicyEngine in backend/mrhub/security/region_policy.py.

It provides:

- Immutable, strict RegionProfile records with jurisdiction identifiers, region and jurisdiction allow-lists, purpose/data/provider/model allow-lists, accountable owner, reviewer, evidence reference, policy version and review validity.
- A RegionalTransferRequest contract containing both processing regions and both legal-jurisdiction identifiers, a controlled Purpose ID, data classification, provider and model.
- A request jurisdiction must be present in its corresponding region profile; the engine does not infer jurisdiction from a region name.
- Mutual permission for cross-region processing: the source explicitly allows outbound processing and the destination explicitly accepts inbound processing.
- Mutual permission for cross-jurisdiction processing: the source permits outbound processing to the destination jurisdiction and the destination permits inbound processing from the source jurisdiction, even when both workloads are hosted in the same region.
- Both relevant profiles must explicitly allow the Purpose ID, data classification, provider and model. Empty allow-lists remain non-permissive.
- Fail-closed outcomes for unknown regions, jurisdiction/profile mismatches, missing transfer permissions, unapproved purposes/data/providers/models, and unreviewed, future-effective, suspended or expired review records.
- Evaluation-only results that include the jurisdiction pair and explicitly state execution_authorized=false and transfer_executed=false.

The RegionalPolicyEngine remains evaluation-only and is not wired to data-transfer execution. Migration 64 now persists owner-scoped, versioned regional policy drafts and distinct jurisdiction control records; an authenticated API supports draft creation, listing and retrieval. Drafts are immutable snapshots, fingerprinted, and audited. Empty allow-lists remain deny-all. The current API intentionally cannot approve, activate, suspend or revoke a policy: the repository's current authentication model has one local owner and does not yet provide an independently authenticated reviewer role. The schema reserves an independent reviewer receipt with a database constraint preventing self-approval, but no approval endpoint is exposed until reviewer identity, authorization and evidence controls are implemented and tested.

The jurisdiction records separate purpose/data/provider/model allow-lists, retention settings, storage/processing regions, cross-border transfer declarations and obligation evidence references. These are owner-supplied declarations, not legal findings. This code does not contain country-specific legal rules, infer legal bases, select providers, move data, or establish that any country or jurisdiction is legally approved. A reviewed profile is an input record, not a legal opinion. Independent reviewer onboarding, approval/revocation transitions, backup/restore, audit lifecycle, key/secret governance and cross-product consumers remain follow-up work.
## 7. Delivery tracks and Work Order mapping

The following `GT-` identifiers are planning tracks, not formal G11 Work Orders. The single authoritative Work Order lifecycle remains in the [G11 Work Order Registry](../management/ECOSYSTEM_WORK_ORDERS.md). Formal Work Orders must have one owning repository and one bounded outcome.

| Track | Scope | Phase coverage | Current state | Exit evidence |
|---|---|---|---|---|
| GT-001 | W0–W15 registry, ownership/dependency map and acceptance definitions | W0–W15 | IN REVIEW | Reviewed phase registry, exact identifiers, owners and acceptance mapping |
| GT-002 | Regional Policy Engine contract and deterministic fail-closed evaluation | W1, W3, W10, W11 | IN REVIEW | Unit/negative tests, strict schemas, review expiry and non-execution guarantees |
| GT-003 | Versioned region and jurisdiction subprofiles, owner-scoped approval, jurisdiction-specific control sets and audit lifecycle | W3, W10, W11 | IN_PROGRESS | Migration 64 persists owner-scoped immutable drafts and jurisdiction controls; authenticated create/list/read API and draft audit event exist; independent reviewer onboarding, approval/revocation transitions, backup/restore and audit lifecycle remain open |
| GT-004 | Authenticated evaluation API and consumer contracts | W1, W3, W4, W5, W9 | PLANNED | OpenAPI/schema, authorization, rate-limit, privacy and consumer contract tests |
| GT-005 | Product-side regional data controls and integration acceptance | W2–W9, W12 | PLANNED | Separate product-owned Work Orders and acceptance in EL_AI, EL_AGENT and MR_SIAVASH_AI |
| GT-006 | Market-specific legal, security, operations and launch readiness | W0, W10–W15 | OWNER / EXTERNAL REVIEW GATE | Qualified legal/security review, named operators, cost approval and market go/no-go |

Track identifiers support sequencing only; they do not replace stable Work Order IDs or phase status. GT-005 must split into linked Work Orders owned by the relevant product repositories before implementation. Each formal Work Order is recorded in G11. Cross-product work uses linked product-owned Work Orders with a shared integration reference. HUB must not edit another product's implementation.

The current coordinating Work Order is **WO-GOV-014**, recorded in G11. It covers the HUB-owned W0–W15 baseline, evaluation-only RegionalPolicyEngine, migration 64 jurisdiction-draft store after H18 migration 62 and Innovation migration 63 and authenticated draft API. It does not approve policies, make later tracks IN_PROGRESS, or accept any market.

## 8. Definition of Done

A W phase is COMPLETED only when all applicable conditions are evidenced:

1. The phase has one accountable owner and bounded scope.
2. Inputs, outputs, dependencies, risks and acceptance criteria are documented.
3. Accepted product boundaries and versioned contracts are respected.
4. Negative, privacy, security, retry/recovery and compatibility tests pass where applicable.
5. Cross-product consumers accept the exact contract/version.
6. Independent review is complete for legal, privacy, safety or security-sensitive scope.
7. Source, CI, integration, local runtime, provider, device and production evidence are separately reported.
8. Evidence identifies exact source SHA and test/check run.
9. Rollback, disable, revocation, deletion and recovery behavior are documented/tested as applicable.
10. Remaining risks, owner gates and linked Work Orders are recorded.

COMPLETED/ACCEPTED is distinct from RELEASED. A release needs market/environment approval and post-release verification. A roadmap row, source file, open PR or successful unit test does not independently complete a phase.

## 9. Initial implementation status and limitations

- The V6.1 namespace registry already includes W0–W15 (16 identifiers). This document supplies the detailed W execution and acceptance crosswalk.
- W10 is an existing identifier titled Global Security Assurance in V6.0. The V6.1 execution overlay says the missing-W10 finding was not reproduced; this baseline preserves its ID/title and expands acceptance scope without creating W16 or a duplicate security program.
- The open master-blueprint draft PR #675 currently contains a contradictory sentence describing W10 as newly added. Reconcile that sentence with the source-verified V6.1 execution-overlay audit in PR #676 before merging the master-blueprint draft.
- G0–G12 governance, X8 data governance, IP provenance and the independent Security Assurance function are reusable foundations, not proof of global readiness.
- The RegionalPolicyEngine remains local deterministic evaluation code and is not connected to the persisted regional-policy draft store or product consumers. The draft store and authenticated draft API are implemented separately; neither authorizes nor executes a live data transfer.
- No jurisdiction, country, hosting region, provider, model, market, legal basis, certification or production environment is approved by this document.
- No global deployment, paid infrastructure, public launch, live provider activation or legal/compliance declaration is authorized by this baseline.

## 10. Change control

A material change to accepted product ownership, security authority, data ownership, identity federation or production topology requires a separately reviewed ADR. Jurisdiction-specific legal interpretation requires qualified review and dated evidence. A new market requires its own decision record. Historical identifiers remain traceable; do not renumber or overwrite them.
