# Ecosystem Work Order Registry — G11

- **Baseline:** 2026-11-29
- **Portfolio authority:** [ADR-0051](../architecture/decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md)
- **Delivery policy:** [Delivery Management Standard](DELIVERY_MANAGEMENT_STANDARD.md)
- **Reusable schema:** [Work Order Template](WORK_ORDER_TEMPLATE.md)
- **Risk authority:** [G9 Risk & Dependency Register](../governance/ECOSYSTEM_RISK_DEPENDENCY_REGISTER.md)
- **Portfolio catalogue:** [G10 Product Portfolio Catalogue](../product/PRODUCT_PORTFOLIO_CATALOG_G10.md)
- **Milestones:** [G11 Portfolio Milestone Register](PORTFOLIO_MILESTONE_REGISTER_G11.md)
- **Status:** Initial governance backlog; statuses are evidence states, not estimates of effort

## 1. Active governance Work Orders

| ID | Phase | Outcome | Owning repository / accountable role | Priority | Status | Dependencies / risks | Acceptance evidence |
|---|---|---|---|---|---|---|---|
| WO-GOV-001 | G0/G1/G4/G8 | Establish and accept the four-product scope, portfolio roles and ADR-0051 | HUB / ecosystem owner + architecture | P1 | ACCEPTED | D-01; R-02 | ADR-0051 and G0–G12 baseline merged on HUB main; EL_AI, EL_AGENT and Website entry points/roadmaps aligned in their respective main branches |
| WO-GOV-002 | G7 | Enforce protected main branches and required review/check policy | All four repositories / repository owner-admin | P1 | BLOCKED | D-02; R-01 | Effective rules read back from GitHub for HUB, EL_AI, EL_AGENT and Website; required checks run on exact PR heads |
| WO-GOV-003 | G6 | Complete per-repository baseline inventory at current exact main SHAs | Each repository / product maintainer | P1 | IN_PROGRESS | D-09; R-03, R-10, R-11 | [G6 inventory](../governance/REPOSITORY_BASELINE_G6.md) now records all four post-merge main SHAs, complete recursive tree counts, workflows, test/fixture paths, docs, manifests, migrations and CODEOWNERS. No recognized lockfiles were found; module/config internals, reproducible clean installs, exact-main CI completion and live/deployment freshness remain open |
| WO-GOV-004 | G2/G3 | Link requirements and use cases to owning product, Work Order and executable verification | HUB coordinates / product owners | P2 | IN_PROGRESS | R-12, R-13 | [Post-merge G2/G3 traceability](../traceability/REQUIREMENT_USECASE_TRACEABILITY.md) maps 44/44 FR/NFR IDs and 303 root-relative source/test file references, all verified against the four current main trees; 12/12 UC sequence headings are present. Exact test identifiers/results and Work Order links remain open |
| WO-GOV-005 | G8 | Establish ADR quality, unique identifier traceability and cross-product contract decision control | HUB / architecture owner | P1 | IN_PROGRESS | D-03, D-09; R-04, R-14 | Shared [ADR template](../architecture/decisions/ADR_TEMPLATE.md) and [ADR index](../architecture/ADR_INDEX.md) adopted; current portfolio decision ADR-0051 has a unique ID; collision aliases are inventoried; no implementation precedes required decision |
| WO-GOV-006 | G9 | Operate the centralized portfolio risk/dependency register | HUB / delivery coordinator + product risk owners | P1 | IN_PROGRESS | D-01…D-10; R-12 | Every active P0/P1 risk has accountable owner, mitigation, dependency, evidence, status and explicit accept/close decision |
| WO-GOV-007 | G11 | Adopt Work Order, milestone, release and evidence lifecycle | HUB / delivery coordinator + product maintainers | P1 | IN_PROGRESS | R-01, R-03, R-11, R-12 | Template, delivery standard and [milestone register](PORTFOLIO_MILESTONE_REGISTER_G11.md) exist; repository adoption, named operators, exact-SHA evidence and owner gates remain open |
| WO-GOV-008 | G12 | Complete licensing, privacy, operational ownership, backup and incident readiness review | Ecosystem owner + qualified adviser + product operators | P1 | OWNER GATE | D-04…D-08; R-05…R-09 | [G12 readiness checklist](../governance/LEGAL_OPERATIONAL_READINESS_CHECKLIST.md) completed with written legal/privacy review, named operators, restore drill, incident/rollback plan and explicit cost/live-service decisions |
| WO-GOV-010 | G3 | Reconcile logical use-case sequences against actual product APIs, schemas and state transitions | HUB coordinates / owning product maintainers | P2 | IN_PROGRESS | R-04, R-13; D-03, D-09 | [G3 sequence diagrams](../architecture/USE_CASE_SEQUENCE_DIAGRAMS.md) include 12 logical flows and verified route/adapter anchors; route/path references are linked to current product code. Product-maintainer review, full schemas/state/denial/recovery acceptance and exact E2E test runs remain open |
| WO-GOV-011 | G7 | Align CI and engineering standards across Python, Android and Website stacks | HUB coordinates / product maintainers + Security Assurance | P1 | IN_PROGRESS | R-01, R-10, R-15 | [G7 standards matrix](../governance/ENGINEERING_STANDARDS_MATRIX_G7.md) reflects merged immutable action pins, pip-audit/Ruff, workflow-security, Scorecard, checkout credential tests and CODEOWNERS across all four mains. Branch protection remains false on all four; HUB and EL_AI post-merge CI still have queued checks; independent assurance remains unassigned |
| WO-GOV-009 | G8 | Reconcile duplicate historical ADR identifiers with a backward-compatible alias/index plan | HUB / architecture owner + product maintainers | P2 | IN_PROGRESS | R-14 | [ADR Index](../architecture/ADR_INDEX.md) now records path-qualified 0042/0046 collisions and exact PR/issue provenance (#4, #3/commit 0caa506, #634, #627, #628, Issue #5 and Issue #512); 0047 is confirmed unique and 0041 is compact/dotted notation. Complete private/external citation review, decide canonical namespace, preserve all historical files and prepare a separately reviewed alias/link migration with regression coverage |
| WO-GOV-012 | G10 | Maintain the owner-reviewed product and capability portfolio | HUB coordinates / ecosystem owner + product maintainers | P1 | IN_PROGRESS | R-03, R-12; D-01, D-09 | [G10 catalogue](../product/PRODUCT_PORTFOLIO_CATALOG_G10.md) is integrated; each capability needs an accountable owner, approved priority, requirement/phase mapping, bounded Work Order and exact acceptance evidence |
| WO-GOV-013 | G5 | Verify maintainer, deputy, independent-assurance and release-operator assignments | HUB coordinates / ecosystem owner + product maintainers | P1 | IN_PROGRESS | R-01, R-12, R-15; D-02 | RACI records @MRSIAVASSHIRBOT as primary owner/maintainer and CODEOWNERS is read back on all four mains. Deputies, independent reviewer and environment-specific release operators remain unassigned/unverified; branch protection is false on all four and requires owner/admin configuration |
| WO-GOV-014 | G4 | Reconcile provider/consumer integration contracts and implementation status across all four products | HUB / architecture owner + EL_AI, EL_AGENT and Website maintainers | P1 | IN_PROGRESS | R-04, R-13; D-03, D-09 | [G4 integration matrix](../architecture/FOUR_PRODUCT_INTEGRATION_MATRIX_G4.md) maps all four ownership/data boundaries and exact source paths. Resolve the human Hybrid Contract v1.0.0 Approved vs manifest v1.1.0 proposed mismatch; keep Android foreground app.launch, Windows heartbeat-only and Website relay not implemented as distinct states. Any further task-relay or Website relay implementation requires separately scoped, reviewed consumer/provider Work Orders and acceptance; this governance Work Order does not authorize broad device/public control |

## 2. Work Order operating rules

1. The ID is stable for the lifetime of the item. If scope becomes materially different, supersede it and create a linked Work Order.
2. Exactly one repository is the implementation owner. Cross-repository work is represented by linked consumer/provider Work Orders and a shared integration identifier.
3. `READY` means dependencies, ownership and acceptance criteria are sufficiently clear to start. An owner gate cannot be treated as READY.
4. `IN_PROGRESS` requires an active branch or a recorded non-code action with a responsible owner and next evidence step.
5. `REVIEW` means the PR/artifact is available and checks are being evaluated; it does not mean accepted.
6. `ACCEPTED` requires all acceptance criteria and independent review evidence. `RELEASED` additionally requires intended-environment verification.
7. Status updates must include date, exact SHA/PR or owner decision, evidence links, and any changed dependency.
8. Do not close another contributor's work, rewrite their branch, or duplicate overlapping paths without coordination.
9. Do not claim that a G phase is DONE merely because its first Work Order or documentation artifact exists.

## 3. Next sequencing

1. WO-GOV-001 is ACCEPTED on 2026-11-27; retain the four-product boundary and ADR-0051 as current authority.
2. Keep WO-GOV-002 blocked until repository owner/admin applies and verifies the branch rules.
3. Run WO-GOV-003 against fresh exact-main snapshots, then update G6 and the dependency pins from observed facts.
4. Continue WO-GOV-004 and WO-GOV-010 against product requirements, sequence flows, APIs and tests; create consumer-side acceptance work where required.
5. Continue WO-GOV-005/009 for ADR index and historical ID compatibility; keep the existing accepted decisions intact.
6. Continue WO-GOV-011 for G7 workflow and standards parity.
7. Maintain WO-GOV-006/007 as ongoing controls; reconcile G9 risks and G11 milestones on every checkpoint.
8. Keep WO-GOV-008 behind the owner/legal/operations gate; complete the [G12 checklist](../governance/LEGAL_OPERATIONAL_READINESS_CHECKLIST.md) with accountable reviewers and do not invent legal or production acceptance.
9. Continue WO-GOV-013 until named deputies, an independent security reviewer, environment-specific release operators and enforced repository review controls are verified.
10. Continue WO-GOV-014 to reconcile G4 provider/consumer contract versions and platform-specific implementation states; create separately reviewed implementation Work Orders before widening any device or Website relay capability.

## 4. Status change log

| Date | Work Order | Change | Evidence |
|---|---|---|---|
| 2026-11-27 | WO-GOV-001 | Existing four-product/G0–G12 baseline identified in PR #639; retained in review rather than duplicated | [PR #639](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/639) |
| 2026-11-27 | WO-GOV-001 | Accepted: ADR-0051 and G0–G12 baseline merged to HUB main; EL_AI, EL_AGENT and Website ownership/roadmap alignment merged to each main | [HUB PR #639](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/639) · [EL_AI PR #147](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AI/pull/147) · [EL_AGENT PR #32](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/pull/32) · [Website PR #319](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/pull/319) |
| 2026-11-27 | WO-GOV-006/007 | Added canonical G9 register and G11 delivery controls/templates as reviewable artifacts | Current branch PR #639; exact Actions evidence pending |
| 2026-11-27 | WO-GOV-003/004/010/011 | Added G6 baseline, G2/G3 traceability map, G3 logical sequence diagrams and G7 standards matrix; follow-up evidence reconciliation remains in progress | Current branch PR #639; exact-head checks pending |

| 2026-11-29 | WO-GOV-003/007/012 | Refreshed exact default-branch source identities and integrated the G10 capability catalogue plus G11 milestone register; detailed acceptance remains open | [G6 baseline](../governance/REPOSITORY_BASELINE_G6.md) · [G10 catalogue](../product/PRODUCT_PORTFOLIO_CATALOG_G10.md) · [G11 milestones](PORTFOLIO_MILESTONE_REGISTER_G11.md) |
| 2026-11-29 | WO-GOV-001 | Confirmed four-product governance baseline and Trust & Provenance core merged to HUB main; source-only follow-up and post-merge audit opened | [HUB #683](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/683) · [HUB #679](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/679) |
| 2026-11-29 | WO-GOV-011/013 | Merged EL_AGENT G7 controls and all three Trust & Provenance consumer integrations; CODEOWNERS now exists on all four main branches | [EL_AGENT #36](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/pull/36) · [EL_AI #164](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AI/pull/164) · [EL_AGENT #35](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/pull/35) · [Website #323](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/pull/323) |
| 2026-11-29 | WO-GOV-003/004/010 | Refreshed post-merge recursive inventories and exact main SHAs; mapped all 44 FR/NFR identifiers, 303 source/test paths and 12 use cases; remaining test-run and environment acceptance stays open | [G6 baseline](../governance/REPOSITORY_BASELINE_G6.md) · [G2/G3 traceability](../traceability/REQUIREMENT_USECASE_TRACEABILITY.md) · [G3 sequences](../architecture/USE_CASE_SEQUENCE_DIAGRAMS.md) |
| 2026-11-29 | WO-GOV-014 | Audited provider/consumer status across all four products; confirmed Android foreground app.launch consumer is merged, Windows client remains heartbeat-only, Website private relay is proposed/not implemented, and Hybrid human-doc/manifest versions disagree | [G4 matrix](../architecture/FOUR_PRODUCT_INTEGRATION_MATRIX_G4.md) · [ADR-0011](../architecture/decisions/0011-personal-device-agent-control-plane.md) · [EL_AGENT PR #25](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/pull/25) |
