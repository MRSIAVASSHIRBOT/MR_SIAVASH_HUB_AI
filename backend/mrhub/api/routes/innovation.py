"""Authenticated API for the owner-scoped innovation lifecycle."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from mrhub.api.dependencies import require_user
from mrhub.config import get_settings
from mrhub.innovation.repository import (
    InnovationConflictError, InnovationNotFound, InnovationRepository,
    InnovationValidationError,
)
from mrhub.security.auth import AuthenticatedUser

router = APIRouter(prefix="/innovation", tags=["innovation"], dependencies=[Depends(require_user)])


class IdeaRequest(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    problem_statement: str = Field(min_length=1, max_length=4000)
    concept: str = Field(min_length=1, max_length=4000)
    domains: list[str] = Field(min_length=1, max_length=8)
    opportunity_id: str | None = Field(default=None, max_length=80)
    novelty_claim: str = Field(default="", max_length=2000)


class ExperimentRequest(BaseModel):
    idea_id: str = Field(min_length=1, max_length=80)
    hypothesis: str = Field(min_length=1, max_length=3000)
    protocol: str = Field(min_length=1, max_length=8000)
    acceptance_criteria: str = Field(min_length=1, max_length=4000)
    config_sha256: str = Field(min_length=64, max_length=64)
    random_seed: int = Field(ge=0, le=2147483647)


class ExperimentResultRequest(BaseModel):
    result_summary: str = Field(min_length=1, max_length=4000)
    result_evidence_ref: str = Field(min_length=1, max_length=500)
    succeeded: bool = True


class PrototypeRequest(BaseModel):
    idea_id: str = Field(min_length=1, max_length=80)
    experiment_id: str | None = Field(default=None, max_length=80)
    name: str = Field(min_length=1, max_length=160)
    version: str = Field(min_length=1, max_length=80)
    artifact_ref: str = Field(min_length=1, max_length=500)
    artifact_sha256: str = Field(min_length=64, max_length=64)
    isolation_notes: str = Field(min_length=1, max_length=2000)


class BenchmarkRequest(BaseModel):
    idea_id: str = Field(min_length=1, max_length=80)
    prototype_id: str | None = Field(default=None, max_length=80)
    metric_name: str = Field(min_length=1, max_length=100)
    baseline_value: float
    observed_value: float
    unit: str = Field(min_length=1, max_length=40)
    sample_size: int = Field(ge=1, le=1000000)
    evaluator_version: str = Field(min_length=1, max_length=80)
    config_sha256: str = Field(min_length=64, max_length=64)
    evidence_ref: str = Field(min_length=1, max_length=500)


class BenchmarkVerificationRequest(BaseModel):
    verification_evidence_ref: str = Field(min_length=1, max_length=500)


class AdoptionRequest(BaseModel):
    idea_id: str = Field(min_length=1, max_length=80)
    rationale: str = Field(min_length=1, max_length=3000)
    rollback_plan: str = Field(min_length=1, max_length=3000)
    adr_ref: str = Field(min_length=1, max_length=500)
    acceptance_evidence_ref: str = Field(min_length=1, max_length=500)


class AdoptionDecisionRequest(BaseModel):
    approved: bool


class InventionRecordRequest(BaseModel):
    idea_id: str = Field(min_length=1, max_length=80)
    record_type: str = Field(min_length=1, max_length=40)
    content: str = Field(min_length=1, max_length=10000)
    evidence_ref: str | None = Field(default=None, max_length=500)


class PriorArtStatusRequest(BaseModel):
    status: str = Field(min_length=1, max_length=20)


def get_innovation_repository() -> InnovationRepository:
    return InnovationRepository(get_settings().database_path)


def _invoke(operation):
    try:
        return operation()
    except InnovationNotFound as exc:
        raise HTTPException(status_code=404, detail="Innovation resource not found") from exc
    except InnovationConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except InnovationValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/ideas")
def list_ideas(user: Annotated[AuthenticatedUser, Depends(require_user)], limit: int = 50):
    return _invoke(lambda: {"items": get_innovation_repository().list_ideas(owner_user_id=user.user_id, limit=limit)})


@router.post("/ideas", status_code=status.HTTP_201_CREATED)
def create_idea(payload: IdeaRequest, user: Annotated[AuthenticatedUser, Depends(require_user)]):
    return _invoke(lambda: get_innovation_repository().create_idea(owner_user_id=user.user_id, **payload.model_dump()))


@router.post("/experiments", status_code=status.HTTP_201_CREATED)
def create_experiment(payload: ExperimentRequest, user: Annotated[AuthenticatedUser, Depends(require_user)]):
    return _invoke(lambda: get_innovation_repository().create_experiment(owner_user_id=user.user_id, **payload.model_dump()))


@router.post("/experiments/{experiment_id}/complete")
def complete_experiment(experiment_id: str, payload: ExperimentResultRequest, user: Annotated[AuthenticatedUser, Depends(require_user)]):
    return _invoke(lambda: get_innovation_repository().complete_experiment(owner_user_id=user.user_id, experiment_id=experiment_id, **payload.model_dump()))


@router.post("/prototypes", status_code=status.HTTP_201_CREATED)
def create_prototype(payload: PrototypeRequest, user: Annotated[AuthenticatedUser, Depends(require_user)]):
    return _invoke(lambda: get_innovation_repository().create_prototype(owner_user_id=user.user_id, **payload.model_dump()))


@router.post("/benchmarks", status_code=status.HTTP_201_CREATED)
def record_benchmark(payload: BenchmarkRequest, user: Annotated[AuthenticatedUser, Depends(require_user)]):
    return _invoke(lambda: get_innovation_repository().record_benchmark(owner_user_id=user.user_id, **payload.model_dump()))


@router.post("/benchmarks/{benchmark_id}/verify")
def verify_benchmark(benchmark_id: str, payload: BenchmarkVerificationRequest, user: Annotated[AuthenticatedUser, Depends(require_user)]):
    return _invoke(lambda: get_innovation_repository().verify_benchmark(owner_user_id=user.user_id, benchmark_id=benchmark_id, **payload.model_dump()))


@router.post("/prototypes/{prototype_id}/accept")
def accept_prototype(prototype_id: str, user: Annotated[AuthenticatedUser, Depends(require_user)]):
    return _invoke(lambda: get_innovation_repository().accept_prototype(owner_user_id=user.user_id, prototype_id=prototype_id))


@router.post("/adoptions", status_code=status.HTTP_201_CREATED)
def propose_adoption(payload: AdoptionRequest, user: Annotated[AuthenticatedUser, Depends(require_user)]):
    return _invoke(lambda: get_innovation_repository().propose_adoption(owner_user_id=user.user_id, **payload.model_dump()))


@router.post("/adoptions/{decision_id}/decide")
def decide_adoption(decision_id: str, payload: AdoptionDecisionRequest, user: Annotated[AuthenticatedUser, Depends(require_user)]):
    return _invoke(lambda: get_innovation_repository().decide_adoption(owner_user_id=user.user_id, decision_id=decision_id, **payload.model_dump()))


@router.post("/records", status_code=status.HTTP_201_CREATED)
def add_invention_record(payload: InventionRecordRequest, user: Annotated[AuthenticatedUser, Depends(require_user)]):
    return _invoke(lambda: get_innovation_repository().add_invention_record(owner_user_id=user.user_id, **payload.model_dump()))



@router.patch("/ideas/{idea_id}/prior-art")
def update_prior_art_status(idea_id: str, payload: PriorArtStatusRequest, user: Annotated[AuthenticatedUser, Depends(require_user)]):
    return _invoke(lambda: get_innovation_repository().update_prior_art_status(owner_user_id=user.user_id, idea_id=idea_id, status=payload.status))
