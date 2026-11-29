# Engineering Standards & CI Matrix — G7

- **Baseline:** 2026-11-29
- **Portfolio:** HUB, EL_AI, EL_AGENT, MR_SIAVASH_AI
- **Authority:** [ADR-0051](../architecture/decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md)
- **Governance:** [G0–G12](../GOVERNANCE_PRODUCT_STRATEGY_G0_G12.md)
- **Status:** PARTIAL — a cross-repository baseline is recorded; enforcement, parity and named maintainer review remain open

## 1. Purpose

This document records the engineering and CI practices observed in the four product repositories and defines the minimum portfolio standard. It does not replace product-specific toolchains. Each repository may use its native stack while meeting the same evidence, security, review and release outcomes.

## 2. Current observed CI/tooling matrix

| Repository | Language/build | Automated checks observed in workflow definition | Platform matrix | Notable gap / follow-up |
|---|---|---|---|---|
| HUB | Python 3.11+ / setuptools; FastAPI; Node checks for bundled Worker gateway | pytest with coverage, Ruff, pip-audit in Backend CI, Node syntax and contract tests, wheel/package smoke | Python 3.11/3.12; Linux and Windows wheel smoke | Make required-check policy explicit; preserve immutable action pinning; establish exact-main evidence and reproducible dependency install |
| EL_AI | Python 3.11+ / setuptools | pytest, Ruff selective lint rules | Python 3.11/3.12 | Verify format/type/security gates and coverage policy; map Telegram delivery requirements to exact tests |
| EL_AGENT | Python 3.11+ / setuptools; Android Gradle/Kotlin | Mainline includes pytest, pip-audit, Ruff correctness baseline, PowerShell syntax parser, workflow-security audit, OpenSSF Scorecard, Android unit tests and debug APK build | Ubuntu + Windows × Python 3.11/3.12; Android Java 17 / SDK 35 / Gradle 8.9 / NDK 27.2 | PR #36 merged as `7a658c9` with 6/6 exact-head checks; PR #39 added scheduler log-redaction coverage; PR #40 clarified Android consumer/Windows heartbeat-only boundaries. Current main SHA `d326289` passes 7/7. Branch-rule enforcement and independent review remain separate gates |
| MR_SIAVASH_AI | Static website; Cloudflare Worker Gateway (Node.js) | Gateway JS syntax checks and Node test runner; separate site Quality/Pages workflow is documented | Node.js 22 for Gateway CI; browser/Pages workflow is separate | Map full static build/accessibility/E2E workflow and exact artifact provenance; verify deployment configuration and lock strategy |

### Source files inspected

| Repository | Evidence path | Observed blob SHA |
|---|---|---|
| HUB | `.github/workflows/ci.yml` | `dc9e899dd80c5a04478a3c65a81334fe6694b919` |
| HUB | `.github/workflows/backend-ci.yml` | `9fa0f27967e31d4b50406714746115fb12f205bd` |
| EL_AI | `.github/workflows/ci.yml` | `8245a10535eecf04438a3fee3e9b0cbe0a69e0d6` |
| EL_AGENT | `.github/workflows/ci.yml` | `a0e85613912f64eadab06bc97248ce4b7c6526e1` |
| EL_AGENT | `.github/workflows/android.yml` | `d7e4c45d31fa2e866b33b0000b4810524e904cae` |
| MR_SIAVASH_AI | `.github/workflows/ci.yml` (Gateway CI) | `1ceb0538463bf8f773fbdceb089097f90641805a` |

A blob SHA identifies the fetched workflow file content; it is not the commit SHA on which an Actions run executed.

## 3. Portfolio minimum engineering standard

### 3.1 Code and packaging

- Keep language/runtime versions explicit in project manifests and CI matrices.
- Keep public APIs, schemas, persistence and inter-product contracts versioned.
- Use the repository's existing package manager/build system; do not introduce a second manager without an ADR and migration plan.
- Keep build artifacts reproducible enough to identify source commit, toolchain and artifact digest.
- Do not commit generated secrets, local databases, private user data or production credentials.
- Keep optional provider/voice/device dependencies optional when the product can operate without them.

### 3.2 Tests and acceptance evidence

- Every behavior change adds or updates focused unit tests.
- Authentication, policy, tools, Telegram, device actions and cross-project APIs require negative tests for invalid identity, missing scope, expiry, revocation, malformed input and unexpected failure.
- Retry/idempotency paths must include duplicates, timeouts, unknown outcomes, cancellation and recovery.
- Persistence changes require migration-order, upgrade, backup and restore coverage.
- Cross-project contracts require both producer and consumer verification; fixture equality is not proof of a live integration.
- Physical-device, live Telegram, cloud control-plane and production acceptance remain separate from hosted CI.
- A reported PASS names the exact commit SHA, workflow/check, result and run URL.

### 3.3 Lint, format and static quality

- Python repositories use a consistent Ruff baseline for lint and, where adopted, formatting; exceptions are documented rather than silently divergent.
- Android/Kotlin code uses the project's configured Gradle/Android validation and unit tests; any added lint tool requires a recorded config and CI gate.
- Website JavaScript uses syntax checks and Node test coverage for Gateway logic; browser accessibility/E2E checks belong to the site quality workflow.
- A green test suite does not replace dependency, secret, workflow and security review.

### 3.4 CI workflow and supply-chain controls

- Workflows use least-privilege permissions; `contents: read` is the normal default for test-only jobs.
- Checkout must not leave a write-capable token persisted unless a specific later step requires it; that need must be justified.
- Prefer immutable full-SHA action pins with a human-readable version comment. Version tags alone are weaker against tag movement.
- Use bounded job timeouts and concurrency groups; cancellation behavior is selected intentionally so a newer run cannot silently erase required evidence.
- Separate test, security, packaging, deployment and production workflows so each status means one clear thing.
- Required check names must be configured in branch rules and must run on the exact PR head.

### 3.5 Documentation and review

- Each repository entry point links product goals, ownership, technical phases, security model, install/run instructions and operational status.
- Use ADRs for cross-product boundaries, data ownership, contract versions, deployment topology and material dependency decisions.
- Every Work Order records owner, scope, non-goals, risk, dependencies, test plan, exact SHA evidence, rollback and acceptance decision.
- PRs are focused and reviewable. Do not overwrite another contributor's branch or duplicate overlapping files.
- Historical status snapshots retain their date and are not reused as current deployment evidence.

## 4. Current portfolio-level gaps

1. **Branch governance:** all four default branches returned `protected=false` in the 2026-11-29 metadata read. Existing owner/admin issues remain open; effective rules must be configured and read back by repository administration.
2. **Action pinning parity:** the audited mainline workflows of HUB, EL_AI, EL_AGENT and Website use full action commit SHAs. EL_AGENT PR #36 merged with immutable-SHA regression coverage plus workflow-security/Scorecard gates; its exact PR head passed 6/6 checks.
3. **Dependency reproducibility:** root-level lock/constraints paths have not been exhaustively inventoried. Select a repository-appropriate reproducible install strategy only after complete tree inspection.
4. **Python lint parity:** HUB and EL_AI mainline CI invoke Ruff; EL_AGENT PR #36 merged the narrow correctness baseline (`E4`, `E7`, `E9`, `F`, `B`) and dependency audit. Its Linux/Windows Python matrix and Android debug build passed on the exact PR head.
5. **Website quality parity:** Gateway CI is explicit; the complete static site quality/accessibility/browser workflow still needs a separate file-level and exact-run inventory.
6. **Required check policy:** workflow existence does not make a check mandatory. Admin read-back of protected-branch rules and exact required check names remains outstanding.
7. **Named maintainers:** RACI records `@MRSIAVASSHIRBOT` as primary owner/maintainer account across all four products. Deputies, an independent security reviewer and environment-specific release operators remain unassigned or unverified.

## 5. Work required to advance G7

- Inventory every workflow in each repository and classify it as test, security, package, preview, deployment or manual.
- Compare action references, token permissions, secret exposure, checkout persistence, timeout and concurrency behavior.
- Confirm the exact test/lint/format/type/dependency audit gates for each runtime.
- Decide and document the required status checks and branch policy; the actual repository settings require owner/admin configuration.
- Link each mandatory standard to a workflow file and exact run evidence on the current candidate.
- Re-review the matrix after material CI/toolchain changes.

## 5.1 Historical pre-merge candidate PR verification snapshot — 2026-11-29

| Repository / control | Candidate PR | Last observed exact-head checks | Remaining merge gate |
|---|---|---|---|
| HUB G0–G12 governance, G2/G3 traceability and checkout policy | [#679](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/679) | 9/13 success; 4 running at `e4e86af` | Python 3.11/3.12 coverage and Windows backup/device regression must finish green |
| HUB Trust & Provenance core | [#683](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/683) | 9/10 success; one Python coverage job running at `1e89e82` | Full tests/coverage and Windows backup/device checks must finish green |
| EL_AGENT immutable Action pins and security gates | [#36](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/pull/36) | 5/6 success; Android debug build running at `4c3a323` | Android debug build must finish successfully; Linux/Windows Python matrix is green |
| EL_AI Trust & Provenance consumer docs | [#164](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AI/pull/164) | 3/3 success | Wait for HUB core #683; consumer docs do not replace shared-core acceptance |
| EL_AGENT Trust & Provenance consumer docs | [#35](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/pull/35) | 4/4 success | Wait for HUB core #683 and keep the same provider contract revision |
| Website Trust & Provenance and checkout credential regression | [#323](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/pull/323) | 3 successful, 2 skipped on the latest observed run | Test passed on exact head; skipped deploy workflows are not release evidence |

These candidate snapshots are historical and have since been superseded by merged PRs: HUB #679 and #683, EL_AI #164, EL_AGENT #35 and #36, and Website #323. The exact PR-head check counts and current mainline evidence are recorded in Section 6.1.

Until effective branch rules, independent review and applicable exact-head checks are enforced and verified, G7 remains PARTIAL.


## 6. Pre-governance-merge exact-main evidence refresh — 2026-11-29

| Product | Exact `main` SHA | Exact-head Actions observed |
|---|---|---:|
| HUB | `317f7d8feb33f7628e003573b703bc1bc0bed78a` | 17 success; 1 duplicate scan cancelled |
| EL_AI | `e28c69f597dfa4a9ba3a080da16e187d0938c937` | 4/4 successful |
| EL_AGENT | `d98aaff9593b7ffac996e0841c1232bae1dee4df` | 5/5 successful |
| MR_SIAVASH_AI | `1bdd35afb2a538b4ac9d3129d627d2bbc051a8f0` | 8/8 successful |

All four branches were `protected=false` at this 2026-11-29 pre-merge read. Exact-head CI was complete for all four observed SHAs: HUB 17 successful check runs plus one duplicate scan cancelled; EL_AI 4/4, EL_AGENT 5/5 and Website 8/8 successful. PR #679 subsequently merged and advanced HUB `main`; Section 6.1 records the post-merge exact-main evidence and supersedes this pre-merge snapshot. Green checks still do **not** satisfy mandatory-check enforcement, independent review, named-maintainer acceptance or live/device release gates.

## 6.1 Post-merge exact-main and review-control checkpoint — 2026-11-29

| Product | Exact `main` SHA | Workflow files | Exact-head check-runs at observation |
|---|---|---:|---|
| HUB | `479d5e26f4287638ddee349e2fff95c4bf0ad033` | 8 | 10 success; 4 queued; 3 cancelled |
| EL_AI | `be5eb388cfca7da5ef0ada0b3177cd51e7fac406` | 4 | 8 success; 2 queued |
| EL_AGENT | `d3262894ce51e52d34c04b18090a2e3c3e1c9dd2` | 4 | 7/7 success |
| MR_SIAVASH_AI | `65dfc5b693280c752e5a2aebe0b6a82421917fcc` | 8 | 8/8 success |

The recursive tree requests for these four SHAs returned `truncated=false`. HUB #679 passed 13/13 exact-head checks and HUB #683 passed 14/14; EL_AI #164 passed 3/3; EL_AGENT #35 passed 4/4 and #36 passed 6/6; Website #323 passed 3 checks with two deploy-related workflows skipped. Merged PR checks are not substitutes for the current main SHA checks shown above.

The exact current main SHAs and workflow counts were re-read from GitHub on 2026-11-29. HUB, EL_AI and Website had queued checks at the observation time; EL_AGENT's current main checks were 7/7 successful. A current branch-protection read was not available to this integration (GitHub returned 403 for the admin-only endpoint); the last successful metadata snapshot recorded all four branches as `protected=false`. Repository administration must read back rulesets/required checks before G7 can advance.

## 6.2 Remaining G7 acceptance gates

- Fresh exact-main Actions must complete successfully for HUB, EL_AI and Website; queued/in-progress checks are not PASS.
- Effective branch rulesets and required status-check names must be read back by a repository administrator.
- Independent security reviewer and deputy maintainers remain unassigned.
- Dependency reproducibility, full Website accessibility/E2E inventory and live/device acceptance remain open.
- A CODEOWNERS file routes review requests but does not enforce a review requirement by itself.


