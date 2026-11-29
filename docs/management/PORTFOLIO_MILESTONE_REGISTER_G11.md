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
| MS-00 | Canonical four-product portfolio and governance baseline | ADR-0051; G0–G12 baseline; G9/G11/G12 artifacts; PR #639; G10/G11 catalogue and post-merge audit PR #679; Trust & Provenance PR #683 | ACCEPTED — 2026-11-27 (portfolio scope); governance evidence expanded 2026-11-29 | Owner-defined four-product scope | ADR-0051 and governance baseline merged to HUB main; EL_AI/EL_AGENT/Website entry points aligned; no implied completion of all G0–G12 owner gates |
| MS-01 | Repository, requirement and engineering evidence reconciled | WO-GOV-003/004/010/011; G6/G7 baselines; G2/G3 traceability; PR #644 | IN_PROGRESS | MS-00; current source heads from all four repositories | Exact default-branch SHAs recorded; all workflows classified; requirements linked to implementation paths/test IDs; sequence diagrams reconciled with actual contracts; stale historical evidence clearly labeled |
| MS-02 | HUB planning, evidence and operator core increment | H10 priority/deadline scheduling (#663), WorkOrder revision/evidence binding (#660), owner-scoped task lifecycle (#661), shared root/specialist budget and Kimi request quota (#658/#665), read-only Telegram tool catalogue (#662), specialist coordination (#654), metadata reranking (#655), bounded memory lifecycle stages (#648), memory expiry cleanup (#656), memory lifecycle UI (#653), versioned immutable prompt-template registry and trusted workflow evidence/correction proposals (#652) | IN_PROGRESS | MS-00; identity, API and workflow foundations H0/H7/H8/H11/H12/H16 | Exact-head CI and verifier-negative tests pass for merged slices; first-class owner-column migration/backfill, overdue/SLA notifications, rescheduling/fairness/cancellation, universal provider budgets, full operator console, trusted production evidence-source adapters, the complete negative evidence matrix and cross-product consumer contracts remain independently gated |
| MS-03 | EL_AI personal-agent and Telegram end-to-end path | E1–E10/E13/E14; durable outbound outbox; Telegram 429 recovery PR #152; guarded Business update opt-in PR #153; pinned HUB hybrid contract sync PR #154; FR-ELAI-01…07; UC-03/04 | IN_PROGRESS — owner/environment gate | HUB scoped API contract; test-bot identity and isolated configuration | Duplicate/update-cursor, confirmed-chunk resume, changed-response quarantine, interrupted/unknown send and bounded 429 retry tests pass in CI; Business updates remain disabled by default and require explicit owner opt-in on local polling; semantic goal-satisfaction/evidence-quality evaluation, the bridge from EL_AI TaskPlan steps to HUB's persisted WorkOrder verifier, and full tool invocation remain open; controlled live test-bot round trip and secret/revocation acceptance remain owner/environment gates |
| MS-04 | EL_AGENT independent Windows/Android acceptance | D0–D14; FR-AGENT-01…07; UC-05/06/07; merged Android consumer PR #25; Draft Windows consumer PR #37 | IN_PROGRESS — device gate | Stable local policy, packaging and device matrix; optional HUB pairing must not be a core dependency; PR #37 requires base synchronization and fresh exact-head checks | Offline/local core acceptance with network/HUB disabled; Windows and supported Android physical-device install/permission/session/recovery checks; package provenance, rollback and support runbook |
| MS-05 | Public Website quality and release readiness | A0–A14; FR-WEB-01…06; UC-08/09/10; PR #338 readback; R-17/WO-GOV-015 | IN_PROGRESS — release gate | Public/private boundary and static/Gateway build contracts | PR #338 observed Production and Preview Workers active, but Preview query-string redaction is disabled, active Worker source SHA is unavailable and D1 migration ledger was not queried; close R-17/WO-GOV-015, complete responsive/RTL/accessibility/browser acceptance, consent/retention tests and backup/rollback approval before production mutation |
| MS-06 | Cross-product contract and security integration | Active scope X1–X10; FR-X-01…04; NFR-SEC/PRIV/REL/OBS | PLANNED — dependency gated | Producer/consumer schemas and identity owners from MS-02…MS-05; draft X0–X23 registry PR #696 is proposed only and requires scope reconciliation/owner approval | Producer and consumer contract suites pass on exact SHAs; identity/scope/revocation, idempotency, timeout, error envelope, correlation and public/private boundaries verified across all enabled integrations |
| MS-07 | Portfolio release and operating readiness | H19, E14, D14, A14, X10; G11/G12; WO-GOV-002/008 | OWNER GATE | MS-01…MS-06 accepted; named release operators and authorized environments | Required branch rules verified; operational owners/runbooks/alerts/backup restore/incident/rollback accepted; legal/privacy and provider-cost decisions recorded; only then authorize release candidates |

## 3. Historical evidence checkpoint — 2026-11-29 (pre-governance merge)

This checkpoint records GitHub source/tree and exact-head Actions evidence observed on 2026-11-29. It is not a live cloud/provider, Telegram test-bot or physical-device acceptance report. The HUB and EL_AI checks listed below were still running/queued at observation time.

| Product | Exact main SHA | Repository blobs | Exact-head Actions |
|---|---|---:|---:|
| HUB | `317f7d8feb33f7628e003573b703bc1bc0bed78a` | 556 | 3 success; 3 in progress; 8 queued |
| EL_AI | `3ede3c57e38b8ec4bb98f891719980b74ddec5fc` | 118 | 4 queued; no failure observed |
| EL_AGENT | `d98aaff9593b7ffac996e0841c1232bae1dee4df` | 85 | 5/5 successful |
| Website | `1bdd35afb2a538b4ac9d3129d627d2bbc051a8f0` | 193 | 8/8 successful |

### HUB

- Current `main` includes the idempotent, owner-scoped private Notes API (PR #671) and owner-scoped personal Todo workflow (PR #674).
- Personal Todo's new code is on main at `317f7d8feb33f7628e003573b703bc1bc0bed78a`; exact-head checks were still in progress/queued, so this is not a green post-merge CI claim.
- WorkOrder verifier coverage, rescheduling/fairness, universal provider budgets, production evidence adapters and cross-product consumer acceptance remain separate gates.

### EL_AI

- Current `main` includes private Notes commands and HUB-backed storage (PR #158), plus the ADR-0051 scope-alignment correction (PR #161).
- Latest EL_AI main check-runs were queued at observation time. The local Telegram runtime remains unconfigured for controlled test-bot acceptance; hosted CI does not establish a live Telegram round trip.

### EL_AGENT

- Exact-main Linux/Windows Python 3.11/3.12 checks and Android debug build/unit tests passed.
- Windows clean-install, local HUB Staging round trip, Android physical-device permissions/session/recovery and offline acceptance remain outstanding. No device was operated.

### Website

- Exact-main static-site/Pages, Gateway tests, Preview smoke, workflow-security and supply-chain checks completed successfully.
- A fresh Cloudflare Production/Preview/D1 control-plane inventory was not performed. Successful CI/Pages checks are not evidence that current Gateway source and D1 state are deployed or production-ready.

### Governance, open proposals and live-service boundary

- All four `main` branches returned `protected=false`; required-check enforcement and PR review policy remain owner/admin actions.
- HUB PRs #675, #676 and #677 are V6.1 documentation proposals, not accepted changes to the canonical 76-phase baseline or G0–G12 status. HUB PR #670 proposes a scope change that conflicts with ADR-0051 and remains on HOLD.
- No Render provisioning, Cloudflare Worker/D1 mutation, secret/access-policy change, live Telegram activation/message, physical-device operation or production-data mutation is claimed by this checkpoint.

## 3.1 Post-merge exact-main checkpoint — 2026-11-29

This snapshot supersedes the historical source identities above for current-main reporting. It was re-read after HUB PR #679 and the subsequent current-main commits. All four recursive trees returned `truncated=false`; blob and workflow counts are derived from those exact trees. Check-run states are point-in-time and queued checks are not PASS.

| Product | Exact `main` SHA | Blob files | Workflow files | Exact-head check-runs |
|---|---|---:|---:|---|
| HUB | `479d5e26f4287638ddee349e2fff95c4bf0ad033` | 579 | 8 | 10 success; 4 queued; 3 cancelled |
| EL_AI | `be5eb388cfca7da5ef0ada0b3177cd51e7fac406` | 122 | 4 | 8 success; 2 queued |
| EL_AGENT | `d3262894ce51e52d34c04b18090a2e3c3e1c9dd2` | 93 | 4 | 7/7 success |
| MR_SIAVASH_AI | `65dfc5b693280c752e5a2aebe0b6a82421917fcc` | 216 | 8 | 8/8 success |

Merged PR-head validation is recorded separately: HUB #679 13/13 and #683 14/14; EL_AI #164 3/3; EL_AGENT #35 4/4 and #36 6/6; Website #323 3 successful checks and 2 deploy-related skips. These PR-head results do not replace current-main check states.

HUB `main` includes the governance audit and portfolio controls from #679 and the Trust & Provenance implementation from #683. Website `main` includes A11 agent/task dashboard readiness PR #333, A12 admin control center audit PR #334, A14 AI developer tools audit PR #336, A2 semantic design-token foundation PR #337, route-family token expansion PR #339 and the read-only Cloudflare live runtime readback PR #338. The readback is a control-plane snapshot; it does not prove active Worker source SHAs, Preview redaction, D1 migration state or production acceptance. Its latest commit is an unsigned revert that removed an accidentally committed, unreviewed autonomy-evidence module; that module is absent from current `main` and is not treated as an accepted implementation. At this observation, HUB and EL_AI had queued checks; EL_AGENT current main checks were 7/7 successful after PR #40; Website current main checks were 8/8 successful after PR #339.

The last successful branch metadata snapshot recorded all four default branches as `protected=false`. A fresh admin-only branch-protection read was unavailable to this integration (403); repository owner/admin read-back remains required. No live Telegram, physical-device, cloud control-plane, production, legal or cost acceptance is inferred from CI.

### Current proposal boundaries

- HUB PR #670 remains an unaccepted proposal conflicting with ADR-0051 and is on HOLD.
- HUB PR #696 is a draft proposal for X0–X23 registries; it must be reconciled with the active X1–X10 inventory and explicitly approved before changing MS-06 scope.
- EL_AGENT PR #37 remains a Draft Windows task-consumer proposal with 6/6 checks on its stale head; it is 2 commits behind/diverged and not mergeable against current main. Windows main is heartbeat-only; any future Windows consumer requires synchronization, fresh CI, live HUB Staging and physical-device acceptance before MS-04 can advance.
- HUB PRs #675–#677 remain V6.1 proposals; they do not supersede the accepted four-product architecture or mark governance phases complete.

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
