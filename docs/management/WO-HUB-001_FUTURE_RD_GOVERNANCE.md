# Work Order WO-HUB-001 — Future R&D Governance and F0 Evaluation Design

- **Work Order ID:** `WO-HUB-001`
- **Title:** Establish governed F0–F18 research portfolio and prepare the first bounded F0 evaluation
- **Governance / technical phase:** `F0–F18`, supported by `H18`, `H19`, `ML1`, `ML12`, `ML13`, `I5`, `I7`
- **Owning product/repository:** `MR_SIAVASH_HUB_AI`
- **Accountable role:** HUB product owner / ecosystem owner
- **Implementer:** HUB engineering
- **Independent reviewer / QA:** To be assigned by repository owner; independent review remains an acceptance gate
- **Priority:** P1
- **Status:** IN_PROGRESS
- **Created / last reviewed:** 2026-11-29
- **Target milestone:** Future R&D governance foundation
- **Related issue / PR / ADR:** PR #690; ADR-0051; governed ML registry PR #682

## 1. Outcome

**Problem / user or operational need**

The F0–F18 future capability portfolio needs traceable ownership, bounded research work, measurable evidence, and a controlled path from proposal to adoption. Existing HUB ML Lab foundations already manage owner-scoped research metadata, datasets, experiment lineage, benchmarks, model artifacts and fail-closed release evidence. A parallel registry would fragment governance.

**Expected outcome**

A canonical F0–F18 portfolio is integrated with HUB governance and the existing ML Lab / Work Order / evaluation foundations. The first candidate, F0 Advanced Reasoning Systems, has a bounded research brief and evaluation design ready for review without enabling autonomous execution, model training, new paid compute or production changes.

**Success measure**

All 19 phases have stable identifiers, mapped owners/dependencies, phase-specific value/feasibility/risk criteria and an explicit status vocabulary. F0 has a falsifiable hypothesis, a baseline plan, held-out task/evaluation design, resource ceiling and stop conditions. No phase is marked validated or production-approved without evidence.

## 2. Scope control

**In scope**
- Maintain the canonical F0–F18 crosswalk and its connection to existing H/I/ML/D/E/A/X capabilities.
- Reuse HUB's existing Work Order, ML Lab metadata/evidence, and evaluation contracts.
- Prepare an advisory/read-only F0 research brief and benchmark protocol.
- Record evidence, decision and residual risks.

**Explicitly out of scope**
- Building a second research registry, database, evaluator or agent control plane.
- Starting model training, fine-tuning, dataset ingestion/download, paid compute or external model publication.
- Granting agents new permissions, changing autonomy policy, collecting personal data or enabling self-deployment.
- Blocking Core release on any F-phase.

**Affected paths, APIs, schemas, workflows or products**
- `docs/research/FUTURE_INTELLIGENCE_CAPABILITIES_F0_F18.md`
- `docs/management/ECOSYSTEM_WORK_ORDERS.md`
- Existing `/ml-lab` metadata/evidence APIs, only where current contracts are sufficient.
- No runtime API/schema change is authorized by this Work Order.

**Cross-product contract**
- Provider / owning authority: HUB owns private research metadata and evidence.
- Consumer(s): EL_AI, EL_AGENT and MR_SIAVASH_AI only through versioned, authenticated contracts when separately approved.
- Contract version: Existing contracts only; no new shared database.
- Data classification and permitted fields: Non-sensitive research metadata and synthetic/approved benchmark descriptors; no raw personal conversations, credentials, tokens or private dataset content.
- Authentication / authorization scope: Existing owner-scoped HUB controls.
- Compatibility and deprecation behavior: No consumer contract change in this Work Order.

## 3. Dependencies and risk

- **Prerequisite Work Orders:** Existing G11 Work Order lifecycle; governed ML registry delivered in PR #682.
- **External dependencies:** None for documentation and evaluation design.
- **Environment / account / device gates:** Exact-head GitHub CI and an independent reviewer for acceptance.
- **Relevant risk IDs from G9:** Reconcile against the current G9 register before any pilot; do not invent or silently assign risk IDs.
- **Security and privacy impact:** Low for documentation-only work; F0 benchmark must use synthetic or explicitly approved non-sensitive inputs.
- **Data migration / backup impact:** None.
- **Cost / billing impact:** No new cost authorized.
- **Rollback / disable strategy:** Revert documentation/Work Order changes; no runtime behavior is changed.

## 4. Acceptance criteria

| ID | Acceptance criterion | Verification method | Evidence / exact SHA | Result |
|---|---|---|---|---|
| AC-01 | All F0–F18 identifiers exist exactly once in the canonical crosswalk | Automated or scripted inventory check | PR #690 candidate SHA | NOT RUN |
| AC-02 | Every phase includes value, feasibility and risk controls | Structured document review | F0–F18 crosswalk | NOT RUN |
| AC-03 | Existing ML Lab and Work Order foundations are reused; no parallel registry is introduced | Architecture review against PR #682 and ADR-0051 | PR #682; ADR-0051 | NOT RUN |
| AC-04 | Core release remains independent of F-phase research | Review release/dependency language | F0–F18 crosswalk | NOT RUN |
| AC-05 | F0 brief defines hypothesis, baseline, held-out evaluation, metrics, resource ceiling and stop conditions | Independent research-design review | F0 evaluation brief (follow-up artifact) | NOT RUN |
| AC-06 | No training, paid compute, personal-data ingestion or production authority is enabled | Scope and code-diff review | PR diff and workflow evidence | NOT RUN |
| AC-07 | Required documentation checks pass on the exact PR head and post-merge main | GitHub Actions exact-SHA checks | PR #690 and resulting main SHA | NOT RUN |

## 5. Implementation and verification plan

- **Design / ADR required:** No new ADR unless the F0 evaluation requires a new cross-product contract or changes an accepted architecture decision.
- **Implementation steps:**
  1. Add canonical F0–F18 portfolio document and README link.
  2. Register this bounded Work Order and extend the reusable template to recognize F phases.
  3. Prepare the F0 evaluation brief as a separate artifact.
  4. Review against existing ML Lab metadata/evidence APIs and avoid duplicate infrastructure.
  5. Run exact-head CI, independent review and post-merge verification.
- **Tests to add or update:** Documentation inventory/link checks if repository conventions provide them; no runtime tests are claimed for documentation-only changes.
- **Commands and workflow checks:** Existing CI, backend CI and workflow security audit on exact PR head.
- **Manual / browser / device / provider acceptance:** GitHub PR review and evidence inspection; no device/provider execution.
- **Documentation and operator changes:** Portfolio crosswalk, Work Order registry, reusable template and README.

## 6. Delivery record

- **Working branch:** `docs/future-rd-f0-f18-20261129`
- **Pull request:** [#690](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/690)
- **Changed files:** See PR file list.
- **Review outcome:** Pending.
- **Merge commit / main SHA:** Not merged.
- **Release tag / version (if applicable):** Not applicable.
- **Post-merge verification:** Pending.
- **Operational evidence:** Documentation branch read-back completed; exact-head checks pending at last review.
- **Residual risks / follow-up Work Orders:** Independent reviewer assignment and F0 experiment execution approval remain open.

## 7. Closure decision

- [ ] All acceptance criteria passed on the exact candidate.
- [ ] Required independent review completed.
- [ ] Security/privacy and compatibility checks completed where applicable.
- [ ] Documentation and operator instructions updated.
- [ ] Required migration, backup, rollback and recovery evidence recorded.
- [ ] Owner-controlled gates satisfied and evidence attached.
- [ ] Post-merge exact-main verification completed.

**Decision:** NOT ACCEPTED — work remains in progress.

**Decision owner and role:** Pending.

**Date and evidence:** 2026-11-29; PR #690.
