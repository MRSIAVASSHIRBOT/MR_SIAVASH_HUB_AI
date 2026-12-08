"""Owner-only lifecycle APIs for the outbound public website connector."""
from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from mrhub.api.dependencies import require_user
from mrhub.config import get_settings
from mrhub.integrations.website_gateway import (
    WebsiteGatewayError,
    pair_website_gateway_connection,
    prepare_website_gateway_connection,
    revoke_website_gateway_connection,
    website_gateway_status,
)
from mrhub.security.auth import AuthenticatedUser

router = APIRouter(
    prefix="/integrations/website-gateway",
    tags=["website-gateway"],
    dependencies=[Depends(require_user)],
)


class PairWebsiteGatewayRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    challenge_id: UUID
    challenge: str = Field(min_length=32, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    connector_id: UUID
    environment: Literal["preview", "production"]
    site_origin: str = Field(min_length=9, max_length=255)
    requested_scopes: list[Literal["public_assistant:process"]] = Field(min_length=1, max_length=1)
    expires_at: int = Field(ge=1, strict=True)
    request_id: UUID | None = None


def _raise_gateway_error(exc: WebsiteGatewayError) -> None:
    status = 400
    if exc.code in {"website_gateway_disabled", "website_gateway_key_passphrase_missing"}:
        status = 503
    elif exc.code in {"connector_already_active", "connector_preparation_conflict"}:
        status = 409
    elif exc.code in {"gateway_unavailable", "gateway_timeout"}:
        status = 503
    elif exc.code.startswith("gateway_http_"):
        try:
            status = int(exc.code.rsplit("_", 1)[1])
        except ValueError:
            status = 502
    raise HTTPException(status_code=status, detail={"code": exc.code}) from exc


@router.get("/status")
def get_website_gateway_status(
    _user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    return website_gateway_status(get_settings())


@router.post("/prepare", status_code=201)
def prepare_website_gateway(
    _user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, str]:
    try:
        return prepare_website_gateway_connection(get_settings())
    except WebsiteGatewayError as exc:
        _raise_gateway_error(exc)
    raise RuntimeError("unreachable")


@router.post("/pair")
async def pair_website_gateway(
    payload: PairWebsiteGatewayRequest,
    _user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, str]:
    try:
        return await pair_website_gateway_connection(
            get_settings(), payload.model_dump(mode="json", exclude_none=True)
        )
    except WebsiteGatewayError as exc:
        _raise_gateway_error(exc)
    raise RuntimeError("unreachable")


@router.post("/revoke")
async def revoke_website_gateway(
    _user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, str]:
    try:
        return await revoke_website_gateway_connection(get_settings())
    except WebsiteGatewayError as exc:
        _raise_gateway_error(exc)
    raise RuntimeError("unreachable")
