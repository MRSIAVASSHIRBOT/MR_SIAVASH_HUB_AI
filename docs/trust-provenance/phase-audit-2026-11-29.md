# IP0–IP12 Evidence Audit — refreshed 2026-11-29

**Canonical policy home:** `MR_SIAVASH_HUB_AI`  
**Portfolio scope:** HUB, EL_AI, EL_AGENT, MR_SIAVASH_AI  
**Review method:** inspect the canonical main heads, merged PRs, relevant registries, CLI, tests and release workflows.  
**Status vocabulary:** IMPLEMENTED means a technical control exists and relevant tests/verification passed; PARTIAL means useful controls exist but coverage or adoption is incomplete; OWNER_ACTION_REQUIRED means a legal, identity, administrative or financial decision cannot be made by automation.

## Exact source baseline

| Product | Main SHA observed | Latest commit signature | Provenance PR |
|---|---|---|---|
| HUB | `479d5e26f4287638ddee349e2fff95c4bf0ad033` | Unverified, unsigned (latest revert commit) | [#683](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/683), merged as `541f613fb841c428c2e8662dcd3f250dd9e7e350` |
| EL_AI | `be5eb388cfca7da5ef0ada0b3177cd51e7fac406` | Verified, reason valid; latest head is Dependabot | [#164](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AI/pull/164), merged as `80d911d34266c93419bac97691a12d7aa713a280` |
| EL_AGENT | `d3262894ce51e52d34c04b18090a2e3c3e1c9dd2` | Verified, reason valid; latest head reconciles Android task-consumer and Windows heartbeat-only status | [#40](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/pull/40), merged as `d3262894ce51e52d34c04b18090a2e3c3e1c9dd2` |
| MR_SIAVASH_AI | `65dfc5b693280c752e5a2aebe0b6a82421917fcc` | Verified, reason valid; latest head extends semantic design tokens across route families | [#339](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/pull/339), merged as `65dfc5b693280c752e5a2aebe0b6a82421917fcc` |

Since the initial baseline was captured, HUB main advanced through two unsigned commits: `a5a451e83032df8038fcc600097adb4f03522246` added `backend/mrhub/security/autonomy_evidence.py` (102 lines), then `479d5e26f4287638ddee349e2fff95c4bf0ad033` reverted that file (102 deletions). The file is absent from the current main tree. The current HUB head is therefore the unsigned revert commit, not the earlier verified baseline. These commits are recorded as historical source movement, not as an accepted autonomy implementation. Since the initial baseline, EL_AGENT advanced through signed PR #39/#40 and MR_SIAVASH_AI advanced through signed PR #337/#338; their current main heads are recorded above. PR #338's read-only Cloudflare control-plane snapshot records Preview query-string redaction disabled, missing active Worker source SHAs and an unqueried D1 migration ledger; no Cloudflare mutation was performed.

GitHub commit verification is not a legal authorship adjudication and does not imply that every commit or release artifact is signed. Exact merged PR-head checks were: HUB #683 14/14 success; EL_AI #164 3/3 success; EL_AGENT #35 4/4, #36 6/6, #39 6/6 and #40 6/6 success; Website #323/#334/#336 each 3 success and 2 deploy-related skips, #337 4 success and 2 deploy-related skips, #338 3 success and 2 deploy-related skips, and #339 4 success and 2 deploy-related skips. Skipped deployment workflows are not counted as successful deployments. The Trust & Provenance release workflow has been committed but has not yet been dispatched; therefore no actual SBOM/attestation output is claimed.

## Phase-by-phase findings

| Phase | Status | Implemented evidence | Remaining acceptance gate |
|---|---|---|---|
| IP0 Brand Identity Registry | PARTIAL | Machine-readable four-product identity registry and required asset fields exist. | Owner must approve legal rightsholder identity, exact official channels/domains, logo variants and identity-to-key binding. Channel and asset inventories are intentionally empty pending confirmation. |
| IP1 Intellectual Property Governance | PARTIAL | Canonical governance home, policy authority, phase definitions, status vocabulary, evidence rules and owner/legal gates documented. | Adopt signed cross-product contributor terms, exception/approval workflow, retention and dispute process; legal review is still needed. |
| IP2 Copyright & Licensing | OWNER_ACTION_REQUIRED | Copyright/license policy records unresolved states; EL_AGENT license metadata discrepancy remains explicitly documented. | Owner/legal counsel must select per-product terms and reconcile metadata with actual LICENSE files. No license is silently chosen or approved. |
| IP3 Contribution & Authorship Ledger | PARTIAL | Dated repository-head/commit verification baseline and contribution evidence schema/index are being added. | Add real contributor-by-contributor records, consent/assignment/permission evidence and reviewed role attribution. Git author strings alone are insufficient. |
| IP4 Source Provenance | PARTIAL | Exact source SHA baseline, Git history, commit verification and file-level signed provenance sidecars are supported. | Extend automated source inventory to all products, generated assets and third-party modifications; publish trusted key binding and preserve source snapshots. |
| IP5 Cryptographic Signature System | PARTIAL | HUB CLI supports encrypted Ed25519 key generation, SHA-256 digest, sidecar signing and public-key verification; tests cover round-trip, tampering, wrong key and overwrite refusal. | Owner must generate and protect the official key, publish approved key fingerprint, establish revocation/rotation custody, and decide commit/release signing policy. No official owner key has been generated by this work. |
| IP6 Build Provenance & Attestation | PARTIAL | HUB workflow builds sdist/wheel, generates SPDX SBOM, creates Sigstore/GitHub attestations and verifies them. Workflow is restricted to manual dispatch or published release. | Run it on an approved source, inspect and archive actual attestations; add product-specific pipelines for EL_AI, EL_AGENT (including Android signing) and MR_SIAVASH_AI Pages/Worker outputs. |
| IP7 Document & Content Provenance | PARTIAL | Versioned JSON Schema and local CLI support signed sidecars for arbitrary files. | Adopt on official documents/media, maintain document IDs and reviewer/source records, and verify owner key binding. No official content has yet been signed. |
| IP8 Brand Asset Protection | PARTIAL | Brand registry defines mandatory provenance, rights-basis, digest, creator, reviewer and allowed-use fields. | Inventory actual logo, visual system, domains and channel assets; calculate digests and verify source/rights evidence. Empty inventory is not protection. |
| IP9 Trademark Strategy | PARTIAL | Clearance, filing, monitoring and evidence workflow documented; no registration is claimed. | Owner/counsel must choose jurisdictions/classes, perform dated searches, assess conflicts and decide on filing. No filing or legal clearance has occurred. |
| IP10 License Compliance | PARTIAL | CLI inventories installed Python distribution license metadata and joins exact package/version decisions; default is NOT_REVIEWED. SPDX SBOM workflow is defined. | Execute inventory on clean release builds; review Python transitive, npm, Gradle, fonts, images, models, datasets and media. Metadata is not a legal conclusion. |
| IP11 Publication & Distribution Integrity | PARTIAL | Product CI/deploy systems exist; HUB has an attestation workflow; product repositories carry citation metadata and owner-routing CODEOWNERS. | Attest exact website/Worker/APK/package/media outputs and verify before promotion. CODEOWNERS is not enforced unless branch protection/rulesets require it. |
| IP12 Ownership Audit & Evidence Archive | PARTIAL | Canonical dated audit, machine-readable registries and indexed evidence archive are being added. | Back up evidence independently, preserve immutable artifact/attestation references, assign reviewer/date and run periodic audits. Repository files alone are not immutable storage. |

## Merged implementation

- HUB PR [#683](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/pull/683): canonical program, machine-readable registries, Ed25519/SHA-256 CLI, license metadata inventory, schema, key custody and trademark guidance, SBOM/attestation workflow and tests. All reported PR checks passed.
- EL_AI PR [#164](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AI/pull/164): citation metadata, CODEOWNERS and product integration guide. All reported PR checks passed.
- EL_AGENT PR [#35](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_EL_AGENT/pull/35): same integration controls; all reported PR checks passed. The existing MIT metadata versus missing root LICENSE remains unresolved.
- MR_SIAVASH_AI PR [#323](https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/pull/323): same integration controls; all reported PR checks passed.

## Required owner/legal decisions

1. Confirm the legal rightsholder/applicant and approve public attribution.
2. Decide product-specific licenses and reconcile metadata/files.
3. Confirm contributor permission and assignment evidence.
4. Approve official domains, handles, logos, brand assets and usage policy.
5. Generate and protect the official signing key; approve key identity binding and recovery.
6. Approve trademark search scope, jurisdictions/classes and any filing budget.
7. Approve publication/release gates and GitHub branch protection/rulesets.
8. Approve retention and independent backup of provenance evidence.

## Completion rule

No phase is complete merely because documentation exists or a PR merged. Completion requires exact revision and artifact references, passing verification, recorded reviewer/date, owner decision where required, and disposition of residual risks. This program improves evidence and tamper detection; it cannot guarantee that copying never occurs or establish legal ownership by itself.
