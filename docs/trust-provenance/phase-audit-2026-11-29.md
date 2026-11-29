# IP0–IP12 Evidence Audit — 2026-11-29

**Portfolio baseline:** Four canonical products  
**Canonical home:** `MR_SIAVASH_HUB_AI`  
**Method:** read-only GitHub repository metadata, recursive default-branch trees, selected manifests, workflows and governance files. Findings are tied to the observed heads listed below; evidence must be refreshed before release.

## Source baseline

| Product | Observed `main` SHA | GitHub commit verification | Current limitations |
|---|---|---|---|
| HUB | `317f7d8feb33f7628e003573b703bc1bc0bed78a` | `verified=true`, reason `valid` | `main` is not protected; Actions had running/queued checks; current release/attestation pipeline absent |
| EL_AI | `e28c69f597dfa4a9ba3a080da16e187d0938c937` | `verified=true`, reason `valid` | `main` is not protected; no canonical copyright/license/citation registry found in its tree |
| EL_AGENT | `d98aaff9593b7ffac996e0841c1232bae1dee4df` | `verified=true`, reason `valid` | `main` is not protected; package metadata says MIT but root LICENSE file was not found |
| MR_SIAVASH_AI | `1bdd35afb2a538b4ac9d3129d627d2bbc051a8f0` | `verified=true`, reason `valid` | `main` is not protected; existing signature-experience test is a visual/CSS test, not a cryptographic signature feature |

A GitHub `verified` commit result confirms the platform's commit signature verification for that commit. It does not establish that every commit was signed, identify a legally authorized signer for all future releases, or attest a built artifact.

## Phase-by-phase status

| Phase | Title | Status | Existing evidence | Gap / exit gate |
|---|---|---|---|---|
| IP0 | Brand Identity Registry | PARTIAL | Four canonical product identities and roles are defined in HUB governance; HUB has `COPYRIGHT.md` and `CITATION.cff`. | This program adds a machine-readable registry. Owner must verify official domains, social handles, logos, brand variants and identity-to-key bindings. |
| IP1 | Intellectual Property Governance | PARTIAL | HUB `COPYRIGHT.md`, G12 legal readiness checklist, ownership RACI and risk register. | Adopt one cross-product policy, contribution intake process, approval records and exception handling. Legal/IP review remains owner action. |
| IP2 | Copyright & Licensing | OWNER_ACTION_REQUIRED | HUB notice reserves all rights and states no project-wide open-source license selected; EL_AGENT `pyproject.toml` declares MIT. | Resolve per-repository/file license status, especially EL_AGENT metadata versus missing root LICENSE. Do not infer rights from GitHub visibility or choose a license automatically. Obtain qualified review where needed. |
| IP3 | Contribution & Authorship Ledger | PARTIAL | Git history, verified commits, HUB `CITATION.cff`, HUB `pyproject` authors and HUB CODEOWNERS. | This program adds a dated baseline ledger. Contributor agreements/permissions, reviewed authorship attribution, co-authored work and external contribution receipts remain unrecorded. |
| IP4 | Source Provenance | PARTIAL | Git history, exact main SHAs, selected source manifests and GitHub commit verification. | Extend to every source/release record; retain source refs, tree/commit SHA, content hashes, third-party source and modification evidence. Current implementation adds file-level signed sidecars, not automatic signatures on every file. |
| IP5 | Cryptographic Signature System | PARTIAL | All four observed latest `main` commits returned `verified=true` from GitHub. HUB already depends on `cryptography`. | Add usable Ed25519 signing and verification for files. Commit-signature coverage, authorized public-key registry, key custody/revocation and signed release policy remain separate gates. |
| IP6 | Build Provenance & Attestation | NOT_IMPLEMENTED | CI, OpenSSF Scorecard, `pip-audit` and workflow-security audits exist in parts of portfolio. | These do not create an SBOM or signed build attestation. Add a HUB release workflow for SBOM + GitHub/Sigstore provenance, verify by artifact digest, then roll out product-specific build workflows. |
| IP7 | Document & Content Provenance | PARTIAL | HUB `CITATION.cff`, copyright notice and release-evidence template. | Add canonical signed envelope schema and CLI; adopt for official documents/content. Human review of owner identity and source reference remains required. |
| IP8 | Brand Asset Protection | NOT_IMPLEMENTED | Product/brand names and selected public identities exist in repository docs. | Create an asset inventory with owner, source, creation date, approvals, license, hashes, approved use and revocation status. Verify official channels/marks and impersonation response process. |
| IP9 | Trademark Strategy | NOT_IMPLEMENTED | No trademark register, search record or filing evidence found in the reviewed source trees. | Strategy document is added. Owner/counsel must search relevant jurisdictions/classes and decide whether to file. No registration or clearance is claimed. |
| IP10 | License Compliance | PARTIAL | HUB backend CI runs `pip-audit`; manifests declare Python/Node/Android dependencies; some supply-chain workflows exist. | `pip-audit` is vulnerability analysis, not license analysis. Add environment metadata inventory and explicit exact-version review records. Extend review to assets/fonts/models/datasets and full transitive dependency graph. |
| IP11 | Publication & Distribution Integrity | PARTIAL | Product CI/deploy workflows, GitHub verified commits, release gate documents. | Tie published website/packages/APKs/videos/documents to exact source commit and digest; attest actual release outputs and verify before promotion. Main branches currently unprotected. |
| IP12 | Ownership Audit & Evidence Archive | PARTIAL | HUB G12 checklist, G9 risk register, release evidence template, GitHub history and current Actions records. | Add a single indexed evidence archive with immutable references, reviewer/date, hash, decision and retention. The archive must be backed up and reviewed periodically. |

## Program implementation in this change

- Canonical policy, phase audit, registries, key-management, document-signing and release-attestation guidance are added under `docs/trust-provenance/`.
- `mrhub-provenance` provides encrypted Ed25519 key generation, artifact hashing, signed JSON sidecars, signature verification and Python distribution license-metadata inventory.
- Tests cover round-trip verification, artifact tampering, wrong key, overwrite prevention and exact package/version license-review matching.
- A dispatch/release workflow creates a Python distribution, generates an SPDX SBOM, attaches Sigstore-backed build and SBOM attestations, and verifies attestations.

## Non-negotiable owner/legal gates

1. Choose and approve the license/terms separately for each product and third-party asset; no license change is made by this implementation.
2. Confirm contributor permissions and the accuracy of author attribution.
3. Approve official brand names, channels, logos and cryptographic signer identity bindings.
4. Decide trademark jurisdictions/classes and obtain qualified legal advice as appropriate.
5. Protect and back up signing keys; disclose revocation and key-compromise procedures.
6. Review all dependency, font, image, model, dataset and content licenses before distributing affected outputs.
7. Configure branch protection and release approval policy in GitHub settings. This code change cannot change repository administrative policy.

## Completion rule

No IP phase is `DONE` solely because files were added. A phase advances only with exact-revision evidence, accepted owner decisions, relevant tests/cryptographic verification and explicit residual-risk disposition. The current program implementation does not constitute legal certification or prove ownership against third parties.
