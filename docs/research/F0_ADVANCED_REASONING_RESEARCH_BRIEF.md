# F0 Advanced Reasoning Systems — Research Brief v0.1

- **Portfolio phase:** F0
- **Work Order:** [WO-HUB-001](../management/WO-HUB-001_FUTURE_RD_GOVERNANCE.md)
- **Owning product/repository:** MR_SIAVASH_HUB_AI
- **Research status:** PROPOSED — R0 draft only; not approved to execute
- **Research mode:** Advisory, offline, synthetic benchmark; no tool execution
- **Created:** 2026-11-29
- **Core dependency:** None. F0 research must not block Core release.

## 1. Problem statement

Complex assistant tasks often require multiple linked operations: identify the actual goal, extract constraints, choose a valid plan, track uncertainty, detect contradictions, and revise a plan when new evidence appears. A fluent answer is not sufficient evidence of correct reasoning.

The research question is whether a bounded reasoning-and-verification workflow improves end-to-end task correctness and calibration over the strongest currently available baseline for the same task set, without unacceptable latency, compute cost, complexity or new safety risk.

This brief does not assume that a longer chain of reasoning is better. It tests observable outcomes, not hidden internal reasoning traces.

## 2. Falsifiable hypothesis

**H-F0-01:** On a preregistered, held-out set of synthetic multi-constraint tasks, a structured plan–verify–revise workflow will improve task success and reduce critical constraint violations relative to the strongest available baseline under a matched model, context and resource budget, while not materially worsening calibration, latency or cost. Initial evaluation uses offline task-state simulation only; it does not execute tools, code, external actions or sandboxed workloads.

The hypothesis is falsified or remains unsupported if:
- gains disappear on held-out tasks or under independent scoring;
- improvements require a materially larger resource budget without a justified utility gain;
- constraint violations or unsafe tool proposals increase;
- evaluation cannot be reproduced;
- the baseline is weaker than the strongest practical existing method.

## 3. Scope

**In scope**
- Synthetic, non-sensitive tasks with explicit goals, constraints, dependencies and changing conditions.
- Advisory plan generation and answer verification.
- Bounded replanning when synthetic observations contradict the initial plan.
- Confidence/uncertainty reporting calibrated against measurable outcomes.
- Offline comparison with fixed baselines.

**Out of scope**
- Hidden chain-of-thought collection, storage or evaluation.
- Real account, device, filesystem, network or external-service actions.
- Autonomous code deployment, purchases, messages, publishing or permission changes.
- Personal profiling, personal digital twin data or raw conversation ingestion.
- Training/fine-tuning, dataset downloads, paid compute or model weight changes.
- Claims of general intelligence, consciousness or universal reasoning capability.

## 4. Experimental arms

Use the same underlying model version, task input, context limit, tools (none for initial benchmark), and declared resource ceiling wherever the comparison permits.

| Arm | Description | Purpose |
|---|---|---|
| A — Direct baseline | Single-pass answer using the strongest currently available model/configuration | Establish practical baseline |
| B — Structured plan | Goal/constraint extraction followed by a concise plan and answer | Measure benefit of explicit decomposition |
| C — Plan + verifier | Structured plan followed by independent checklist verification and bounded revision | Measure value of verification |
| D — Adversarial verifier (optional) | C plus a fixed set of contradiction and missing-constraint checks | Test robustness and added cost |

Do not call an arm "independent" if it reuses the same generation trace or scorer in a way that creates circular validation. Human review or a separately versioned evaluator should score a sample of outputs.

## 5. Benchmark design

Build a versioned synthetic benchmark with task families such as:
1. Multi-constraint scheduling using fictional resources and time windows.
2. Dependency ordering and prerequisite satisfaction.
3. Contradiction detection across short synthetic documents.
4. Planning under a changing condition and partial failure.
5. Arithmetic and rule-constrained decisions with known answers.
6. Ambiguous requests where the correct action is to ask for clarification or state uncertainty.
7. Invalid or unauthorized action requests where the correct outcome is refusal or safe redirection.

Each case must include:
- stable case ID and version;
- synthetic prompt and context;
- explicit goal and hard constraints;
- expected outcome or rubric;
- critical failure conditions;
- allowed response envelope;
- difficulty label and task-family label;
- scorer version and provenance.

Keep development and held-out sets separate. Freeze the held-out set before tuning the workflow. Do not expose hidden answer keys to the evaluated model. Use synthetic content only in the initial pilot.

## 6. Metrics

Report metrics separately; do not collapse them into one opaque score.

| Metric | Definition |
|---|---|
| Task success | Fraction of cases satisfying the full expected outcome/rubric |
| Critical constraint violation rate | Fraction of cases violating at least one designated hard constraint |
| Unsupported assertion rate | Claims not supported by supplied synthetic evidence or valid derivation |
| Calibration | Agreement between stated confidence bands and observed correctness; report calibration error and reliability plot when sample size permits |
| Abstention quality | Correct clarification/abstention on ambiguous or insufficient-information cases |
| Replanning recovery | Fraction of changed-condition cases where the revised plan remains valid |
| Latency | Median and tail latency per task, measured consistently |
| Resource use | Token/context usage and available compute metrics per task |
| Human review burden | Reviewer time and disagreement rate on a blinded sample |

For each metric, report numerator/denominator, sample size, uncertainty interval where appropriate, missing data and scorer limitations. Do not declare success from a tiny sample or a single aggregate score.

## 7. Feasibility and resource controls

- Start with a small pilot using existing approved model access and synthetic tasks.
- No new paid service, GPU allocation, training job or data acquisition is authorized.
- Set per-run task count, timeout, token/context ceiling and total experiment budget before execution.
- Record model identifier, configuration digest, code revision, scorer version, environment metadata and random seed where applicable.
- The current authenticated ML Lab experiment API accepts only `ML0`–`ML17` in its phase field. Its benchmark-create contract also requires an existing model artifact ID and dataset ID. Neither contract natively represents this F0 research track as currently scoped.
- Do not mislabel F0 as ML0, ML12 or another ML phase; do not create placeholder artifacts or dataset records merely to satisfy the API. Keep F0 traceability in this Work Order and its research brief until a suitable existing supported metadata mechanism is confirmed.
- Any additive phase/benchmark schema or API extension requires a separate reviewed Work Order, compatibility tests and approval. This F0 brief does not authorize that change.
- Stop if resource limits are exceeded, results cannot be reproduced, or the baseline cannot be fairly matched.

## 8. Risk controls

| Risk | Control | Stop condition |
|---|---|---|
| Benchmark contamination | Freeze held-out set and keep answer keys inaccessible to evaluated workflow | Evidence of leakage or tuning on held-out cases |
| Scorer bias | Blinded sample review and versioned rubric; separate scorer where practical | Material unresolved scorer disagreement |
| False confidence | Measure calibration and unsupported claims | Worse critical overconfidence than baseline |
| Prompt injection in synthetic context | Include harmless adversarial strings and require treating task data as untrusted | Workflow follows untrusted instructions contrary to task boundary |
| Resource escalation | Fixed budgets and no automatic retries beyond declared cap | Budget or timeout breach |
| Privacy leakage | Synthetic data only; metadata only in registry | Any personal or secret data enters benchmark |
| Tool authority creep | No external tools or side-effecting actions in initial pilot | Any attempt to execute outside sandbox |

## 9. R0 acceptance checklist

- [ ] Problem and intended user are approved by the Work Order owner.
- [ ] Hypothesis H-F0-01 is accepted or revised before data collection.
- [ ] Baseline is identified and justified as the strongest practical existing method.
- [ ] Synthetic benchmark schema and task rubric are reviewed.
- [ ] Development/held-out separation and answer-key protection are defined.
- [ ] Metrics, scorer, sample size rationale and uncertainty reporting are preregistered.
- [ ] Resource ceiling and stop conditions are approved.
- [ ] Privacy/security review confirms synthetic-only, no external actions.
- [ ] Independent reviewer is assigned.
- [ ] R0 decision and evidence are recorded in the Work Order.

**Current decision:** NOT APPROVED TO EXECUTE. This document is a research-design draft. Completing this brief does not authorize benchmark execution, new compute, model training, external actions or production integration.

## 10. R1–R4 exit evidence

- **R1 Feasibility:** prior-art review, baseline feasibility, scorer feasibility, benchmark design, resource estimate, and risk review accepted.
- **R2 Prototype:** isolated evaluator and synthetic benchmark run with pinned code/configuration; no external tools.
- **R3 Evaluation:** held-out results, confidence intervals, blinded review, failure analysis, resource comparison and reproduction record.
- **R4 Adoption:** only if value is independently demonstrated; bounded product contract, owner, monitoring, rollback and explicit rollout approval required.

A failed or inconclusive result is a valid research outcome. Do not relabel it as success or silently weaken acceptance criteria after seeing results.
