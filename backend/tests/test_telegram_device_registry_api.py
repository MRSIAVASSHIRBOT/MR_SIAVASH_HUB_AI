"""Telegram-facing, owner-scoped EL_AGENT device registry and task tests."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException, Response

from mrhub.api.routes import telegram_integration as telegram_routes


def _identity():
    return SimpleNamespace(
        owner_user_id="owner-1",
        client_id=str(uuid4()),
        telegram_user_id=123456,
        scopes=frozenset({"devices:read", "devices:run"}),
    )


def _device(*, platform="windows", scopes=None):
    return {
        "device_id": str(uuid4()),
        "platform": platform,
        "label": "Owner workstation",
        "agent_version": "1.2.3",
        "os_version": "Windows",
        "advertised_capabilities": ["app.launch"],
        "granted_scopes": scopes or ["device.heartbeat", "app.launch"],
        "status": "active",
        "created_at": datetime.now(UTC).isoformat(),
        "last_seen_at": datetime.now(UTC).isoformat(),
        "revoked_at": None,
        "runtime_state": "ready",
        "app_uptime_seconds": 120,
        "last_task_id": None,
        "access_token": "must-never-be-returned",
        "refresh_token": "must-never-be-returned",
    }


def test_device_registry_requires_separate_owner_grant(monkeypatch, tmp_path):
    monkeypatch.setattr(
        telegram_routes,
        "_active_telegram_owner_permissions",
        lambda _owner: frozenset(),
    )
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=tmp_path / "hub.sqlite3"),
    )

    with pytest.raises(HTTPException) as error:
        telegram_routes.list_telegram_devices(Response(), _identity())

    assert error.value.status_code == 403
    assert "device.registry.read" in error.value.detail


def test_device_registry_returns_only_bounded_owner_metadata(monkeypatch, tmp_path):
    device = _device()

    class FakeDeviceRepository:
        def __init__(self, _path):
            pass

        def list_devices(self, owner_user_id):
            assert owner_user_id == "owner-1"
            return [device]

    monkeypatch.setattr(
        telegram_routes,
        "_active_telegram_owner_permissions",
        lambda _owner: frozenset({"device.registry.read"}),
    )
    monkeypatch.setattr(telegram_routes, "DevicePairingRepository", FakeDeviceRepository)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=tmp_path / "hub.sqlite3"),
    )
    response = Response()

    result = telegram_routes.list_telegram_devices(response, _identity())

    assert result.contract_version == "telegram_device_registry.v1"
    assert result.count == 1
    assert result.devices[0].device_id == device["device_id"]
    assert result.devices[0].granted_scopes == ["device.heartbeat", "app.launch"]
    assert response.headers["Cache-Control"] == "private, no-store"
    serialized = result.model_dump_json()
    assert "access_token" not in serialized
    assert "refresh_token" not in serialized
    assert "os_version" not in serialized
    assert "last_task_id" not in serialized


@pytest.mark.parametrize(("created", "expected_status"), [(True, 201), (False, 200)])
def test_telegram_device_app_launch_is_allowlisted_idempotent_and_owner_granted(
    monkeypatch, tmp_path, created, expected_status
):
    device = _device()
    captured = {}

    class FakeDeviceRepository:
        def __init__(self, _path):
            pass

        def list_devices(self, owner_user_id):
            assert owner_user_id == "owner-1"
            return [device]

    class FakeTaskRepository:
        def __init__(self, _path):
            pass

        def create(self, **kwargs):
            captured.update(kwargs)
            now = datetime.now(UTC)
            return ({
                "task_id": str(uuid4()),
                "device_id": kwargs["device_id"],
                "action": "app.launch",
                "app": kwargs["app"],
                "status": "queued",
                "scheduled_at": (kwargs["scheduled_at"] or now).isoformat(),
                "expires_at": (now + timedelta(seconds=kwargs["expires_in_seconds"])).isoformat(),
                "outcome_verified": None,
            }, created)

    class FakePolicyEngine:
        def evaluate(self, action):
            captured["policy_action"] = action
            return SimpleNamespace(decision=telegram_routes.PolicyDecision.ALLOW)

    class FakeAuditLogger:
        def __init__(self, _repository):
            pass

        def record(self, **kwargs):
            captured["audit"] = kwargs

    monkeypatch.setattr(
        telegram_routes,
        "_active_telegram_owner_permissions",
        lambda _owner: frozenset({"device.registry.read", "device.app_launch"}),
    )
    monkeypatch.setattr(telegram_routes, "DevicePairingRepository", FakeDeviceRepository)
    monkeypatch.setattr(telegram_routes, "DeviceTaskRepository", FakeTaskRepository)
    monkeypatch.setattr(telegram_routes, "PolicyEngine", FakePolicyEngine)
    monkeypatch.setattr(telegram_routes, "AuditLogger", FakeAuditLogger)
    monkeypatch.setattr(telegram_routes, "_tasks_repository", lambda: object())
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=tmp_path / "hub.sqlite3"),
    )

    response = Response(status_code=201)
    request = telegram_routes.TelegramDeviceAppLaunchRequest(
        app="calculator",
        idempotency_key=uuid4(),
    )
    result = telegram_routes.submit_telegram_device_app_launch(
        device_id=UUID(device["device_id"]),
        payload=request,
        identity=_identity(),
        response=response,
    )

    assert result.contract_version == "telegram_device_task.v1"
    assert result.task.app == "calculator"
    assert result.task.status == "queued"
    assert result.idempotent_replay is (not created)
    assert response.status_code == expected_status
    assert captured["action"] == "app.launch"
    assert captured["owner_confirmed"] is False
    assert captured["required_owner_permissions"] == frozenset({
        "device.registry.read", "device.app_launch"
    })
    assert response.headers["Cache-Control"] == "private, no-store"
    assert captured["audit"]["actor_type"] == "telegram_client"


def test_telegram_device_app_launch_rejects_platform_unsupported_app(monkeypatch, tmp_path):
    device = _device(platform="android")

    class FakeDeviceRepository:
        def __init__(self, _path):
            pass

        def list_devices(self, _owner_user_id):
            return [device]

    monkeypatch.setattr(
        telegram_routes,
        "_active_telegram_owner_permissions",
        lambda _owner: frozenset({"device.registry.read", "device.app_launch"}),
    )
    monkeypatch.setattr(telegram_routes, "DevicePairingRepository", FakeDeviceRepository)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=tmp_path / "hub.sqlite3"),
    )

    with pytest.raises(HTTPException) as error:
        telegram_routes.submit_telegram_device_app_launch(
            device_id=UUID(device["device_id"]),
            payload=telegram_routes.TelegramDeviceAppLaunchRequest(
                app="notepad",
                idempotency_key=uuid4(),
            ),
            identity=_identity(),
            response=Response(),
        )

    assert error.value.status_code == 422
    assert "not supported" in error.value.detail


def test_telegram_device_routes_are_registered_with_explicit_scopes():
    from mrhub.main import create_app

    paths = create_app().openapi()["paths"]
    assert "/integrations/telegram/devices" in paths
    assert "/integrations/telegram/devices/{device_id}/app-launch" in paths
    assert "/integrations/telegram/devices/{device_id}/tasks/{task_id}" in paths
