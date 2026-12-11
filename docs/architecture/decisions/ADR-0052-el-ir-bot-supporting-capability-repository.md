# ADR-0052 — EL_IR_BOT as a supported capability repository

- Status: Proposed for owner review
- Date: 2026-11-29
- Decision owner: Ecosystem owner
- Related: ADR-0051

## Context
The owner explicitly requested continued development across MR_SIAVASH_EL_AI and MR_SIAVASH_EL_IR_BOT using the 58-item capability brief and Telegram screenshots. ADR-0051 remains authoritative for product boundaries: EL_AI owns the canonical Telegram runtime; HUB owns private memory, durable workflows, policy, approvals and audit.

## Decision
1. EL_AI remains the canonical Telegram application, bot lifecycle, identity, conversation, command/Inline UX, media intake and user-facing delivery owner.
2. EL_IR_BOT becomes an actively maintained supporting repository for compatibility adapters, reusable media/document/provider modules, legacy behavior parity, migration tooling and contract tests. It is not a fifth product or a second production bot.
3. Both repositories implement the same versioned capability contracts. No implicit shared database, credentials, identity, memory or ambient trust is allowed.
4. HUB remains authoritative for private memory, durable tasks/plans, capability grants, approval decisions, audit and cross-product orchestration.
5. Public capabilities are disabled by default, rate-limited and isolated from owner-private context.
6. External services require explicit provider contracts, user configuration, least-privilege credentials, rate limits, provenance and honest stale/unavailable states. No undocumented scraping or terms-violating access is assumed.
7. Email, publishing, account changes, paid operations and other consequential side effects require explicit confirmation after preview.
8. National-ID validation is checksum/format only; card lookup accepts BIN prefix only and never a full card number. Vehicle-owner lookup, identity lookup, covert tracking and biometric identification are excluded. Location/social monitoring requires opt-in and supported official APIs.
9. The 58 items are a backlog, not a completion claim. Each needs implementation, authorization, tests, documentation and acceptance evidence.
10. Source-only work must not deploy, register live webhooks, send real messages/emails, provision paid services, alter production secrets or mutate live databases.

## Ownership
| Domain | EL_AI | EL_IR_BOT | HUB |
|---|---|---|---|
| Telegram lifecycle and UX | Canonical owner | Compatibility tests/adapters | Identity grants/policy |
| Media and file processing | User-facing orchestration | Reusable adapters/parity fixtures | Durable artifacts/workflows where supported |
| Notes, tasks, reminders, habits, wiki | UX and adapters | Legacy compatibility/migration | Canonical private data and task authority |
| Agent planning/chains | Conversation and plan preview | Compatibility fixtures | Planning, policy, execution, audit |
| Group moderation | Telegram UX and permission checks | Adapter compatibility | No substitute for Telegram admin rights |
| Tiers, quotas, analytics, API | User-facing client | Supporting integration | Shared policy/usage authority where implemented |

## Delivery gates
- Inventory and contracts for all 58 items.
- Capability contracts and threat model.
- P0 vertical slice with deterministic tests and mocked providers.
- Feature-by-feature implementation and negative authorization tests.
- Isolated test-bot acceptance with synthetic data.
- Separate owner authorization for live credentials, webhooks, deployments, paid services and external side effects.

## Consequence
Both requested repositories receive maintained source, tests and documentation, while EL_AI remains the single Telegram runtime and HUB remains the private control plane. This honors the two-repository request without creating duplicate bots or state authorities.
