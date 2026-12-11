import sqlite3
from uuid import uuid4

from fastapi.testclient import TestClient

from mrhub.config import get_settings
from mrhub.infrastructure.database import TaskRepository
from mrhub.main import create_app
from mrhub.security.audit import AuditLogger
from mrhub.security.tool_permissions import ToolPermissionService


def _owner_client(tmp_path, monkeypatch):
    database_path = tmp_path / "telegram-device-routes.sqlite3"
    monkeypatch.setenv("MRH_DATABASE_PATH", str(database_path))
    get_settings.cache_clear()
    client = TestClient(create_app())
    password = "test-only-strong-password-2026"
    assert client.post("/auth/setup", json={"password": password}).status_code == 201
    login = client.post("/auth/login", json={"username": "owner", "password": password})
    assert login.status_code == 200
    client.headers.update({"Authorization": f"Bearer {login.json()['access_token']}"})
    with sqlite3.connect(database_path) as connection:
        owner_user_id = connection.execute(
            "SELECT user_id FROM auth_users LIMIT 1"
        ).fetchone()[0]
    repository = TaskRepository(database_path)
    permissions = ToolPermissionService(repository, AuditLogger(repository))
    return client, database_path, owner_user_id, permissions


def _pair_telegram(client, scopes):
    payload = {
        "telegram_user_id": 123456789,
        "client_id": str(uuid4()),
        "label": "Telegram device bridge test",
        "scopes": scopes,
    }
    challenge = client.post("/integrations/telegram/pairing-challenges", json=payload)
    assert challenge.status_code == 201, challenge.text
    exchange = client.post(
        "/integrations/telegram/exchange",
        json={
            "pairing_code": challenge.json()["pairing_code"],
            "telegram_user_id": payload["telegram_user_id"],
            "client_id": payload["client_id"],
        },
    )
    assert exchange.status_code == 200, exchange.text
    return {
        "Authorization": f"Bearer {exchange.json()['access_token']}",
        "X-Telegram-User-Id": str(payload["telegram_user_id"]),
    }


def _pair_device(client, scopes=None):
    device_id = str(uuid4())
    payload = {
        "device_id": device_id,
        "platform": "windows",
        "label": "Test Windows device",
        "advertised_capabilities": ["device.heartbeat", "app.launch"],
        "scopes": scopes or ["device.heartbeat", "app.launch"],
    }
    challenge = client.post("/devices/pairing-challenges", json=payload)
    assert challenge.status_code == 201, challenge.text
    exchange = client.post(
        "/devices/pair",
        json={
            "pairing_code": challenge.json()["pairing_code"],
            "device_id": device_id,
            "agent_version": "0.1.0",
            "os_version": "Windows 11",
        },
    )
    assert exchange.status_code == 200, exchange.text
    return device_id


def test_telegram_device_routes_require_independent_client_and_owner_grants(
    tmp_path, monkeypatch
):
    client, _database_path, owner_id, permissions = _owner_client(tmp_path, monkeypatch)
    telegram_headers = _pair_telegram(client, ["devices:read", "devices:run"])
    device_id = _pair_device(client)

    # A Telegram scope alone never substitutes for the owner's HUB permission grant.
    assert client.get(
        "/integrations/telegram/devices", headers=telegram_headers
    ).status_code == 403

    permissions.grant(owner_id, "device.registry.read", 600)
    listed = client.get("/integrations/telegram/devices", headers=telegram_headers)
    assert listed.status_code == 200, listed.text
    assert listed.json()["contract_version"] == "telegram_device_registry.v1"
    assert listed.json()["count"] == 1
    assert listed.json()["devices"][0]["device_id"] == device_id
    assert "access_token" not in listed.text
    assert "refresh_token" not in listed.text

    app_idempotency_key = str(uuid4())
    body = {"app": "notepad", "idempotency_key": app_idempotency_key}
    denied = client.post(
        f"/integrations/telegram/devices/{device_id}/app-launch",
        json=body,
        headers=telegram_headers,
    )
    assert denied.status_code == 403

    permissions.grant(owner_id, "device.app_launch", 600)
    created = client.post(
        f"/integrations/telegram/devices/{device_id}/app-launch",
        json=body,
        headers=telegram_headers,
    )
    assert created.status_code == 201, created.text
    task = created.json()["task"]
    assert task["action"] == "app.launch"
    assert task["required_scope"] == "app.launch"
    assert task["parameters"] == {"app": "notepad"}
    assert created.json()["idempotent_replay"] is False

    replay = client.post(
        f"/integrations/telegram/devices/{device_id}/app-launch",
        json=body,
        headers=telegram_headers,
    )
    assert replay.status_code == 200, replay.text
    assert replay.json()["task"]["task_id"] == task["task_id"]
    assert replay.json()["idempotent_replay"] is True

    status = client.get(
        f"/integrations/telegram/devices/{device_id}/tasks/{task['task_id']}",
        headers=telegram_headers,
    )
    assert status.status_code == 200, status.text
    assert status.json()["task"]["task_id"] == task["task_id"]

    permissions.revoke(owner_id, "device.app_launch")
    revoked_grant = client.post(
        f"/integrations/telegram/devices/{device_id}/app-launch",
        json={"app": "calculator", "idempotency_key": str(uuid4())},
        headers=telegram_headers,
    )
    assert revoked_grant.status_code == 403

    permissions.revoke(owner_id, "device.registry.read")
    assert client.get(
        "/integrations/telegram/devices", headers=telegram_headers
    ).status_code == 403
    get_settings.cache_clear()


def test_telegram_device_mutation_requires_devices_run_scope_even_with_owner_grants(
    tmp_path, monkeypatch
):
    client, _database_path, owner_id, permissions = _owner_client(tmp_path, monkeypatch)
    telegram_headers = _pair_telegram(client, ["devices:read"])
    device_id = _pair_device(client)
    permissions.grant(owner_id, "device.registry.read", 600)
    permissions.grant(owner_id, "device.app_launch", 600)

    response = client.post(
        f"/integrations/telegram/devices/{device_id}/app-launch",
        json={"app": "calculator", "idempotency_key": str(uuid4())},
        headers=telegram_headers,
    )
    assert response.status_code == 403
    get_settings.cache_clear()


def test_telegram_device_routes_reject_unknown_fields_and_unpaired_devices(
    tmp_path, monkeypatch
):
    client, _database_path, owner_id, permissions = _owner_client(tmp_path, monkeypatch)
    telegram_headers = _pair_telegram(client, ["devices:read", "devices:run"])
    permissions.grant(owner_id, "device.registry.read", 600)
    permissions.grant(owner_id, "device.app_launch", 600)

    unknown_field = client.post(
        f"/integrations/telegram/devices/{uuid4()}/app-launch",
        json={"app": "notepad", "idempotency_key": str(uuid4()), "command": "powershell"},
        headers=telegram_headers,
    )
    assert unknown_field.status_code == 422

    unpaired = client.post(
        f"/integrations/telegram/devices/{uuid4()}/app-launch",
        json={"app": "notepad", "idempotency_key": str(uuid4())},
        headers=telegram_headers,
    )
    assert unpaired.status_code == 404
    get_settings.cache_clear()
