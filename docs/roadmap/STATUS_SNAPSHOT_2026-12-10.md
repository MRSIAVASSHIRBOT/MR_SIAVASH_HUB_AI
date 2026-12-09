# Four-product evidence snapshot — 2026-12-10

This snapshot records verified repository heads, automation evidence, recent cross-product merges, and release gates. It does **not** redefine the scope or exit criteria of H0–H20, E0–E14, D0–D14, A0–A14, or X1–X10. A passing workflow is not live product acceptance.

## Exact mainline baselines

| Product | Repository | Main SHA | Evidence at this baseline |
|---|---|---|---|
| HUB | `MR_SIAVASH_HUB_AI` | `4d6b46c1a712ae89ddfc276de4128eb2d83110e7` | Backend CI, CI, Windows Launcher Validation, Workflow Security Audit, OpenSSF Scorecard and Video Render Integration passed. The current-main Defensive Python Scan also passed. |
| Website | `MR_SIAVASH_AI` | `bf0f34375d7f9fb6e8b049179a9ae74f353f6afe` | Gateway CI, Gateway runtime smoke, Gateway preview smoke, Workflow Security Audit and OpenSSF Scorecard passed. Quality checks, GitHub Pages deployment, Gateway CI and Workflow Security Audit passed for the documentation refresh PR #365 exact head; the merge refreshed the static-site release documentation. PR #363 is merged. |
| EL_AI | `MR_SIAVASH_EL_AI` | `dd96b7dd68ae59b4aa80b2788a155fbf4bf178dc` | CI, Telegram Edge Worker Tests, Workflow Security Audit and OpenSSF Scorecard passed. Production deploy run #48403087904 failed at credential preflight; D1 preflight and Worker deploy were skipped. |
| EL_AGENT | `MR_SIAVASH_EL_AGENT` | `59db30bc49cb7f70a3c10aa133938d6aa8215902` | CI, Workflow Security Audit and OpenSSF Scorecard passed; the post-merge Android debug build also completed successfully. |

## Newly merged cross-product changes

- **EL_AGENT PR #55:** merged the L15 runtime-supervision slice, Android encrypted execution snapshots/no-replay recovery, and owner-confirmed Windows workspace/process operations. PR #58 refreshed README, Security and phase audit documentation and merged as `59db30bc49cb7f70a3c10aa133938d6aa8215902`. Exact-head CI, Workflow Security Audit and Android build passed before the code merge. Physical Windows/Android acceptance and live HUB Staging remain open.
- **EL_AI PR #283:** merged as `cde975493cb8958a8b5e09369d9cc984eeb24460`. It adds the public Telegram `/website` command and localized guide. The post-merge deployment failed because the Actions secret `CLOUDFLARE_API_TOKEN` and variable `CLOUDFLARE_ACCOUNT_ID` were empty; the workflow skipped D1 preflight and Worker deployment. Do not mark the new command production-deployed.
- **Website PR #363:** merged; PR #364 also merged as `1d62ffc6e1c98e1c76b32c656c34e6d4d961e662`. PR #363 adds structured, bounded, per-endpoint production Gateway monitor diagnostics. PR #364 adds the main-push trigger and credential-free pinned checkout. The post-merge main monitor run `48405756451` exercised the production endpoints successfully: public routes and Gateway health/readiness/modules/content passed; all three admin URLs returned 302 to the configured Cloudflare Access login path; support and analytics no-consent POST probes returned 400 with `consent_required`.

## Current integration dependencies

| Integration | Current PR state | Dependency / acceptance gate |
|---|---|---|
| Website public Gateway relay ↔ HUB | Website PR #361 and HUB PR #716 are Draft | Paired two-sided contract, owner authentication, signed outbound request, public-only data boundary, D1 migration preflight, negative tests and live pair verification. Do not merge one side alone. |
| EL_AI Telegram device bridge ↔ HUB | HUB PR #712 (E7) and PR #713 (E8, stacked on #712); EL_AI PR #262 is Draft | PR #713 depends on #712. EL_AI #262 currently requests direct Telegram device routes that are not published in HUB main. A versioned Telegram authorization/approval/invocation contract, owner scope grant, paired-device scope, one-use action approval, revocation recheck and audit are mandatory. Do not bypass HUB ToolRegistry's owner-session boundary. |
| OpenMontage content handoff ↔ HUB | HUB PR #717 and EL_AI PR #277 are Draft | EL_AI's owner-scoped export endpoint and manifest entry are not present in HUB main. Agree output schema, archive bounds/integrity, `video:read` scope and owner authorization before merging either side. |
| EL_AGENT ↔ HUB | EL_AGENT consumer code merged; no live integration acceptance | Isolated Staging pairing, scope grants, claim/outcome, revocation, expiry, audit and physical Windows/Android tests remain owner/environment gates. |

## Remaining phase-level work

The phase status tables remain authoritative for scope. The following known incomplete areas must not be relabeled Done based only on PR merges:

- **HUB:** H5, H10, H13, H17 and H18 remain partial; H20 remains research/gated. H10 still needs canonical WorkOrder digest/revision persistence, production verifier adapters, EL_AI E8 consumer integration and a negative evidence matrix. Cross-product X contracts need exact consumer compatibility tests.
- **EL_AI:** E7/E8 integration and live pairing remain partial; E9/E20 production evidence covers Worker v62 from the previous runtime commit, not the latest main command. PR #262 remains blocked on the HUB contract. Live Telegram owner acceptance, Business account acceptance and the new Worker deployment remain open.
- **EL_AGENT:** L15 supervision and process/workspace implementation are merged, but Windows 11 / Android physical acceptance and HUB Staging remain open. L16 signed update lifecycle and L17 cross-device coordination are not implemented. L0 remains undefined until its owner supplies scope and acceptance criteria.
- **Website:** the production monitor now verifies the deployed public surfaces and access/consent guards. The latest validated probe result is successful, but production static-site quality/deployment and the cross-project HUB relay pair still require their own gates.

## Governance and owner gates

- All four GitHub `main` branches were read as `protected=false` with no required status checks at the last branch-metadata review. The available GitHub integration was read-only for branch protection; no rulesets or protections were changed. The repository owner must configure PR-required merges, current-head required checks, no force-push, and no branch deletion in GitHub Settings.
- EL_AI deployment requires repository Actions secret `CLOUDFLARE_API_TOKEN` and variable `CLOUDFLARE_ACCOUNT_ID`. Values were not read or modified. Add them only in GitHub's secret-management UI after validating token scope and target account.
- Do not paste secrets, Telegram session strings, login codes or owner tokens into chat or source control.
- No physical Windows or Android device was operated in this repository audit. No live HUB Staging round-trip or connected Telegram Business account acceptance was performed.

## Audit standard

For each phase keep five distinct evidence columns: (1) source implemented, (2) versioned integration works, (3) automated tests cover the real contract, (4) live owner/environment acceptance is recorded, and (5) exact production version, bindings, schema and health are read back. Only mark a phase Done when its own exit criteria and all dependencies are met.
