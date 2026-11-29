# Foundation Model & AI Research Strategy (2026–2030)

- **Program owner:** `MR_SIAVASH_HUB_AI`
- **Portfolio authority:** [ADR-0051](../architecture/decisions/ADR-0051-four-product-ecosystem-scope-and-telegram-ownership.md)
- **Phase crosswalk:** [ML0–ML17](../roadmap/EXTENDED_PHASE_CROSSWALK.md)
- **Status:** Initial strategy; execution remains evidence-gated.
- **Last reviewed:** 2026-11-29

## 1. Mission

Build a credible, reproducible research capability that can evaluate existing models, adapt small models for specific tasks, and progressively develop original model components. The lab must not confuse API integration, local inference, or a model catalogue with ownership of a trained model.

The immediate objective is **research capability**, not training a large foundation model. Large-scale pretraining is a long-term option that requires a separately approved data, compute, staffing, funding, safety, and legal case.

## 2. Architecture and ownership

HUB owns the central ML research metadata, dataset governance, experiment lineage, evaluation evidence, model artifact registry, and lifecycle gates.

- **HUB:** authoritative private research registry, evidence, policy gates, model routing contracts and shared evaluation records.
- **MR_SIAVASH_AI:** may show public-safe research notes, model cards, learning material, and aggregate status. It must not store private datasets, model credentials, training artifacts or owner-only experiment records.
- **EL_AI:** may request approved inference capabilities through published HUB contracts. It does not own model training, the model registry, or Telegram-side model secrets.
- **EL_AGENT:** may use an explicitly configured local runtime under device policy. It does not become a second model registry or training control plane.

There is no shared database across products. Consumers integrate through versioned, authenticated contracts and keep their own compatibility tests.

## 3. Research progression

### Stage A — Establish a trustworthy research record

1. Define a research question, falsifiable hypothesis, intended users, success criteria and known limitations.
2. Register source data before use. Record owner, source type, license, consent/permission decision, provenance, retention date, version, content digest and record count.
3. Use synthetic or explicitly permitted, small datasets for the first experiments.
4. Freeze the dataset snapshot, model and tokenizer references, code revision, random seed, configuration digest and safe environment metadata for each run.
5. Record measured results with evaluator version, metric definition, benchmark data reference and evidence location.
6. Keep failed and inconclusive experiments. Do not rewrite results to make a run look successful.

### Stage B — Evaluate before adapting

Start with existing small, locally runnable models and carefully scoped tasks. Establish task-specific baselines before changing model weights.

Evaluate at least:
- task quality and failure categories;
- Persian and English performance where the task requires both;
- latency, memory and energy/resource cost on the actual target device;
- privacy, prompt-injection resistance, unsafe output handling and tool-use boundaries;
- stability across fixed seeds, repeated runs and representative input slices.

A benchmark score without a task definition, dataset provenance, evaluator version, configuration and reproducible evidence is not an accepted result.

### Stage C — Specialize small models

Fine-tuning or adapter work can begin only after:
- the base model's license and use restrictions are reviewed;
- the training/evaluation data has an approved provenance and retention decision;
- a held-out evaluation split is documented and protected from training leakage;
- compute capacity, cost ceiling, expected duration and rollback plan are approved;
- an experiment is registered before execution;
- safety and quality evaluations are defined before observing the result.

Prefer parameter-efficient methods and small controlled experiments when they fit the model license and hardware. A successful run must produce a content digest, training lineage, evaluation record and model card before its artifact can be considered for release.

### Stage D — Post-training and multimodal research

Preference optimization, alignment work, multilingual model research and multimodal training are later tracks. They require representative and legally usable data, expert-defined evaluation, safety review, and explicit compute approval. Existing image, audio, video or chat adapters do not count as model training.

### Stage E — Consider original pretraining only after a gate review

No large pretraining project may start until an owner-approved decision package demonstrates:
- a defensible research objective and reason that existing models/adaptation cannot meet it;
- lawful dataset rights, provenance, consent, retention and quality;
- validated tokenizer and data-mixture experiments;
- compute hardware, memory, storage, bandwidth, power, operating cost and time budget;
- qualified technical staffing and operational ownership;
- independent safety, privacy, security, and model-release review;
- reproducible pilot results and a bounded rollback/stop plan.

A negative feasibility decision is a valid research outcome. Do not spend resources merely to claim that a model was trained from scratch.

## 4. Dataset governance rules

The initial registry stores metadata and cryptographic digests, not raw dataset contents. A dataset remains `pending_review` until all required checks are evidenced.

Approval requires:
- an identifiable license and a recorded license decision with evidence;
- documented consent or a reasoned not-required decision; owner-provided data requires documented consent;
- a passing quality assessment;
- provenance sufficient to reconstruct where the data came from;
- an unexpired retention period, when one is declared;
- an immutable content digest and version.

Restricted, prohibited, withdrawn, expired or unassessed data cannot be attached to a new experiment. Dataset versions are immutable snapshots for experiment lineage. A changed dataset receives a new version and digest.

Do not put personal data, raw prompts/conversations, credentials, private URLs, or data contents into metadata fields. Data ingestion, deduplication, redaction, splitting and transformation pipelines are not yet implemented by the initial metadata registry.

## 5. Reproducibility contract

Every registered experiment records, when applicable:
- ML phase and experiment type;
- hypothesis and intended task;
- base model and tokenizer references and their content identifiers;
- code revision;
- random seed;
- canonical configuration JSON and SHA-256;
- bounded, non-secret environment metadata;
- dataset identifiers, versions and content SHA-256 snapshots;
- final metrics and output artifact SHA-256;
- timestamps and failure/block status.

The metadata contract makes experiments auditable; it does not itself guarantee deterministic execution. Runtime/container pinning, deterministic kernels, artifact storage, immutable run logs and an automated rerun verifier remain future acceptance requirements.

## 6. Model artifact lifecycle

A model artifact enters as a **candidate**. Trained artifacts must link to a completed experiment and match its output digest. An artifact can be marked **released** in the internal registry only when approved license evidence, an evidence-backed benchmark, passing evaluation evidence, passing safety evidence, and a release evidence reference are all present.

The lifecycle status is an internal governance record. It does not upload, deploy, distribute or make the binary publicly available. Binary storage, artifact signing, independent evaluation and production rollout are separate capabilities and remain gated.

## 7. Research success measures

Track outcomes by task rather than chasing a generic parameter count:
- reproducible experiment rate;
- percentage of datasets with complete provenance and legal review;
- benchmark coverage across target tasks and languages;
- quality improvement over a fixed baseline and held-out test set;
- safety regression rate and unresolved high-severity findings;
- latency, peak RAM/VRAM and cost per successful task;
- percentage of released artifacts with complete lineage and rollback evidence;
- number of hypotheses rejected early because evidence showed low value.

Do not optimize a single benchmark score at the expense of privacy, safety, robustness, latency or cost.

## 8. Initial delivery order

1. ML0 research strategy and ownership.
2. ML1 experiment/reproducibility metadata and immutable dataset snapshots.
3. ML2 dataset provenance, license, consent, retention and quality gates.
4. ML12 benchmark evidence registry and evaluator contracts.
5. ML13 model safety evidence and release checks.
6. ML16 internal artifact lineage and lifecycle.
7. ML3 data quality/transformation tooling and ML4 resource planning.
8. Small ML5/ML6/ML8 experiments only after dataset, compute and evaluation gates are accepted.
9. ML7/ML9/ML10/ML11/ML17 remain long-term gated tracks.

The next engineering slices must be driven by a reviewed Work Order, not by opening all phases in parallel.
