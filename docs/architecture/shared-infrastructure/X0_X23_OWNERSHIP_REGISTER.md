# X0–X23 Shared Infrastructure Ownership Register

- **Document ID:** X-ARCH-001
- **Version:** 1.0.0
- **Status:** Proposed implementation baseline; owner acceptance and independent review pending
- **Canonical authority:** `MR_SIAVASH_HUB_AI`
- **Portfolio authority:** [ADR-0051](../decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md)
- **Machine-readable ownership:** [phase-ownership.json](../../../contracts/registry/v1/phase-ownership.json)
- **Shared contract catalogue:** [contract-catalog.json](../../../contracts/registry/v1/contract-catalog.json)

## 1. Governing decision

Keep X0–X23 as the shared-infrastructure workstream. It is not a fifth product, a shared database, or a mandate to deploy 24 microservices.

Use central governance with product-owned implementations:

1. Every phase has exactly one accountable owner.
2. HUB owns cross-product coordination, phase ownership metadata, shared contract indexing and integration evidence.
3. Product repositories remain authoritative for their own runtime, local data, user experience, transport, deployment and device actions.
4. Consumers pin provider contract revisions and maintain their own conformance tests.
5. Registry discovery never grants authorization.
6. Shared contracts do not imply shared credentials, shared databases, ambient trust or automatic private-context synchronization.

## 2. Canonical product boundaries

| Product | Canonical authority | Explicitly outside its authority |
|---|---|---|
| `MR_SIAVASH_HUB_AI` | Cross-product intelligence, planning, orchestration, private owner memory, policy, approvals, shared registries and audit | Telegram transport UX, public website identity/content, device-local action policy |
| `MR_SIAVASH_EL_AI` | Personal conversation, Telegram identity/channel lifecycle, update intake, command routing and user-facing delivery | HUB private-memory database, global policy authority, device-local execution |
| `MR_SIAVASH_EL_AGENT` | Standalone Windows/Android runtime, local identity/state/policy, scheduler and bounded device actions | Mandatory HUB dependency, Telegram transport, cross-product private-memory authority |
| `MR_SIAVASH_AI` | Public identity, website/workspace, learning/developer experience, public content and public Gateway | Private HUB credentials, private owner memory, internal workflow state and device control |

Independent Security Assurance reviews cross-cutting risks; it is not a fifth product or a feature owner.

## 3. Single accountable owner per phase

The machine-readable registry is authoritative for phase IDs, owner assignments, dependencies and lifecycle state.

| Phase | Accountable owner | Scope boundary |
|---|---|---|
| X0 | HUB | Ownership register, product boundaries, producer/consumer map and dependency graph |
| X1 | HUB | Contract catalogue, schema lifecycle, compatibility policy and validation entry point |
| X2 | HUB | Cross-product principal references and trusted pairing metadata; product-local identities remain local |
| X3 | HUB | Cross-product tenant model and isolation policy; implementation gated pending approved multi-tenant requirements |
| X4 | HUB | Approved service/API metadata; registration does not grant access |
| X5 | HUB | Cross-product event envelope, delivery semantics, idempotency and messaging contract |
| X6 | HUB | Shared profile schema and safe configuration distribution; secrets stay in platform secret stores |
| X7 | HUB | Cross-product artifact metadata and lifecycle references; producers own bytes and access checks |
| X8 | HUB | Data classification, purpose/consent, lineage, retention vocabulary and policy |
| X9 | HUB | Private shared-memory interface; product conversation and local memory remain separate |
| X10 | HUB | Shared knowledge ingestion/retrieval contract, provenance and access filtering |
| X11 | HUB | Model/provider metadata and lifecycle; products own adapters, credentials and routing |
| X12 | HUB | Capability descriptors and permission metadata; discovery never authorizes execution |
| X13 | HUB | Cross-product agent catalogue; product runtimes own their lifecycle |
| X14 | HUB | Cross-project scheduling and notification contracts; Telegram delivery and local scheduling stay product-owned |
| X15 | HUB | Common trace/correlation vocabulary and redaction requirements; each product owns telemetry storage |
| X16 | HUB | Usage event schema and cross-product resource accounting; no billing commitment |
| X17 | HUB | Shared locale identifiers and formatting metadata; products own translations and UX |
| X18 | MR_SIAVASH_AI | Public developer portal, SDK presentation and integration onboarding |
| X19 | HUB | Cross-product compatibility matrix, support windows and deprecation policy |
| X20 | HUB | Cross-product workflow orchestration and recovery/evidence policy |
| X21 | HUB | Authenticated service discovery and explicit federation/revocation policy |
| X22 | HUB | Ecosystem public/private API boundary policy; Website owns public Gateway implementation, HUB owns private API |
| X23 | HUB | Cross-product integration verification and evidence-based readiness gates |

**Ownership semantics:** the accountable phase owner governs the shared capability contract and lifecycle. This does not transfer ownership of product-local implementation files, data, credentials or runtime behavior.

## 4. Dependency graph

The dependency list is recorded in `phase-ownership.json` and validated for unknown references and cycles. Dependencies are final-acceptance prerequisites, not a requirement to block all exploratory work until every predecessor is complete.

## 5. Delivery waves

| Wave | Phases | Exit outcome |
|---|---|---|
| W0 | X0 | One owner per phase, explicit boundaries and acyclic dependency graph |
| W1 | X1 | Pinned contract catalogue, lifecycle/compatibility rules and deterministic validation |
| W2 | X2, X3, X6, X8 | Identity, tenant decision, configuration and data-governance boundaries |
| W3 | X4, X5, X7, X15 | Service, event, artifact and observability contracts |
| W4 | X9–X13 | Memory, knowledge, model, capability and agent interfaces |
| W5 | X14, X16–X19 | Scheduling, accounting, localization, developer experience and compatibility |
| W6 | X20–X22 | Workflow, federation and public/private API boundaries |
| W7 | X23 | End-to-end evidence for participating products and environments |

## 6. X0 acceptance gate

X0 is not accepted merely because this document exists. Acceptance requires 24 unique phase IDs, exactly one accountable owner per phase, a known and acyclic dependency graph, agreement with ADR-0051 and the accepted RACI, explicit product-local authority and data ownership, and independent review of cross-boundary risks.

## 7. X1 acceptance gate

X1 requires a machine-readable Git-tracked catalogue with immutable source commit/blob references; stable contract ID, version, lifecycle, owner, providers, consumers, format and compatibility policy; provider-owned source contracts; CI schema/OpenAPI validation; consumer conformance tests; major-version breaking changes; explicit deprecation windows; and fail-closed handling of unknown versions. Runtime consumers must never fetch an unpinned `main` schema.

### Known reconciliation blockers

1. HUB's hybrid manifest reports `1.1.0 / proposed`, while `docs/integrations/hybrid-integration-contract-v1.md` reports `1.0.0 / Approved baseline`. The catalogue preserves the machine-readable source state and records the discrepancy; it does not silently approve or rewrite either artifact.
2. MR_SIAVASH_AI's OpenAPI document describes itself as a partial route contract and contains a placeholder server URL. It is registered as proposed, not as a production endpoint inventory.
3. EL_AGENT has an independent hybrid architecture document, but no dedicated machine-readable device contract path was found in the inspected main tree. This is an explicit coverage gap pending provider-owned source and consumer conformance tests.

## 8. Registry implementation and status discipline

The initial registry is repository-backed and stores metadata/references only, not duplicated contract payloads, credentials, secrets or user data. Validation uses the Python standard library. No network registry service, shared database, secret movement, paid infrastructure or production activation is introduced.

Statuses: `planned`, `in_progress`, `implemented`, `verified`, `accepted`, `blocked`. Source presence, an open PR, or green CI alone does not mean `accepted`.

Changes to phase ownership, product authority, trust boundaries or compatibility policy require an explicit architecture decision and review by affected product owners. This register does not supersede ADR-0051, the product RACI or provider contracts.
