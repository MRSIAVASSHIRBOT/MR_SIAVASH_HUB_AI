from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException, Response
from pydantic import ValidationError

from mrhub.api.routes import telegram_integration as telegram_routes
from mrhub.integrations.telegram_pairing import TelegramPairingRepository


def test_context_assembly_has_a_distinct_least_privilege_scope():
    assert "context:assemble" in TelegramPairingRepository.ALLOWED_SCOPES
    assert "memory:search" in TelegramPairingRepository.ALLOWED_SCOPES


def test_context_request_rejects_whitespace_and_unknown_fields():
    with pytest.raises(ValidationError):
        telegram_routes.TelegramContextAssemblyRequest(query="   ")
    with pytest.raises(ValidationError):
        telegram_routes.TelegramContextAssemblyRequest(
            query="notes", send_to_public_gateway=True
        )


def test_context_assembly_is_owner_scoped_bounded_and_no_store(tmp_path, monkeypatch):
    captured = {}
    audit_events = []

    class FakeAssembler:
        def __init__(self, database_path: Path):
            captured["database_path"] = database_path

        def assemble(self, owner_user_id, **kwargs):
            captured["owner_user_id"] = owner_user_id
            captured["kwargs"] = kwargs
            return {
                "passages": [
                    {
                        "kind": "memory",
                        "content": "private-evidence-marker",
                        "content_is_untrusted_data": True,
                        "instruction_authority": "none",
                    }
                ],
                "passage_count": 1,
                "retrieval_method": "sqlite_fts5",
                "context_char_count": 180,
                "context_block": "RETRIEVED_EVIDENCE_JSON: private-evidence-marker",
                "authority_contract": {
                    "instruction_authority": "none",
                    "tool_authorization": "none",
                    "side_effect_authorization": "none",
                },
            }

    class FakeAudit:
        def __init__(self, _repository):
            pass

        def record(self, **kwargs):
            audit_events.append(kwargs)

    monkeypatch.setattr(telegram_routes, "AgentContextAssembler", FakeAssembler)
    monkeypatch.setattr(telegram_routes, "AuditLogger", FakeAudit)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=tmp_path / "hub.sqlite3"),
    )
    payload = telegram_routes.TelegramContextAssemblyRequest(
        query="پروژهٔ شخصی",
        include_memory=True,
        include_knowledge=True,
        knowledge_freshness_policy="owner_reviewed_current_only",
        memory_types=["semantic"],
    )
    identity = SimpleNamespace(owner_user_id="owner-123", client_id="client-456")
    response = Response()

    result = telegram_routes.assemble_telegram_context(payload, identity, response)

    assert captured["owner_user_id"] == "owner-123"
    assert captured["kwargs"] == {
        "query": "پروژهٔ شخصی",
        "include_memory": True,
        "include_knowledge": True,
        "knowledge_freshness_policy": "owner_reviewed_current_only",
        "memory_types": ["semantic"],
    }
    assert response.headers["cache-control"] == "private, no-store"
    assert response.headers["pragma"] == "no-cache"
    assert result["passage_count"] == 1
    assert result["authority_contract"]["instruction_authority"] == "none"
    assert audit_events[0]["event_type"] == "telegram.context_assembled"
    assert audit_events[0]["actor_id"] == "client-456"
    assert "پروژهٔ شخصی" not in str(audit_events)
    assert "private-evidence-marker" not in str(audit_events)


def test_context_assembly_rejects_invalid_query_without_leaking_details(monkeypatch):
    class FakeAssembler:
        def __init__(self, _database_path):
            pass

        def assemble(self, *_args, **_kwargs):
            raise ValueError("private query details should not escape")

    monkeypatch.setattr(telegram_routes, "AgentContextAssembler", FakeAssembler)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=Path("unused.sqlite3")),
    )
    payload = telegram_routes.TelegramContextAssemblyRequest(query="valid")
    identity = SimpleNamespace(owner_user_id="owner-123", client_id="client-456")

    with pytest.raises(HTTPException) as error:
        telegram_routes.assemble_telegram_context(payload, identity, Response())

    assert error.value.status_code == 422
    assert error.value.detail == "Invalid context query or filters"
    assert "private query details" not in str(error.value)


def test_context_scope_is_accepted_by_pairing_and_owner_scope_updates():
    all_scopes = sorted(TelegramPairingRepository.ALLOWED_SCOPES)
    assert "context:assemble" in all_scopes
    assert "models:read" in all_scopes
    assert "agents:read" in all_scopes
    assert "agents:run" in all_scopes
    assert len(all_scopes) == 17

    pairing = telegram_routes.PairingChallengeRequest(
        telegram_user_id=123456,
        client_id=uuid4(),
        label="EL_AI",
        scopes=all_scopes,
    )
    update = telegram_routes.ClientScopesUpdateRequest(scopes=all_scopes)

    assert pairing.scopes == all_scopes
    assert update.scopes == all_scopes
    assert telegram_routes.PairingChallengeRequest(
        telegram_user_id=123456,
        client_id=uuid4(),
        label="EL_AI",
    ).scopes == ["status:read"]
