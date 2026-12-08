"""Read-only, explicitly scoped Telegram model catalogue tests."""

from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException, Response

from mrhub.api.routes import telegram_integration as telegram_routes
from mrhub.integrations.telegram_pairing import TelegramPairingRepository


def _descriptor(
    provider: str = "ollama",
    model: str = "small-text",
    *,
    local: bool = True,
    available: bool = True,
) -> SimpleNamespace:
    return SimpleNamespace(
        provider=provider,
        model=model,
        capability=SimpleNamespace(
            text=True,
            vision=False,
            audio=False,
            tool_calling=False,
        ),
        local=local,
        priority=10,
        available=available,
    )


def test_telegram_model_catalog_returns_only_bounded_non_secret_descriptors(monkeypatch):
    descriptors = [
        _descriptor(),
        _descriptor("moonshot", "kimi-small", local=False),
    ]

    class FakeRegistry:
        def catalog(self):
            return descriptors

    class FakeRouter:
        registry = FakeRegistry()

        def select(self, *_args, **_kwargs):
            raise AssertionError("Catalogue listing must not select a model")

        def generate(self, *_args, **_kwargs):
            raise AssertionError("Catalogue listing must not start inference")

    monkeypatch.setattr(
        telegram_routes,
        "build_model_router",
        lambda **kwargs: (
            FakeRouter()
            if kwargs == {"include_stub": False}
            else (_ for _ in ()).throw(AssertionError("Unexpected router configuration"))
        ),
    )
    response = Response()
    result = telegram_routes.list_telegram_models(
        response,
        SimpleNamespace(owner_user_id="owner-1", client_id=str(uuid4())),
    )

    assert result.contract_version == "telegram_model_catalog.v1"
    assert result.count == 2
    assert [item.provider for item in result.models] == ["ollama", "moonshot"]
    assert result.models[0].capabilities.text is True
    assert result.models[0].capabilities.vision is False
    assert result.models[0].local is True
    assert result.models[1].local is False
    assert result.health_probes_performed is False
    assert result.inference_started is False
    assert result.selection_changed is False
    assert response.headers["Cache-Control"] == "private, no-store"
    assert response.headers["Pragma"] == "no-cache"
    serialized = result.model_dump_json()
    assert "api_key" not in serialized
    assert "secret" not in serialized
    assert "Authorization" not in serialized


def test_telegram_model_catalog_rejects_more_than_fifty_descriptors(monkeypatch):
    descriptors = [_descriptor(model=f"model-{index}") for index in range(51)]

    class FakeRegistry:
        def catalog(self):
            return descriptors

    class FakeRouter:
        registry = FakeRegistry()

    monkeypatch.setattr(
        telegram_routes,
        "build_model_router",
        lambda **_kwargs: FakeRouter(),
    )

    with pytest.raises(HTTPException) as error:
        telegram_routes.list_telegram_models(
            Response(),
            SimpleNamespace(owner_user_id="owner-1", client_id=str(uuid4())),
        )

    assert error.value.status_code == 503
    assert error.value.detail == "Model catalog exceeds the supported response limit"


def test_models_read_is_an_independent_opt_in_pairing_scope():
    from mrhub.api.routes.telegram_integration import (
        ClientScopesUpdateRequest,
        PairingChallengeRequest,
        TelegramScope,
    )

    assert "models:read" in TelegramScope.__args__
    assert "models:read" in TelegramPairingRepository.ALLOWED_SCOPES
    assert "models:read" not in telegram_routes.DEFAULT_SCOPES

    default = PairingChallengeRequest(
        telegram_user_id=123456789,
        client_id=uuid4(),
        label="default scope remains minimal",
    )
    assert default.scopes == ["status:read"]

    scopes = [
        "status:read",
        "tools:read",
        "models:read",
        "devices:read",
        "devices:run",
        "tasks:read",
        "tasks:result",
        "tasks:create",
        "tasks:cancel",
        "tasks:manage",
        "memory:search",
        "memory:write",
        "context:assemble",
        "video:read",
        "video:analyze",
        "video:render",
        "video:cancel",
    ]
    challenge = PairingChallengeRequest(
        telegram_user_id=123456789,
        client_id=uuid4(),
        label="all explicit read/write scopes",
        scopes=scopes,
    )
    update = ClientScopesUpdateRequest(scopes=scopes)

    assert "models:read" in challenge.scopes
    assert "devices:read" in challenge.scopes
    assert "devices:run" in challenge.scopes
    assert "devices:read" in update.scopes
    assert "devices:run" in update.scopes
    assert "models:read" not in TelegramPairingRepository.ALLOWED_SCOPES - {"models:read"}


def test_telegram_model_catalog_openapi_contract_is_read_only():
    from mrhub.main import create_app

    operation = create_app().openapi()["paths"]["/integrations/telegram/models"]["get"]
    response = operation["responses"]["200"]["content"]["application/json"]["schema"]
    assert response["$ref"].endswith("/TelegramModelCatalogResponse")
    assert operation["parameters"]
    assert any(item["name"] == "X-Telegram-User-Id" for item in operation["parameters"])
