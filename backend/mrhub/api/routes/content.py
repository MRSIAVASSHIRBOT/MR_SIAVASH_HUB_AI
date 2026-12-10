"""Authenticated local-first content draft lifecycle; no publishing side effects."""
from __future__ import annotations

import shutil
import sqlite3
import tempfile
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from starlette.background import BackgroundTask

from mrhub.api.dependencies import require_user
from mrhub.config import get_settings
from mrhub.content.openmontage import build_openmontage_handoff_bundle
from mrhub.content.repository import ContentDraftRepository, MediaAttachmentError
from mrhub.media.repository import MAX_OUTPUT_BYTES, MediaAssetRepository
from mrhub.security.audit import AuditLogger
from mrhub.security.auth import AuthenticatedUser

router = APIRouter(prefix="/content/drafts", tags=["content"], dependencies=[Depends(require_user)])
Platform = Literal["instagram", "telegram", "generic"]
ContentType = Literal["caption", "script", "reel_script", "reel", "post_text", "video_brief"]
DraftStatus = Literal["draft", "approved", "archived"]


class ContentDraftCreate(BaseModel):
    platform: Platform
    content_type: ContentType
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=20_000)
    hashtags: list[str] = Field(default_factory=list, max_length=30)
    media_asset_id: UUID | None = None

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Draft title must not be blank")
        return value.strip()

    @field_validator("body")
    @classmethod
    def body_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Draft body must not be blank")
        return value.strip()

    @field_validator("hashtags")
    @classmethod
    def normalize_hashtags(cls, values: list[str]) -> list[str]:
        normalized = [value.strip() for value in values]
        if any(not value or len(value) > 60 for value in normalized):
            raise ValueError("Each hashtag must contain 1 to 60 characters")
        return normalized


class ContentDraftUpdate(BaseModel):
    platform: Platform | None = None
    content_type: ContentType | None = None
    title: str | None = Field(default=None, min_length=1, max_length=200)
    body: str | None = Field(default=None, min_length=1, max_length=20_000)
    hashtags: list[str] | None = Field(default=None, max_length=30)
    media_asset_id: UUID | None = None

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("Draft title must not be blank")
        return value.strip() if value is not None else None

    @field_validator("body")
    @classmethod
    def body_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("Draft body must not be blank")
        return value.strip() if value is not None else None

    @field_validator("hashtags")
    @classmethod
    def normalize_hashtags(cls, values: list[str] | None) -> list[str] | None:
        if values is None:
            return None
        normalized = [value.strip() for value in values]
        if any(not value or len(value) > 60 for value in normalized):
            raise ValueError("Each hashtag must contain 1 to 60 characters")
        return normalized


def _repository() -> ContentDraftRepository:
    return ContentDraftRepository(get_settings().database_path)


def _audit(
    repository: ContentDraftRepository,
    user: AuthenticatedUser,
    event: str,
    draft_id: str,
    reason: str,
) -> None:
    AuditLogger(repository.tasks).record(
        event_type=event,
        outcome="success",
        subject_type="content_draft",
        subject_id=draft_id,
        actor_type="user",
        actor_id=user.user_id,
        metadata={"reason_code": reason},
    )


def _duplicate_conflict() -> HTTPException:
    return HTTPException(
        status_code=409,
        detail="An identical draft already exists for this owner and platform/content type",
    )


@router.post("", status_code=201)
def create_draft(
    payload: ContentDraftCreate,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    repository = _repository()
    try:
        record = repository.create(user.user_id, user.user_id, **payload.model_dump())
    except MediaAttachmentError as exc:
        raise HTTPException(status_code=422, detail="Invalid media attachment") from exc
    except sqlite3.IntegrityError as exc:
        duplicate = repository.find_duplicate(
            user.user_id,
            repository._hash(
                payload.platform,
                payload.content_type,
                payload.body,
                payload.hashtags,
                str(payload.media_asset_id) if payload.media_asset_id is not None else None,
            ),
        )
        if duplicate is not None:
            raise _duplicate_conflict() from exc
        raise HTTPException(status_code=422, detail="Content draft violates a storage constraint") from exc
    _audit(repository, user, "content.draft_created", str(record["draft_id"]), "draft_created")
    return record


@router.get("")
def list_drafts(
    user: Annotated[AuthenticatedUser, Depends(require_user)],
    limit: int = Query(default=50, ge=1, le=100),
    status: DraftStatus | None = None,
) -> dict[str, object]:
    records = _repository().list_drafts(user.user_id, limit, status)
    return {"drafts": records, "count": len(records)}


@router.get("/{draft_id}/versions")
def list_draft_versions(
    draft_id: UUID,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    versions = _repository().versions(user.user_id, draft_id)
    if versions is None:
        raise HTTPException(status_code=404, detail="Content draft not found")
    return {"versions": versions, "count": len(versions)}


@router.get("/{draft_id}")
def get_draft(
    draft_id: UUID,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    record = _repository().get(user.user_id, draft_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Content draft not found")
    return record


@router.get("/{draft_id}/openmontage-export")
def export_openmontage_handoff(
    draft_id: UUID,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> FileResponse:
    """Export a video draft as a portable, owner-scoped OpenMontage agent handoff."""
    repository = _repository()
    draft = repository.get(user.user_id, draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="Content draft not found")
    if draft.get("content_type") not in {"video_brief", "reel_script", "reel"}:
        raise HTTPException(status_code=422, detail="OpenMontage export requires a video draft")

    temporary_directory = Path(tempfile.mkdtemp(prefix="mrhub-openmontage-"))
    try:
        asset_record = None
        verified_asset_path = None
        asset_id = draft.get("media_asset_id")
        if asset_id is not None:
            media_repository = MediaAssetRepository(get_settings().database_path)
            asset_record = media_repository.get(user.user_id, UUID(str(asset_id)))
            if asset_record is None:
                raise HTTPException(status_code=409, detail="media_asset_unavailable")
            verified_asset_path = temporary_directory / "verified-source"
            try:
                media_repository.create_verified_snapshot(asset_record, verified_asset_path)
            except (OSError, ValueError):
                raise HTTPException(status_code=409, detail="media_asset_integrity_failed") from None

        title_slug = "".join(
            character.lower() if character.isalnum() else "-"
            for character in str(draft.get("title", "video"))
        ).strip("-")
        title_slug = "-".join(part for part in title_slug.split("-") if part)[:48] or "video"
        archive_path = temporary_directory / f"{title_slug}-openmontage-handoff.zip"
        try:
            build_openmontage_handoff_bundle(
                draft,
                archive_path,
                asset_record=asset_record,
                verified_asset_path=verified_asset_path,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="openmontage_handoff_invalid") from exc
        if archive_path.stat().st_size > MAX_OUTPUT_BYTES:
            raise HTTPException(status_code=413, detail="openmontage_handoff_too_large")

        _audit(
            repository,
            user,
            "content.draft_openmontage_exported",
            str(draft_id),
            "openmontage_handoff_exported",
        )
        return FileResponse(
            archive_path,
            media_type="application/zip",
            filename=archive_path.name,
            headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"},
            background=BackgroundTask(shutil.rmtree, temporary_directory, ignore_errors=True),
        )
    except Exception:
        shutil.rmtree(temporary_directory, ignore_errors=True)
        raise


@router.patch("/{draft_id}")
def update_draft(
    draft_id: UUID,
    payload: ContentDraftUpdate,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    submitted = payload.model_dump(exclude_unset=True)
    if not submitted or any(
        value is None for key, value in submitted.items() if key != "media_asset_id"
    ):
        raise HTTPException(status_code=422, detail="Provide at least one supported field")
    repository = _repository()
    try:
        record = repository.update(user.user_id, user.user_id, draft_id, submitted)
    except sqlite3.IntegrityError as exc:
        raise _duplicate_conflict() from exc
    except MediaAttachmentError as exc:
        raise HTTPException(status_code=422, detail="Invalid media attachment") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if record is None:
        raise HTTPException(status_code=404, detail="Content draft not found")
    _audit(repository, user, "content.draft_updated", str(draft_id), "draft_updated")
    return record


@router.post("/{draft_id}/approve")
def approve_draft(
    draft_id: UUID,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    repository = _repository()
    try:
        record = repository.approve(user.user_id, draft_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if record is None:
        raise HTTPException(status_code=404, detail="Content draft not found")
    _audit(repository, user, "content.draft_approved", str(draft_id), "draft_approved")
    return record


@router.post("/{draft_id}/revoke-approval")
def revoke_draft_approval(
    draft_id: UUID,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    repository = _repository()
    try:
        record = repository.revoke_approval(user.user_id, draft_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if record is None:
        raise HTTPException(status_code=404, detail="Content draft not found")
    _audit(repository, user, "content.draft_approval_revoked", str(draft_id), "approval_revoked")
    return record


@router.post("/{draft_id}/archive")
def archive_draft(
    draft_id: UUID,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    repository = _repository()
    record = repository.archive(user.user_id, draft_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Content draft not found")
    _audit(repository, user, "content.draft_archived", str(draft_id), "draft_archived")
    return record


@router.post("/{draft_id}/restore")
def restore_draft(
    draft_id: UUID,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    repository = _repository()
    try:
        record = repository.restore(user.user_id, draft_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if record is None:
        raise HTTPException(status_code=404, detail="Content draft not found")
    _audit(repository, user, "content.draft_restored", str(draft_id), "draft_restored")
    return record


@router.delete("/{draft_id}", status_code=204)
def delete_draft(
    draft_id: UUID,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> Response:
    repository = _repository()
    if not repository.delete(user.user_id, draft_id):
        raise HTTPException(status_code=404, detail="Content draft not found")
    _audit(repository, user, "content.draft_deleted", str(draft_id), "draft_deleted")
    return Response(status_code=204)
