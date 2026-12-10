import asyncio
import hashlib
import os
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import pytest
from fastapi import HTTPException
from fastapi.responses import StreamingResponse

from mrhub.api.routes import telegram_integration as telegram_routes
from mrhub.integrations.telegram_pairing import TelegramPairingRepository


def test_telegram_render_history_uses_bounded_owner_scoped_cursor_paging(monkeypatch):
    owner = "owner-a"
    first_id = UUID("11111111-1111-4111-8111-111111111111")
    second_id = UUID("22222222-2222-4222-8222-222222222222")
    first_time = "2026-11-16T10:00:00+00:00"
    second_time = "2026-11-15T10:00:00+00:00"
    rows = [
        {"render_id": str(first_id), "created_at": first_time},
        {"render_id": str(second_id), "created_at": second_time},
    ]
    calls = []

    class FakeRepository:
        def __init__(self, _database_path):
            pass

        def list_for_owner(self, owner_user_id, *, limit, before=None):
            calls.append((owner_user_id, limit, before))
            if before is None:
                return rows[:limit]
            return rows[1:2]

        def get(self, owner_user_id, render_id):
            assert owner_user_id == owner
            return {
                "render_id": str(render_id),
                "status": "completed",
                "output_asset_id": None,
                "error_code": None,
                "created_at": first_time,
                "updated_at": first_time,
            }

    monkeypatch.setattr(telegram_routes, "VideoRenderJobRepository", FakeRepository)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=Path("unused.sqlite")),
    )
    identity = SimpleNamespace(owner_user_id=owner)

    first = telegram_routes.list_telegram_video_renders(identity, limit=1)
    assert first["count"] == 1
    assert first["renders"][0]["render_id"] == str(first_id)
    assert first["next_cursor"]
    assert calls[0][0:2] == (owner, 2)

    second = telegram_routes.list_telegram_video_renders(
        identity, limit=1, cursor=first["next_cursor"]
    )
    assert second["count"] == 1
    assert second["renders"][0]["render_id"] == str(second_id)
    assert second["next_cursor"] is None
    assert calls[1][2] == (first_time, first_id)


def test_telegram_render_history_rejects_invalid_cursor(monkeypatch):
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=Path("unused.sqlite")),
    )
    with pytest.raises(HTTPException) as error:
        telegram_routes.list_telegram_video_renders(
            SimpleNamespace(owner_user_id="owner-a"), cursor="not/a/cursor"
        )
    assert error.value.status_code == 422


def test_telegram_render_file_requires_completed_owner_asset_and_verified_mp4(
    tmp_path, monkeypatch
):
    render_id = UUID("33333333-3333-4333-8333-333333333333")
    asset_id = UUID("44444444-4444-4444-8444-444444444444")
    path = tmp_path / "private-render.mp4"
    content = b"\x00\x00\x00\x18ftypisom"
    path.write_bytes(content)
    digest = hashlib.sha256(content).hexdigest()
    calls = []

    class FakeRenderRepository:
        def __init__(self, _database_path):
            pass

        def get(self, owner_user_id, requested_render_id):
            calls.append(("render", owner_user_id, requested_render_id))
            return {
                "render_id": str(render_id),
                "status": "completed",
                "output_asset_id": str(asset_id),
            }

    class FakeMediaRepository:
        def __init__(self, _database_path):
            pass

        def get(self, owner_user_id, requested_asset_id):
            calls.append(("asset", owner_user_id, requested_asset_id))
            return {
                "asset_id": str(asset_id),
                "media_type": "video/mp4",
                "processing_status": "stored",
                "storage_key": "private-render.mp4",
                "file_size": len(content),
                "content_hash": digest,
            }

        def file_path(self, storage_key):
            assert storage_key == "private-render.mp4"
            return path

    monkeypatch.setattr(
        telegram_routes, "VideoRenderJobRepository", FakeRenderRepository
    )
    monkeypatch.setattr(
        telegram_routes, "MediaAssetRepository", FakeMediaRepository
    )
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=tmp_path / "hub.sqlite"),
    )

    response = telegram_routes.download_telegram_video_render(
        render_id, SimpleNamespace(owner_user_id="owner-a")
    )
    assert isinstance(response, StreamingResponse)
    assert response.media_type == "video/mp4"
    assert response.headers["content-length"] == str(len(content))
    assert response.headers["content-disposition"] == (
        f'attachment; filename="render-{render_id}.mp4"'
    )
    assert response.headers["cache-control"] == "private, no-store"
    assert calls == [
        ("render", "owner-a", render_id),
        ("asset", "owner-a", asset_id),
    ]

    # The response must stream from the descriptor that was checksum-verified,
    # not reopen a potentially replaced path after validation.
    if os.name != "nt":
        path.unlink()
        path.write_bytes(b"replacement-after-verification")

    async def read_body():
        return b"".join([chunk async for chunk in response.body_iterator])

    assert asyncio.run(read_body()) == content


def test_telegram_render_file_rejects_missing_or_oversized_output(tmp_path, monkeypatch):
    render_id = UUID("55555555-5555-4555-8555-555555555555")
    asset_id = UUID("66666666-6666-4666-8666-666666666666")
    path = tmp_path / "large.mp4"
    content = b"\x00\x00\x00\x18ftypisom" + (b"x" * 32)
    path.write_bytes(content)

    class FakeRenderRepository:
        def __init__(self, _database_path):
            pass

        def get(self, _owner_user_id, _render_id):
            return {"status": "completed", "output_asset_id": str(asset_id)}

    class FakeMediaRepository:
        def __init__(self, _database_path):
            pass

        def get(self, _owner_user_id, _asset_id):
            return {
                "media_type": "video/mp4",
                "processing_status": "processed",
                "storage_key": "large.mp4",
                "file_size": len(content),
                "content_hash": hashlib.sha256(content).hexdigest(),
            }

        def file_path(self, _storage_key):
            return path

    monkeypatch.setattr(telegram_routes, "VideoRenderJobRepository", FakeRenderRepository)
    monkeypatch.setattr(telegram_routes, "MediaAssetRepository", FakeMediaRepository)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=tmp_path / "hub.sqlite"),
    )
    monkeypatch.setattr(telegram_routes, "MAX_TELEGRAM_VIDEO_BYTES", 20)

    with pytest.raises(HTTPException) as error:
        telegram_routes.download_telegram_video_render(
            render_id, SimpleNamespace(owner_user_id="owner-a")
        )
    assert error.value.status_code == 413
    assert error.value.detail["code"] == "telegram_video_render_too_large"


def test_telegram_openmontage_export_is_owner_scoped_and_returns_handoff_zip(
    tmp_path, monkeypatch
):
    import json
    import zipfile
    from io import BytesIO

    draft_id = UUID("77777777-7777-4777-8777-777777777777")
    owner = "owner-a"
    calls = []

    class FakeContentRepository:
        def __init__(self, _database_path):
            pass

        def get(self, owner_user_id, requested_draft_id):
            calls.append((owner_user_id, requested_draft_id))
            if owner_user_id != owner or requested_draft_id != draft_id:
                return None
            return {
                "draft_id": str(draft_id),
                "content_type": "video_brief",
                "title": "Persian DNS explainer",
                "body": "Explain DNS resolution in a short original animation.",
                "platform": "instagram",
                "hashtags": ["#DNS"],
                "version": 2,
                "content_hash": "a" * 64,
                "status": "draft",
                "media_asset_id": None,
            }

    class FakeAuditLogger:
        def __init__(self, _repository):
            pass

        def record(self, **kwargs):
            calls.append(("audit", kwargs["event_type"], kwargs["actor_id"]))

    monkeypatch.setattr(telegram_routes, "ContentDraftRepository", FakeContentRepository)
    monkeypatch.setattr(telegram_routes, "AuditLogger", FakeAuditLogger)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=tmp_path / "hub.sqlite"),
    )
    monkeypatch.setattr(
        telegram_routes.tempfile,
        "mkdtemp",
        lambda prefix: str(tmp_path / (prefix + "bundle")),
    )

    identity = SimpleNamespace(owner_user_id=owner, client_id="telegram-client-a")
    response = telegram_routes.export_telegram_openmontage_handoff(draft_id, identity)

    assert response.media_type == "application/zip"
    assert response.headers["cache-control"] == "private, no-store"
    with zipfile.ZipFile(BytesIO(Path(response.path).read_bytes())) as archive:
        handoff = json.loads(archive.read("openmontage-handoff.json"))
        assert handoff["format"] == "mrhub.openmontage-handoff"
        assert handoff["openmontage_pipeline"] == "animated-explainer"
        assert handoff["source"]["draft_version"] == 2
        assert handoff["safety"]["external_publishing_not_authorized"] is True
    assert calls == [
        (owner, draft_id),
        ("audit", "telegram.content_draft_openmontage_exported", "telegram-client-a"),
    ]


def test_telegram_openmontage_export_rejects_non_video_and_missing_drafts(
    tmp_path, monkeypatch
):
    draft_id = UUID("88888888-8888-4888-8888-888888888888")

    class FakeContentRepository:
        def __init__(self, _database_path):
            pass

        def get(self, owner_user_id, requested_draft_id):
            if requested_draft_id != draft_id:
                return None
            return {
                "content_type": "caption",
                "title": "Caption",
                "body": "Not a video brief.",
            }

    monkeypatch.setattr(telegram_routes, "ContentDraftRepository", FakeContentRepository)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=tmp_path / "hub.sqlite"),
    )
    identity = SimpleNamespace(owner_user_id="owner-a", client_id="telegram-client-a")

    with pytest.raises(HTTPException) as error:
        telegram_routes.export_telegram_openmontage_handoff(
            UUID("99999999-9999-4999-8999-999999999999"), identity
        )
    assert error.value.status_code == 404

    with pytest.raises(HTTPException) as error:
        telegram_routes.export_telegram_openmontage_handoff(draft_id, identity)
    assert error.value.status_code == 422


async def _test_telegram_openmontage_mp4_import_stores_and_attaches_existing_owner_media(
    tmp_path, monkeypatch
):
    draft_id = UUID("abababab-abab-4bab-8bab-abababababab")
    owner = "owner-a"
    asset_id = UUID("cdcdcdcd-cdcd-4dcd-8dcd-cdcdcdcdcdcd")
    content = b"\x00\x00\x00\x18ftypisom-openmontage"
    calls = []
    idempotency_state = {"status": None, "transitions": []}

    class FakeIdempotencyRepository:
        def __init__(self, _database_path):
            pass

        def reserve(self, scope, key, digest):
            calls.append(("reserve", scope, key, digest))
            if idempotency_state["status"] is None:
                idempotency_state["status"] = "accepted"
                return SimpleNamespace(
                    record=SimpleNamespace(status="accepted"), created=True
                )
            return SimpleNamespace(
                record=SimpleNamespace(status=idempotency_state["status"]),
                created=False,
            )

        def transition(self, scope, key, expected, target):
            assert idempotency_state["status"] == expected
            idempotency_state["status"] = target
            idempotency_state["transitions"].append((expected, target))

    class FakeContentRepository:
        def __init__(self, _database_path):
            pass

        def get(self, owner_user_id, requested_draft_id):
            assert owner_user_id == owner
            assert requested_draft_id == draft_id
            return {
                "draft_id": str(draft_id),
                "owner_user_id": owner,
                "platform": "telegram",
                "content_type": "video_brief",
                "status": "approved",
                "version": 4,
            }

        def update(self, owner_user_id, changed_by, requested_draft_id, changes):
            calls.append(("attach", owner_user_id, changed_by, requested_draft_id, changes))
            return {
                "draft_id": str(draft_id),
                "version": 5,
                "media_asset_id": changes["media_asset_id"],
                "status": "draft",
            }

    class FakeMediaRepository:
        def __init__(self, _database_path):
            self.tasks = object()

        def store_upload(self, owner_user_id, filename, media_type, data):
            calls.append(("store", owner_user_id, filename, media_type, bytes(data)))
            return {
                "asset_id": str(asset_id),
                "file_size": len(data),
                "content_hash": "f" * 64,
                "processing_status": "stored",
            }

    class FakeAuditLogger:
        def __init__(self, _repository):
            pass

        def record(self, **kwargs):
            calls.append(("audit", kwargs["event_type"], kwargs["actor_id"]))

    class FakeRequest:
        def __init__(self):
            self.headers = {
                "content-type": "video/mp4",
                "content-length": str(len(content)),
                "idempotency-key": "el-ai:123456:77:openmontage-import",
            }

        async def stream(self):
            yield content[:8]
            yield content[8:]

    monkeypatch.setattr(telegram_routes, "ContentDraftRepository", FakeContentRepository)
    monkeypatch.setattr(telegram_routes, "IdempotencyRepository", FakeIdempotencyRepository)
    monkeypatch.setattr(telegram_routes, "MediaAssetRepository", FakeMediaRepository)
    monkeypatch.setattr(telegram_routes, "AuditLogger", FakeAuditLogger)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=tmp_path / "hub.sqlite"),
    )

    response = await telegram_routes.import_telegram_openmontage_media(
        draft_id,
        FakeRequest(),
        SimpleNamespace(owner_user_id=owner, client_id="telegram-client-a"),
        idempotency_key="el-ai:123456:77:openmontage-import",
    )
    assert response["draft_version"] == 5
    assert response["approval"] == "cleared"
    assert response["publishing"] == "not_started"
    assert response["media_asset"]["asset_id"] == str(asset_id)
    assert sum(call[0] == "store" for call in calls) == 1
    assert sum(call[0] == "attach" for call in calls) == 1
    assert next(call for call in calls if call[0] == "attach") == (
        "attach", owner, "telegram-client-a", draft_id, {"media_asset_id": str(asset_id)}
    )
    assert calls[-1] == (
        "audit",
        "telegram.content_draft_openmontage_media_imported",
        "telegram-client-a",
    )
    assert idempotency_state["status"] == "completed"
    assert idempotency_state["transitions"] == [
        ("accepted", "running"),
        ("running", "completed"),
    ]

    replay = await telegram_routes.import_telegram_openmontage_media(
        draft_id,
        FakeRequest(),
        SimpleNamespace(owner_user_id=owner, client_id="telegram-client-a"),
        idempotency_key="el-ai:123456:77:openmontage-import",
    )
    assert replay["idempotent_replay"] is True
    assert sum(call[0] == "store" for call in calls) == 1
    assert sum(call[0] == "attach" for call in calls) == 1


async def _test_telegram_openmontage_mp4_import_rejects_invalid_signature_before_storage(
    tmp_path, monkeypatch
):
    draft_id = UUID("dededede-dede-4ded-8ded-dededededede")

    class FakeContentRepository:
        def __init__(self, _database_path):
            pass

        def get(self, owner_user_id, requested_draft_id):
            return {
                "platform": "telegram",
                "content_type": "video_brief",
                "status": "draft",
            }

    class FakeRequest:
        def __init__(self):
            self.headers = {"content-type": "video/mp4"}

        async def stream(self):
            yield b"not an mp4 container"

    monkeypatch.setattr(telegram_routes, "ContentDraftRepository", FakeContentRepository)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=tmp_path / "hub.sqlite"),
    )
    with pytest.raises(HTTPException) as error:
        await telegram_routes.import_telegram_openmontage_media(
            draft_id,
            FakeRequest(),
            SimpleNamespace(owner_user_id="owner-a", client_id="client-a"),
        )
    assert error.value.status_code == 415


def test_telegram_video_write_is_an_explicit_pairing_scope():
    assert "video:write" in TelegramPairingRepository.ALLOWED_SCOPES
    assert "video:write" not in telegram_routes.DEFAULT_SCOPES


def test_telegram_openmontage_mp4_import_stores_and_attaches_existing_owner_media(
    tmp_path, monkeypatch
):
    asyncio.run(
        _test_telegram_openmontage_mp4_import_stores_and_attaches_existing_owner_media(
            tmp_path, monkeypatch
        )
    )


def test_telegram_openmontage_mp4_import_rejects_invalid_signature_before_storage(
    tmp_path, monkeypatch
):
    asyncio.run(
        _test_telegram_openmontage_mp4_import_rejects_invalid_signature_before_storage(
            tmp_path, monkeypatch
        )
    )
