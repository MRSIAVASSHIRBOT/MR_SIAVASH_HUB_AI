"""Authenticated owner-scoped regional policy draft API.

These endpoints persist policy evidence only. Draft creation is not approval,
legal advice, runtime authorization, or permission to transfer data.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from mrhub.api.dependencies import require_user
from mrhub.config import get_settings
from mrhub.security.auth import AuthenticatedUser
from mrhub.security.regional_policy_store import (
    RegionalPolicyDraft,
    RegionalPolicyStore,
)

router = APIRouter(
    prefix="/regional-policies",
    tags=["regional-policy"],
    dependencies=[Depends(require_user)],
)


def get_regional_policy_store() -> RegionalPolicyStore:
    return RegionalPolicyStore(get_settings().database_path)


@router.post("", status_code=201)
def create_regional_policy_draft(
    payload: RegionalPolicyDraft,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    try:
        return get_regional_policy_store().create(user.user_id, payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail="Regional policy version already exists or owner is invalid",
        ) from exc


@router.get("")
def list_regional_policy_drafts(
    user: Annotated[AuthenticatedUser, Depends(require_user)],
    limit: int = Query(default=50, ge=1, le=100),
) -> dict[str, object]:
    records = get_regional_policy_store().list(owner_user_id=user.user_id, limit=limit)
    return {"profiles": records, "count": len(records)}


@router.get("/{profile_id}")
def get_regional_policy_draft(
    profile_id: str,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    record = get_regional_policy_store().get(profile_id, owner_user_id=user.user_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Regional policy profile not found")
    return record
