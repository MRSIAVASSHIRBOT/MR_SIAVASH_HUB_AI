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
    assert "devices:read" in all_scopes
    assert "devices:run" in all_scopes
    assert len(all_scopes) == 19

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


def test_agent_scopes_are_independent_and_not_defaulted():
    from mrhub.api.routes.telegram_integration import DEFAULT_SCOPES, TelegramScope

    assert "agents:read" in TelegramPairingRepository.ALLOWED_SCOPES
    assert "agents:run" in TelegramPairingRepository.ALLOWED_SCOPES
    assert "agents:read" in TelegramScope.__args__
    assert "agents:run" in TelegramScope.__args__
    assert "agents:read" not in DEFAULT_SCOPES
    assert "agents:run" not in DEFAULT_SCOPES


def test_agent_run_request_is_strictly_bounded():
    with pytest.raises(ValidationError):
        telegram_routes.TelegramAgentRunRequest(goal="x" * 1001)
    defaults = telegram_routes.TelegramAgentRunRequest(goal="review")
    assert defaults.include_memory is False
    assert defaults.include_knowledge is False
    with pytest.raises(ValidationError):
        telegram_routes.TelegramAgentRunRequest(goal="review", include_memory="true")
    with pytest.raises(ValidationError):
        telegram_routes.TelegramAgentRunRequest(
            goal="review", max_runtime_seconds=31
        )
    with pytest.raises(ValidationError):
        telegram_routes.TelegramAgentRunRequest(
            goal="review", max_total_output_tokens=1537
        )
    with pytest.raises(ValidationError):
        telegram_routes.TelegramAgentRunRequest(
            goal="review", execute_task=True
        )


def test_agent_catalog_exposes_only_frozen_profile_metadata():
    from mrhub.agents.registry import build_default_agent_registry
    from mrhub.integrations.telegram_pairing import TelegramClientIdentity

    registry = build_default_agent_registry()
    request = SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace(agent_registry=registry))
    )
    response = Response()
    identity = TelegramClientIdentity(
        owner_user_id="owner-1",
        client_id=str(uuid4()),
        telegram_user_id=123456,
        label="EL_AI",
        scopes=frozenset({"agents:read"}),
    )

    result = telegram_routes.list_telegram_agents(request, response, identity)

    assert result.contract_version == "telegram_agent_registry.v1"
    assert result.count == len(result.agents)
    assert result.instructions_exposed is False
    assert result.execution_authorized is False
    assert all(not hasattr(item, "instructions") for item in result.agents)
    assert response.headers["Cache-Control"] == "private, no-store"


def test_agent_run_uses_only_local_inference_and_text_echo(monkeypatch, tmp_path):
    from mrhub.agents.registry import build_default_agent_registry
    from mrhub.integrations.telegram_pairing import TelegramClientIdentity

    captured = {"audit": [], "context": {}, "tools": None, "model": {}}

    class FakeAssembler:
        def __init__(self, _database_path):
            pass

        def assemble(self, owner_user_id, **kwargs):
            captured["context"] = {"owner": owner_user_id, **kwargs}
            return {
                "passages": [{
                    "reference": "memory://entries/12345678-1234-4234-8234-123456789abc",
                    "trust_classification": "owner_authored_unverified",
                    "content": "private context must not be copied into response",
                }],
                "passage_count": 1,
            }

    class FakeModelRouter:
        def select(self, request):
            captured["model"]["request"] = request
            return SimpleNamespace(provider="ollama", model="llama-local")

    class FakeToolRegistry:
        def scoped(self, names):
            captured["tools"] = set(names)
            return self

    class FakeOrchestrator:
        def __init__(self, model_router, tool_registry, agent_registry):
            captured["orchestrator"] = {
                "tools": tool_registry,
                "registry": agent_registry,
            }

        def run(self, loop_request, **kwargs):
            captured["loop_request"] = loop_request
            captured["permissions"] = kwargs["permission_provider"]()
            return {
                "status": "completed",
                "answer": "پاسخ آزمایشی",
                "error_code": None,
                "selected_provider": {
                    "provider": "ollama",
                    "model": "llama-local",
                },
                "turns": 2,
                "tool_calls": 1,
                "resource_usage": {"delegations": 1},
                "trace": [{"private": "must not be returned"}],
            }

    class FakeAudit:
        def __init__(self, _repository):
            pass

        def record(self, **kwargs):
            captured["audit"].append(kwargs)

    def fake_build_tool_registry(**kwargs):
        captured["tool_build"] = kwargs
        return FakeToolRegistry()

    def fake_build_model_router(**kwargs):
        captured["model"] = kwargs
        return FakeModelRouter()

    monkeypatch.setattr(telegram_routes, "get_settings", lambda: SimpleNamespace(database_path=tmp_path / "hub.db"))
    monkeypatch.setattr(telegram_routes, "AgentContextAssembler", FakeAssembler)
    monkeypatch.setattr(telegram_routes, "build_model_router", fake_build_model_router)
    monkeypatch.setattr(telegram_routes, "build_tool_registry", fake_build_tool_registry)
    monkeypatch.setattr(telegram_routes, "AgentOrchestrator", FakeOrchestrator)
    monkeypatch.setattr(telegram_routes, "_tasks_repository", lambda: object())
    monkeypatch.setattr(telegram_routes, "AuditLogger", FakeAudit)

    request = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(agent_registry=build_default_agent_registry())
        )
    )
    response = Response()
    identity = TelegramClientIdentity(
        owner_user_id="owner-private",
        client_id=str(uuid4()),
        telegram_user_id=123456,
        label="EL_AI",
        scopes=frozenset({"agents:run", "context:assemble"}),
    )

    result = telegram_routes.run_telegram_agent(
        telegram_routes.TelegramAgentRunRequest(
            goal="بررسی معماری",
            include_memory=True,
            include_knowledge=True,
            max_turns=2,
            max_runtime_seconds=12,
        ),
        identity,
        request,
        response,
    )

    assert captured["model"]["provider_mode"] == "local"
    assert captured["model"]["include_stub"] is False
    assert captured["tools"] == {"text.echo"}
    assert captured["permissions"] == frozenset()
    assert captured["loop_request"].max_turns == 2
    assert captured["loop_request"].max_runtime_seconds == 12
    assert captured["loop_request"].max_tool_calls == 1
    assert captured["context"]["owner"] == "owner-private"
    assert result.answer == "پاسخ آزمایشی"
    assert result.permitted_tools == ["text.echo"]
    assert result.external_side_effects_performed is False
    assert result.context_sources[0].reference.startswith("memory://")
    assert not hasattr(result, "trace")
    assert "private context" not in str(result.model_dump())
    assert response.headers["Cache-Control"] == "private, no-store"
    assert captured["audit"][0]["actor_type"] == "telegram_client"
    assert captured["audit"][0]["actor_id"] == identity.client_id
    assert "بررسی معماری" not in str(captured["audit"][0]["metadata"])



def test_agent_run_requires_context_scope_before_provider_selection_or_retrieval(
    monkeypatch, tmp_path
):
    from mrhub.agents.registry import build_default_agent_registry
    from mrhub.integrations.telegram_pairing import TelegramClientIdentity

    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=tmp_path / "hub.db"),
    )
    monkeypatch.setattr(
        telegram_routes,
        "build_model_router",
        lambda **_kwargs: pytest.fail("Scope denial must happen before provider selection"),
    )
    request = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(agent_registry=build_default_agent_registry())
        )
    )
    identity = TelegramClientIdentity(
        owner_user_id="owner-private",
        client_id=str(uuid4()),
        telegram_user_id=123456,
        label="EL_AI",
        scopes=frozenset({"agents:run"}),
    )

    with pytest.raises(HTTPException) as error:
        telegram_routes.run_telegram_agent(
            telegram_routes.TelegramAgentRunRequest(
                goal="review",
                include_memory=True,
                include_knowledge=False,
            ),
            identity,
            request,
            Response(),
        )

    assert error.value.status_code == 403
    assert "context:assemble" in error.value.detail


def test_agent_run_fails_closed_when_local_inference_is_unavailable(monkeypatch):
    from mrhub.agents.registry import build_default_agent_registry
    from mrhub.integrations.telegram_pairing import TelegramClientIdentity

    class UnavailableModelRouter:
        def select(self, _request):
            raise LookupError("provider unavailable")

    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=Path("unused.db")),
    )
    monkeypatch.setattr(
        telegram_routes,
        "build_model_router",
        lambda **_kwargs: UnavailableModelRouter(),
    )
    request = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(agent_registry=build_default_agent_registry())
        )
    )
    identity = TelegramClientIdentity(
        owner_user_id="owner-private",
        client_id=str(uuid4()),
        telegram_user_id=123456,
        label="EL_AI",
        scopes=frozenset({"agents:run"}),
    )

    with pytest.raises(HTTPException) as error:
        telegram_routes.run_telegram_agent(
            telegram_routes.TelegramAgentRunRequest(goal="review"),
            identity,
            request,
            Response(),
        )
    assert error.value.status_code == 503
    assert "no remote provider fallback" in str(error.value.detail)
