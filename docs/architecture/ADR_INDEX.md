# Architecture Decision Index — G8

- **Baseline:** 2026-11-29
- **Owner:** HUB architecture / ecosystem owner
- **Scope:** HUB, EL_AI, EL_AGENT, MR_SIAVASH_AI and shared contracts
- **Authority:** [ADR-0051 — four-product ecosystem scope](decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md)

## 1. Purpose and rules

This index is the navigation and identifier registry for architecture decisions used by the four-product ecosystem. The exact file path is the canonical citation key; do not identify a decision by its number alone until the historical duplicate IDs have been resolved through a separately reviewed ADR-governance change.

Rules:
1. Accepted decisions are not silently rewritten. Material changes create a new ADR that explicitly supersedes the relevant decision.
2. Proposed decisions are not implementation or production authorization.
3. Every new ADR must use a unique ID reserved in this index before the file is created.
4. Cross-product decisions must record scope, owners, data-flow/security impact, migration/rollback, verification evidence and approval.
5. Duplicate historical IDs remain visible here; do not mass-rename historical files or change links without a dedicated compatibility plan.

## 2. HUB architecture and runtime decisions

| File / identifier | Title | Status observed | Scope / note |
|---|---|---|---|
| [adr-0041-unified-job-recovery.md](adr-0041-unified-job-recovery.md) | Unified Job Engine, Workflow Recovery, and Resume (ADR-004.1 in heading) | Accepted | Job/workflow lifecycle and recovery |
| [adr-0042-knowledge-memory.md](adr-0042-knowledge-memory.md) | Local-first Knowledge and Memory Architecture (ADR-0042) | Proposed | Knowledge/memory ownership and retrieval |
| [adr-0042-worker-owned-workflow-execution.md](adr-0042-worker-owned-workflow-execution.md) | Worker-Owned Agent Workflow Execution and Cancellation (ADR-0042) | Proposed implementation contract | **Identifier collision:** shares number 0042 with knowledge/memory ADR |
| [adr-0043-fenced-workflow-cancellation.md](adr-0043-fenced-workflow-cancellation.md) | Fenced Workflow Cancellation and Crash Recovery | Proposed in PR #7 | Durable cancellation and stale-worker fencing |
| [adr-0044-awi-plan-execution-bridge.md](adr-0044-awi-plan-execution-bridge.md) | Safe AWI Plan-to-Execution Bridge | Proposed design | Does not authorize execution by itself |
| [adr-0045-tool-lifecycle-trace-correlation.md](adr-0045-tool-lifecycle-trace-correlation.md) | Correlate tool lifecycle events with workflow attempts | Accepted | Tool lifecycle correlation |
| [adr-0046-workorder-evidence-evaluation.md](adr-0046-workorder-evidence-evaluation.md) | Digest-bound WorkOrder evidence evaluation | Accepted | H10; read-only semantic evidence contract |
| [decisions/ADR-0046-four-repository-scope-and-agent-bridge-boundary.md](decisions/ADR-0046-four-repository-scope-and-agent-bridge-boundary.md) | Four-repository scope and Agent/Bridge boundary | Accepted historically; **superseded for current portfolio scope** | **Identifier collision:** shares number 0046 with WorkOrder evidence ADR; its EL_IR_BOT scope is historical only |
| [decisions/ADR-0047-process-local-http-request-metrics.md](decisions/ADR-0047-process-local-http-request-metrics.md) | Bounded process-local HTTP request metrics | Accepted | H15; **retain ADR-0047 for this existing decision** |
| [decisions/ADR-0050-paios-product-boundaries-and-agent-runtime.md](decisions/ADR-0050-paios-product-boundaries-and-agent-runtime.md) | PAIOS product boundaries and replaceable agent runtime | Proposed (runtime architecture only) | Product-taxonomy/legacy-Bridge assumptions superseded by ADR-0051; remaining runtime proposal remains reviewable |
| [decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md](decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md) | Four-product ecosystem scope and Telegram ownership | Accepted by ecosystem owner; merged to HUB main in PR #639 on 2026-11-27 | Current portfolio authority; supersedes conflicting product-scope assumptions in ADR-0046 and ADR-0050 |

### Unmerged proposal requiring explicit scope reconciliation

HUB PR [#670](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/670) proposes ADR-0052 to add `MR_SIAVASH_EL_IR_BOT` as a supporting capability repository. This proposal is **not merged or accepted** and conflicts with the current accepted ADR-0051 boundary, which excludes that repository from active execution. Keep PR #670 on HOLD. It must not change the portfolio, capability ownership or integration plan unless the ecosystem owner explicitly accepts a superseding ADR after review.

## 3. Other HUB decisions

The following files exist under docs/architecture/decisions/; statuses should be read from each record because this index records path and topic rather than inferring acceptance from file presence.

| File | Topic |
|---|---|
| [0002-control-plane-services.md](decisions/0002-control-plane-services.md) | Control-plane services |
| [0004-versioned-schema-migrations.md](decisions/0004-versioned-schema-migrations.md) | Versioned schema migrations |
| [0005-local-inference-adapter.md](decisions/0005-local-inference-adapter.md) | Local inference adapter |
| [0007-telegram-client-pairing.md](decisions/0007-telegram-client-pairing.md) | Telegram client pairing |
| [0008-review-only-agent-proposals.md](decisions/0008-review-only-agent-proposals.md) | Review-only agent proposals |
| [0009-owner-scoped-agent-proposals.md](decisions/0009-owner-scoped-agent-proposals.md) | Owner-scoped agent proposals |
| [0010-read-only-agent-proposal-evaluation.md](decisions/0010-read-only-agent-proposal-evaluation.md) | Read-only proposal evaluation |
| [0011-personal-device-agent-control-plane.md](decisions/0011-personal-device-agent-control-plane.md) | Personal device-agent control plane |
| [ADR-0001-cloudflare-integration.md](decisions/ADR-0001-cloudflare-integration.md) | Cloudflare integration |
| [ADR-0002-cloudflare-workers-gateway.md](decisions/ADR-0002-cloudflare-workers-gateway.md) | Cloudflare Workers Gateway |
| [ADR-0006-central-project-control-center.md](decisions/ADR-0006-central-project-control-center.md) | Central project control center |

## 4. Website decisions

The public Website maintains its own product-local decision records in MR_SIAVASH_AI/docs/decisions/:

| File | Topic |
|---|---|
| 0001-cloudflare-backend-boundary.md | Cloudflare backend boundary |
| 0003-internal-principal-identity-mapping.md | Internal principal identity mapping |
| 0004-hub-integration-boundary.md | HUB integration boundary |

These records retain their repository-local IDs and are not renumbered into the HUB sequence. Any shared decision must point to both producer and consumer records.

## 5. Known identifier collisions and cleanup plan

The current source inventory confirms two actual duplicate numeric IDs. ADR-0041 uses compact filename notation and a dotted display heading, which is a formatting distinction rather than a second decision:
- **0042 — actual duplicate:** knowledge/memory architecture and worker-owned workflow execution.
- **0046 — actual duplicate:** WorkOrder evidence evaluation (architecture root) and four-repository scope/Agent-Bridge boundary (decisions subfolder).
- **0047 — not an actual duplicate in the current tree:** bounded process-local HTTP request metrics is the sole indexed ADR-0047 file and remains an accepted decision. ADR-0051 is the current four-product portfolio decision; do not reuse or renumber 0047.
- **0041 notation:** `adr-0041-unified-job-recovery.md` displays `ADR-004.1` in its heading. This is the compact filename versus dotted display form of the same decision; preserve the existing path and cite it exactly.

The 2026-11-29 inbound-reference scan found:
| Numeric ID | HUB references | Other active-product references | Canonical path-qualified records |
|---|---:|---|---|
| 0042 | 6 files | No exact matches found in EL_AI, EL_AGENT or MR_SIAVASH_AI | docs/architecture/adr-0042-knowledge-memory.md; docs/architecture/adr-0042-worker-owned-workflow-execution.md |
| 0046 | 7 files | No exact current-main text match in EL_AI, EL_AGENT or MR_SIAVASH_AI after direct file read-back | docs/architecture/adr-0046-workorder-evidence-evaluation.md; docs/architecture/decisions/ADR-0046-four-repository-scope-and-agent-bridge-boundary.md |
| 0047 | 3 files | No exact matches found in EL_AI, EL_AGENT or MR_SIAVASH_AI | docs/architecture/decisions/ADR-0047-process-local-http-request-metrics.md |

The numeric-ID inventory table is a source-text search on the four current default branches; Section 5.1 adds the PR/issue provenance that was found by GitHub search and direct history reads. This combined inventory is still not exhaustive for deleted Git history, every historical comment, private external citations, forks or third-party mirrors. Paths are therefore the safe unique identifiers; the search result is not authority to rewrite historical IDs.

### 5.1 GitHub PR/issue provenance inventory — 2026-11-29

The PR/issue search was extended beyond current source files. This identifies the historical origin of the duplicate records; it does not authorize renumbering or rewriting accepted decisions.

| Identifier / file | Historical source | Exact outcome observed | Interpretation |
|---|---|---|---|
| ADR-0042 — `adr-0042-knowledge-memory.md` | PR [#4](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/4) | Merged 2026-11-01 at `ca5bc51871a85bf4c1ad22baed60a1ce84569907` | Local-first knowledge/memory record; its own document status remains Proposed |
| ADR-0042 — `adr-0042-worker-owned-workflow-execution.md` | Main commit `0caa50637800c470b1d52f4ebd2ada78f9196ab8`; related PR [#3](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/3) and Issue [#5](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/issues/5) | Commit `0caa506` added the file to main on 2026-11-01; PR #3 is **closed without merge**; Issue #5 is closed | Do not describe PR #3 as merged. The source entered main through the separate integration commit |
| ADR-0046 — `adr-0046-workorder-evidence-evaluation.md` | PR [#634](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/634) | Merged 2026-11-25 at `7cbfaf2150a1d6330d824020e550bb6a372584d9` | Accepted digest-bound WorkOrder evidence decision |
| ADR-0046 — `decisions/ADR-0046-four-repository-scope-and-agent-bridge-boundary.md` | PR [#627](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/627) | Merged 2026-11-25 at `2a7eca2cc583b2750abc3e1c39509388e78bea99` | Historical four-repository/Bridge scope; current portfolio scope is superseded by ADR-0051 |
| ADR-0047 — `decisions/ADR-0047-process-local-http-request-metrics.md` | PR [#628](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/628) | Merged 2026-11-25 at `032d6d913e80845f59b9b98e2777440232f4207f` | One accepted metrics decision only; not a numeric collision |

GitHub issue search found no separate current issue that introduces a second ADR-0042 or ADR-0046 decision. Issue #512 contains a historical comment referring to the G0–G12 / ADR-0047 governance checkpoint and PR #639; it is an inbound mention, not another ADR-0047 file or decision. PR #628's changed-file list also touches the ADR-0046 scope record, but its new decision is ADR-0047 metrics and does not create a third ADR-0046 record.

The source search found no exact current-main ADR-0042, ADR-0046 or ADR-0047 text references in EL_AGENT or MR_SIAVASH_AI. A phrase-level match previously surfaced in the EL_AI 2026-11-26 checkpoint, but direct current-main file read-back contains no literal ADR-0046 citation; do not count that stale search hit as an active external reference. Private external citations, deleted Git history, forks and third-party mirrors remain outside this inventory.
 
This is a traceability defect, not evidence that any decision should be deleted. WO-GOV-009 now tracks the compatibility work. Its next steps are:
1. Complete the inbound-link inventory for GitHub PR/issue references and known external citations before changing any filename.
2. Decide a stable ID namespace and canonical index owner.
3. Add immutable aliases or redirect notes for duplicate historical identifiers.
4. Change links only in a separately reviewed PR with a complete reference audit.
5. Keep original files and historical decision meaning intact.

Until a compatibility change is accepted, use the full relative path (or GitHub file URL) as the unique identifier.

## 6. New ADR reservation

- Highest accepted portfolio ADR: **ADR-0051**.
- ADR-0052 is reserved by unmerged proposal PR #670 and must not be reused while that proposal is open. Reserve a new portfolio ADR only after its disposition is explicit.
- Product-local ADR sequences remain local to their repositories.
