# MR_SIAVASH AI ECOSYSTEM — Blueprint V6.1 Execution Overlay

- **Document type:** Versioned execution specification and namespace-compatibility overlay
- **Version:** 6.1
- **Baseline date:** 2026-12-01
- **Vision source:** MR_SIAVASH AI ECOSYSTEM V6.0, dated 2026-11-26
- **Canonical implementation authority:** Four-product architecture in ADR-0051 and current repository baselines
- **Status:** Initial review candidate; not a claim that the extended roadmap is implemented or accepted phase-by-phase
- **Owner:** Ecosystem owner
- **Canonical home:** MR_SIAVASH_HUB_AI

## 1. Purpose and authority

This document translates the owner-supplied V6.1 execution directive into a versioned, traceable roadmap overlay. It preserves V6.0 history, resolves identifier ambiguity, and connects the extended roadmap to the existing four-product engineering baseline.

It does **not** create a second Project Control database, replace the existing Work Order lifecycle, or silently supersede accepted architecture decisions.

Authority is applied in this order:

1. Applicable safety, legal, privacy, security, and platform constraints.
2. The latest explicit ecosystem-owner decisions, recorded with provenance.
3. Accepted architecture decisions, especially ADR-0051, until a superseding decision is explicitly accepted.
4. Current source repositories, exact commits, tests, contracts, and runtime evidence.
5. Current G0–G12 governance and four-product phase inventory.
6. This V6.1 overlay and the V6.0 historical blueprint.
7. Unverified proposals and research hypotheses.

If V6.1 wording changes a previously accepted decision, preserve both versions and record the transition. Do not silently rewrite history or claim a proposed change is already accepted.

## 2. Canonical portfolio boundaries

The active product portfolio remains exactly four repositories, consistent with ADR-0051.

| Product | Canonical responsibility | Implementation authority |
|---|---|---|
| MR_SIAVASH_HUB_AI | Central intelligence, planning, workflow/task orchestration, private owner memory, policy, approvals, tools/capabilities and audit | HUB main and accepted contracts |
| MR_SIAVASH_EL_AI | Personal conversational agent, Telegram transport, Telegram identity/session, commands, channel lifecycle and user-facing delivery | EL_AI main |
| MR_SIAVASH_EL_AGENT | Standalone local/device runtime, Windows and Android adapters, device-local identity/state/policy and bounded local actions | EL_AGENT main |
| MR_SIAVASH_AI | Public digital identity, website, AI workspace, learning/developer experience and public Gateway | Website main |

Cross-product integration must use versioned, authenticated, least-privilege contracts. No shared database, ambient trust, implicit permission inheritance, or forwarding private HUB memory to public surfaces is introduced.

### Explicit exclusions

- Gshop is outside this execution scope. Do not access, inspect, modify, deploy, or create dependencies on it.
- MR_SIAVASH_EL_IR_BOT is outside this execution scope. Do not access, inspect, modify, migrate, deploy, or create dependencies on it.
- The ecosystem Telegram bot remains owned by MR_SIAVASH_EL_AI. It is not a separate repository or bridge project.

These exclusions are hard boundaries, not backlog items.

## 3. Two-level phase model

The repository already has two distinct phase layers. Keep them separate.

### 3.1 Compact executable baseline

The current FOUR_PRODUCT_TECHNICAL_PHASES inventory defines **76 compact implementation phases**:

| Workstream | Compact IDs | Count | Owner |
|---|---|---:|---|
| HUB | H0–H20 | 21 | MR_SIAVASH_HUB_AI |
| Personal Agent / Telegram | E0–E14 | 15 | MR_SIAVASH_EL_AI |
| Local Device Agent | D0–D14 | 15 | MR_SIAVASH_EL_AGENT |
| Public Platform | A0–A14 | 15 | MR_SIAVASH_AI |
| Shared contracts/infrastructure | X1–X10 | 10 | HUB coordinates; each product owns its producer/consumer implementation |
| **Total** | | **76** | |

This is the current compact source/test ownership baseline. It is not a statement that all 76 phases are complete.

### 3.2 Extended V6.1 capability registry

The V6.1 extended registry contains **265 canonical roadmap identifiers across 14 namespaces**. These IDs describe the full capability and program map. They are not 265 independent services, repositories, or currently executable workstreams.

| Namespace | Canonical range | Count | Primary owner / coordination |
|---|---|---:|---|
| Governance | G0–G12 | 13 | HUB governance; ecosystem owner retains strategic authority |
| Central Intelligence | H0–H32 | 33 | MR_SIAVASH_HUB_AI |
| Personal Agent | E0–E21 | 22 | MR_SIAVASH_EL_AI |
| Device Runtime | ELAG-L1–ELAG-L19 | 19 | MR_SIAVASH_EL_AGENT |
| Public Platform | A0–A22 | 23 | MR_SIAVASH_AI |
| Shared Infrastructure | X0–X23 | 24 | HUB coordinates; logical service owner assigned per capability |
| Innovation | I0–I15 | 16 | HUB research/architecture |
| Model Research | ML0–ML17 | 18 | HUB model/research |
| Trust & Provenance | IP0–IP12 | 13 | HUB coordinates; assurance responsibilities remain independent |
| National Program | N0–N22 | 23 | Governance program; legal/public authority cannot be inferred from repository ownership |
| Autonomy Framework | AUT-L0–AUT-L8 | 9 | HUB architecture; applies across the portfolio |
| Global Platform | W0–W15 | 16 | HUB strategy and relevant product owners; jurisdiction-specific gates |
| Infrastructure | INF0–INF16 | 17 | HUB infrastructure coordination; owner approval for cost/production |
| Future Research | F0–F18 | 19 | HUB research; feasibility and evidence gates |

Count verification: 13 + 33 + 22 + 19 + 23 + 24 + 16 + 18 + 13 + 23 + 9 + 16 + 17 + 19 = **265**.

The 76 compact phases and the 265 extended identifiers overlap by design. Never add their counts together or interpret the extended count as a completion percentage.

### 3.3 Existing crosswalk

The existing EXTENDED_PHASE_CROSSWALK maps the expanded HUB, EL_AI, EL_AGENT, Website, shared infrastructure, Innovation and ML workstreams to the compact baseline. Keep its mappings and recorded status evidence.

This V6.1 overlay extends namespace governance to IP, N, AUT, W, INF and F, and clarifies the ambiguous EL_AGENT/Autonomy L identifiers. It does not overwrite existing phase definitions or duplicate their implementation records.

## 4. Canonical identifiers, aliases and collision policy

Canonical IDs must be globally unambiguous within the ecosystem registry.

| Canonical V6.1 ID | Historical/source ID | Meaning | Rule |
|---|---|---|---|
| ELAG-L1–ELAG-L19 | EL_AGENT L0–L19 in V6.0; source L0 is legacy-only | Extended local/device runtime capabilities | Use ELAG-L1–L19 as the V6.1 canonical range. Keep V6.0 L0 as a source-only historical alias; compact executable IDs D0–D14 remain unchanged. |
| AUT-L0–AUT-L8 | Autonomy L0–L8 in V6.0 | Autonomy maturity levels | Use AUT-L prefix in new registry records. Never store a bare L0–L8 as a canonical ID. |
| M1@V6.0 | M1 — Independent Security Foundation | Earlier milestone scope | Preserve as a historical milestone version and retain its security obligations. |
| M1@V6.1 | M1 — Architecture & Engineering Foundation | Revised milestone scope in the owner's V6.1 directive | Use for the V6.1 sequence; map security requirements into cross-cutting security architecture rather than deleting them. |

### 4.1 L namespace collision

V6.0 uses L0–L19 for EL_AGENT and also reuses L0–L8 for the Autonomy Framework. Therefore a bare L0–L8 is ambiguous without its program context.

- New EL_AGENT roadmap records use ELAG-L1 through ELAG-L19.
- V6.0's EL_AGENT L0 remains a historical source alias only; it is not part of the V6.1 canonical ELAG-L1–ELAG-L19 range.
- New Autonomy records use AUT-L0 through AUT-L8.
- Historical unqualified identifiers remain searchable aliases only when accompanied by their original program/source context.
- Compact EL_AGENT implementation IDs D0–D14 remain canonical for the current executable inventory and are linked to corresponding extended capability records.
- Do not rename source files, database fields, API contracts, or existing Work Orders solely to make their display IDs match this overlay.

### 4.2 Legacy SEC identifiers

V6.0's M1/M5/M8 sequence refers to SEC0–SEC27. SEC is not a separately numbered namespace in the V6.1 owner-supplied registry. Preserve those references as historical security-program aliases and map the underlying controls to G7/G8/G9/G12, X8, IP4–IP6 and applicable product acceptance tests. The independent Security & Assurance workstream remains cross-cutting; it is not a fifth product.

## 5. Blueprint audit: source-verified corrections

The following findings were checked against the located V6.0 source document, not inferred from the V6.1 directive.

| Audit item | V6.0 source evidence | V6.1 disposition |
|---|---|---|
| L2 in EL_AGENT was missing | The V6.0 EL_AGENT table defines L2 as Secure Pairing Interface (source line 242). | Finding not reproduced. Retain the definition; qualify the ID as ELAG-L2. Map implementation evidence to compact D2/D11 where applicable. |
| L0–L8 overlaps Autonomy and EL_AGENT | V6.0 defines EL_AGENT L0–L19 and Autonomy L0–L8 in separate sections (source lines 242 and 544–556). | Confirmed namespace collision. Resolve with ELAG-L and AUT-L canonical prefixes, retaining scoped aliases. |
| W10 was missing | The V6.0 Global AI Platform table contains W10 Global Security Assurance (source line 640). | Finding not reproduced. Keep W10; audit its dependencies and acceptance criteria rather than creating a duplicate. |
| M1 was missing | V6.0 Master Development Sequence defines M1 as Independent Security Foundation (source line 762). | Finding not reproduced as an omission. V6.1 intentionally changes M1 to Architecture & Engineering Foundation; preserve M1@V6.0 and M1@V6.1 as versioned milestone records. |
| Definition of Done tables were corrupt | The located V6.0 core Definition of Done table at source lines 707–723 is readable and contains 16 criteria. | The core table corruption claim was not reproduced in this copy. Other V6.0 tables still require a complete structural audit before declaring the whole document clean. |
| Phase totals were inconsistent | V6.0 and the later four-product implementation baseline use different scope layers and counting rules. | Keep counts separate: 76 compact implementation phases; 265 extended V6.1 identifiers. Publish namespace arithmetic explicitly. |

The 16 core V6.0 DoD dimensions are Functional, Architecture, Security, Data, Unit Testing, Integration, E2E, AI Evaluation, Regression, Performance, Observability, Recovery, Compliance, Provenance, Documentation and Acceptance. V6.1 may add criteria, but must not weaken applicable criteria. Record N/A with a reason where a criterion does not apply.

## 6. V6.1 milestone sequence M0–M12

Milestones are outcome groupings, not substitutes for phase IDs or Work Orders. Dependencies and current evidence outrank a rigid numeric order.

| Milestone | Name | Main phase coverage | Entry / exit emphasis |
|---|---|---|---|
| M0 | Vision, Governance & Baseline | G0–G12 | Product scope, requirements, ownership, current source baselines, risk and legal/operational boundaries |
| M1 | Architecture & Engineering Foundation | G4–G9, X0–X2, X8, IP4–IP6 | Product boundaries, ADRs, versioned contracts, engineering standards, dependencies, trust boundaries and security foundation |
| M2 | Minimum Viable HUB | H0–H12, relevant X1/X2 | Minimum useful intent-to-plan-to-execution lifecycle, durable state, bounded workers, recovery and contracts |
| M3 | First Operational EL_AI | E0–E10, HUB contracts | Usable conversational agent and dedicated Telegram interface; owner pairing, session isolation, delivery/idempotency and explicit HUB opt-in |
| M4 | Memory, Knowledge & Model Infrastructure | H13–H17, relevant X7–X11, ML prerequisites | Model/provider registry, retrieval, memory governance, source attribution, privacy and retention |
| M5 | Controlled Tools & Autonomy | H18–H24, X5/X6/X8, AUT-L0–AUT-L8 | Capability manifests, policy gates, evidence evaluation, replanning, budgets, scheduler and bounded multi-agent behavior |
| M6 | Local Execution | ELAG-L1–ELAG-L19, compact D0–D14 | Windows first, standalone operation, local policy, device identity/pairing, cancellation and offline behavior, then Android physical-device acceptance |
| M7 | Web Platform | A0–A22 | Public workspace and Gateway, access-controlled administration, privacy and strict separation from private HUB data |
| M8 | Quality, Operations & Production | H25–H29, relevant X7/X8 and INF | Observability, reliability, security assurance, backup/restore, release/rollback and environment-specific acceptance |
| M9 | Innovation & AI Research | I0–I15, ML0–ML17, IP0–IP12, relevant F phases | Prior art, lawful data governance, reproducible experiments, benchmarks, provenance and controlled adoption |
| M10 | National Readiness | N0–N19 | Feasibility, mandate, legal framework, independent oversight, public-interest assessment, sovereign data/compute and pilot design |
| M11 | National Deployment | N20–N22 | Only after legal authority, funding, infrastructure, independent evaluation, operational ownership and public accountability |
| M12 | Global Expansion | W0–W15 | Per-market legal/data review, localization, regional operations, security assurance and international compatibility |

M10 is not an authorization to act as a national authority. M11 is blocked unless the relevant public mandate, legal permissions, independent oversight and production readiness exist. M12 requires separate market-by-market legal, privacy, data residency and operational review.

## 7. Phase Registry record schema

Each extended phase record must contain:

- Phase ID and Canonical ID
- Historical aliases and source version
- Name, program and owner project
- Objective and bounded scope
- Dependencies and required capabilities
- Acceptance criteria and verification methods
- Priority and risk references
- Current status and implementation progress
- Source files/components and owning repository
- Test evidence with exact commit SHA and check/run reference
- Integration and consumer-acceptance status
- Documentation and decision references
- Remaining work, blockers and next Work Order

Maintain the registry by extending the existing HUB roadmap/crosswalk and SPC Work Order controls. Do not create a second database or competing progress calculator. A phase record is not a Work Order; one phase may need multiple bounded Work Orders, and cross-repository integration uses linked Work Orders with one implementation owner per repository.

## 8. Status model compatibility

The V6.1 owner-facing status vocabulary is retained, while G11 Work Orders continue to use the repository's existing lifecycle.

| V6.1 phase status | Meaning | G11 Work Order relationship |
|---|---|---|
| PLANNED | Known scope; prerequisites not yet satisfied | PROPOSED |
| READY | Dependencies, owner and acceptance criteria are clear | READY |
| IN_PROGRESS | Implementation or an owned evidence task is active | IN_PROGRESS |
| BLOCKED | A named dependency, permission or environment prevents safe progress | BLOCKED |
| UNDER_REVIEW | Candidate is submitted for independent review | REVIEW |
| VERIFICATION_FAILED | A required verification failed; preserve failure evidence and remediation | REVIEW or BLOCKED, with verification result recorded separately |
| COMPLETED | Phase acceptance criteria pass with required integration evidence | ACCEPTED; this does not imply a production release |
| DEPRECATED | Superseded or retired with reason and replacement mapping | CANCELLED/SUPERSEDED with alias retained |

G11 RELEASED remains separate from COMPLETED/ACCEPTED: release requires the intended environment/version and post-release verification. Never treat an open PR, branch, partial CI, draft, or source-code presence as phase completion.

## 9. Active dependency and overlap controls

- G0–G12, G6 and the current four-product inventory remain the governance baseline.
- WO-GOV-003 already owns the in-progress exact-repository baseline refresh. Continue it; do not create a duplicate G6 audit.
- WO-GOV-005 and WO-GOV-009 already cover ADR quality and historical identifier collision handling. This overlay links to them and does not renumber existing ADRs.
- Earlier PR references for owner-scoped Todo work are historical audit context. Re-read current default branches and PRs before opening overlapping work; this overlay does not authorize a competing implementation.
- HUB PR #686 is a Draft provider-side H18 change. This PR adds no EL_AI consumer adapter or real cross-product E2E acceptance; keep it gated until the consumer contract, task binding and evidence semantics are verified together.
- The older V6.1 overlay PR #676 is based on a main SHA that is 25 commits behind the current main and reuses WO-GOV-012, which is already assigned to the G10 Product Portfolio on current main. Do not merge it as-is; this replacement is created directly from current main and uses WO-GOV-016. The overlay does not edit the compact phase inventory or extended crosswalk.
- HUB main is currently unprotected according to the GitHub branch metadata read. WO-GOV-002 remains an owner/admin control; do not claim or silently apply branch protection.

### Initial critical path

1. Refresh G6 repository baselines and exact-head CI evidence for all four products.
2. Reconcile HUB H18 persisted Telegram planning (Draft PR #686) with an EL_AI consumer adapter and exact cross-product acceptance; do not claim semantic goal completion from task-binding evidence.
3. Stabilize HUB contracts/identity scopes consumed by EL_AI.
4. Complete EL_AI Telegram update/delivery, duplicate, retry, rate-limit and ambiguous-outcome acceptance with a test bot; production activation remains owner-gated.
5. Continue EL_AGENT standalone Windows-first acceptance; physical Windows/Android evidence remains separate from CI.
6. Keep MR_SIAVASH_AI public Gateway and public/private boundaries independent; production/Cloudflare/D1 evidence must be freshly verified before release.
7. Run I/ML/IP experiments only with reproducible evidence, appropriate data/license controls and an independent acceptance path.

## 10. V6.1 Overlay Work Order

**Work Order ID:** WO-GOV-016  
**Title:** Versioned V6.1 phase namespace and milestone compatibility overlay  
**Owner project:** MR_SIAVASH_HUB_AI  
**Related phases:** G4, G8, G10, G11, X0, X8, IP4–IP6  
**Dependencies:** WO-GOV-003, WO-GOV-005, WO-GOV-009; accepted ADR-0051  
**Initial status:** IN_PROGRESS; promote to UNDER_REVIEW only after the current-main PR and exact-head checks exist; not COMPLETED  
**Initial state:** V6.0 contains overlapping unqualified L identifiers; the current repository has a 76-phase compact baseline and a partial extended crosswalk; the owner's V6.1 directive introduces a larger 14-namespace registry and revised M1 milestone.  
**Desired state:** One versioned, source-traceable V6.1 overlay that keeps the four-product authority, preserves compact IDs, qualifies ambiguous aliases and records verified corrections without duplicating existing registries.

### Scope

- Add a versioned V6.1 execution overlay in canonical HUB documentation.
- Record all 14 namespaces and verify the arithmetic for 265 extended IDs.
- Keep the compact 76-phase inventory distinct from extended capability IDs.
- Qualify EL_AGENT L1–L19 as canonical ELAG-L1–L19, retain V6.0 L0 as a source-only historical alias, and qualify Autonomy L0–L8 as AUT-L0–L8.
- Version the M1 transition while preserving the V6.0 meaning and security obligations.
- Record the W10, EL_AGENT L2, M1 and core DoD source checks.
- Link to existing G6/G8/G10/G11 registries instead of creating parallel control stores.

### Explicit non-goals

- No production deployment, release, secret rotation, branch-protection change, paid resource, live Telegram operation or physical-device action.
- No direct change to EL_AI, EL_AGENT or MR_SIAVASH_AI in this documentation-only Work Order.
- No change to Gshop or MR_SIAVASH_EL_IR_BOT.
- No merge of an unrelated or stale PR and no renumbering of existing source phases, ADRs, Work Orders or database records.

### Acceptance criteria

| ID | Acceptance criterion | Verification |
|---|---|---|
| AC-01 | Four canonical product boundaries and both exclusions are explicit | Architecture/source review |
| AC-02 | All 14 namespaces are present and the extended count equals 265 | Deterministic range arithmetic |
| AC-03 | The compact implementation inventory remains 76 and is not added to the extended count | Reconcile the canonical technical phase inventory |
| AC-04 | ELAG-L and AUT-L IDs are distinct; bare legacy L aliases are scoped, never canonical | Alias/collision audit |
| AC-05 | V6.0 M1 is preserved and V6.1 M1 is versioned, with prior security scope retained | Source comparison and mapping review |
| AC-06 | W10 and EL_AGENT L2 source findings are recorded accurately | V6.0 source line review |
| AC-07 | ADR-0051, G6, G8, G10, G11, compact inventory and crosswalk are linked without a competing database | Documentation/link review |
| AC-08 | Work Order state, phase state and release state are not conflated | G11 lifecycle compatibility review |
| AC-09 | No source code, runtime, secret, production or excluded-project changes are included | PR changed-path and scope review |
| AC-10 | Exact-head documentation CI and relevant repository quality checks pass before acceptance | GitHub Actions on the PR head |

### Verification and rollback

Documentation-only change. Verify the changed-path list, namespace count, identifier uniqueness, internal links, Markdown tables and exact-head CI. Rollback is a normal revert of the documentation commit; no data migration or runtime state is touched.

## 11. Version history

| Version | Date | Change |
|---|---|---|
| V6.0 | 2026-11-26 | Original national/global vision and extended phase/milestone design |
| V6.1 | 2026-12-01 | Added a current-main execution overlay; reconciled the accepted four-product architecture; distinguished the compact 76-phase inventory from 265 extended roadmap IDs; canonicalized ELAG-L1–L19 and AUT-L0–L8; retained V6.0 L0 as a historical alias; versioned M1 and recorded source-verified corrections |

## 12. Evidence and limitations at the 2026-12-01 refresh

Exact default-branch evidence read for this documentation revision:

- HUB main: `b801ff0cf2ab90c2ca6f11f0363c7b22150b94c3`; **14/14** GitHub Actions checks completed successfully, including the Python 3.11/3.12 suites, Windows wheel smoke, Windows backup/device regression, real FFmpeg integration, workflow security audit and supply-chain scan.
- MR_SIAVASH_AI main: `9acc4059ca2aca30a007ba90c41f7fa6ab146723`; **8/8** checks completed successfully, including GitHub Pages build/deploy and Gateway verification.
- HUB PR #676 remains unmerged and is not a valid source for direct promotion: its base is `cd166db6188385cffc5b811e8281836364206797`, 25 commits behind the current HUB main, and its Work Order ID conflicts with the current G10 registry.
- HUB PR #686 remains Draft. Its provider-side tests passed on its own head, but this does not establish a deployed EL_AI consumer or cross-product E2E acceptance.
- EL_AI and EL_AGENT exact main SHAs were not refreshed in this documentation-only pass. No current status or completion claim is made for those repositories here.
- The successful GitHub Pages workflow is CI/deployment evidence for the recorded commit, not proof of Cloudflare source-SHA provenance, remote D1 migration parity, or legal/operational release acceptance.
- No production resources, Worker settings, secrets, database state, physical devices or excluded projects were changed by this Work Order.

The V6.1 extended namespace arithmetic in this revision is **265**, not 266: ELAG-L1–ELAG-L19 contributes 19 canonical identifiers. The historical V6.0 EL_AGENT L0 is retained only as a source-context alias, not silently counted as a V6.1 canonical phase.

This is a source-backed documentation proposal. It does not establish that the 265 extended phases are implemented, that the 76 compact phases are complete, that a Telegram integration is operational, or that any legal, physical-device or production gate has been accepted.

## 13. Canonical linked references

- [Accepted four-product architecture — ADR-0051](../architecture/decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md)
- [Governance and Product Strategy — G0–G12](../GOVERNANCE_PRODUCT_STRATEGY_G0_G12.md)
- [Compact four-product technical phase inventory](FOUR_PRODUCT_TECHNICAL_PHASES.md)
- [Extended phase crosswalk](EXTENDED_PHASE_CROSSWALK.md)
- [Repository baseline — G6](../governance/REPOSITORY_BASELINE_G6.md)
- [Delivery management standard — G11](../management/DELIVERY_MANAGEMENT_STANDARD.md)
- [Work Order registry](../management/ECOSYSTEM_WORK_ORDERS.md)
- [Work Order template](../management/WORK_ORDER_TEMPLATE.md)
