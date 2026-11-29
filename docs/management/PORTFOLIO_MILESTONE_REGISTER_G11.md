# Portfolio Milestone Register — G11

- **Baseline:** 2026-11-29
- **Portfolio authority:** [ADR-0051](../architecture/decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md)
- **Delivery controls:** [Delivery Management Standard](DELIVERY_MANAGEMENT_STANDARD.md)
- **Work Order schema/register:** [Template](WORK_ORDER_TEMPLATE.md) · [Governance Work Orders](ECOSYSTEM_WORK_ORDERS.md)
- **Technical roadmap:** [Four-product phase inventory](../roadmap/FOUR_PRODUCT_TECHNICAL_PHASES.md)
- **Status:** Initial milestone baseline; no target dates are committed until the ecosystem owner approves sequencing/capacity

## 1. Milestone model

A milestone is an outcome and exit gate, not a calendar promise. It can contain Work Orders from more than one repository, but each Work Order retains one accountable implementation owner.

- Milestones have stable IDs and explicit entry/exit conditions.
- Candidate dates remain **UNSCHEDULED** until the owner approves priority/capacity and any external dependency.
- Parallel work is permitted only where changed paths, product ownership and contract versions do not conflict.
- A milestone does not become accepted because its PRs were opened or merged; all exit criteria need evidence.
- Live Telegram, physical devices, cloud control planes, legal decisions and paid infrastructure remain separate owner/environment gates.

## 2. Portfolio milestone register

| Milestone ID | Outcome | Scope / linked work | Status | Entry / dependency | Exit criteria |
|---|---|---|---|---|---|
| MS-00 | Canonical four-product portfolio and governance baseline | ADR-0051; G0–G12 baseline; G9/G11/G12 artifacts; PR #639 | ACCEPTED — 2026-11-27 | Owner-defined four-product scope | ADR-0051 and governance baseline merged to HUB main; EL_AI/EL_AGENT/Website entry points aligned; no implied completion of all G0–G12 owner gates |
| MS-01 | Repository, requirement and engineering evidence reconciled | WO-GOV-003/004/010/011; G6/G7 baselines; G2/G3 traceability; PR #644 | IN_PROGRESS | MS-00; current source heads from all four repositories | Exact default-branch SHAs recorded; all workflows classified; requirements linked to implementation paths/test IDs; sequence diagrams reconciled with actual contracts; stale historical evidence clearly labeled |
| MS-02 | HUB planning, evidence and operator core increment | H10 priority/deadline scheduling (#663), WorkOrder revision/evidence binding (#660), owner-scoped task lifecycle (#661), shared root/specialist budget and Kimi request quota (#658/#665), read-only Telegram tool catalogue (#662), specialist coordination (#654), metadata reranking (#655), bounded memory lifecycle stages (#648), memory expiry cleanup (#656), memory lifecycle UI (#653), versioned immutable prompt-template registry and trusted workflow evidence/correction proposals (#652) | IN_PROGRESS | MS-00; identity, API and workflow foundations H0/H7/H8/H11/H12/H16 | Exact-head CI and verifier-negative tests pass for merged slices; first-class owner-column migration/backfill, overdue/SLA notifications, rescheduling/fairness/cancellation, universal provider budgets, full operator console, trusted production evidence-source adapters, the complete negative evidence matrix and cross-product consumer contracts remain independently gated |
| MS-03 | EL_AI personal-agent and Telegram end-to-end path | E1–E10/E13/E14; durable outbound outbox; Telegram 429 recovery PR #152; guarded Business update opt-in PR #153; pinned HUB hybrid contract sync PR #154; FR-ELAI-01…07; UC-03/04 | IN_PROGRESS — owner/environment gate | HUB scoped API contract; test-bot identity and isolated configuration | Duplicate/update-cursor, confirmed-chunk resume, changed-response quarantine, interrupted/unknown send and bounded 429 retry tests pass in CI; Business updates remain disabled by default and require explicit owner opt-in on local polling; semantic goal-satisfaction/evidence-quality evaluation, the bridge from EL_AI TaskPlan steps to HUB's persisted WorkOrder verifier, and full tool invocation remain open; controlled live test-bot round trip and secret/revocation acceptance remain owner/environment gates |
| MS-04 | EL_AGENT independent Windows/Android acceptance | D0–D14; FR-AGENT-01…07; UC-05/06/07 | IN_PROGRESS — device gate | Stable local policy, packaging and device matrix; optional HUB pairing must not be a core dependency | Offline/local core acceptance with network/HUB disabled; Windows and supported Android physical-device install/permission/session/recovery checks; package provenance, rollback and support runbook |
| MS-05 | Public Website quality and release readiness | A0–A14; FR-WEB-01…06; UC-08/09/10 | IN_PROGRESS — release gate | Public/private boundary and static/Gateway build contracts | Responsive/RTL/accessibility and browser acceptance; public Gateway negative isolation tests; data/consent/retention acceptance; current Preview/Production/D1 readback and backup/rollback approval before production mutation |
| MS-06 | Cross-product contract and security integration | X1–X10; FR-X-01…04; NFR-SEC/PRIV/REL/OBS | PLANNED — dependency gated | Producer/consumer schemas and identity owners from MS-02…MS-05 | Producer and consumer contract suites pass on exact SHAs; identity/scope/revocation, idempotency, timeout, error envelope, correlation and public/private boundaries verified across all enabled integrations |
| MS-07 | Portfolio release and operating readiness | H19, E14, D14, A14, X10; G11/G12; WO-GOV-002/008 | OWNER GATE | MS-01…MS-06 accepted; named release operators and authorized environments | Required branch rules verified; operational owners/runbooks/alerts/backup restore/incident/rollback accepted; legal/privacy and provider-cost decisions recorded; only then authorize release candidates |

## 3. Current evidence checkpoint — 2026-11-28

This checkpoint records current source and exact-head CI evidence observed on 2026-11-28. PR labels and branch names are not phase acceptance. It is not a live cloud, provider, Telegram test-bot or physical-device readback.

All four recursive Git trees were complete (truncated=false). File counts are blobs only; source/config counts classify common code/config extensions and are not a line-by-line source audit.

| Product | Exact main SHA | Files | Source/config paths | Exact-head Actions |
|---|---|---:|---:|---:|
| HUB | `ed18b54cd6da93b8d3a39b202957bf0d57bbfc76` | 555 | 399 | 12/14 completed successful; 2 in progress, no failures |
| EL_AI | `29840e0163e41418cbc872abfee55c28c0d5e714` | 106 | 74 | 5/5 successful |
| EL_AGENT | `d98aaff9593b7ffac996e0841c1232bae1dee4df` | 85 | 61 | 5/5 successful |
| Website | `55fbd9cd45fa8ff3974526e91af7f846f80d5e1f` | 193 | 96 | 8/8 successful |

### HUB

- Mainline includes H10 priority/deadline scheduling (#663); H23 shared root/specialist execution budget (#658) and durable owner-scoped Kimi request limits (#665); WorkOrder revision/digest binding and read-only evaluation (#660); owner-scoped task lifecycle (#661); read-only Telegram tool catalogue (#662); specialist coordination (#654); metadata-based knowledge reranking (#655); bounded memory lifecycle stages (#648), expiry cleanup (#656), and owner-reviewed memory UI (#653); versioned immutable prompt-template registry and trusted workflow evidence/correction proposals (#652); and Telegram publisher retry-after handling (#667).
- H10 remains PARTIAL: first-class task owner migration/backfill, post-create reprioritization/deadline editing, overdue/SLA notifications, configurable fairness and cooperative cancellation remain.
- H18/H23 remain PARTIAL: all remote inference/provider paths, external quotas, durable compute/storage and cross-product accounting, complete evidence verifier coverage and load/fairness acceptance remain.
- Current open HUB PRs: #618 (Draft paid Render proposal), #637 (PromptForge local UI with DOM-injection fix and security regression tests), and #668 (this refreshed portfolio baseline). PR #667's Telegram publishing retry-after correction is merged. PRs #636, #650, #659 and the superseded #666 baseline were closed; the G10/G11 material from #650 is incorporated here.
- Do not provision Render resources or enable paid Auto Sync from PR #618; it remains an explicit owner-cost decision.

### EL_AI

- Mainline includes Telegram HTTP 429 recovery with safe outbox retry (#152) and the pinned HUB hybrid contract sync (#154).
- The Telegram runtime remains unconfigured for live/test-bot acceptance. Hosted tests do not establish a live Telegram round trip. EL_AI's typed telegram_agent_plan.v1 consumer (#132) and criterion-execution coverage (#136) are merged; semantic goal-satisfaction/evidence-quality evaluation, the bridge to HUB's persisted WorkOrder verifier and full tool/skill invocation remain separate work.

### EL_AGENT

- Mainline has hosted Ubuntu/Windows Python checks and Android debug build checks. Windows clean-install, local HUB Staging round trip, Android physical-device and Persian voice acceptance remain outstanding. No device was operated in this checkpoint.

### Website

- Mainline includes A12 consented privacy-safe aggregate analytics and A13 static asset budget checks. A14 remains partial: Preview SSE acceptance, Preview D1 migrations 0008/0009, source-to-runtime provenance, backup/restore rehearsal and reviewed release gates remain outstanding.
- No fresh Cloudflare control-plane readback or Worker/D1 mutation was performed.

### Governance and live-service boundary

The owner previously reported HUB, EL_AI and MR_SIAVASH_AI main branches as unprotected with empty rulesets. Fresh protection/ruleset API reads returned 403 in this review; EL_AGENT protection remains unverified. A repository administrator must verify required checks and protection rules before release.

No Cloudflare deployment, D1 migration, Render provisioning, secret/Access-policy change, Telegram bot activation, production post, physical-device operation or production-data mutation is claimed by this checkpoint.

---

## 4. Dependency graph and execution sequence

```mermaid
flowchart TD
  GOV[MS-00 Governance baseline accepted] --> BASE[MS-01 Source and evidence reconciliation]
  BASE --> HUB[MS-02 HUB core increments]
  BASE --> ELAI[MS-03 EL_AI Telegram acceptance]
  BASE --> AGENT[MS-04 EL_AGENT device acceptance]
  BASE --> WEB[MS-05 Website release readiness]
  HUB --> X[MS-06 Cross-product contract/security integration]
  ELAI --> X
  AGENT --> X
  WEB --> X
  X --> REL[MS-07 Portfolio release and operations]
```

MS-02 through MS-05 may proceed in parallel only when their product ownership and changed files do not overlap. MS-06 depends on the stable contracts and acceptance evidence of each participating provider/consumer. MS-07 remains blocked until all applicable owner/environment gates are met.

## 5. Release candidate control

For each product release candidate, record:

- Release ID, version, environment and audience.
- Exact source SHA(s), artifact digest(s), dependency and contract versions.
- Included and excluded Work Orders and known issues.
- Exact-head test/check results and independent review.
- Security/privacy, migration, backup/restore and rollback evidence where applicable.
- Named release operator and explicit owner decisions for paid, production, public publishing, Telegram and physical-device operations.
- Post-release smoke/health evidence on the exact deployed version.

Never interpret a successful CI workflow as proof that a deployed service, Telegram bot, Android app, Windows installer, remote database or production traffic is healthy.

## 6. G11 milestone acceptance

A milestone may be closed only when:

1. Its outcome and exit criteria are met for the exact included source revisions.
2. Linked Work Orders are ACCEPTED; release milestones additionally require RELEASED evidence.
3. Applicable G9 P0/P1 risks are mitigated or explicitly accepted by the authorized owner.
4. Cross-product consumers verify the exact supported provider contract versions.
5. External/account/device/legal/cost gates have written owner evidence.
6. Residual risks, deferred capabilities and next milestone dependencies are recorded.

No calendar dates, percentage-complete claims or release commitments are created by this register.

## 7. Source and delivery checkpoint — 2026-11-29

The current default-branch source identities were refreshed in [G6 Repository Baseline](../governance/REPOSITORY_BASELINE_G6.md). This milestone register does not treat a new commit, open PR, green partial workflow, or repository documentation update as milestone acceptance.

At this checkpoint, no complete exact-head CI matrix was established for all four current SHAs, and no new live environment, Telegram, or physical-device acceptance was performed. Milestones that depend on those gates remain PARTIAL or OWNER GATE as recorded above. No delivery dates or completion percentages are inferred.
