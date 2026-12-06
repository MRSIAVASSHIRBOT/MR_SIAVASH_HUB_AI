"""Versioned, bounded envelope for cross-product MAF evidence references.

The envelope is metadata only. Producer identity must be supplied by the
authenticated service principal and compared here; payload fields never
authenticate their own producer.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EvidenceProducer(StrEnum):
    HUB = "MR_SIAVASH_HUB_AI"
    EL_AI = "MR_SIAVASH_EL_AI"
    EL_AGENT = "MR_SIAVASH_EL_AGENT"
    WEBSITE = "MR_SIAVASH_AI"
    EL_IR_BOT = "MR_SIAVASH_EL_IR_BOT"


class EcosystemEvidenceType(StrEnum):
    CROSS_PROJECT_COORDINATION = "cross_project_coordination"
    ADAPTIVE_REPLANNING = "adaptive_replanning"
    RESEARCH_EXPERIMENT = "research_experiment"
    ECOSYSTEM_RELEASE = "ecosystem_release"


class AutonomyEvidenceEnvelope(BaseModel):
    """Untrusted transport envelope, accepted only after principal binding."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    contract_version: str = "1.0"
    evidence_type: EcosystemEvidenceType
    producer_product: EvidenceProducer
    owner_scope: str = Field(min_length=1, max_length=128)
    project_scope: str = Field(min_length=1, max_length=96)
    related_project_scope: str = Field(min_length=1, max_length=96)
    correlation_id: str = Field(min_length=1, max_length=128)
    work_order_id: str = Field(min_length=1, max_length=128)
    workflow_id: str | None = Field(default=None, max_length=36)
    occurred_at: datetime
    expires_at: datetime
    source_ref: str = Field(min_length=1, max_length=512)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    verifier_id: str = Field(min_length=1, max_length=96)

    @field_validator("contract_version")
    @classmethod
    def supported_contract_version(cls, value: str) -> str:
        if value != "1.0":
            raise ValueError("Unsupported autonomy evidence contract version")
        return value

    @field_validator("owner_scope", "project_scope", "related_project_scope", "correlation_id", "work_order_id", "source_ref", "verifier_id")
    @classmethod
    def reject_control_characters(cls, value: str) -> str:
        if any(ord(char) < 32 for char in value):
            raise ValueError("Evidence metadata contains control characters")
        return value

    @field_validator("workflow_id")
    @classmethod
    def validate_workflow_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = str(UUID(value))
        if normalized != value:
            raise ValueError("Workflow reference must be a canonical UUID")
        return value

    @model_validator(mode="after")
    def validate_time_window(self) -> "AutonomyEvidenceEnvelope":
        if self.occurred_at.tzinfo is None or self.expires_at.tzinfo is None:
            raise ValueError("Evidence timestamps must be timezone-aware")
        if self.expires_at <= self.occurred_at:
            raise ValueError("Evidence expiry must follow its occurrence time")
        if self.expires_at - self.occurred_at > timedelta(days=30):
            raise ValueError("Evidence validity window exceeds 30 days")
        return self


def verify_authenticated_producer(
    envelope: AutonomyEvidenceEnvelope,
    *,
    authenticated_product: EvidenceProducer,
    now: datetime | None = None,
) -> bool:
    """Bind envelope to transport-authenticated identity and reject stale/future evidence."""
    current = now or datetime.now(UTC)
    if current.tzinfo is None:
        raise ValueError("Verification time must be timezone-aware")
    if envelope.producer_product is not authenticated_product:
        return False
    if envelope.occurred_at > current + timedelta(minutes=5):
        return False
    if envelope.expires_at <= current:
        return False
    return True
