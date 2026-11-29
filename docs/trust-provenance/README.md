# MR_SIAVASH TRUST & PROVENANCE

**Program:** MR_SIAVASH TRUST & PROVENANCE  
**Canonical governance home:** `MR_SIAVASH_HUB_AI`  
**Portfolio:** HUB, EL_AI, EL_AGENT and MR_SIAVASH_AI  
**Baseline:** 2026-11-29  
**Status:** Technical foundation in implementation; legal and owner decisions remain open.

## Authority and boundaries

This is an independent, cross-cutting assurance program, not a fifth product or a new runtime owner. HUB hosts the canonical policy, registry schemas, evidence index and reusable signing/verification tools. Each product remains the source of truth for its own source code, commits, dependencies, builds, deployments, data and releases. The program records cross-product evidence; it does not transfer copyright or operational ownership to HUB.

The accountable ecosystem owner retains approval of licensing, contributor terms, trademarks, official brand channels, distribution and production releases. A cryptographic signature proves that a particular key signed particular bytes; it does not by itself prove that the signer legally owns the work, that a license is compatible, or that the artifact is safe.

## Evidence states

- `IMPLEMENTED`: code/configuration exists and its relevant test or external verification passed.
- `PARTIAL`: a real control exists, but coverage, automation, governance or acceptance is incomplete.
- `NOT_IMPLEMENTED`: no reliable implementation evidence was found at the inspected source revision.
- `OWNER_ACTION_REQUIRED`: only the owner, repository administrator or qualified adviser can complete the decision.
- `NOT_APPLICABLE`: requires a recorded rationale and accountable approval; never inferred from absence.

A phase is not complete because a document exists or a pull request is open. Completion requires source links, exact commit or artifact digest, tests/verification results, owner, date and residual risks.

## Program layout

- `phase-audit-2026-11-29.md`: IP0–IP12 status, evidence and exit criteria.
- `registries/brand-identity.json`: canonical portfolio/product/brand identifiers; public channels remain unverified until owner confirmation.
- `registries/contribution-ledger.json`: dated baseline of repository heads and GitHub's commit-verification results. This is not a legal authorship adjudication.
- `registries/dependency-license-review.json`: explicit package/license-review decisions. Empty reviews mean unreviewed, not approved.
- `multi-ecosystem-inventory.md`: read-only npm/Gradle dependency and selected asset discovery, with unsupported formats and legal-review limits stated.
- `schemas/provenance-envelope.schema.json`: signed-file sidecar contract.
- `cryptographic-key-management.md`: key generation, custody, revocation and recovery rules.
- `document-signing.md`: local Ed25519 sidecar signing and verification.
- `release-attestation.md`: SBOM and build provenance attestation rules.
- `trademark-strategy.md`: brand protection workflow and owner/legal gates.

## Quick start

Install the HUB package in a Python 3.11+ environment. The existing `cryptography` dependency supplies Ed25519 support.

```powershell
python -m pip install -e .
mrhub-provenance keygen --private-key "$HOME/.mrsiavash/keys/provenance-ed25519.pem" --public-key "$HOME/.mrsiavash/keys/provenance-ed25519.pub.pem"
mrhub-provenance sign --artifact .\document.pdf --private-key "$HOME/.mrsiavash/keys/provenance-ed25519.pem" --output .\document.pdf.provenance.json --project MR_SIAVASH_HUB_AI --document-id DOC-2026-0001 --version 1.0.0 --source-reference "git:main@FULL_COMMIT_SHA"
mrhub-provenance verify --artifact .\document.pdf --signature .\document.pdf.provenance.json --public-key "$HOME/.mrsiavash/keys/provenance-ed25519.pub.pem"
```

The CLI prompts for the private-key passphrase without echoing it. Key files are never written to the repository and existing key/signature files are never overwritten. Store the private key in an OS-protected location or encrypted offline backup. Publish the public key fingerprint and its owner-approved identity binding through a separately reviewed trust registry before treating signatures as official.

## Integration rule

All products must publish their own `CITATION.cff`, identify a product maintainer through CODEOWNERS, preserve commit history, generate an SBOM for distributable artifacts, and attach build provenance to the exact artifact digest before a release is considered provenance-complete. These are staged gates: this initial HUB implementation does not retroactively attest previous builds or claim that the other products' artifacts are already attested.
