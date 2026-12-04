# Website Expanded-Audit to Canonical Technical-Phase Crosswalk

**Baseline:** 2026-11-29  
**Authority:** `docs/roadmap/FOUR_PRODUCT_TECHNICAL_PHASES.md` is the canonical technical-phase inventory. The Website `docs/audits/A0_...` through `A14_...` files use an explicitly named *Expanded phase* audit namespace. Matching numeric prefixes do not prove that the two phase IDs have the same meaning.

## 1. Why this crosswalk exists

The Website repository contains two A0–A14 sequences with materially different definitions after A4:

- The canonical technical inventory defines A5 as Public Assistant UX, A6 as Secure Public Gateway, A7 as optional private HUB integration, A8 as protected administration, A9 as editorial publishing, A10 as public AI/developer tools, A11 as explicit public integrations, A12 as consent-based analytics/support/CRM, A13 as security/performance/SEO and A14 as production readiness.
- The expanded audit files use A5 for Learning Interactive Labs, A6 for AI Workspace, A7 for AI Chat & Multimodal, A8 for AI Gateway, A9 for HUB Integration, A10 for EL_AGENT Integration, A11 for Agent & Task Dashboard, A12 for Admin & Control Center, A13 for Content & Publishing Engine and A14 for AI & Developer Tools.

Treating the numeric prefixes as identical would misassign requirements, Work Orders, ownership and acceptance evidence. Preserve the existing audit filenames as historical expanded-phase identifiers; use canonical technical IDs for all new roadmap, traceability and release decisions.

## Current source and acceptance checkpoint — 2026-12-04

The canonical phase definitions below are unchanged. This snapshot makes the repository evidence current without renumbering or redefining any phase.

| Product | Exact observed main SHA | Current integration/release evidence | Outstanding acceptance |
|---|---|---|---|
| HUB | `29af8f31024f82043e96328983fc116b03f4ef18` | H18 persisted Telegram plan producer PR #686 has 6/6 exact-head checks; private context assembly PR #705 has 12/12 exact-head runs. | Both are Draft; H18 consumer acceptance in EL_AI, owner grant/revoke and Staging/live path evidence remain open. |
| EL_AGENT | `b734c46610eb7c73c3f51aea4d484c3031402a90` | L14/L15 Windows consumer/supervision stack #41/#43/#45/#47 and read-only telemetry #46 have passing hosted checks on their respective exact heads. | All remain Draft; physical Windows/Android and HUB Staging acceptance are not established. The #46 branch is based on an older main snapshot. |
| EL_AI | `55bbb6e138538b9544a8010b81757178e5e790a4` | Rich Telegram UX PR #223 and private context retrieval PR #222 have passing exact-head checks; #225 has security audit success while full CI is not yet evidenced. | Local Telegram runtime, token/webhook, live message delivery and cross-project round-trip remain unverified. H18 consumer PR #165 is non-mergeable against its old base. |
| MR_SIAVASH_AI | `380aeeb3e61e65e172d178bf254669c95a805ab0` | Seven exact-main workflows pass, including Gateway and Pages checks. | Production Worker provenance, remote D1 migration/backup evidence and manual accessibility/device checks remain separate. |

The historical observations in the 2026-11-29 alignment rows below remain useful provenance, not current runtime evidence. Re-check the exact main SHA and relevant PR head before every release decision.

## 2. Canonical technical-phase crosswalk

| Canonical technical phase | Canonical meaning | Related expanded audit artifact(s) | Alignment and current evidence |
|---|---|---|---|
| A0 | Static-site foundation, build, routing and hosting boundaries | [A0 Platform Foundation](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A0_PLATFORM_FOUNDATION_AUDIT_2026-11-29.md) | Direct alignment. Continue to use the technical-phase definition and its exact-main evidence. |
| A1 | Digital identity, public information architecture and navigation | [A1 Identity & Account](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A1_IDENTITY_ACCOUNT_AUDIT_2026-11-29.md) | Direct alignment; account/private identity claims still require their own auth and privacy acceptance. |
| A2 | Responsive design, accessibility, typography, themes and motion | [A2 UI/UX Design System](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A2_UI_UX_DESIGN_SYSTEM_AUDIT_2026-11-29.md) | Direct alignment. The latest Website main includes the semantic design-token foundation through PR #337 and route-family token expansion through PR #339; full viewport, keyboard, screen-reader and RTL acceptance remain separate. |
| A3 | Portfolio, project catalogue and truthful status metadata | [A3 Digital Identity & Portfolio](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A3_DIGITAL_IDENTITY_PORTFOLIO_AUDIT_2026-11-29.md) | Direct alignment. Public build-time metadata must not be described as live private runtime health. |
| A4 | Learning/knowledge center and content curriculum | [A4 Knowledge Center](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A4_KNOWLEDGE_CENTER_AUDIT_2026-11-29.md), [expanded A5 Learning & Interactive Labs](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A5_LEARNING_INTERACTIVE_LABS_AUDIT_2026-11-29.md), and the local Personal Workspace portion of [expanded A11 Agent & Task Dashboard](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A11_AGENT_TASK_DASHBOARD_AUDIT_2026-11-29.md) | The expanded A5 learning audit is feature-aligned to canonical A4, not canonical A5. The expanded A11 audit's browser-local tasks/favorites are not a private agent-run dashboard; keep that distinction explicit. |
| A5 | Public assistant UX, session/privacy disclosure and content workflow | [expanded A7 AI Chat & Multimodal](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A7_AI_CHAT_MULTIMODAL_AUDIT_2026-11-29.md), plus the consent/mode-separation portions of [expanded A6 AI Workspace](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A6_AI_WORKSPACE_AUDIT_2026-11-29.md) | Partial alignment. Text chat and SSE are partial; multimodal input is not implemented. The expanded A6 audit describes an unimplemented dedicated private workspace, not canonical A6. |
| A6 | Secure public Gateway, validation, quotas, rate limits and service protection | [expanded A8 AI Gateway & API](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A8_AI_GATEWAY_API_AUDIT_2026-11-29.md) | Direct feature alignment. Core public Gateway exists; contract maturity, abuse controls and operational acceptance remain open. |
| A7 | Optional private HUB integration through versioned authenticated contracts | [expanded A9 HUB Integration](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A9_HUB_INTEGRATION_AUDIT_2026-11-29.md) and the proposed private/device portion of [expanded A10 EL_AGENT Integration](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/blob/main/docs/audits/A10_EL_AGENT_INTEGRATION_AUDIT_2026-11-29.md) | Partial alignment. Public metadata boundary exists; private pairing and live device/runtime integration remain unimplemented or separately gated. Owner-approved contract, consent, revocation and negative-auth tests are required. |
| A8 | Access-protected administration and append-only audit | [expanded A12 Admin & Control Center](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A12_ADMIN_CONTROL_CENTER_AUDIT_2026-11-29.md), plus the future agent-run portion of [expanded A11 Agent & Task Dashboard](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A11_AGENT_TASK_DASHBOARD_AUDIT_2026-11-29.md) | Partial alignment. Protected admin surfaces exist in source; end-to-end authenticated browser acceptance is open. The agent-run dashboard is explicitly not implemented; browser-local tasks are not agent runs. |
| A9 | Content authoring, editorial workflow and publishing controls | [expanded A13 Content & Publishing Engine](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A13_CONTENT_PUBLISHING_ENGINE_AUDIT_2026-11-29.md) | Direct feature alignment. CMS exists in source; live release, migration, external distribution and rollback acceptance remain open. |
| A10 | Public AI/developer tools with bounded local/browser execution | [expanded A14 AI & Developer Tools](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A14_AI_DEVELOPER_TOOLS_AUDIT_2026-11-29.md) | Direct feature alignment. Safe local tools exist; an integrated developer environment is not implemented. Python course/learning portions may also map to A4. |
| A11 | Explicit public integrations (GitHub, Telegram links, APIs) | No one-to-one expanded audit artifact. Some public project metadata appears in expanded A3; private HUB/device proposals appear in expanded A9/A10 and must not be conflated with public integrations. | Coverage gap. Create a dedicated audit for public integration scopes, consent, credential handling, failure disclosure and revocation. |
| A12 | Consent-based analytics/support, minimization, retention and CRM | Support/analytics portions of [expanded A8 AI Gateway & API](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A8_AI_GATEWAY_API_AUDIT_2026-11-29.md) and [expanded A12 Admin & Control Center](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/A12_ADMIN_CONTROL_CENTER_AUDIT_2026-11-29.md) | Partial alignment. Source and tests exist; remote migration/release, retention execution and privacy acceptance remain open. |
| A13 | Security, accessibility, performance, SEO, caching and payload hardening | No dedicated one-to-one expanded audit artifact; findings are distributed across A0–A14 audits. | Coverage gap. Require a consolidated exact-main security/accessibility/performance budget and regression report. |
| A14 | Production readiness, monitoring, backup, rollback and release | No dedicated one-to-one expanded audit artifact. Expanded A14 is AI & Developer Tools, which maps to canonical A10 instead. Website PR #338 adds a read-only Cloudflare control-plane snapshot. | Partial evidence only: Production/Preview Workers were observed active, but Preview redaction is disabled, active source SHA is missing, D1 migration ledger was not queried, and no backup/restore/rollback or production release decision is evidenced. |

## 3. Unassigned expanded capabilities

1. **Dedicated private AI Workspace (expanded A6):** its audit says it is not implemented. It does not become canonical A6 by sharing the numeric prefix. Keep it as an unnumbered future capability until the product owner approves scope, data boundaries and an ADR.
2. **Agent-run dashboard (expanded A11):** the audit confirms only a browser-local Personal Workspace today. A live agent inventory, run timeline, heartbeat, approvals, cancellation and result viewer are not implemented. Do not count local tasks as Hub agent jobs.
3. **EL_AGENT device/runtime integration (expanded A10):** public project discovery is not device enrollment or command execution. Map any future private integration through canonical A7 and the approved shared contracts; keep device actions scope-gated and independently accepted.

## 4. Acceptance rules

- Canonical technical phase IDs come only from `FOUR_PRODUCT_TECHNICAL_PHASES.md`.
- Expanded audit filenames remain unchanged for historical traceability; new links must identify both the expanded audit name and canonical phase mapping.
- A source audit, green CI run or roadmap row is not proof of live deployment, device acceptance, legal approval or production readiness.
- Do not renumber or merge phases silently. Any change to canonical phase meaning requires an owner-reviewed ADR and a backward-compatible traceability update.
- Work Order WO-GOV-013 owns completion of this crosswalk and reconciliation of all G3/G10/G11 references.
