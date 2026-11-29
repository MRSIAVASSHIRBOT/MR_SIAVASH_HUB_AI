# Repository Baseline — G6

- **Baseline date:** 2026-11-29
- **Scope:** HUB, EL_AI, EL_AGENT, MR_SIAVASH_AI
- **Portfolio authority:** [ADR-0051](../architecture/decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md)
- **Governance:** [G0–G12](../GOVERNANCE_PRODUCT_STRATEGY_G0_G12.md)
- **Status:** PARTIAL — all four recursive source trees and exact-main CI states are rechecked; detailed module/config/dependency and live-environment reconciliation remains open

## 1. Evidence method and limits

This inventory combines the complete recursive Git tree scans, exact default-branch commit and Actions metadata, and selected README, manifest, workflow and deployment reads. The original focused source review began on 2026-11-27; source/tree/check-run identities were refreshed on 2026-11-29. Blob SHAs identify individual file contents, not repository commit SHAs.

All four recursive Git tree requests for the 2026-11-29 snapshot completed with `truncated=false`. The inventory does **not** claim exhaustive dependency/lockfile discovery, source-code line-by-line audit, secret inspection, live infrastructure readback, or production acceptance. No credentials or secret values were read. Branch protection status is recorded from the current GitHub read and must be re-read by a repository administrator before release.

## 2. Portfolio-level snapshot

| Repository | Product boundary | Runtime / primary stack | Build and CI evidence | Current acceptance boundary |
|---|---|---|---|---|
| [MR_SIAVASH_HUB_AI](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI) | Central intelligence, planning, workflows, private memory, policy, approvals and audit | Python 3.11+; FastAPI; Pydantic; HTTPX; SQLite; local-first model adapters | Setuptools project; Python 3.11/3.12 CI; pytest/coverage, Ruff, Node gateway checks, Linux/Windows wheel smoke in the CI definition | Local runtime and CI are distinct from paid Render deployment and live operations |
| [MR_SIAVASH_EL_AI](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AI) | Personal conversational agent and complete Telegram implementation boundary | Python 3.11+; HTTPX; Keyring; python-dotenv; cryptography | Setuptools project; Python 3.11/3.12 CI; Ruff and pytest | README states local polling runtime is unconfigured and current test-bot end-to-end acceptance is not claimed |
| [MR_SIAVASH_EL_AGENT](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT) | Standalone local/device runtime for Windows and Android | Python 3.11+ for Windows/local runtime; Android Gradle/Kotlin module | Python 3.11/3.12 on Ubuntu and Windows; PowerShell syntax validation; Android debug build/unit test workflow | Hosted CI is not physical Windows/Android acceptance; README says Hub Staging and physical-device acceptance remain pending |
| [MR_SIAVASH_AI](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI) | Public digital identity, static website, learning workspace and public Gateway | Static Persian-first web app; Cloudflare Worker Gateway package using Node.js | Gateway CI uses Node.js 22, syntax checks and Node test runner under `cloudflare/gateway`; static site quality/Pages has separate deployment evidence | Public/Preview/Production source and D1 state require fresh control-plane readback; historical notes are not current release authorization |

### Pre-governance-merge exact-main source/tree/CI checkpoint — 2026-11-29

This checkpoint supersedes older SHA and exact-head CI tables below where they differ. It records the four mainline revisions audited before this governance PR merges; the merge will advance HUB `main` and its post-merge Actions must be verified separately. All four recursive Git trees completed with `truncated=false`; counts are blob entries only. Exact-head check-runs were refreshed after the product commits: HUB 17 successful with one duplicate scan cancelled, EL_AI 4/4 successful, EL_AGENT 5/5 successful and Website 8/8 successful.

| Product | Exact `main` SHA | Blob files | Workflow files | Exact-head Actions |
|---|---|---:|---:|---:|
| HUB | `317f7d8feb33f7628e003573b703bc1bc0bed78a` | 556 | 7 | 17 success; 1 duplicate scan cancelled |
| EL_AI | `e28c69f597dfa4a9ba3a080da16e187d0938c937` | 119 | 4 | 4/4 success |
| EL_AGENT | `d98aaff9593b7ffac996e0841c1232bae1dee4df` | 85 | 2 | 5/5 success |
| MR_SIAVASH_AI | `1bdd35afb2a538b4ac9d3129d627d2bbc051a8f0` | 193 | 8 | 8/8 success |

**Workflow inventory observed on the exact trees**

- HUB: `.github/workflows/backend-ci.yml`, `bandit.yml`, `ci.yml`, `scorecard.yml`, `video-render-integration.yml`, `windows-launcher-validation.yml`, `workflow-security.yml`.
- EL_AI: `.github/workflows/ci.yml`, `scorecard.yml`, `telegram-edge-worker.yml`, `workflow-security.yml`.
- EL_AGENT: `.github/workflows/android.yml`, `ci.yml`.
- MR_SIAVASH_AI: `.github/workflows/ci.yml`, `deploy.yml`, `gateway-preview-smoke.yml`, `gateway-preview.yml`, `gateway-production.yml`, `gateway-smoke.yml`, `scorecard.yml`, `workflow-security.yml`.

**Primary manifests/build files observed**

- HUB: `pyproject.toml`.
- EL_AI: `pyproject.toml`, `cloudflare/telegram-edge/package.json`.
- EL_AGENT: `pyproject.toml`, `build.gradle.kts`, `android/build.gradle.kts`.
- MR_SIAVASH_AI: `cloudflare/gateway/package.json`.

The full-tree check did not find conventional lock/constraints files at these names: `uv.lock`, `poetry.lock`, `Pipfile.lock`, `requirements*.txt`, `package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, or `gradle.lockfile`. This does not prescribe a new package manager. Reproducibility still needs a per-product decision and clean-install evidence.

GitHub branch metadata returned `protected=false` for all four `main` branches. Existing owner/admin issues remain HUB #304, EL_AI #5, EL_AGENT #27 and Website #70. This documentation update does not modify repository rulesets or access policy.

At the observation time, exact-head checks were 3 success / 3 in progress / 8 queued for HUB, 4 queued for EL_AI, 5/5 success for EL_AGENT and 8/8 success for Website. CI proves only the workflow's tested behavior. No line-by-line audit of every source file, secret-value inspection, Cloudflare/Render control-plane readback, Telegram test-bot round trip, Windows clean-install, or physical Android/Windows acceptance was performed in this checkpoint.

### Historical exact-main source and CI checkpoint — 2026-11-27

This table supersedes the initial portfolio heads/check-run snapshots above for the current default-branch state observed on 2026-11-27. It remains a GitHub source/Actions snapshot, not live deployment, Telegram or physical-device acceptance.

| Repository | Current `main` SHA | Exact-head check-runs | Pending / failed | Open PRs observed | `main` protection |
|---|---|---:|---|---|---|
| HUB | `47a8e4fee206ef72e928fa3ce381a52ee4324921` | 14 success; one duplicate scan run cancelled after a successful scan completed | 0 pending; 0 failures | #641 H10 API, #639 governance, #637 PromptForge, #636 portfolio status, #618 Draft Render isolation | `protected=false` |
| EL_AI | `368cbdf808f9bde672edee4f8fef6ad3fe8e8577` | 4 success | 0 pending; 0 failures | None | `protected=false` |
| EL_AGENT | `d98aaff9593b7ffac996e0841c1232bae1dee4df` | 5 success | 0 pending; 0 failures | None | `protected=false` |
| MR_SIAVASH_AI | `2a37c00d06b34a29c78c8b6b3aa9da3f0dd6d00a` | 8 success | 0 pending; 0 failures | #318 Dependabot workflow-action update | `protected=false` |

Source links:
- [HUB main checks](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/actions)
- [EL_AI main checks](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AI/actions)
- [EL_AGENT main checks](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/actions)
- [Website main checks](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/actions)

### H10 API merge — post-merge exact-main checkpoint — 2026-11-27

HUB `main` now points to `4f684b8a8494ffe263db6769b312f884cd6df311`, which integrates PR #641 (owner-scoped, read-only WorkOrder evidence evaluation API). At the latest read, GitHub reported 10 check-runs on this exact SHA: 5 succeeded, 3 were in progress and 2 were queued; no failed checks had been observed. Do not treat this snapshot as fully green until all ten conclude successfully.

The PR-head validation suite passed before merge. The post-merge runtime smoke, Windows FFmpeg, backup/device and full test results remain separately tracked on the exact main SHA.

## 3. Repository details

### 3.1 HUB

**Observed project manifest:** `pyproject.toml`, blob `389333b9f60cda6180b5dce3dca7dafc4e76cae9`.

- Package: `mr-siavash-hub-ai`; Python requirement: `>=3.11`; setuptools build backend.
- Runtime dependencies declared include FastAPI, Uvicorn, Pydantic, pydantic-settings, HTTPX and cryptography.
- The README documents separate API and pull-worker processes, SQLite persistence and a persistent `MRH_WORKFLOW_PAYLOAD_KEY` for durable encrypted workflow payloads.
- `.github/workflows/ci.yml` blob `dc9e899dd80c5a04478a3c65a81334fe6694b919` defines Python 3.11/3.12, backend tests/coverage, Ruff, Node syntax/contract tests and Linux/Windows wheel packaging smoke.
- `.github/workflows/backend-ci.yml` blob `9fa0f27967e31d4b50406714746115fb12f205bd` defines Python 3.11 install, pip-audit, Ruff and pytest coverage.
- `render.yaml` blob `a269b7ef05989b80493d837c7a7777626947f306` describes a paid Starter service with a 10 GB persistent disk, auto-deploy off and host-supplied secrets. This file is configuration evidence only; it does not prove that resources are provisioned or authorize provisioning.

**G6 follow-up:** the exact default-branch SHA and current workflow/check-run set are now recorded above. Complete the deeper backend module/migration/test-layer/config inventory, reproducible clean-install strategy and backup/restore evidence. Keep Render cost/provisioning separate under G12.

### 3.2 EL_AI

**Observed project manifest:** `pyproject.toml`, blob `068890611111c5e4a95bc6192835f6375e4f07db`.

- Package: `mr-siavash-el-ai`; Python requirement: `>=3.11`; setuptools build backend.
- Runtime dependencies include HTTPX, Keyring, python-dotenv and cryptography.
- Development extras include pytest, pytest-asyncio and Ruff.
- `.github/workflows/ci.yml` blob `8245a10535eecf04438a3fee3e9b0cbe0a69e0d6` defines Python 3.11/3.12, editable dev installation, Ruff and pytest.
- The README defines EL_AI as owner of Telegram update intake, identity, commands, conversation, message delivery and channel lifecycle; HUB remains authoritative for private memory, tasks and policy.
- The README states that the local Python polling runtime is not configured, no current test-bot end-to-end result is claimed, and production bot activation is not claimed.

**G6 follow-up:** inventory every Telegram adapter/worker and its tests; verify configuration validation and credential storage paths without reading secret values; map each delivery state to a test; distinguish local simulation, test-bot acceptance and production activation. No production Telegram action is implied.

### 3.3 EL_AGENT

**Observed Python manifest:** `pyproject.toml`, blob `f06cd8ce10dc3a58de1b725bf0f5002d0401db20`.

- Package: `mr-siavash-el-agent`; Python requirement: `>=3.11`; setuptools build backend.
- Python runtime dependencies include FastAPI, Uvicorn, mss and Pillow. Optional extras define voice dependencies and Keyring support for cloud/pairing features.
- Root `build.gradle.kts`, blob `c7ad7549e74f63b6958ba4e171cc08161976da49`, declares Android Gradle Plugin 8.7.3 and Kotlin Android 2.0.21.
- `.github/workflows/ci.yml` blob `5b45b2ec32b65acea86ad6fe25a1c7539cd0ea82` defines an Ubuntu/Windows × Python 3.11/3.12 matrix, PowerShell installer syntax validation and pytest.
- `.github/workflows/android.yml` blob `1ba45b9c849e52f5e5876f13601fa52b4b05d980` defines Java 17, Android SDK 35, Gradle 8.9, Android unit tests and a debug APK build.
- The README describes a Windows local API/CLI/control center and Android companion; it explicitly states Hub Staging and physical-device acceptance remain pending.

**G6 follow-up:** finish Android module/Gradle wrapper/source inventory; verify reproducible APK build inputs and artifact provenance; establish supported Windows/Android device matrix; keep physical-device acceptance in D14/G12 and do not infer it from hosted CI.

### 3.4 MR_SIAVASH_AI

**Observed public product:** README blob `7577c92ec477160ff9ceeae9d64236a38047b37a`.

- The README describes a Persian-first public web application, learning modules, browser-local workspace and public Gateway. Private HUB memory, credentials, durable tasks and EL_AGENT device execution are outside this product boundary.
- `cloudflare/gateway/package.json`, blob `86dfcdf19450952d3ca68865a609e8d6c91106fc`, declares a private ES module package with a Node test script.
- `.github/workflows/ci.yml`, blob `1ceb0538463bf8f773fbdceb089097f90641805a`, defines Node.js 22, JavaScript syntax checks and `npm test --prefix cloudflare/gateway`.
- The Gateway source path observed is `cloudflare/gateway/src/index.js`; it uses bounded method/header allowlists and public FAQ/module knowledge in the inspected source excerpt.
- The tested root paths did not contain `package.json` or `wrangler.toml`; the Gateway package did not contain a `package-lock.json` at the inspected path. This is a bounded path check, not a claim that no build metadata or lockfile exists anywhere in the repository.
- `docs/ROADMAP.md` is dated 2026-11-23 and includes historical production/preview observations and explicit release gates. Treat these as dated historical records, not fresh live control-plane state.

**G6 follow-up:** map all static build/deploy workflows and their artifact provenance; locate the current Worker/Pages configuration and dependency lock strategy; obtain fresh read-only Production/Preview/D1 inventory before any deployment or migration; confirm public/private isolation on the exact current source.

## 4. Cross-repository standards findings

| Area | Observed state | Required follow-up |
|---|---|---|
| Runtime versions | Python 3.11+ in HUB, EL_AI and EL_AGENT; CI matrices differ by repo. Website Gateway uses Node 22 in its workflow. | Publish a current per-product support matrix and keep developer/CI versions aligned. |
| Python packaging | Setuptools-based `pyproject.toml` in the three Python repositories. | Confirm lock/constraints strategy and clean-install reproducibility for each repository. |
| Android packaging | EL_AGENT has a dedicated Android Gradle/Kotlin workflow. | Inventory Gradle wrapper, module plugins, SDK/NDK requirements, signing and release provenance. |
| Automated checks | All products have documented CI; tests differ by runtime and product. | Add a required-check map and verify status checks on protected PRs/default branches. |
| Secrets | HUB/EL_AI/EL_AGENT docs describe isolated secret/key handling. No secret contents were inspected. | Verify secret names, scopes, rotation and environment separation by metadata only; never log values. |
| Deployments | HUB Render config describes paid persistent storage; Website uses Cloudflare Gateway/Pages workflows; EL_AI/EL_AGENT have separate runtime/operator paths. | Keep source CI, preview, production, Telegram and device evidence separate. |
| Branch governance | G0–G12 baseline recorded all four default branches as `protected=false` on 2026-11-29 and linked existing owner/admin issues. | Repository admin must freshly configure and read back rulesets/required checks; documentation cannot change GitHub access policy. |

## 5. Dependency and lockfile audit boundary

The inspected manifests prove direct dependency declarations, not complete transitive dependency resolution. The root-level paths `uv.lock`, `poetry.lock` and `requirements.txt` were checked for HUB and EL_AI; the inspected `uv.lock` path was checked for EL_AGENT; the Website Gateway's `package-lock.json` path was checked. These checks did not locate those files at those exact paths.

This is not yet an exhaustive recursive lockfile inventory. Before adopting a lock tool, inspect each full repository tree and choose a strategy appropriate to its existing packaging workflow. Do not introduce a new dependency manager or make speculative dependency changes as part of G6 documentation.

## 6. G6 exit criteria

G6 can advance from PARTIAL only when each product has:

1. An exact default-branch commit SHA and timestamped source inventory.
2. A module/architecture map covering entry points, boundaries, data stores and external interfaces.
3. A verified manifest, lock/constraints and build-tool inventory.
4. A configuration and secret-*name* inventory without exposing secret values.
5. A test/CI map with exact workflow names, tested commit SHAs and observed results.
6. A deployment/runtime map that distinguishes local, CI, staging, production, Telegram and physical-device evidence.
7. A risk/dependency list with owners and linked Work Orders.

Until those items are reconciled, G6 remains PARTIAL.

## 7. Evidence files

- HUB: `README.md`, `pyproject.toml`, `.github/workflows/ci.yml`, `.github/workflows/backend-ci.yml`, `render.yaml`.
- EL_AI: `README.md`, `pyproject.toml`, `.github/workflows/ci.yml`, `docs/operations/portfolio-checkpoint-2026-11-26.md`.
- EL_AGENT: `README.md`, `pyproject.toml`, `build.gradle.kts`, `.github/workflows/ci.yml`, `.github/workflows/android.yml`.
- Website: `README.md`, `cloudflare/gateway/package.json`, `cloudflare/gateway/src/index.js`, `.github/workflows/ci.yml`, `docs/ROADMAP.md`.


## 8. Historical pre-merge recursive source-tree inventory — 2026-11-29

These counts describe the pre-merge tree identities in the historical snapshot and are superseded for current-main traceability by Section 9. “Test/fixture paths” is a path inventory count, not a test-case count. “Docs paths” counts files under docs/. No secret value, cloud runtime, production database or physical device was bulk-inspected.

| Product | Blobs | Workflow files | Test/fixture paths | Docs paths | SQL migration files | Build/package manifests | Recognized lockfiles |
|---|---:|---:|---:|---:|---:|---|---|
| HUB | 556 | 7 | 187 | 145 | 0 standalone SQL files; Python migration module present | pyproject.toml | none found |
| EL_AI | 119 | 4 | 43 | 25 | 2 Telegram-edge historical/schema files | pyproject.toml; cloudflare/telegram-edge/package.json | none found |
| EL_AGENT | 85 | 2 | 21 | 11 | 0 | pyproject.toml; root and Android Gradle build/settings manifests; gradle.properties | none found |
| MR_SIAVASH_AI | 193 | 8 | 36 | 25 | 9 Cloudflare Gateway SQL migrations | cloudflare/gateway/package.json | none found |

The recursive inventory matched these lockfile patterns and found none in the four trees: uv.lock, poetry.lock, Pipfile.lock, package-lock.json, pnpm-lock.yaml, yarn.lock, gradle.lockfile, Cargo.lock, and requirements*.txt. This is an observed absence at the listed SHAs, not an assertion that every dependency mechanism was exhaustively identified.

### 8.1 Reproducible-install and source/CI evidence

- HUB defines Python 3.11/3.12 CI, backend checks, Ruff, pip-audit, Bandit, Windows wheel smoke, video-render integration and startup/runtime checks. Exact-main GitHub Actions evidence at HUB 317f7d8 records 17 successful checks and one duplicate scan run cancelled. The CI install step proves installation worked in the runner for that run; it does not pin the full transitive dependency graph.
- EL_AI defines Python 3.11/3.12 tests, workflow security, Scorecard and the separate Telegram-edge Worker workflow. Exact-main Actions at e28c69f were 4/4 successful. The edge Worker CI is not live Telegram bot acceptance and is not evidence that the historic external Bridge is an active deployment dependency.
- At the pre-merge EL_AGENT SHA d98aaff, Python 3.11/3.12 Ubuntu/Windows and Android debug build/unit-test workflows had 5/5 checks passed. Since then, PR #36 merged the immutable Action pins, pip-audit, Ruff, workflow-security and Scorecard gates; these controls are now on current main SHA 8c196cff (see Section 9).
- Website defines Node-based Gateway CI, static-site quality/accessibility checks, Pages deployment workflow, Preview/Production Gateway workflows, runtime smoke, workflow security and Scorecard. Exact-main Actions at 1bdd35a were 8/8 successful; this does not prove a fresh Cloudflare Production/Preview Worker or D1 control-plane readback.

### 8.2 Remaining G6 closure gates

1. Choose and adopt a product-appropriate lock/constraints strategy for Python, Node and Gradle where dependency determinism is required; add clean-install verification against committed dependency inputs.
2. Reconcile backend modules, schema migrations, configuration, feature flags, generated artifacts, test-fixture inventories and runtime entry points at the new post-merge SHAs.
3. Re-read production/preview/staging control planes and deployment source parity using authorized read-only access; do not infer them from GitHub CI.
4. Perform authorized backup/restore rehearsals, including HUB database plus matching workflow-encryption key; keep device acceptance separate from hosted CI.
5. Refresh all four main SHAs and exact-head workflow identities after every subsequent merge; the 2026-11-29 post-merge reconciliation is recorded in Section 9.

G6 remains PARTIAL until reproducible dependency installation, deeper module/config/migration review and applicable live/backup/device evidence are recorded. A complete Git tree scan and successful CI do not alone close this phase.

## 9. Post-merge exact-main audit — 2026-11-29

The following snapshot replaces the earlier pre-merge SHA/count snapshot for current-main traceability. Every recursive tree was complete (truncated=false). Counts use Git blobs/paths and do not imply that every file was deeply reviewed.

| Product | Current audited main SHA | Blobs | Workflows | Test/fixture paths | Docs paths | SQL migration files | Other migration evidence | Build manifests | Recognized lockfiles | Code files | CODEOWNERS |
|---|---|---:|---:|---:|---:|---:|---|---|---|---:|
| HUB | 479d5e26f4287638ddee349e2fff95c4bf0ad033 | 579 | 8 | 190 | 160 | 0 | Python migration registry through version 61 | pyproject.toml | none found | 393 | .github/CODEOWNERS |
| EL_AI | be5eb388cfca7da5ef0ada0b3177cd51e7fac406 | 122 | 4 | 43 | 26 | 2 | Cloudflare Telegram Edge SQL | pyproject.toml; cloudflare/telegram-edge/package.json | none found | 76 | .github/CODEOWNERS |
| EL_AGENT | d3262894ce51e52d34c04b18090a2e3c3e1c9dd2 | 93 | 4 | 24 | 12 | 0 | no SQL migration tree found | pyproject.toml; root/Android Gradle manifests and properties | none found | 64 | .github/CODEOWNERS |
| MR_SIAVASH_AI | 1b91c6737565d9b83f1905e0fbfb0bbebc0631db | 216 | 8 | 38 | 43 | 9 | Cloudflare Gateway SQL migrations 0001–0009 | cloudflare/gateway/package.json | none found | 141 | .github/CODEOWNERS |

### 9.1 Post-merge Actions evidence at exact current main SHAs

| Product | Last observed exact-main check state | Interpretation |
|---|---|---|
| HUB | 10 completed success; 3 cancelled; 4 queued | Not yet a completed green mainline CI result; test, Windows backup/device regression, FFmpeg, security and supply-chain jobs were pending |
| EL_AI | 8 completed success; 2 Python matrix jobs queued (the separate Python 3.11/3.12 run at the preceding main commit completed 2/2 successfully) | Current main test matrix is not yet fully green until the queued Python 3.12 job completes |
| EL_AGENT | 2 completed success; 4 queued; 1 in progress | Current main SHA d326289 includes merged PR #40 Android/Windows status correction; CI on the new main head is still running |
| MR_SIAVASH_AI | 9/9 completed success | Current main SHA 1b91c67 includes PR #338 read-only Cloudflare A0 audit; CI passed, but Preview redaction remains disabled, Worker source SHA is absent from deployment metadata and D1 migration ledgers were not queried |

The G7 governance workflow set and CODEOWNERS files are now present on all four main branches. The branch metadata read still returned protected=false for all four; CODEOWNERS presence does not enforce reviews or required status checks.

### 9.2 Current G6 closure status

G6 remains PARTIAL. The recursive source/test/workflow/manifest/migration inventory is refreshed, but no recognized package lockfile was found in any product tree, reproducible clean-install evidence is not yet universal, HUB and EL_AI have outstanding/queued checks, while Website has 9/9 checks completed successfully following PR #338; the Cloudflare A0 readback still records Preview redaction/source-provenance/D1 evidence gaps, and production/preview source parity, backup/restore drills, physical-device acceptance and live-service evidence remain separate gates. No runtime or production health is inferred from GitHub Actions.
