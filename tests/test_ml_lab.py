import sqlite3

import pytest
from fastapi.testclient import TestClient

from client_helpers import authenticated_client
from mrhub.config import get_settings
from mrhub.main import create_app
from mrhub.ml_lab.repository import MLLabNotFound, MLLabRepository


def _create_approved_synthetic_dataset(client, *, name="synthetic-eval-fixture"):
    created = client.post(
        "/ml-lab/datasets",
        json={
            "name": name,
            "version": "1.0.0",
            "source_kind": "synthetic",
            "license_id": "CC0-1.0",
            "provenance_note": "Generated locally from deterministic synthetic fixtures.",
            "content_sha256": "a" * 64,
            "record_count": 120,
        },
    )
    assert created.status_code == 201, created.text
    dataset_id = created.json()["dataset_id"]
    reviewed = client.post(
        f"/ml-lab/datasets/{dataset_id}/review",
        json={
            "license_status": "approved",
            "license_evidence_ref": "docs/licenses/synthetic-fixture.md",
            "consent_status": "not_required",
            "consent_evidence_ref": None,
            "quality_status": "passed",
            "lifecycle_status": "approved",
        },
    )
    assert reviewed.status_code == 200, reviewed.text
    return reviewed.json()


def test_ml_lab_status_is_authenticated_and_does_not_claim_training_readiness():
    anonymous = TestClient(create_app())
    assert anonymous.get("/ml-lab/status").status_code in (401, 403)

    client = authenticated_client()
    response = client.get("/ml-lab/status")
    assert response.status_code == 200
    body = response.json()
    assert body["owner"] == "MR_SIAVASH_HUB_AI"
    assert body["metadata_registry"] is True
    assert body["offline_jsonl_dataset_inspection"] is True
    assert body["dataset_raw_content_storage"] is False
    assert body["training_execution_enabled"] is False
    assert body["model_downloads_enabled"] is False
    assert body["research_lab_readiness"] == "governed_metadata_foundation_only"
    assert client.post("/ml-lab/experiments/anything/run").status_code == 404


def test_dataset_approval_fails_closed_for_license_consent_and_quality(tmp_path, monkeypatch):
    client = authenticated_client()
    created = client.post(
        "/ml-lab/datasets",
        json={
            "name": "owner-provided-not-consented",
            "version": "1",
            "source_kind": "owner_provided",
            "license_id": "owner-grant",
            "provenance_note": "Owner supplied sample data with provenance noted.",
            "content_sha256": "b" * 64,
            "record_count": 4,
        },
    )
    assert created.status_code == 201
    dataset_id = created.json()["dataset_id"]

    not_consented = client.post(
        f"/ml-lab/datasets/{dataset_id}/review",
        json={
            "license_status": "approved",
            "license_evidence_ref": "evidence/license.md",
            "consent_status": "not_required",
            "consent_evidence_ref": None,
            "quality_status": "passed",
            "lifecycle_status": "approved",
        },
    )
    assert not_consented.status_code == 409

    missing_quality = client.post(
        f"/ml-lab/datasets/{dataset_id}/review",
        json={
            "license_status": "approved",
            "license_evidence_ref": "evidence/license.md",
            "consent_status": "documented",
            "consent_evidence_ref": "evidence/consent.md",
            "quality_status": "not_assessed",
            "lifecycle_status": "approved",
        },
    )
    assert missing_quality.status_code == 409

    approved = client.post(
        f"/ml-lab/datasets/{dataset_id}/review",
        json={
            "license_status": "approved",
            "license_evidence_ref": "evidence/license.md",
            "consent_status": "documented",
            "consent_evidence_ref": "evidence/consent.md",
            "quality_status": "passed",
            "lifecycle_status": "approved",
        },
    )
    assert approved.status_code == 200
    assert approved.json()["lifecycle_status"] == "approved"

    unsafe_uri = client.post(
        "/ml-lab/datasets",
        json={
            "name": "unsafe-source",
            "version": "1",
            "source_kind": "public",
            "source_uri": "https://127.0.0.1/private",
            "license_id": "unknown",
            "provenance_note": "Must be rejected before any fetch is attempted.",
            "content_sha256": "c" * 64,
            "record_count": 1,
        },
    )
    assert unsafe_uri.status_code == 422


def test_experiment_registry_freezes_config_and_approved_dataset_snapshot():
    client = authenticated_client()
    dataset = _create_approved_synthetic_dataset(client)
    payload = {
        "phase": "ML5",
        "experiment_kind": "architecture",
        "name": "small-reproducibility-check",
        "hypothesis": "A fixed seed and frozen input snapshot make the run reproducible.",
        "model_ref": "local/llama3.1:8b",
        "tokenizer_ref": "model-tokenizer-reference",
        "base_model_sha256": "d" * 64,
        "code_revision": "git:0123456789abcdef",
        "random_seed": 42,
        "config": {"learning_rate": 0.0001, "batch_size": 1},
        "environment": {"python": "3.11", "runtime": "cpu", "hardware_profile": "operator-recorded"},
        "dataset_ids": [dataset["dataset_id"]],
    }
    created = client.post("/ml-lab/experiments", json=payload)
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["status"] == "registered"
    assert body["config"] == payload["config"]
    assert len(body["config_sha256"]) == 64
    assert body["dataset_snapshot"]["datasets"] == [{
        "dataset_id": dataset["dataset_id"],
        "version": "1.0.0",
        "sha256": "a" * 64,
    }]
    assert len(body["dataset_snapshot_sha256"]) == 64

    unsafe_environment = {
        **payload,
        "name": "must-not-store-secret-metadata",
        "environment": {"python": "3.11", "api_key": "never-store-this"},
    }
    rejected = client.post("/ml-lab/experiments", json=unsafe_environment)
    assert rejected.status_code == 422

    completed = client.post(
        f"/ml-lab/experiments/{body['experiment_id']}/complete",
        json={
            "status": "completed",
            "metrics": {"loss": 0.125, "steps": 10},
            "artifact_sha256": "e" * 64,
        },
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"
    assert completed.json()["metrics"] == {"loss": 0.125, "steps": 10}


def test_model_release_requires_verified_benchmark_license_and_safety_evidence():
    client = authenticated_client()
    dataset = _create_approved_synthetic_dataset(client)
    created = client.post(
        "/ml-lab/models/artifacts",
        json={
            "name": "example-research-model",
            "version": "0.1.0",
            "origin": "external",
            "artifact_sha256": "f" * 64,
            "model_ref": "local/example-model",
            "tokenizer_ref": "local/example-tokenizer",
            "license_id": "Apache-2.0",
        },
    )
    assert created.status_code == 201, created.text
    artifact_id = created.json()["artifact_id"]

    premature_release = client.post(
        f"/ml-lab/models/artifacts/{artifact_id}/release",
        json={"release_evidence_ref": "evidence/release.md"},
    )
    assert premature_release.status_code == 409

    benchmark = client.post(
        "/ml-lab/benchmarks",
        json={
            "artifact_id": artifact_id,
            "dataset_id": dataset["dataset_id"],
            "task_name": "text-classification-synthetic",
            "metric_name": "accuracy",
            "metric_value": 0.94,
            "metric_unit": "ratio",
            "evaluator_version": "fixture-evaluator-v1",
            "config_sha256": "1" * 64,
            "random_seed": 7,
        },
    )
    assert benchmark.status_code == 201
    benchmark_id = benchmark.json()["benchmark_id"]
    assert benchmark.json()["verification_status"] == "reported"

    without_verified_benchmark = client.post(
        f"/ml-lab/models/artifacts/{artifact_id}/review",
        json={
            "license_status": "approved",
            "license_evidence_ref": "evidence/model-license.md",
            "evaluation_status": "passed",
            "evaluation_evidence_ref": "evidence/evaluation.md",
            "safety_status": "passed",
            "safety_evidence_ref": "evidence/safety.md",
        },
    )
    assert without_verified_benchmark.status_code == 409

    verified = client.post(
        f"/ml-lab/benchmarks/{benchmark_id}/verify",
        json={"evidence_ref": "evidence/benchmark-run.json"},
    )
    assert verified.status_code == 200
    assert verified.json()["verification_status"] == "verified"

    reviewed = client.post(
        f"/ml-lab/models/artifacts/{artifact_id}/review",
        json={
            "license_status": "approved",
            "license_evidence_ref": "evidence/model-license.md",
            "evaluation_status": "passed",
            "evaluation_evidence_ref": "evidence/evaluation.md",
            "safety_status": "passed",
            "safety_evidence_ref": "evidence/safety.md",
        },
    )
    assert reviewed.status_code == 200
    released = client.post(
        f"/ml-lab/models/artifacts/{artifact_id}/release",
        json={"release_evidence_ref": "evidence/release-review.md"},
    )
    assert released.status_code == 200
    assert released.json()["lifecycle_status"] == "released"

    retired = client.post(f"/ml-lab/models/artifacts/{artifact_id}/retire")
    assert retired.status_code == 200
    assert retired.json()["lifecycle_status"] == "retired"


def test_trained_artifact_must_match_completed_experiment_output_and_records_are_owner_scoped():
    client = authenticated_client()
    payload = {
        "phase": "ML8",
        "experiment_kind": "fine_tuning",
        "name": "adapter-training-record",
        "hypothesis": "The declared output digest must match the registered artifact.",
        "config": {"method": "parameter-efficient-adaptation"},
        "environment": {"runtime": "local", "device": "cpu"},
        "dataset_ids": [],
    }
    experiment = client.post("/ml-lab/experiments", json=payload)
    assert experiment.status_code == 201
    experiment_id = experiment.json()["experiment_id"]

    not_completed = client.post(
        "/ml-lab/models/artifacts",
        json={
            "name": "unproven-adapter",
            "version": "1",
            "origin": "fine_tuned",
            "artifact_sha256": "2" * 64,
            "experiment_id": experiment_id,
            "license_id": "research-only",
        },
    )
    assert not_completed.status_code == 409

    output_digest = "3" * 64
    finish = client.post(
        f"/ml-lab/experiments/{experiment_id}/complete",
        json={"status": "completed", "metrics": {"loss": 0.2}, "artifact_sha256": output_digest},
    )
    assert finish.status_code == 200

    mismatch = client.post(
        "/ml-lab/models/artifacts",
        json={
            "name": "mismatched-adapter",
            "version": "1",
            "origin": "fine_tuned",
            "artifact_sha256": "4" * 64,
            "experiment_id": experiment_id,
            "license_id": "research-only",
        },
    )
    assert mismatch.status_code == 409

    artifact = client.post(
        "/ml-lab/models/artifacts",
        json={
            "name": "lineage-bound-adapter",
            "version": "1",
            "origin": "fine_tuned",
            "artifact_sha256": output_digest,
            "experiment_id": experiment_id,
            "license_id": "research-only",
        },
    )
    assert artifact.status_code == 201

    database_path = get_settings().database_path
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """INSERT INTO auth_users (user_id, username, salt, password_hash, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            ("other-ml-owner", "other-ml-owner@example.test", "salt", "hash", "2026-11-29T00:00:00+00:00"),
        )
    repository = MLLabRepository(database_path)
    with pytest.raises(MLLabNotFound):
        repository.get_model_artifact(
            owner_user_id="other-ml-owner", artifact_id=artifact.json()["artifact_id"]
        )


def test_model_artifact_cannot_be_released_when_benchmark_or_safety_gate_fails():
    client = authenticated_client()
    dataset = _create_approved_synthetic_dataset(client)
    artifact = client.post(
        "/ml-lab/models/artifacts",
        json={
            "name": "unsafe-candidate",
            "version": "1",
            "origin": "base",
            "artifact_sha256": "5" * 64,
            "license_id": "license-needs-review",
        },
    )
    artifact_id = artifact.json()["artifact_id"]
    benchmark = client.post(
        "/ml-lab/benchmarks",
        json={
            "artifact_id": artifact_id,
            "dataset_id": dataset["dataset_id"],
            "task_name": "basic-generation",
            "metric_name": "exact-match",
            "metric_value": 0.5,
            "metric_unit": "ratio",
            "evaluator_version": "v1",
            "config_sha256": "6" * 64,
            "random_seed": 1,
        },
    )
    assert benchmark.status_code == 201
    assert client.post(
        f"/ml-lab/benchmarks/{benchmark.json()['benchmark_id']}/verify",
        json={"evidence_ref": "evidence/result.json"},
    ).status_code == 200

    reviewed = client.post(
        f"/ml-lab/models/artifacts/{artifact_id}/review",
        json={
            "license_status": "approved",
            "license_evidence_ref": "evidence/license.md",
            "evaluation_status": "passed",
            "evaluation_evidence_ref": "evidence/eval.md",
            "safety_status": "failed",
            "safety_evidence_ref": "evidence/safety-fail.md",
        },
    )
    assert reviewed.status_code == 200
    release = client.post(
        f"/ml-lab/models/artifacts/{artifact_id}/release",
        json={"release_evidence_ref": "evidence/release.md"},
    )
    assert release.status_code == 409


def test_expired_dataset_is_blocked_from_new_experiments_benchmarks_and_verification():
    client = authenticated_client()
    dataset = _create_approved_synthetic_dataset(client, name="retention-controlled-dataset")
    artifact = client.post(
        "/ml-lab/models/artifacts",
        json={
            "name": "retention-test-model",
            "version": "1",
            "origin": "external",
            "artifact_sha256": "7" * 64,
            "license_id": "Apache-2.0",
        },
    )
    assert artifact.status_code == 201
    benchmark = client.post(
        "/ml-lab/benchmarks",
        json={
            "artifact_id": artifact.json()["artifact_id"],
            "dataset_id": dataset["dataset_id"],
            "task_name": "retention-test",
            "metric_name": "accuracy",
            "metric_value": 0.8,
            "metric_unit": "ratio",
            "evaluator_version": "v1",
            "config_sha256": "8" * 64,
            "random_seed": 1,
        },
    )
    assert benchmark.status_code == 201

    with sqlite3.connect(get_settings().database_path) as connection:
        connection.execute(
            "UPDATE ml_datasets SET retention_until = '2020-01-01' WHERE dataset_id = ?",
            (dataset["dataset_id"],),
        )

    experiment = client.post(
        "/ml-lab/experiments",
        json={
            "phase": "ML8",
            "experiment_kind": "fine_tuning",
            "name": "must-not-use-expired-data",
            "hypothesis": "Expired datasets are blocked at use time.",
            "config": {"method": "adapter"},
            "environment": {"runtime": "test"},
            "dataset_ids": [dataset["dataset_id"]],
        },
    )
    assert experiment.status_code == 409

    blocked_benchmark = client.post(
        f"/ml-lab/benchmarks/{benchmark.json()['benchmark_id']}/verify",
        json={"evidence_ref": "evidence/too-late.json"},
    )
    assert blocked_benchmark.status_code == 409
    assert client.get(
        f"/ml-lab/benchmarks?artifact_id={artifact.json()['artifact_id']}"
    ).json()["items"][0]["verification_status"] == "reported"
