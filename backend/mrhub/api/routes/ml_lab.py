"""Authenticated API for the governed Foundation Model and AI Research Lab.

The endpoints manage metadata, lineage and evidence. They do not launch training,
download data/models, or publish artifacts to external model hubs.
"""
from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from mrhub.api.dependencies import require_user
from mrhub.config import get_settings
from mrhub.ml_lab.repository import (
    MLLabConflictError,
    MLLabNotFound,
    MLLabRepository,
    MLLabValidationError,
)
from mrhub.security.auth import AuthenticatedUser


router = APIRouter(prefix="/ml-lab", tags=["ml-research-lab"], dependencies=[Depends(require_user)])


def get_ml_lab_repository() -> MLLabRepository:
    return MLLabRepository(get_settings().database_path)


class StrictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DatasetCreateRequest(StrictRequest):
    name: str = Field(min_length=1, max_length=160)
    version: str = Field(min_length=1, max_length=80)
    source_kind: Literal["synthetic", "public", "licensed", "owner_provided"]
    source_uri: str | None = Field(default=None, max_length=2048)
    license_id: str = Field(min_length=1, max_length=160)
    provenance_note: str = Field(min_length=1, max_length=2000)
    content_sha256: str = Field(min_length=64, max_length=64)
    record_count: int = Field(ge=0, le=1_000_000_000_000, strict=True)
    retention_until: str | None = Field(default=None, max_length=10)


class DatasetReviewRequest(StrictRequest):
    license_status: Literal["needs_review", "approved", "restricted", "prohibited"]
    license_evidence_ref: str | None = Field(default=None, max_length=500)
    consent_status: Literal["missing", "documented", "not_required", "withdrawn"]
    consent_evidence_ref: str | None = Field(default=None, max_length=500)
    quality_status: Literal["not_assessed", "passed", "failed", "needs_review"]
    lifecycle_status: Literal["pending_review", "approved", "rejected", "withdrawn"]


class ExperimentCreateRequest(StrictRequest):
    phase: Literal[
        "ML0", "ML1", "ML2", "ML3", "ML4", "ML5", "ML6", "ML7", "ML8",
        "ML9", "ML10", "ML11", "ML12", "ML13", "ML14", "ML15", "ML16", "ML17",
    ]
    experiment_kind: Literal[
        "research", "pretraining", "fine_tuning", "post_training", "benchmark",
        "safety", "inference", "architecture", "tokenizer", "multilingual", "multimodal",
    ]
    name: str = Field(min_length=1, max_length=160)
    hypothesis: str = Field(min_length=1, max_length=2000)
    model_ref: str | None = Field(default=None, max_length=500)
    tokenizer_ref: str | None = Field(default=None, max_length=500)
    base_model_sha256: str | None = Field(default=None, min_length=64, max_length=64)
    code_revision: str | None = Field(default=None, max_length=200)
    random_seed: int | None = Field(default=None, ge=0, le=2_147_483_647, strict=True)
    config: dict[str, object]
    environment: dict[str, object]
    dataset_ids: list[str] = Field(default_factory=list, max_length=50)


class ExperimentCompleteRequest(StrictRequest):
    status: Literal["completed", "failed", "blocked"]
    metrics: dict[str, object] = Field(default_factory=dict)
    artifact_sha256: str | None = Field(default=None, min_length=64, max_length=64)


class ModelArtifactCreateRequest(StrictRequest):
    name: str = Field(min_length=1, max_length=160)
    version: str = Field(min_length=1, max_length=80)
    origin: Literal["external", "base", "pretrained", "fine_tuned", "adapter", "quantized"]
    artifact_sha256: str = Field(min_length=64, max_length=64)
    model_ref: str | None = Field(default=None, max_length=500)
    tokenizer_ref: str | None = Field(default=None, max_length=500)
    experiment_id: str | None = Field(default=None, max_length=80)
    license_id: str = Field(min_length=1, max_length=160)


class ModelArtifactReviewRequest(StrictRequest):
    license_status: Literal["needs_review", "approved", "restricted", "prohibited"]
    license_evidence_ref: str | None = Field(default=None, max_length=500)
    evaluation_status: Literal["not_evaluated", "passed", "failed"]
    evaluation_evidence_ref: str | None = Field(default=None, max_length=500)
    safety_status: Literal["not_assessed", "passed", "failed"]
    safety_evidence_ref: str | None = Field(default=None, max_length=500)


class EvidenceReferenceRequest(StrictRequest):
    evidence_ref: str = Field(min_length=1, max_length=500)


class ModelReleaseRequest(StrictRequest):
    release_evidence_ref: str = Field(min_length=1, max_length=500)


class BenchmarkCreateRequest(StrictRequest):
    artifact_id: str = Field(min_length=1, max_length=80)
    dataset_id: str = Field(min_length=1, max_length=80)
    task_name: str = Field(min_length=1, max_length=160)
    metric_name: str = Field(min_length=1, max_length=100)
    metric_value: float
    metric_unit: str = Field(min_length=1, max_length=40)
    evaluator_version: str = Field(min_length=1, max_length=80)
    config_sha256: str = Field(min_length=64, max_length=64)
    random_seed: int = Field(ge=0, le=2_147_483_647, strict=True)


def _raise_repository_error(exc: Exception) -> None:
    if isinstance(exc, MLLabNotFound):
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if isinstance(exc, MLLabConflictError):
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if isinstance(exc, MLLabValidationError):
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    raise exc


@router.get("/status")
def lab_status() -> dict[str, object]:
    """Describe implemented metadata capabilities without claiming training readiness."""
    return {
        "owner": "MR_SIAVASH_HUB_AI",
        "phase_range": ["ML0", "ML17"],
        "metadata_registry": True,
        "dataset_raw_content_storage": False,
        "training_execution_enabled": False,
        "model_downloads_enabled": False,
        "external_model_publication_enabled": False,
        "release_requires": [
            "approved_model_license_evidence",
            "evidence_backed_benchmark",
            "passing_model_evaluation",
            "passing_model_safety_review",
            "release_evidence_reference",
        ],
        "research_lab_readiness": "governed_metadata_foundation_only",
    }


@router.post("/datasets", status_code=status.HTTP_201_CREATED)
def create_dataset(
    payload: DatasetCreateRequest,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    try:
        return get_ml_lab_repository().create_dataset(owner_user_id=user.user_id, **payload.model_dump())
    except (MLLabNotFound, MLLabConflictError, MLLabValidationError) as exc:
        _raise_repository_error(exc)


@router.get("/datasets")
def list_datasets(
    user: Annotated[AuthenticatedUser, Depends(require_user)],
    limit: int = 50,
) -> dict[str, object]:
    try:
        items = get_ml_lab_repository().list_datasets(owner_user_id=user.user_id, limit=limit)
        return {"items": items, "count": len(items)}
    except (MLLabNotFound, MLLabConflictError, MLLabValidationError) as exc:
        _raise_repository_error(exc)


@router.post("/datasets/{dataset_id}/review")
def review_dataset(
    dataset_id: str,
    payload: DatasetReviewRequest,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    try:
        return get_ml_lab_repository().review_dataset(
            owner_user_id=user.user_id, dataset_id=dataset_id, **payload.model_dump()
        )
    except (MLLabNotFound, MLLabConflictError, MLLabValidationError) as exc:
        _raise_repository_error(exc)


@router.post("/experiments", status_code=status.HTTP_201_CREATED)
def create_experiment(
    payload: ExperimentCreateRequest,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    try:
        return get_ml_lab_repository().create_experiment(
            owner_user_id=user.user_id, **payload.model_dump()
        )
    except (MLLabNotFound, MLLabConflictError, MLLabValidationError) as exc:
        _raise_repository_error(exc)


@router.get("/experiments")
def list_experiments(
    user: Annotated[AuthenticatedUser, Depends(require_user)],
    limit: int = 50,
) -> dict[str, object]:
    try:
        items = get_ml_lab_repository().list_experiments(owner_user_id=user.user_id, limit=limit)
        return {"items": items, "count": len(items)}
    except (MLLabNotFound, MLLabConflictError, MLLabValidationError) as exc:
        _raise_repository_error(exc)


@router.post("/experiments/{experiment_id}/complete")
def complete_experiment(
    experiment_id: str,
    payload: ExperimentCompleteRequest,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    try:
        return get_ml_lab_repository().complete_experiment(
            owner_user_id=user.user_id, experiment_id=experiment_id, **payload.model_dump()
        )
    except (MLLabNotFound, MLLabConflictError, MLLabValidationError) as exc:
        _raise_repository_error(exc)


@router.post("/models/artifacts", status_code=status.HTTP_201_CREATED)
def create_model_artifact(
    payload: ModelArtifactCreateRequest,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    try:
        return get_ml_lab_repository().create_model_artifact(
            owner_user_id=user.user_id, **payload.model_dump()
        )
    except (MLLabNotFound, MLLabConflictError, MLLabValidationError) as exc:
        _raise_repository_error(exc)


@router.get("/models/artifacts")
def list_model_artifacts(
    user: Annotated[AuthenticatedUser, Depends(require_user)],
    limit: int = 50,
) -> dict[str, object]:
    try:
        items = get_ml_lab_repository().list_model_artifacts(owner_user_id=user.user_id, limit=limit)
        return {"items": items, "count": len(items)}
    except (MLLabNotFound, MLLabConflictError, MLLabValidationError) as exc:
        _raise_repository_error(exc)


@router.post("/models/artifacts/{artifact_id}/review")
def review_model_artifact(
    artifact_id: str,
    payload: ModelArtifactReviewRequest,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    try:
        return get_ml_lab_repository().review_model_artifact(
            owner_user_id=user.user_id, artifact_id=artifact_id, **payload.model_dump()
        )
    except (MLLabNotFound, MLLabConflictError, MLLabValidationError) as exc:
        _raise_repository_error(exc)


@router.post("/models/artifacts/{artifact_id}/release")
def release_model_artifact(
    artifact_id: str,
    payload: ModelReleaseRequest,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    try:
        return get_ml_lab_repository().release_model_artifact(
            owner_user_id=user.user_id, artifact_id=artifact_id,
            release_evidence_ref=payload.release_evidence_ref,
        )
    except (MLLabNotFound, MLLabConflictError, MLLabValidationError) as exc:
        _raise_repository_error(exc)


@router.post("/models/artifacts/{artifact_id}/retire")
def retire_model_artifact(
    artifact_id: str,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    try:
        return get_ml_lab_repository().retire_model_artifact(
            owner_user_id=user.user_id, artifact_id=artifact_id
        )
    except (MLLabNotFound, MLLabConflictError, MLLabValidationError) as exc:
        _raise_repository_error(exc)


@router.post("/benchmarks", status_code=status.HTTP_201_CREATED)
def create_benchmark(
    payload: BenchmarkCreateRequest,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    try:
        return get_ml_lab_repository().create_benchmark(
            owner_user_id=user.user_id, **payload.model_dump()
        )
    except (MLLabNotFound, MLLabConflictError, MLLabValidationError) as exc:
        _raise_repository_error(exc)


@router.get("/benchmarks")
def list_benchmarks(
    user: Annotated[AuthenticatedUser, Depends(require_user)],
    artifact_id: str | None = None,
    limit: int = 50,
) -> dict[str, object]:
    try:
        items = get_ml_lab_repository().list_benchmarks(
            owner_user_id=user.user_id, artifact_id=artifact_id, limit=limit
        )
        return {"items": items, "count": len(items)}
    except (MLLabNotFound, MLLabConflictError, MLLabValidationError) as exc:
        _raise_repository_error(exc)


@router.post("/benchmarks/{benchmark_id}/verify")
def verify_benchmark(
    benchmark_id: str,
    payload: EvidenceReferenceRequest,
    user: Annotated[AuthenticatedUser, Depends(require_user)],
) -> dict[str, object]:
    try:
        return get_ml_lab_repository().verify_benchmark(
            owner_user_id=user.user_id, benchmark_id=benchmark_id,
            evidence_ref=payload.evidence_ref,
        )
    except (MLLabNotFound, MLLabConflictError, MLLabValidationError) as exc:
        _raise_repository_error(exc)
