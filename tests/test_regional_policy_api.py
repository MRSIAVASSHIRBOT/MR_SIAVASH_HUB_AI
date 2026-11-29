import json
import secrets
import sqlite3

import pytest
from fastapi.testclient import TestClient

from client_helpers import authenticated_client
from mrhub.config import get_settings
from mrhub.infrastructure.database import TaskRepository
from mrhub.main import create_app
from mrhub.security.auth import _password_digest


def policy_payload(**overrides):
    payload = {
        "region_id": "region-west",
        "policy_version": "v1",
        "jurisdictions": [
            {
                "jurisdiction_id": "AZ",
                "allowed_purposes": ["public-content-summary"],
                "allowed_data_classifications": ["public"],
                "allowed_providers": ["local-provider"],
                "allowed_models": ["safe-model-v1"],
                "max_retention_days": 30,
                "delete_on_expiry": True,
                "allowed_storage_regions": ["region-west"],
                "allowed_processing_regions": ["region-west"],
                "cross_border_transfer_allowed": False,
                "allowed_transfer_jurisdictions": [],
                "obligation_evidence_refs": ["evidence:privacy-review-1"],
            }
        ],
    }
    payload.update(overrides)
    return payload


def test_regional_policy_api_requires_authentication(tmp_path, monkeypatch):
    monkeypatch.setenv("MRH_DATABASE_PATH", str(tmp_path / "regional-policy-api.sqlite3"))
    get_settings.cache_clear()
    response = TestClient(create_app()).post(
        "/regional-policies", json=policy_payload()
    )
    assert response.status_code in (401, 403)
    get_settings.cache_clear()


def test_regional_policy_api_create_list_get_and_audit():
    client = authenticated_client()
    created = client.post("/regional-policies", json=policy_payload())
    assert created.status_code == 201
    record = created.json()
    assert record["status"] == "draft"
    assert record["jurisdictions"][0]["jurisdiction_id"] == "AZ"

    listed = client.get("/regional-policies")
    assert listed.status_code == 200
    assert listed.json()["count"] == 1
    assert listed.json()["profiles"][0]["profile_id"] == record["profile_id"]

    fetched = client.get(f"/regional-policies/{record['profile_id']}")
    assert fetched.status_code == 200
    assert fetched.json()["policy_fingerprint"] == record["policy_fingerprint"]

    with sqlite3.connect(get_settings().database_path) as connection:
        events = connection.execute(
            """SELECT event_type, outcome, subject_type, subject_id, actor_id
               FROM audit_events
               WHERE subject_type = 'regional_policy_profile' AND subject_id = ?""",
            (record["profile_id"],),
        ).fetchall()
    assert events == [
        (
            "regional_policy.draft_created",
            "draft",
            "regional_policy_profile",
            record["profile_id"],
            record["owner_user_id"],
        )
    ]
    with sqlite3.connect(get_settings().database_path) as connection:
        metadata_json = connection.execute(
            "SELECT metadata_json FROM audit_events WHERE subject_id = ?",
            (record["profile_id"],),
        ).fetchone()[0]
    assert json.loads(metadata_json) == {"jurisdiction_count": 1}


def test_regional_policy_api_is_owner_scoped():
    client = authenticated_client()
    created = client.post("/regional-policies", json=policy_payload())
    record = created.json()

    password = "second-owner-test-password-2026"
    salt = secrets.token_bytes(16)
    TaskRepository(get_settings().database_path).create_auth_user(
        "second-owner",
        "second-owner",
        salt.hex(),
        _password_digest(password, salt).hex(),
    )
    login = client.post(
        "/auth/login",
        json={"username": "second-owner", "password": password},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    assert client.get("/regional-policies", headers=headers).json() == {
        "profiles": [],
        "count": 0,
    }
    assert client.get(
        f"/regional-policies/{record['profile_id']}", headers=headers
    ).status_code == 404


def test_regional_policy_api_rejects_duplicate_versions_and_invalid_policy():
    client = authenticated_client()
    assert client.post("/regional-policies", json=policy_payload()).status_code == 201
    duplicate = client.post("/regional-policies", json=policy_payload())
    assert duplicate.status_code == 409

    invalid = client.post(
        "/regional-policies",
        json=policy_payload(jurisdictions=[]),
    )
    assert invalid.status_code == 422


def test_regional_policy_api_rolls_back_profile_when_audit_write_fails(monkeypatch):
    client = authenticated_client()

    def fail_audit_write(connection, event):
        raise RuntimeError("simulated audit storage failure")

    monkeypatch.setattr(
        TaskRepository, "_insert_audit_event", staticmethod(fail_audit_write)
    )
    with pytest.raises(RuntimeError, match="simulated audit storage failure"):
        client.post("/regional-policies", json=policy_payload())

    with sqlite3.connect(get_settings().database_path) as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM regional_policy_profiles"
        ).fetchone()[0]
    assert count == 0
