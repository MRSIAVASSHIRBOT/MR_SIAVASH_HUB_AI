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
| HUB | Python 3.11+ / setuptools; FastAPI; Node checks for bundled Worker gateway | pytest with coverage, Ruff, pip-audit in Backend CI, Bandit, workflow-security/zizmor, Scorecard, Node syntax/contracts, Windows wheel and FFmpeg smoke | Python 3.11/3.12; Linux and Windows wheel smoke | 8 mainline workflows include immutable action SHAs and CODEOWNERS; main post-merge CI has 8 queued and 1 in-progress checks at SHA 479d5e2 |
| EL_AI | Python 3.11+ / setuptools | pytest, Ruff, workflow-security/zizmor, OpenSSF Scorecard and Telegram Edge Worker checks | Python 3.11/3.12 | 4 mainline workflows; main SHA be5eb38 had 7 successful checks and one Python 3.12 job queued at last read; live bot acceptance remains separate |
| EL_AGENT | Python 3.11+ / setuptools; Android Gradle/Kotlin | Mainline pytest, pip-audit, Ruff, PowerShell syntax parser, workflow-security/zizmor, OpenSSF Scorecard, Android unit tests and debug APK build | Ubuntu + Windows × Python 3.11/3.12; Android Java 17 / SDK 35 / Gradle 8.9 / NDK 27.2 | PR #36 merged; current main SHA 2a7d0fc includes PR #39 scheduler-log redaction regression tests and has 6/6 completed successful post-merge checks; physical device acceptance remains separate |
| MR_SIAVASH_AI | Static website; Cloudflare Worker Gateway (Node.js) | Gateway JS syntax/Node tests, static-site quality/accessibility, Pages, Preview/Production Gateway, runtime smoke, workflow-security/zizmor and Scorecard | Node.js 22 for Gateway CI; browser/Pages workflow is separate | Current main SHA 1b91c67 includes PR #323, A11 audit #333, A2 tokens #337 and A0 read-only Cloudflare readback #338; 9/9 Actions pass. Preview redaction is disabled and active Worker source SHAs/remote D1 migration ledgers remain unverified. |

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
2. **Action pinning parity:** all inspected mainline workflows use full action commit SHAs. EL_AGENT's immutable-SHA regression, pip-audit, Ruff, workflow-security and Scorecard gates are now merged; Website's regression test enforces immutable checkout pins and non-persistent credentials.
3. **Dependency reproducibility:** root-level lock/constraints paths have not been exhaustively inventoried. Select a repository-appropriate reproducible install strategy only after complete tree inspection.
4. **Python lint parity:** HUB, EL_AI and EL_AGENT mainline CI invoke Ruff; EL_AGENT mainline also runs pip-audit and the explicit correctness baseline (`E4`, `E7`, `E9`, `F`, `B`). Android build/unit tests passed in the current mainline post-merge run.
5. **Website quality parity:** Gateway CI is explicit; the complete static site quality/accessibility/browser workflow still needs a separate file-level and exact-run inventory.
6. **Required check policy:** workflow existence does not make a check mandatory. Admin read-back of protected-branch rules and exact required check names remains outstanding.
7. **Named maintainers:** RACI records `@MRSIAVASSHIRBOT` as primary owner/maintainer account across all four products. Deputies, an independent security reviewer and environment-specific release operators remain unassigned or unverified.

## 5. Current post-merge exact-main verification — 2026-11-29

| Repository | Current main SHA | Exact-main Actions state | Merge / acceptance status |
|---|---|---|---|
| HUB | 479d5e26f4287638ddee349e2fff95c4bf0ad033 | 5 success; 3 cancelled; 8 queued; 1 in progress | G0–G12 and Trust & Provenance PRs merged; main CI is not yet complete until every queued check finishes |
| EL_AI | be5eb388cfca7da5ef0ada0b3177cd51e7fac406 | 8 success; 2 queued | Trust & Provenance consumer PR #164 merged; current Python 3.12 job still pending |
| EL_AGENT | 2a7d0fc80748e6bbb4d957aa8a1b787bc0d6fa86 | 6/6 success | PR #36, #35 and #39 merged; current main includes scheduler-log redaction regression coverage |
| Website | cf85162c04a69ef70e70a1ca02a8a311e3441dfc | 1 success; 2 in progress; 3 queued | PR #323 and A11 PR #333 are merged; PR #337 semantic design-token foundation also merged; current exact-main CI is still running |

CODEOWNERS read-back exists on all four main branches. A separate post-merge repository metadata read still returned protected=false for all four main branches; branch protection and required-check enforcement remain an owner/admin action. Skipped manual deployment workflows are not live release evidence.

## 6. Work required to advance G7

- Inventory every workflow in each repository and classify it as test, security, package, preview, deployment or manual.
- Compare action references, token permissions, secret exposure, checkout persistence, timeout and concurrency behavior.
- Confirm the exact test/lint/format/type/dependency audit gates for each runtime.
- Decide and document the required status checks and branch policy; the actual repository settings require owner/admin configuration.
- Link each mandatory standard to a workflow file and exact run evidence on the current candidate.
- Re-review the matrix after material CI/toolchain changes.

## 7. Historical PR verification snapshot — pre-merge 2026-11-29

The following table records what was observed on the candidate PR heads before merge. It is retained for audit history only. The current mainline merge and post-merge CI status is in Section 5; do not use this historical table as a current PR or release gate.

| Repository / control | Candidate PR | Last observed exact-head checks | Remaining merge gate |
|---|---|---|---|
| HUB G0–G12 governance, G2/G3 traceability and checkout policy | [#679](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/679) | 9/13 success; 4 running at `e4e86af` | Python 3.11/3.12 coverage and Windows backup/device regression must finish green |
| HUB Trust & Provenance core | [#683](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/683) | 9/10 success; one Python coverage job running at `1e89e82` | Full tests/coverage and Windows backup/device checks must finish green |
| EL_AGENT immutable Action pins and security gates | [#36](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/pull/36) | 5/6 success; Android debug build running at `4c3a323` | Android debug build must finish successfully; Linux/Windows Python matrix is green |
| EL_AI Trust & Provenance consumer docs | [#164](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AI/pull/164) | 3/3 success | Wait for HUB core #683; consumer docs do not replace shared-core acceptance |
| EL_AGENT Trust & Provenance consumer docs | [#35](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/pull/35) | 4/4 success | Wait for HUB core #683 and keep the same provider contract revision |
| Website Trust & Provenance and checkout credential regression | [#323](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/pull/323) | 3 successful, 2 skipped on the latest observed run | Test passed on exact head; skipped deploy workflows are not release evidence |

The PR-specific gates above were closed by merge. G7 remains PARTIAL until enforced branch rules, independent review, reproducible dependency inputs and the required assurance checks are in place.


## 8. Historical pre-governance-merge exact-main checkpoint — 2026-11-29

| Product | Exact `main` SHA | Exact-head Actions observed |
|---|---|---:|
| HUB | `317f7d8feb33f7628e003573b703bc1bc0bed78a` | 17 success; 1 duplicate scan cancelled |
| EL_AI | `e28c69f597dfa4a9ba3a080da16e187d0938c937` | 4/4 successful |
| EL_AGENT | `d98aaff9593b7ffac996e0841c1232bae1dee4df` | 5/5 successful |
| MR_SIAVASH_AI | `1bdd35afb2a538b4ac9d3129d627d2bbc051a8f0` | 8/8 successful |

All four branches were `protected=false` at this 2026-11-29 pre-merge read. Exact-head CI was complete for all four observed SHAs: HUB 17 successful check runs plus one duplicate scan cancelled; EL_AI 4/4, EL_AGENT 5/5 and Website 8/8 successful. The governance and product PRs subsequently advanced all four default branches. Current post-merge SHAs and check states are recorded in Section 5 above. Green checks still do **not** satisfy mandatory-check enforcement, independent review, named-maintainer acceptance or live/device release gates.

Previously recorded standards gaps remain active: owner/admin rulesets and required-check read-back are unavailable; independent security assurance and deputies are not assigned; dependency lock/reproducibility strategy remains open; Website's full accessibility/E2E inventory still needs exact path/test mapping; and physical-device acceptance remains separate from hosted Android CI.
