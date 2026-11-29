"""Authenticated API for innovation portfolio prioritization."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from mrhub.api.dependencies import require_user
from mrhub.config import get_settings
from mrhub.innovation.portfolio import (
    InnovationPortfolioRepository,
    PortfolioNotFound,
    PortfolioValidationError,
)
from mrhub.security.auth import AuthenticatedUser

router = APIRouter(
    prefix="/innovation/portfolio",
    tags=["innovation-portfolio"],
    dependencies=[Depends(require_user)],
)


class PortfolioReviewRequest(BaseModel):
    idea_id: str = Field(min_length=1, max_length=80)
    strategic_fit: int = Field(ge=0, le=5)
    expected_impact: int = Field(ge=0, le=5)
    feasibility: int = Field(ge=0, le=5)
    confidence: int = Field(ge=0, le=5)
    urgency: int = Field(ge=0, le=5)
    effort_points: int = Field(ge=0, le=100)
    risk_points: int = Field(ge=0, le=5)
    rationale: str = Field(min_length=1, max_length=3000)
    dependencies: list[str] = Field(default_factory=list, max_length=20)


def get_portfolio_repository() -> InnovationPortfolioRepository:
    return InnovationPortfolioRepository(get_settings().database_path)


def _invoke(operation):
    try:
        return operation()
    except PortfolioNotFound as exc:
        raise HTTPException(status_code=404, detail="Innovation idea not found") from exc
    except PortfolioValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("")
def list_portfolio(
    user: Annotated[AuthenticatedUser, Depends(require_user)],
    limit: int = Query(default=50, ge=1, le=100),
):
    return _invoke(
        lambda: {
            "items": get_portfolio_repository().list_portfolio(
                owner_user_id=user.user_id, limit=limit
            )
        }
    )


@router.post("/reviews", status_code=201)
def create_portfolio_review(
    payload: PortfolioReviewRequest,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
):
    return _invoke(
        lambda: get_portfolio_repository().create_review(
            owner_user_id=user.user_id, **payload.model_dump()
        )
    )
