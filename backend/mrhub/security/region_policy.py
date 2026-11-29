"""Fail-closed policy evaluation for region-scoped data processing.

This module evaluates declarative regional policies only. It does not move data,
authorize an execution by itself, or determine what the law requires in a jurisdiction.
"""

from collections.abc import Mapping
from datetime import UTC, datetime
from enum import StrEnum
from types import MappingProxyType
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

RegionId = Annotated[
    str, Field(min_length=2, max_length=32, pattern=r"^[a-z][a-z0-9-]*$", strict=True)
]
JurisdictionId = Annotated[
    str, Field(min_length=2, max_length=32, pattern=r"^[A-Z0-9][A-Z0-9_-]*$", strict=True)
]
PolicyReference = Annotated[
    str,
    Field(
        min_length=3,
        max_length=160,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:/@#-]*$",
        strict=True,
    ),
]
ProviderId = Annotated[
    str, Field(min_length=2, max_length=80, pattern=r"^[a-z][a-z0-9_.:-]*$", strict=True)
]
ModelId = Annotated[
    str,
    Field(min_length=2, max_length=120, pattern=r"^[a-z][a-z0-9_.:/-]*$", strict=True),
]
PurposeId = Annotated[
    str, Field(min_length=3, max_length=80, pattern=r"^[a-z][a-z0-9-]*$", strict=True)
]


class DataClassification(StrEnum):
    """Internal classification labels; jurisdiction-specific labels map to these."""

    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


class RegionReviewStatus(StrEnum):
    UNREVIEWED = "unreviewed"
    APPROVED = "approved"
    SUSPENDED = "suspended"


class RegionalPolicyDecision(StrEnum):
    ALLOW = "allow"
    REQUIRE_REVIEW = "require_review"
    DENY = "deny"


class RegionalPolicyReason(StrEnum):
    POLICY_CHECKS_PASSED = "policy_checks_passed"
    UNKNOWN_SOURCE_REGION = "unknown_source_region"
    UNKNOWN_DESTINATION_REGION = "unknown_destination_region"
    SOURCE_JURISDICTION_NOT_IN_PROFILE = "source_jurisdiction_not_in_profile"
    DESTINATION_JURISDICTION_NOT_IN_PROFILE = "destination_jurisdiction_not_in_profile"
    CROSS_JURISDICTION_NOT_ALLOWED = "cross_jurisdiction_not_allowed"
    PURPOSE_NOT_ALLOWED = "purpose_not_allowed"
    SOURCE_REVIEW_NOT_EFFECTIVE = "source_review_not_effective"
    DESTINATION_REVIEW_NOT_EFFECTIVE = "destination_review_not_effective"
    SOURCE_REVIEW_REQUIRED = "source_review_required"
    DESTINATION_REVIEW_REQUIRED = "destination_review_required"
    SOURCE_REVIEW_EXPIRED = "source_review_expired"
    DESTINATION_REVIEW_EXPIRED = "destination_review_expired"
    SOURCE_POLICY_SUSPENDED = "source_policy_suspended"
    DESTINATION_POLICY_SUSPENDED = "destination_policy_suspended"
    CROSS_BORDER_NOT_ALLOWED = "cross_border_not_allowed"
    DATA_CLASSIFICATION_NOT_ALLOWED = "data_classification_not_allowed"
    PROVIDER_NOT_ALLOWED = "provider_not_allowed"
    MODEL_NOT_ALLOWED = "model_not_allowed"


class RegionProfile(BaseModel):
    """Reviewed policy facts for one logical processing region.

    Empty allow-lists intentionally mean that processing is not approved.
    A profile is usable only with accountable, time-bounded review evidence.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    region_id: RegionId
    jurisdictions: frozenset[JurisdictionId] = Field(min_length=1, max_length=16)
    policy_version: str = Field(
        min_length=1,
        max_length=40,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$",
        strict=True,
    )
    policy_owner: PolicyReference
    review_status: RegionReviewStatus = RegionReviewStatus.UNREVIEWED
    reviewed_by: PolicyReference | None = None
    review_evidence_ref: PolicyReference | None = None
    reviewed_at: datetime | None = None
    review_expires_at: datetime | None = None
    allowed_data_classifications: frozenset[DataClassification] = Field(
        default_factory=frozenset, max_length=4
    )
    allowed_inbound_regions: frozenset[RegionId] = Field(
        default_factory=frozenset, max_length=64
    )
    allowed_outbound_regions: frozenset[RegionId] = Field(
        default_factory=frozenset, max_length=64
    )
    allowed_inbound_jurisdictions: frozenset[JurisdictionId] = Field(
        default_factory=frozenset, max_length=64
    )
    allowed_outbound_jurisdictions: frozenset[JurisdictionId] = Field(
        default_factory=frozenset, max_length=64
    )
    allowed_purposes: frozenset[PurposeId] = Field(default_factory=frozenset, max_length=64)
    allowed_providers: frozenset[ProviderId] = Field(default_factory=frozenset, max_length=64)
    allowed_models: frozenset[ModelId] = Field(default_factory=frozenset, max_length=256)

    @field_validator("reviewed_at", "review_expires_at")
    @classmethod
    def require_aware_review_timestamps(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("review timestamps must include a timezone")
        return value.astimezone(UTC)

    @model_validator(mode="after")
    def validate_approval_evidence(self) -> "RegionProfile":
        if self.review_status is RegionReviewStatus.APPROVED:
            required = (
                self.reviewed_by,
                self.review_evidence_ref,
                self.reviewed_at,
                self.review_expires_at,
            )
            if any(item is None for item in required):
                raise ValueError(
                    "approved regional policies require reviewer, evidence and validity dates"
                )
            assert self.reviewed_at is not None
            assert self.review_expires_at is not None
            if self.review_expires_at <= self.reviewed_at:
                raise ValueError("review_expires_at must be later than reviewed_at")
            if self.reviewed_by == self.policy_owner:
                raise ValueError("policy owner cannot independently review its own policy")
        return self


class RegionalTransferRequest(BaseModel):
    """Validated facts for a proposed data-processing location decision."""

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    source_region: RegionId
    destination_region: RegionId
    source_jurisdiction: JurisdictionId
    destination_jurisdiction: JurisdictionId
    data_classification: DataClassification
    purpose: PurposeId
    provider_id: ProviderId
    model_id: ModelId


class RegionalPolicyResult(BaseModel):
    """Policy evaluation output; it is never an execution or transfer receipt."""

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    decision: RegionalPolicyDecision
    reason: RegionalPolicyReason
    source_region: RegionId
    destination_region: RegionId
    source_jurisdiction: JurisdictionId
    destination_jurisdiction: JurisdictionId
    policy_versions: tuple[str, ...] = ()
    evaluated_at: datetime
    evaluation_only: Literal[True] = True
    execution_authorized: Literal[False] = False
    transfer_executed: Literal[False] = False


class RegionalPolicyEngine:
    """Evaluate transfers against explicit, mutually compatible regional profiles."""

    def __init__(self, profiles: Mapping[str, RegionProfile]) -> None:
        normalized: dict[str, RegionProfile] = {}
        for key, profile in profiles.items():
            if key != profile.region_id:
                raise ValueError("profile registry key must match profile.region_id")
            normalized[key] = profile
        self._profiles = MappingProxyType(normalized)

    def evaluate(
        self,
        request: RegionalTransferRequest,
        *,
        evaluated_at: datetime | None = None,
    ) -> RegionalPolicyResult:
        """Return a deterministic policy result without performing the transfer."""
        now = evaluated_at or datetime.now(UTC)
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("evaluated_at must include a timezone")
        now = now.astimezone(UTC)

        source = self._profiles.get(request.source_region)
        if source is None:
            return self._result(
                request, RegionalPolicyDecision.DENY,
                RegionalPolicyReason.UNKNOWN_SOURCE_REGION, now,
            )

        destination = self._profiles.get(request.destination_region)
        if destination is None:
            return self._result(
                request, RegionalPolicyDecision.DENY,
                RegionalPolicyReason.UNKNOWN_DESTINATION_REGION, now,
                (source.policy_version,),
            )

        profiles = (source,) if source.region_id == destination.region_id else (source, destination)
        versions = tuple(profile.policy_version for profile in profiles)

        if request.source_jurisdiction not in source.jurisdictions:
            return self._result(
                request, RegionalPolicyDecision.DENY,
                RegionalPolicyReason.SOURCE_JURISDICTION_NOT_IN_PROFILE, now, versions,
            )
        if request.destination_jurisdiction not in destination.jurisdictions:
            return self._result(
                request, RegionalPolicyDecision.DENY,
                RegionalPolicyReason.DESTINATION_JURISDICTION_NOT_IN_PROFILE, now, versions,
            )

        for index, profile in enumerate(profiles):
            role = "source" if index == 0 else "destination"
            if profile.review_status is RegionReviewStatus.SUSPENDED:
                reason = (
                    RegionalPolicyReason.SOURCE_POLICY_SUSPENDED
                    if role == "source"
                    else RegionalPolicyReason.DESTINATION_POLICY_SUSPENDED
                )
                return self._result(
                    request, RegionalPolicyDecision.DENY, reason, now, versions
                )
            if profile.review_status is not RegionReviewStatus.APPROVED:
                reason = (
                    RegionalPolicyReason.SOURCE_REVIEW_REQUIRED
                    if role == "source"
                    else RegionalPolicyReason.DESTINATION_REVIEW_REQUIRED
                )
                return self._result(
                    request, RegionalPolicyDecision.REQUIRE_REVIEW, reason, now, versions
                )
            if profile.reviewed_at is None or profile.reviewed_at > now:
                reason = (
                    RegionalPolicyReason.SOURCE_REVIEW_NOT_EFFECTIVE
                    if role == "source"
                    else RegionalPolicyReason.DESTINATION_REVIEW_NOT_EFFECTIVE
                )
                return self._result(
                    request, RegionalPolicyDecision.REQUIRE_REVIEW, reason, now, versions
                )
            if profile.review_expires_at is None or profile.review_expires_at <= now:
                reason = (
                    RegionalPolicyReason.SOURCE_REVIEW_EXPIRED
                    if role == "source"
                    else RegionalPolicyReason.DESTINATION_REVIEW_EXPIRED
                )
                return self._result(
                    request, RegionalPolicyDecision.REQUIRE_REVIEW, reason, now, versions
                )

        if source.region_id != destination.region_id and (
            destination.region_id not in source.allowed_outbound_regions
            or source.region_id not in destination.allowed_inbound_regions
        ):
            return self._result(
                request, RegionalPolicyDecision.DENY,
                RegionalPolicyReason.CROSS_BORDER_NOT_ALLOWED, now, versions,
            )

        if request.source_jurisdiction != request.destination_jurisdiction and (
            request.destination_jurisdiction not in source.allowed_outbound_jurisdictions
            or request.source_jurisdiction not in destination.allowed_inbound_jurisdictions
        ):
            return self._result(
                request, RegionalPolicyDecision.DENY,
                RegionalPolicyReason.CROSS_JURISDICTION_NOT_ALLOWED, now, versions,
            )

        for profile in profiles:
            checks = (
                (
                    request.purpose in profile.allowed_purposes,
                    RegionalPolicyReason.PURPOSE_NOT_ALLOWED,
                ),
                (
                    request.data_classification in profile.allowed_data_classifications,
                    RegionalPolicyReason.DATA_CLASSIFICATION_NOT_ALLOWED,
                ),
                (
                    request.provider_id in profile.allowed_providers,
                    RegionalPolicyReason.PROVIDER_NOT_ALLOWED,
                ),
                (
                    request.model_id in profile.allowed_models,
                    RegionalPolicyReason.MODEL_NOT_ALLOWED,
                ),
            )
            for allowed, reason in checks:
                if not allowed:
                    return self._result(
                        request, RegionalPolicyDecision.DENY, reason, now, versions
                    )

        return self._result(
            request, RegionalPolicyDecision.ALLOW,
            RegionalPolicyReason.POLICY_CHECKS_PASSED, now, versions,
        )

    @staticmethod
    def _result(
        request: RegionalTransferRequest,
        decision: RegionalPolicyDecision,
        reason: RegionalPolicyReason,
        evaluated_at: datetime,
        policy_versions: tuple[str, ...] = (),
    ) -> RegionalPolicyResult:
        return RegionalPolicyResult(
            decision=decision,
            reason=reason,
            source_region=request.source_region,
            destination_region=request.destination_region,
            source_jurisdiction=request.source_jurisdiction,
            destination_jurisdiction=request.destination_jurisdiction,
            policy_versions=policy_versions,
            evaluated_at=evaluated_at,
        )
