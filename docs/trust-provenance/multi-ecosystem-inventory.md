# Multi-ecosystem source inventory

The HUB now provides a read-only source-tree discovery command:

```powershell
mrhub-source-inventory --root . --output .\trust-provenance-inventory.json
```

The report discovers:

- npm dependencies from `package-lock.json` (lockfile v1 dependency trees and v2/v3 package maps);
- Gradle coordinates from `gradle.lockfile`;
- the presence of `yarn.lock` and `pnpm-lock.yaml`, which are detected but not parsed in this version;
- selected image, audio, video, font, model and dataset files, with SHA-256 for files within the configured hash-size limit.

Every dependency and asset defaults to `NOT_REVIEWED`. A package's `license` metadata is discovery information, not approval. The report does not determine compatibility, rights, copyright, or legal compliance.

## Hashing and exclusions

The default per-asset hash limit is 50 MiB. Larger files are listed with `hash_status=SKIPPED_SIZE_LIMIT` and no digest, rather than silently claiming integrity coverage. Override the limit deliberately with `--max-hash-bytes`.

The walker prunes common generated/vendor directories such as `.git`, `.venv`, `node_modules`, `.gradle`, `build` and `dist` before descending. Symlinks are not followed or inventoried. Run the command against each product's clean source checkout and the exact release source revision.

Python installed-distribution inventory remains separate:

```powershell
mrhub-provenance licenses --policy docs/trust-provenance/registries/dependency-license-review.json --output python-license-inventory.json
```

## Current limits

- Yarn and pnpm lockfile parsing is not implemented.
- Gradle lockfiles provide coordinates, not authoritative license identifiers.
- Static file discovery is extension-based and does not prove that every asset has been found.
- Python installed-environment inventory must run in the actual build environment.
- System packages, remote APIs, provider terms and external datasets require separate evidence.
- The report is a discovery artifact, not a legal review. No record is approved automatically.

A future compliance gate should consume reviewed exact-version decisions and fail closed for missing or stale evidence, but only after the owner/legal review process and supported ecosystem parsers are complete.
