# ML0–ML17 Implementation and Integration Audit

- **Audit date:** 2026-11-29
- **Product owner:** `MR_SIAVASH_HUB_AI`
- **Main baseline inspected:** `317f7d8feb33f7628e003573b703bc1bc0bed78a`
- **Review branch:** `feat/ml-lab-governed-registry-20261129`
- **Portfolio authority:** [ADR-0051](../architecture/decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md)
- **Phase authority:** [Extended ecosystem crosswalk](../roadmap/EXTENDED_PHASE_CROSSWALK.md)
- **Strategy:** [Foundation Model & AI Research Strategy](../research/FOUNDATION_MODEL_RESEARCH_STRATEGY_2026_2030.md)

## 1. Executive result

The current main branch has useful model-adjacent foundations, but it does **not** contain a foundation-model training lab. It has explicit provider adapters and routing (Ollama/local and explicitly enabled Kimi), model profile/resource advice, owner-scoped people-needs research, and synthetic retrieval-quality evaluation. Those are useful prerequisites, not evidence of dataset curation, pretraining, fine-tuning, post-training or model ownership.

The review branch adds an owner-scoped metadata/evidence foundation:
- dataset catalogue with license, consent, provenance, retention, quality, content digest and approval state;
- reproducibility ledger with phase, hypothesis, seed, model/tokenizer references, code revision, canonical config digest, safe environment metadata and frozen approved-dataset snapshots;
- experiment completion records and output digest;
- model artifact metadata with experiment lineage and candidate/released/retired lifecycle;
- benchmark result records and evidence references;
- fail-closed release checks requiring approved license, evidence-backed benchmark, passing evaluation, passing safety review and release evidence.

**This is a metadata registry, not a trainer.** It does not store raw datasets or model binaries, fetch URLs, download weights, invoke training frameworks, start training jobs, perform automatic evaluation or publish model artifacts.

## 2. Status definitions

- **PARTIAL:** a useful slice exists, but one or more phase acceptance criteria remain unmet.
- **PLANNED / GATED:** no accepted end-to-end implementation evidence exists, or a required data/compute/owner decision is absent.
- **OWNER / ENVIRONMENT GATE:** code cannot close the phase without real owner, hardware, legal or production acceptance.
- A green CI run, a source file, a model adapter, a roadmap row or a manually entered metric is not by itself proof of end-to-end completion.

## 3. Phase-by-phase findings

| Phase | Status after this branch | Current evidence and changes | Missing acceptance / next gate |
|---|---|---|---|
| ML0 — AI Research Strategy | PARTIAL | A 2026–2030 strategy defines ownership, staged research, success measures and pretraining gate. | Owner approval of measurable research priorities, budget and named reviewers. |
| ML1 — Research Reproducibility | PARTIAL | New experiment ledger records code revision, seed, canonical config digest, environment metadata, dataset snapshots, metrics and output digest. | Actual runner/container capture, deterministic rerun comparison, immutable logs and artifact store. |
| ML2 — Dataset Governance | PARTIAL | New owner-scoped dataset metadata records provenance, source, license, evidence, consent, retention, quality, digest and review state. Approval fails closed. | Legal/owner review of each real corpus; evidence provenance validation; retention/withdrawal operations and independent quality checks. |
| ML3 — Data Engineering | PLANNED / GATED | The registry records digest and record count only; no raw content is ingested. | Safe ingestion, schema validation, deduplication, redaction, split management and versioned transformation pipelines. |
| ML4 — Compute & Training Infrastructure | PLANNED / GATED | Existing hardware diagnostics and model resource estimates are planning-only. | Training worker, isolated execution, actual GPU/VRAM inventory, storage planning, quotas, cost ceiling and capacity approval. |
| ML5 — Model Architecture Research | PARTIAL | Hypotheses and architecture experiment metadata can be registered and tied to a reproducibility record. | Literature/prior-art workflow, controlled architecture comparisons and repeatable measurements. |
| ML6 — Tokenizer & Data Mixture Research | PLANNED / GATED | No tokenizer training or data-mixture evaluation pipeline found. | Tokenizer experiments, licensed multilingual corpora, segmentation/coverage metrics and mixture ablations. |
| ML7 — Foundation Model Pretraining | PLANNED / GATED | No pretraining pipeline or accepted run evidence found. | Data/compute/legal/staffing gate, distributed trainer, checkpointing, monitoring, evaluation and reproducible pilot. |
| ML8 — Fine-tuning & Specialization | PLANNED / GATED | New registry supports lineage for completed fine-tuning records; a trained artifact must match the experiment output digest. No fine-tuning runner exists. | Approved data split, model-license review, training/adapter worker, held-out evaluation and hardware/cost approval. |
| ML9 — Post-training & Alignment | PLANNED / GATED | No preference/reward/post-training pipeline or expert review process found. | Curated preference data, protocol, expert annotators/reviewers, robustness checks and safety evaluation. |
| ML10 — Multilingual Intelligence | PLANNED / GATED | UI language support and provider capabilities are not measured model performance. | Persian/English and target-language datasets, dialect/task benchmarks, tokenizer evaluation and expert linguistic review. |
| ML11 — Multimodal Model Research | PLANNED / GATED | Existing vision/media adapters are service integrations, not multimodal model training. | Licensed multimodal corpus, alignment/data pipeline, training infrastructure and modality-specific evaluation. |
| ML12 — Model Evaluation & Benchmarking | PARTIAL | Existing synthetic retrieval benchmark plus new model/dataset/metric/evaluator-version/seed/config evidence ledger and verification state. | Standardized task benchmark packs, executable evaluator harness, held-out sets, independent verification and baseline reports. |
| ML13 — Model Safety & Reliability | PARTIAL | Artifact review captures license/evaluation/safety evidence; release is denied unless all gates and a verified benchmark exist. | Actual safety test harness, adversarial/privacy/robustness suites, cross-model regression and independent safety review. |
| ML14 — Inference Optimization | PARTIAL | Existing resource advisor estimates RAM fit and provider adapters expose model-serving primitives. | Quantization/throughput/latency/quality benchmarks on target devices; memory and concurrency profiles. |
| ML15 — Model Serving Infrastructure | PARTIAL | Existing model registry/router and explicit local/remote provider adapters are wired to the HUB API. | Dedicated production serving lifecycle, SLOs, bounded queueing, capacity/fairness metrics, canary/rollback and deployment acceptance. |
| ML16 — Model Registry & Lifecycle | PARTIAL | New internal artifact metadata registry records digest, origin, experiment lineage, license/evaluation/safety evidence and candidate/released/retired transitions. | Immutable binary storage, signed provenance/attestations, independent review, retention/deletion policy and deployment binding. |
| ML17 — Advanced AI Research | PLANNED / GATED | Strategy reserves this for longer-term research; no accepted advanced research workflow exists. | Funded and approved research proposal with measurable hypothesis, compute/data plan and independent review. |

## 4. Main-branch foundations inspected

| Area | Observed implementation | What it does not prove |
|---|---|---|
| Provider integration | `backend/mrhub/providers/` includes provider contracts, Ollama/Kimi adapters, registry and capability-aware router. | No weights are trained or owned by HUB; remote fallback remains explicitly configured. |
| Model API | `backend/mrhub/api/routes/models.py` provides authenticated catalogue, provider selection/health and explicitly configured generation paths. | Not a training API, artifact registry or automated evaluation harness. |
| Resource planning | `backend/mrhub/diagnostics/model_profiles.py` contains illustrative unverified profiles; `resource_advisor.py` estimates RAM suitability. | GPU VRAM, real benchmark capacity and training feasibility are not established. |
| Research | `backend/mrhub/research/` plus `/research` routes store owner-scoped needs/evidence/outcome records. | This is product/people-needs research, not an ML dataset warehouse. |
| Evaluation | Knowledge retrieval evaluation uses synthetic/local fixtures and an authenticated endpoint. | It is not an evaluation suite for general model quality or safety. |
| Website | `MR_SIAVASH_AI` contains public research/learning pages and Gateway code. | It does not own private model datasets, training or artifact lifecycle. |
| Telegram agent | `MR_SIAVASH_EL_AI` owns Telegram interaction under ADR-0051. | It is not a second ML research control plane. |
| Local device agent | `MR_SIAVASH_EL_AGENT` has an Android offline model catalog/store: owner-initiated import into app-private storage, CPU-only llama.cpp/whisper.cpp runtime, Qwen3 Farsi and Whisper candidates, structural size/header checks. | This is local inference, not dataset research or model training. Model authenticity is not cryptographically verified and target-device quality/latency/thermal behavior remain unverified. Future consumption of HUB release metadata must be an explicit versioned contract; no shared DB, automatic download, or silent installation. |

## 5. Review-branch implementation map

| Path | Responsibility |
|---|---|
| `backend/mrhub/ml_lab/repository.py` | Validation, owner-scoped persistence, dataset approval, experiment lineage, benchmark evidence and artifact lifecycle gates. |
| `backend/mrhub/api/routes/ml_lab.py` | Authenticated metadata API under `/ml-lab`; no training or download operations. |
| `backend/mrhub/infrastructure/migrations.py` | Additive schema migration 61; prior migrations remain unchanged. |
| `backend/mrhub/main.py` | Mounts the ML lab API in the canonical HUB app. |
| `tests/test_ml_lab.py` | Authentication, dataset approval, experiment snapshots, secret metadata rejection, lineage, benchmark and release gates. |
| `tests/test_migrations.py` | Maintains the v60 upgrade test and adds v61 registry schema coverage. |
| `docs/research/FOUNDATION_MODEL_RESEARCH_STRATEGY_2026_2030.md` | Program strategy, ownership, stage gates and pretraining decision criteria. |

## 6. Security and data boundaries

- API endpoints inherit authenticated-user requirements and every record query is owner-scoped.
- Dataset URLs are syntax-checked as public HTTPS references only; the service does not fetch them.
- Raw dataset contents and binary model weights are not stored by this change.
- Dataset approval requires license evidence, consent decision, passing quality status and a non-expired retention date.
- Trained model records must reference a completed experiment and match its output SHA-256.
- A benchmark is initially only reported. Marking it verified requires an evidence reference; this is an owner-attested evidence pointer, not independent third-party validation.
- A model cannot be released internally until license, benchmark, evaluation, safety and release evidence are all present.
- Experiment configuration/environment documents reject credential-like keys and have size bounds.
- No background training, model download, external model publication, deployment or paid compute is initiated.

## 7. Integration and remaining work

HUB is the single producer of ML research contracts. EL_AI, EL_AGENT and MR_SIAVASH_AI remain consumers only where needed. No cross-repository database or duplicated registry is introduced. Public website material must be explicitly curated and de-identified; owner-only experiment and dataset metadata stay in HUB. EL_AGENT's existing owner-initiated offline model import remains device-local. A future consumer contract may supply a signed release manifest (artifact digest, license evidence, runtime/engine compatibility and device constraints) for a user-reviewed import, but it must not auto-download or install. The current HUB registry stores metadata only and does not yet issue signed manifests or binary artifacts.

The implementation on this review branch still requires exact-head CI. After CI, review the new API/migration and strategy, then merge through the repository's normal protected process. Do not update the currently open, overlapping Crosswalk audit PR by editing its main-branch target in parallel; reconcile the phase status overlay after that review lands.

## 8. Completion statement

No ML0–ML17 phase is fully complete as a Foundation Model Lab. This audit records real implemented foundations and does not disguise roadmap or metadata work as model training. The immediate deliverable is an auditable, owner-scoped research registry and strategy. Actual data pipelines, compute infrastructure, training, fine-tuning, post-training, multilingual/multimodal evaluation and production model serving remain separate gated work.
