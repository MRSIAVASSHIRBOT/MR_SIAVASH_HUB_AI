# Build Provenance, SBOM and Release Attestation

The HUB workflow `.github/workflows/trust-provenance.yml` runs only by manual dispatch or after an explicitly published GitHub release. It builds the Python distribution, generates an SPDX JSON SBOM, creates a SLSA provenance attestation for the exact distribution files and an SBOM attestation, then verifies the attestations using GitHub CLI.

The workflow grants `id-token: write`, `attestations: write` and `artifact-metadata: write` only to the attestation job, plus `contents: read`. It does not publish a release, write repository contents, deploy a service, create a paid resource or activate external integrations.

Verify a downloaded artifact from a trusted environment:

```bash
gh attestation verify ./dist/mr_siavash_hub_ai-*.whl --repo MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI
```

The SBOM is a discovery record of components detected by the scanner. It is not by itself a license approval. Review direct and transitive dependencies and include non-package assets, fonts, models, datasets and content separately. Artifact attestations bind an artifact digest to build assertions; they do not guarantee that the source or binary is secure, lawful or free from defects.

The first workflow covers the HUB Python package only. EL_AI, EL_AGENT (including signed Android packages) and MR_SIAVASH_AI static/Worker outputs need product-specific reproducible build workflows and acceptance records before their artifacts can be described as attested.
