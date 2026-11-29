# ML3 Offline Dataset Quality Pipeline

- **Status:** Implemented as a bounded local inspection utility; not a dataset ingestion or training service.
- **Owner:** `MR_SIAVASH_HUB_AI`
- **Data handling:** Reads the source file in streaming mode. It does not upload, copy, modify, or persist raw records.

## Supported contract

The first ML3 increment accepts UTF-8 JSON Lines (JSONL), with one JSON object per non-empty line. It computes the raw-file SHA-256 and reports record count, byte count, field names, observed top-level field types, exact duplicate record count, required-field omissions, and type conflicts.

The inspector rejects invalid UTF-8/JSON, duplicate JSON object keys, non-finite numbers, non-object or empty-object records, blank lines, symbolic links, empty files, files that change during inspection, and inputs above hard resource caps:

- File size: 512 MiB
- Single record: 1 MiB
- Record count: 100,000

These caps are deliberately fixed upper bounds. Callers may lower them but cannot raise them.

## Usage

Install the project with its normal package workflow, then run:

```bash
mrhub-ml-dataset-inspect ./datasets/my-data.jsonl --required-field prompt --required-field completion
```

Or run from a source checkout:

```bash
PYTHONPATH=backend python -m mrhub.ml_lab.dataset_pipeline ./datasets/my-data.jsonl
```

The command writes a JSON report to stdout and exits with code 0 for a valid file, or code 2 for an inspection error. A structurally valid dataset can still return `quality_status: needs_review` when duplicate records, required-field omissions, or type conflicts are found.

## Governance boundary

The report's `content_sha256` and `record_count` can be supplied to the existing owner-scoped Dataset Registry after license, consent, provenance, retention, and quality review. The inspector does not approve a dataset and does not call the registry automatically.

This first increment does not perform semantic quality scoring, PII detection/redaction, language classification, deduplication/removal, train/validation/test splitting, remote ingestion, or model training. It only detects exact duplicate lines and structural issues. Never treat structural validity as proof of lawful collection or suitability for training.
