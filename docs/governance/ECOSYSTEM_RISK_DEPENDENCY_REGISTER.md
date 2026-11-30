# Ecosystem Risk & Dependency Register — G9

- **Baseline:** 2026-11-29
- **Authority:** [G0–G12 governance baseline](../GOVERNANCE_PRODUCT_STRATEGY_G0_G12.md) and [ADR-0051](../architecture/decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md)
- **Portfolio:** HUB, EL_AI, EL_AGENT, MR_SIAVASH_AI
- **Status:** Initial centralized register; active items remain open until their closure evidence is recorded
- **Review rule:** Refresh this register whenever a material repository, architecture, security, deployment, cost, legal, or operational fact changes, and during each milestone/release review

## 1. Purpose and operating rules

This register is the canonical G9 record for portfolio-level risks and dependencies. It consolidates the initial risk summary in the G0–G12 baseline and makes each item actionable.

A risk is not closed because a mitigation was proposed, a branch exists, a PR was opened, or CI passed. Closure requires the named evidence and a dated review decision. A dependency is not satisfied by an assumption; its evidence must be linked.

### Rating model

**Likelihood:** Unlikely / Possible / Likely.

**Impact:** Low / Moderate / High / Critical.

**Priority mapping:**

| Priority | Rule | Response |
|---|---|---|
| P0 | Critical impact, or a credible path to unauthorized data/action or irreversible production harm | Stop affected release/action; owner/security review required |
| P1 | High impact with Possible/Likely likelihood, or any unmitigated high-impact owner gate | Must be mitigated or explicitly accepted before dependent release |
| P2 | Moderate impact or a material engineering/reliability gap with bounded impact | Schedule in a milestone and track to acceptance |
| P3 | Low impact / improvement | Maintain as backlog; reassess on change |

Ratings are initial qualitative assessments based on recorded repository evidence, not measured incident probabilities. Re-rate when new evidence changes likelihood or impact.

### Status vocabulary

- **OPEN:** risk exists and has not met its closure criteria.
- **MITIGATING:** an implementation or review action is in progress; risk remains open.
- **OWNER GATE:** only the ecosystem owner, repository admin, legal adviser, billing owner, or physical-device operator can satisfy the dependency.
- **ACCEPTED:** an authorized owner has explicitly accepted a documented residual risk with a review date.
- **CLOSED:** objective closure evidence is linked and the reviewer/date are recorded.

## 2. Active risk register

| ID | Risk and evidence | Likelihood | Impact | Priority / status | Accountable owner | Mitigation and closure evidence |
|---|---|---|---|---|---|---|
| R-01 | **Main-branch governance is not enforced.** A fresh post-merge GitHub metadata read on 2026-11-29 still returns `protected=false` for all four repositories. Existing admin issues: [HUB #304](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/issues/304), [EL_AI #5](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AI/issues/5), [EL_AGENT #27](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/issues/27), [Website #70](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/issues/70). CODEOWNERS now exists on all four mains but does not enforce review. | Likely | High | P1 / OWNER GATE | Repository owner/admin | Configure branch protection or rulesets for all four default branches; require PR review and the correct exact-head checks; restrict force-push/deletion and document bypass policy. Close only after independently reading back each repository's effective rules. |
| R-02 | **Historical Telegram Bridge scope still appears in downstream documentation.** The accepted ADR-0051 four-product portfolio is on HUB `main`, but older HUB Telegram operations instructions and Hybrid contract language, plus the former EL_AI capability catalogue, required scope reconciliation; HUB PR #670 also proposes the excluded scope. | Possible | High | P1 / MITIGATING | Ecosystem owner + EL_AI maintainer + HUB architecture | Mark legacy transport instructions historical, remove EL_IR_BOT as an active contract consumer, align the EL_AI catalogue, and keep #670 on HOLD. Close only after all current entry points and consumer contracts agree with ADR-0051. |
| R-03 | **CI evidence can be mistaken for production/live acceptance.** The governance baseline explicitly distinguishes GitHub source/CI from live Telegram, cloud control planes, physical devices, and production services. | Likely | High | P1 / OPEN | Each product operational owner | Keep separate evidence states for unit/CI, integration, staging, real device, external provider, deployment, and production. Release reports must name exact commit, environment, test identity, and observed outcome. |
| R-04 | **Cross-product identity, authorization, or private-data boundaries can drift.** The architecture assigns private shared intelligence/policy to HUB, Telegram interaction to EL_AI, device-local execution to EL_AGENT, and public-only website behavior to MR_SIAVASH_AI. | Possible | Critical | P0 / OPEN | HUB security + all product maintainers | Keep versioned contracts and least-privilege scopes; add negative consumer contract tests for unauthorized scope, stale credentials, revocation, public/private leakage, replay, and malformed responses. Close per contract and exact-main CI evidence, plus independent security review for high-risk paths. |
| R-05 | **Paid infrastructure may be provisioned before cost approval.** HUB PR #618 is a Draft Render proposal involving paid services/disks and explicitly requires owner review of the full plan, recurring charges, and auto-sync settings before provisioning. | Possible | High | P1 / OWNER GATE | Ecosystem billing owner | Keep PR #618 Draft and resources unprovisioned until the account owner inspects the current plan and recurring amount, confirms auto-sync state, and gives explicit approval. CI is not financial authorization. |
| R-06 | **Telegram end-to-end behavior remains short of live acceptance.** The EL_AI technical inventory marks E10 partial and requires test-bot acceptance for update intake, delivery, duplicate/unknown/expired/rate-limit/media paths. | Possible | High | P1 / OWNER GATE | EL_AI maintainer + bot operator | Complete isolated adapter/contract tests first; then perform a controlled test-bot acceptance with a non-production identity, bounded traffic, sanitized evidence, and rollback/disable path. Do not send production messages as a substitute. |
| R-07 | **Windows/Android physical-device acceptance is not established by CI alone.** EL_AGENT D14 is an owner/environment gate and requires supported-platform install, security, offline, and rollback evidence on real devices. | Possible | High | P1 / OWNER GATE | EL_AGENT maintainer + device operator | Maintain a device/OS matrix; execute documented physical-device acceptance with permission-denial and offline paths; retain redacted logs and package hashes. Do not mark device phases done from hosted CI only. |
| R-08 | **Legal/IP/privacy readiness is not independently approved.** HUB `COPYRIGHT.md` and Website README state that no project-wide open-source license has been granted; EL_AGENT `pyproject.toml` declares MIT but has no root LICENSE/NOTICE text; EL_AI has no root license notice/metadata. This is a four-product licensing/provenance decision, not merely a missing file. | Possible | High | P1 / OWNER GATE | Ecosystem owner + qualified legal adviser | Use the four-product evidence in [G12 readiness checklist](LEGAL_OPERATIONAL_READINESS_CHECKLIST.md); decide or explicitly retain terms for each repository; reconcile EL_AGENT metadata; inventory third-party assets/dependencies; review attribution, privacy notices, terms, data collection/retention, provider processing and jurisdictional obligations. Record reviewer, date, scope, and approved documents. Do not make legal-compliance claims before review. |
| R-09 | **Loss of the local workflow-encryption key can make queued workflow payloads unrecoverable.** The HUB README states that the database and `MRH_WORKFLOW_PAYLOAD_KEY` must be backed up together. | Possible | High | P1 / OPEN | HUB operations owner | Document protected key custody and backup pairing; test restore of both database and key in an isolated environment; record recovery time, integrity checks, and key rotation/recovery limitations. Never place the key in source control or logs. |
| R-10 | **Dependency reproducibility is not yet pinned by recognized lockfiles in the four current main trees.** The complete recursive inventories at HUB `479d5e2`, EL_AI `be5eb38`, EL_AGENT `8c196cf` and Website `a0a859b` returned no recognized Python, Node or Gradle lockfiles/requirements constraints. | Possible | Moderate | P2 / OPEN | Maintainers of each repository | Choose a product-appropriate deterministic dependency input strategy without changing package managers speculatively; add clean-install reproducibility checks and review transitive dependency updates. Keep CI success separate from dependency pinning. |
| R-11 | **Evidence freshness can silently decay.** Repository heads, PR queues, Actions runs, provider versions and deployment state change independently; the governance/technical inventories are dated snapshots. | Likely | Moderate | P2 / OPEN | HUB delivery coordinator + product maintainers | Timestamp each checkpoint with exact SHAs and run identifiers; refresh after merges/releases and before dependent work; mark stale observations rather than presenting them as current. |
| R-12 | **Deputy and independent assurance roles are unassigned, although primary repository ownership and CODEOWNERS routing are now recorded.** `@MRSIAVASSHIRBOT` is the primary maintainer for all four products; CODEOWNERS exists on each main branch. | Possible | High | P1 / OPEN | Ecosystem owner + delivery coordinator | Confirm deputy maintainers/release operators and a genuinely independent security reviewer. Keep high-risk changes blocked from self-approval; maintain one accountable owner, one repository scope, explicit paths/contracts and exact acceptance evidence per Work Order. |
| R-13 | **Path-level traceability is verified, but execution-level evidence is not yet complete.** The post-merge audit resolves all 44 FR/NFR IDs and 303 source/test path references against exact four-main trees, with 12/12 UC sequence headings present. This does not prove every listed test ran or passed. | Possible | Moderate | P2 / MITIGATING | Product/requirements owner + product maintainers | Preserve root-relative product-qualified paths; link stable test IDs, exact run URLs and Work Orders; reconcile unsupported or not-implemented behaviors. Close only after exact-SHA test evidence and sample-based acceptance review. |
| R-14 | **Two historical ADR identifiers are genuinely duplicated; one additional label uses compact versus dotted notation.** ADR-0042 identifies knowledge/memory and worker-owned workflow execution; ADR-0046 identifies WorkOrder evidence evaluation and the historical four-repository Bridge boundary. ADR-0047 is a single accepted metrics decision; ADR-0041 is filename `0041` / heading `004.1`, not another duplicate. ADR-0051 is the current four-product portfolio authority. | Possible | Moderate | P2 / MITIGATING | HUB architecture owner + product architects | Current tree plus PR/issue provenance is indexed: #4 / commit `0caa506` for 0042 records (PR #3 closed unmerged; Issue #5 closed); #634 / #627 for 0046; #628 for 0047. Preserve historical files and cite path-qualified IDs. Complete private/external citation inventory, decide canonical namespace, and execute any alias/link migration in a separate reviewed PR with regression coverage. |

| R-15 | **Supply-chain workflow controls are now more consistent, but branch enforcement and independent assurance remain open.** Immutable action SHA pins are on all four mainlines; EL_AGENT security/Ruff/pip-audit/Scorecard gates are merged; Website and HUB checkout-credential regression tests are present. Current HUB/EL_AI/Website mainline Actions still have in-progress or queued checks at the last read. | Possible | Moderate | P2 / MITIGATING | HUB delivery coordinator + product maintainers + Security Assurance | Finish exact-main CI on pending SHAs; select mandatory check names; repository admin must enforce/read back branch rulesets; assign independent Security Assurance and deputies. Do not lower risk based solely on workflow presence. |
| R-16 | **Cloudflare A0 readback found an unsafe Preview telemetry setting and unresolved runtime provenance.** On 2026-11-29 the Preview Gateway reported `redact_query_string=false`; Production reported true. Neither active Worker deployment record exposed a repository commit SHA, and neither Production nor Preview D1 migration ledger was queried. | Possible | High | P1 / OWNER GATE | Website maintainer + Cloudflare operator / account owner | Keep prompts, credentials, support text and private data out of query strings. Change Preview redaction only through a reviewed, authorized Preview configuration/release procedure and verify by fresh GET readback. Record immutable source SHA for the next reviewed deployment and perform a separately authorized read-only D1 migration-ledger comparison. No config, deployment or D1 mutation is authorized by this audit. See [Cloudflare readback](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/CLOUDFLARE_LIVE_READBACK_2026-11-29.md). |

## 3. Cross-product dependency register

| ID | Dependency | Provider → consumer | Why it matters | Required evidence / gate | Status |
|---|---|---|---|---|---|
| D-01 | Four-product scope authority | Ecosystem owner → all four products | Prevents duplicate ownership and legacy scope drift | ADR-0051 accepted and merged; remaining EL_AI catalogue mismatch and PR #670 reconciled | MITIGATING |
| D-02 | Protected integration branches | Repository owner/admin → all four repositories | Ensures reviewed and checked changes reach `main` | Read-back of required rulesets/checks on each default branch | OWNER GATE |
| D-03 | HUB authenticated, versioned contracts | HUB → EL_AI / optional EL_AGENT / approved consumers | Shared private workflows and intelligence must not create ambient trust | Consumer contract tests, scope-negative tests, compatibility matrix, revocation and audit evidence | OPEN |
| D-04 | Telegram test environment | EL_AI configuration + test-bot operator → E10 acceptance | Allows safe real transport acceptance without production messaging | Test identity, isolated credentials, controlled update/send tests, redacted evidence, disable procedure | OWNER GATE |
| D-05 | Physical Windows/Android devices | Device operator → EL_AGENT | Hosted CI cannot prove real-device permissions, UX, offline and recovery behavior | Device/OS matrix and signed acceptance record | OWNER GATE |
| D-06 | Legal and privacy decisions | Ecosystem owner / qualified adviser → all products | Licensing, notices, data processing and public-service terms are owner/legal decisions | Written review outcome and approved public-facing documents | OWNER GATE |
| D-07 | Billing and deployment authorization | Account/billing owner → optional Render/cloud deployment | Prevents unapproved recurring cost and external side effects | Current provider plan, exact recurring charges, auto-sync state, explicit approval | OWNER GATE |
| D-08 | Backup and encryption-key custody | HUB operator → HUB recovery | Encrypted workflow payloads require the matching key during restoration | Isolated restore drill proving database/key pairing and integrity | OPEN |
| D-09 | Cross-repository source compatibility | Each provider repository → each consumer repository | Prevents stale pins and schema/API mismatch | Exact source SHAs, contract fixtures, consumer tests and revalidated deployment pins | OPEN |
| D-10 | Representative product metrics | Product owner → G0/G1 review | Numeric targets must be based on real usage rather than invented values | Agreed measurement period, baseline, metric definition and privacy-safe source | OWNER GATE |
| D-11 | Cloudflare Preview observability, Worker source provenance and D1 migration ledger | Website maintainer + Cloudflare operator → A0/G12 | Preview query telemetry must redact query values; deployed Worker source must be tied to an immutable repository SHA; remote D1 schema state must be independently checked | Approved Preview configuration change/readback, release source-SHA annotation/readback, separately authorized read-only Production/Preview D1 ledger evidence | OWNER GATE |

## 4. Review and escalation

- Review all P0/P1 risks before every release candidate and any production-impacting action.
- Reconcile P2 risks during milestone planning and at least once per portfolio checkpoint.
- Every update must record **date, editor/role, changed field, evidence link, and reason** in the relevant PR or checkpoint.
- Escalate immediately when a risk crosses into unauthorized access/data disclosure, unapproved recurring cost, unrecoverable data loss, or an irreversible production action.
- Do not downgrade a risk solely because a mitigation PR was opened; require merged code/configuration and relevant verification evidence.
- Keep the small summary table in the G0–G12 document synchronized with this detailed register.

## 5. Change log

| Date | Change | Evidence |
|---|---|---|
| 2026-11-27 | Initial centralized G9 register created from the four-product governance baseline, repository status evidence, HUB operating guidance and documented owner gates; R-13/R-14 added for G2/G3 traceability and ADR consistency |
| 2026-11-29 | Refreshed R-10/R-12/R-13/R-15 after the four-product mainline merges; exact-main inventories, CODEOWNERS, requirement path verification and remaining branch/role/CI gates recorded | [G6 post-merge baseline](REPOSITORY_BASELINE_G6.md) · [G7 standards](ENGINEERING_STANDARDS_MATRIX_G7.md) · [G2/G3 traceability](../traceability/REQUIREMENT_USECASE_TRACEABILITY.md) | [G0–G12 baseline](../GOVERNANCE_PRODUCT_STRATEGY_G0_G12.md), [HUB project status](../PROJECT_STATUS.md), [HUB README](../../README.md), [HUB copyright notice](../../COPYRIGHT.md), [four-product phase inventory](../roadmap/FOUR_PRODUCT_TECHNICAL_PHASES.md) |
