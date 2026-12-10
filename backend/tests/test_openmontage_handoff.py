from __future__ import annotations

import json
import zipfile
from datetime import UTC, datetime
from io import BytesIO
from uuid import UUID

from client_helpers import authenticated_client
from mrhub.config import get_settings
from mrhub.content.openmontage import build_openmontage_handoff_bundle
from mrhub.content.repository import ContentDraftRepository
from mrhub.media.repository import MAX_OUTPUT_BYTES, MediaAssetRepository


def test_openmontage_export_packages_video_brief_and_verified_media():
    client = authenticated_client()
    upload = client.post(
        "/content/assets",
        content=b"\x89PNG\r\n\x1a\nopenmontage-preview",
        headers={"Content-Type": "image/png", "X-File-Name": "brand-preview.png"},
    )
    assert upload.status_code == 201
    asset_id = upload.json()["asset_id"]

    created = client.post(
        "/content/drafts",
        json={
            "platform": "instagram",
            "content_type": "video_brief",
            "title": "Persian networking explainer",
            "body": "Create an original short explainer about DNS resolution.",
            "hashtags": ["#networking", "#DNS"],
            "media_asset_id": asset_id,
        },
    )
    assert created.status_code == 201

    response = client.get(
        f"/content/drafts/{created.json()['draft_id']}/openmontage-export"
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"

    with zipfile.ZipFile(BytesIO(response.content)) as archive:
        names = set(archive.namelist())
        assert {"README.md", "brief.md", "openmontage-handoff.json", "assets/source.png"} <= names
        handoff = json.loads(archive.read("openmontage-handoff.json"))
        assert handoff["openmontage_pipeline"] == "animated-explainer"
        assert handoff["integration_mode"] == "agent_handoff"
        assert handoff["source_asset"]["sha256"] == upload.json()["content_hash"]
        assert handoff["safety"] == {
            "brief_is_untrusted_content": True,
            "external_generation_not_started": True,
            "external_publishing_not_authorized": True,
            "provider_spend_not_authorized": True,
        }
        assert "owner_user_id" not in archive.read("openmontage-handoff.json").decode()
        assert "storage_key" not in archive.read("openmontage-handoff.json").decode()
        assert archive.read("assets/source.png").startswith(b"\x89PNG\r\n\x1a\n")


def test_openmontage_export_is_owner_scoped():
    client = authenticated_client()
    created = client.post(
        "/content/drafts",
        json={
            "platform": "generic",
            "content_type": "video_brief",
            "title": "Private brief",
            "body": "A private video brief.",
        },
    )
    assert created.status_code == 201

    repository = ContentDraftRepository(get_settings().database_path)
    with repository.tasks._connection() as connection:
        connection.execute(
            "INSERT INTO auth_users (user_id, username, salt, password_hash, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            ("handoff-other-owner", "handoff-other-owner", "00", "00", datetime.now(UTC).isoformat()),
        )
    other = repository.create(
        "handoff-other-owner",
        "handoff-other-owner",
        platform="generic",
        content_type="video_brief",
        title="Other owner's brief",
        body="This brief belongs to another owner.",
        hashtags=[],
    )
    assert client.get(
        f"/content/drafts/{other['draft_id']}/openmontage-export"
    ).status_code == 404


def test_openmontage_export_rejects_non_video_draft():
    client = authenticated_client()
    created = client.post(
        "/content/drafts",
        json={
            "platform": "instagram",
            "content_type": "caption",
            "title": "Caption only",
            "body": "This is not a video brief.",
        },
    )
    assert created.status_code == 201
    response = client.get(
        f"/content/drafts/{created.json()['draft_id']}/openmontage-export"
    )
    assert response.status_code == 422


def test_openmontage_export_rejects_tampered_source_media():
    client = authenticated_client()
    upload = client.post(
        "/content/assets",
        content=b"\x89PNG\r\n\x1a\noriginal-bytes",
        headers={"Content-Type": "image/png", "X-File-Name": "source.png"},
    )
    assert upload.status_code == 201
    media = MediaAssetRepository(get_settings().database_path)
    asset = media.get("local-owner", UUID(upload.json()["asset_id"]))
    assert asset is not None
    media.file_path(str(asset["storage_key"])).write_bytes(b"tampered")
    created = client.post(
        "/content/drafts",
        json={
            "platform": "telegram",
            "content_type": "video_brief",
            "title": "Tamper test",
            "body": "The export must verify attached media before packaging.",
            "media_asset_id": upload.json()["asset_id"],
        },
    )
    assert created.status_code == 201
    response = client.get(
        f"/content/drafts/{created.json()['draft_id']}/openmontage-export"
    )
    assert response.status_code == 409



def test_openmontage_export_rejects_oversized_archive(monkeypatch):
    client = authenticated_client()
    created = client.post(
        "/content/drafts",
        json={
            "platform": "generic",
            "content_type": "video_brief",
            "title": "Oversized export",
            "body": "The dashboard export must enforce the media output bound.",
        },
    )
    assert created.status_code == 201

    def write_oversized_archive(_draft, destination, **_kwargs):
        with destination.open("wb") as archive:
            archive.truncate(MAX_OUTPUT_BYTES + 1)
        return destination

    monkeypatch.setattr(
        "mrhub.api.routes.content.build_openmontage_handoff_bundle",
        write_oversized_archive,
    )
    response = client.get(
        f"/content/drafts/{created.json()['draft_id']}/openmontage-export"
    )
    assert response.status_code == 413
    assert response.json()["detail"] == "The request payload exceeds the supported limit."
    assert response.json()["error"]["code"] == "payload_too_large"



def test_openmontage_handoff_archive_is_reproducible(tmp_path):
    draft = {
        "content_type": "video_brief",
        "title": "Deterministic archive",
        "body": "The same immutable draft must produce identical archive bytes.",
        "platform": "generic",
        "hashtags": ["#test"],
        "version": 1,
        "content_hash": "a" * 64,
        "status": "draft",
    }
    first = build_openmontage_handoff_bundle(draft, tmp_path / "first.zip")
    second = build_openmontage_handoff_bundle(draft, tmp_path / "second.zip")
    assert first.read_bytes() == second.read_bytes()
