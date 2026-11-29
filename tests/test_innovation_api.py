from fastapi.testclient import TestClient

from client_helpers import authenticated_client
from mrhub.main import create_app


def test_innovation_experiment_prototype_benchmark_and_adoption_lifecycle():
    client = authenticated_client()
    idea_response = client.post("/innovation/ideas", json={
        "title": "Evidence-first experiment workspace",
        "problem_statement": "Small engineering teams struggle to reproduce prototype results.",
        "concept": "A versioned experiment record linking hypotheses, configurations, artifacts and measured outcomes.",
        "domains": ["research", "developer-tools"],
        "novelty_claim": "Potential workflow combination; novelty not established.",
    })
    assert idea_response.status_code == 201, idea_response.text
    idea = idea_response.json()
    idea_id = idea["idea_id"]

    experiment_response = client.post("/innovation/experiments", json={
        "idea_id": idea_id,
        "hypothesis": "Recording configuration digests and seeds improves reproducibility.",
        "protocol": "Run the same bounded evaluation with a fixed configuration and seed.",
        "acceptance_criteria": "The recorded run can be independently repeated with matching inputs.",
        "config_sha256": "a" * 64,
        "random_seed": 42,
    })
    assert experiment_response.status_code == 201, experiment_response.text
    experiment_id = experiment_response.json()["experiment_id"]

    completed = client.post(f"/innovation/experiments/{experiment_id}/complete", json={
        "result_summary": "The experiment protocol completed; this is a recorded result, not independent verification.",
        "result_evidence_ref": "evidence/experiment-run-001.json",
        "succeeded": True,
    })
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"

    prototype_response = client.post("/innovation/prototypes", json={
        "idea_id": idea_id,
        "experiment_id": experiment_id,
        "name": "Experiment workspace prototype",
        "version": "0.1.0",
        "artifact_ref": "artifacts/prototype-001.tar",
        "artifact_sha256": "b" * 64,
        "isolation_notes": "Metadata-only record; artifact is not executed by this service.",
    })
    assert prototype_response.status_code == 201, prototype_response.text
    prototype_id = prototype_response.json()["prototype_id"]
    assert prototype_response.json()["lifecycle_status"] == "isolated"

    benchmark_response = client.post("/innovation/benchmarks", json={
        "idea_id": idea_id,
        "prototype_id": prototype_id,
        "metric_name": "repeatability_rate",
        "baseline_value": 0.5,
        "observed_value": 0.9,
        "unit": "ratio",
        "sample_size": 20,
        "evaluator_version": "repeatability-check-v1",
        "config_sha256": "c" * 64,
        "evidence_ref": "evidence/benchmark-001.json",
    })
    assert benchmark_response.status_code == 201, benchmark_response.text
    benchmark_id = benchmark_response.json()["benchmark_id"]
    assert benchmark_response.json()["verification_status"] == "reported"

    accepted_before_verification = client.post(f"/innovation/prototypes/{prototype_id}/accept")
    assert accepted_before_verification.status_code == 409

    verified = client.post(f"/innovation/benchmarks/{benchmark_id}/verify", json={
        "verification_evidence_ref": "evidence/review-001.json",
    })
    assert verified.status_code == 200
    assert verified.json()["verification_status"] == "verified"
    assert verified.json()["verification_evidence_ref"] == "evidence/review-001.json"

    accepted = client.post(f"/innovation/prototypes/{prototype_id}/accept")
    assert accepted.status_code == 200
    assert accepted.json()["lifecycle_status"] == "accepted"

    adoption = client.post("/innovation/adoptions", json={
        "idea_id": idea_id,
        "rationale": "The validated prototype meets the recorded acceptance criteria.",
        "rollback_plan": "Disable the feature flag and restore the prior stable implementation.",
        "adr_ref": "docs/architecture/decisions/ADR-XXXX.md",
        "acceptance_evidence_ref": "evidence/acceptance-001.json",
    })
    assert adoption.status_code == 201, adoption.text
    decision_id = adoption.json()["decision_id"]
    approved = client.post(f"/innovation/adoptions/{decision_id}/decide", json={"approved": True})
    assert approved.status_code == 200
    assert approved.json()["decision"] == "approved"

    premature_prior_art = client.patch(
        f"/innovation/ideas/{idea_id}/prior-art", json={"status": "reviewed"}
    )
    assert premature_prior_art.status_code == 409

    record = client.post("/innovation/records", json={
        "idea_id": idea_id,
        "record_type": "prior_art_review",
        "content": "Reviewed sources A and B on 2026-11-29; scope and limitations recorded. No legal novelty conclusion is asserted.",
        "evidence_ref": "evidence/prior-art-review.md",
    })
    assert record.status_code == 201
    assert len(record.json()["content_sha256"]) == 64

    prior_art = client.patch(f"/innovation/ideas/{idea_id}/prior-art", json={"status": "reviewed"})
    assert prior_art.status_code == 200
    assert prior_art.json()["prior_art_status"] == "reviewed"

    listed = client.get("/innovation/ideas")
    assert listed.status_code == 200
    assert listed.json()["items"][0]["lifecycle_status"] == "adopted"


def test_innovation_rejects_unsafe_artifact_references_and_unverified_adoption():
    client = authenticated_client()
    idea = client.post("/innovation/ideas", json={
        "title": "Safe prototype handling",
        "problem_statement": "Prototype artifacts must not escape their workspace.",
        "concept": "Store artifact references and checksums without executing them.",
        "domains": ["security"],
    })
    assert idea.status_code == 201
    idea_id = idea.json()["idea_id"]

    unsafe = client.post("/innovation/prototypes", json={
        "idea_id": idea_id, "name": "Unsafe", "version": "0.1",
        "artifact_ref": "../outside.bin", "artifact_sha256": "d" * 64,
        "isolation_notes": "Should be rejected.",
    })
    assert unsafe.status_code == 422

    no_experiment = client.post("/innovation/prototypes", json={
        "idea_id": idea_id, "name": "Unproven", "version": "0.1",
        "artifact_ref": "artifacts/unproven.bin", "artifact_sha256": "d" * 64,
        "isolation_notes": "No experiment or benchmark exists.",
    })
    assert no_experiment.status_code == 201
    adoption = client.post("/innovation/adoptions", json={
        "idea_id": idea_id, "rationale": "Premature", "rollback_plan": "Rollback",
        "adr_ref": "ADR-0000", "acceptance_evidence_ref": "evidence/missing",
    })
    assert adoption.status_code == 409


def test_innovation_api_requires_authentication():
    client = TestClient(create_app())
    assert client.get("/innovation/ideas").status_code in (401, 403)


def test_v62_creates_owner_scoped_innovation_tables(tmp_path):
    import sqlite3
    from mrhub.infrastructure.database import TaskRepository
    from mrhub.infrastructure.migrations import MIGRATIONS

    database_path = tmp_path / "innovation.sqlite3"
    TaskRepository(database_path).initialize()
    connection = sqlite3.connect(database_path)
    try:
        version = connection.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0]
        assert version == 62
        tables = {
            row[0] for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        assert {
            "innovation_ideas", "innovation_experiments", "innovation_prototypes",
            "innovation_benchmarks", "innovation_adoption_decisions",
            "innovation_invention_records",
        } <= tables
        columns = {
            row[1] for row in connection.execute("PRAGMA table_info(innovation_benchmarks)")
        }
        assert "verification_evidence_ref" in columns
        assert MIGRATIONS[-1].version == 62
    finally:
        connection.close()



def test_innovation_repository_is_strictly_owner_scoped(tmp_path):
    import sqlite3

    import pytest

    from mrhub.innovation.repository import InnovationNotFound, InnovationRepository
    from mrhub.infrastructure.database import TaskRepository

    database_path = tmp_path / "innovation-owner-scope.sqlite3"
    TaskRepository(database_path).initialize()
    connection = sqlite3.connect(database_path)
    try:
        for user_id, username in (
            ("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "innovation-a@example.test"),
            ("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "innovation-b@example.test"),
        ):
            connection.execute(
                """INSERT INTO auth_users
                   (user_id, username, salt, password_hash, created_at)
                   VALUES (?, ?, 'salt', 'hash', '2026-11-29T00:00:00+00:00')""",
                (user_id, username),
            )
        connection.commit()
    finally:
        connection.close()

    repository = InnovationRepository(database_path)
    idea = repository.create_idea(
        owner_user_id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
        title="Private research idea",
        problem_statement="Owner-scoped data must remain isolated.",
        concept="Queries always bind the authenticated owner identifier.",
        domains=["security"],
    )
    with pytest.raises(InnovationNotFound):
        repository.get_idea(
            owner_user_id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
            idea_id=str(idea["idea_id"]),
        )
    with pytest.raises(InnovationNotFound):
        repository.create_experiment(
            owner_user_id="innovation-owner-b",
            idea_id=str(idea["idea_id"]),
            hypothesis="Cross-owner access should fail.",
            protocol="No experiment is run.",
            acceptance_criteria="The request is rejected.",
            config_sha256="e" * 64,
            random_seed=1,
        )
