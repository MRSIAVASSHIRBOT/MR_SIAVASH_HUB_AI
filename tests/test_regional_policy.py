from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from mrhub.security.region_policy import (
    DataClassification,
    RegionalPolicyDecision,
    RegionalPolicyEngine,
    RegionalPolicyReason,
    RegionalTransferRequest,
    RegionProfile,
    RegionReviewStatus,
)

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)


def profile(region_id: str, **overrides) -> RegionProfile:
    values = {
        "region_id": region_id,
        "jurisdictions": frozenset({"AZ" if region_id == "region-a" else "EU"}),
        "policy_version": "v1",
        "policy_owner": "governance.team",
        "review_status": RegionReviewStatus.APPROVED,
        "reviewed_by": "qualified-reviewer-1",
        "review_evidence_ref": "evidence:review-001",
        "reviewed_at": NOW - timedelta(days=1),
        "review_expires_at": NOW + timedelta(days=30),
        "allowed_data_classifications": frozenset({DataClassification.PUBLIC}),
        "allowed_purposes": frozenset({"public-content-summary"}),
        "allowed_providers": frozenset({"local-provider"}),
        "allowed_models": frozenset({"safe-model-v1"}),
    }
    values.update(overrides)
    return RegionProfile(**values)


def request(**overrides) -> RegionalTransferRequest:
    values = {
        "source_region": "region-a",
        "destination_region": "region-a",
        "source_jurisdiction": "AZ",
        "destination_jurisdiction": "AZ",
        "data_classification": DataClassification.PUBLIC,
        "purpose": "public-content-summary",
        "provider_id": "local-provider",
        "model_id": "safe-model-v1",
    }
    values.update(overrides)
    return RegionalTransferRequest(**values)


def test_same_region_processing_requires_reviewed_explicit_allow_lists():
    result = RegionalPolicyEngine({"region-a": profile("region-a")}).evaluate(
        request(), evaluated_at=NOW
    )

    assert result.decision is RegionalPolicyDecision.ALLOW
    assert result.reason is RegionalPolicyReason.POLICY_CHECKS_PASSED
    assert result.policy_versions == ("v1",)
    assert result.source_jurisdiction == "AZ"
    assert result.destination_jurisdiction == "AZ"
    assert result.evaluation_only is True
    assert result.execution_authorized is False
    assert result.transfer_executed is False


def test_cross_region_processing_requires_mutual_permission():
    source = profile(
        "region-a",
        allowed_outbound_regions=frozenset({"region-b"}),
        allowed_outbound_jurisdictions=frozenset({"EU"}),
    )
    destination = profile(
        "region-b",
        allowed_inbound_regions=frozenset({"region-a"}),
        allowed_inbound_jurisdictions=frozenset({"AZ"}),
    )
    engine = RegionalPolicyEngine({"region-a": source, "region-b": destination})

    result = engine.evaluate(
        request(destination_region="region-b", destination_jurisdiction="EU"),
        evaluated_at=NOW,
    )

    assert result.decision is RegionalPolicyDecision.ALLOW
    assert result.policy_versions == ("v1", "v1")
    assert result.transfer_executed is False


def test_one_sided_cross_region_permission_is_denied():
    source = profile("region-a", allowed_outbound_regions=frozenset({"region-b"}))
    destination = profile("region-b")
    result = RegionalPolicyEngine(
        {"region-a": source, "region-b": destination}
    ).evaluate(
        request(destination_region="region-b", destination_jurisdiction="EU"),
        evaluated_at=NOW,
    )

    assert result.decision is RegionalPolicyDecision.DENY
    assert result.reason is RegionalPolicyReason.CROSS_BORDER_NOT_ALLOWED


@pytest.mark.parametrize(
    ("payload", "reason"),
    [
        ({"source_region": "unknown"}, RegionalPolicyReason.UNKNOWN_SOURCE_REGION),
        ({"destination_region": "unknown"}, RegionalPolicyReason.UNKNOWN_DESTINATION_REGION),
    ],
)
def test_unknown_region_is_denied(payload, reason):
    engine = RegionalPolicyEngine({"region-a": profile("region-a")})
    result = engine.evaluate(request(**payload), evaluated_at=NOW)

    assert result.decision is RegionalPolicyDecision.DENY
    assert result.reason is reason


def test_unreviewed_region_requires_review():
    unreviewed = RegionProfile(
        region_id="region-a",
        jurisdictions=frozenset({"AZ"}),
        policy_version="v1",
        policy_owner="governance.team",
    )
    result = RegionalPolicyEngine({"region-a": unreviewed}).evaluate(
        request(), evaluated_at=NOW
    )

    assert result.decision is RegionalPolicyDecision.REQUIRE_REVIEW
    assert result.reason is RegionalPolicyReason.SOURCE_REVIEW_REQUIRED


def test_expired_review_requires_fresh_review():
    expired = profile("region-a", review_expires_at=NOW - timedelta(seconds=1))
    result = RegionalPolicyEngine({"region-a": expired}).evaluate(
        request(), evaluated_at=NOW
    )

    assert result.decision is RegionalPolicyDecision.REQUIRE_REVIEW
    assert result.reason is RegionalPolicyReason.SOURCE_REVIEW_EXPIRED


def test_suspended_policy_is_denied():
    suspended = profile(
        "region-a", review_status=RegionReviewStatus.SUSPENDED
    )
    result = RegionalPolicyEngine({"region-a": suspended}).evaluate(
        request(), evaluated_at=NOW
    )

    assert result.decision is RegionalPolicyDecision.DENY
    assert result.reason is RegionalPolicyReason.SOURCE_POLICY_SUSPENDED


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        (
            {"allowed_data_classifications": frozenset()},
            RegionalPolicyReason.DATA_CLASSIFICATION_NOT_ALLOWED,
        ),
        ({"allowed_providers": frozenset()}, RegionalPolicyReason.PROVIDER_NOT_ALLOWED),
        ({"allowed_models": frozenset()}, RegionalPolicyReason.MODEL_NOT_ALLOWED),
        ({"allowed_purposes": frozenset()}, RegionalPolicyReason.PURPOSE_NOT_ALLOWED),
    ],
)
def test_empty_allow_lists_deny_processing(changes, reason):
    engine = RegionalPolicyEngine({"region-a": profile("region-a", **changes)})
    result = engine.evaluate(request(), evaluated_at=NOW)

    assert result.decision is RegionalPolicyDecision.DENY
    assert result.reason is reason


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"allowed_models": frozenset()}, RegionalPolicyReason.MODEL_NOT_ALLOWED),
        ({"allowed_providers": frozenset()}, RegionalPolicyReason.PROVIDER_NOT_ALLOWED),
        (
            {"allowed_data_classifications": frozenset()},
            RegionalPolicyReason.DATA_CLASSIFICATION_NOT_ALLOWED,
        ),
        ({"allowed_purposes": frozenset()}, RegionalPolicyReason.PURPOSE_NOT_ALLOWED),
    ],
)
def test_destination_policy_must_allow_requested_data_provider_and_model(changes, reason):
    source = profile(
        "region-a",
        allowed_outbound_regions=frozenset({"region-b"}),
        allowed_outbound_jurisdictions=frozenset({"EU"}),
    )
    destination = profile(
        "region-b",
        allowed_inbound_regions=frozenset({"region-a"}),
        allowed_inbound_jurisdictions=frozenset({"AZ"}),
        **changes,
    )
    engine = RegionalPolicyEngine({"region-a": source, "region-b": destination})
    result = engine.evaluate(
        request(destination_region="region-b", destination_jurisdiction="EU"),
        evaluated_at=NOW,
    )

    assert result.decision is RegionalPolicyDecision.DENY
    assert result.reason is reason


def test_approved_profile_requires_reviewer_evidence_and_validity():
    with pytest.raises(ValidationError):
        RegionProfile(
            region_id="region-a",
            jurisdictions=frozenset({"AZ"}),
            policy_version="v1",
            policy_owner="governance.team",
            review_status=RegionReviewStatus.APPROVED,
        )


def test_policy_owner_cannot_act_as_independent_reviewer():
    with pytest.raises(ValidationError, match="cannot independently review"):
        profile("region-a", reviewed_by="governance.team")


def test_naive_review_timestamps_are_rejected():
    with pytest.raises(ValidationError):
        profile("region-a", reviewed_at=datetime(2026, 11, 28, 12, 0))


def test_registry_key_must_match_profile_identity():
    with pytest.raises(ValueError, match="registry key"):
        RegionalPolicyEngine({"wrong-key": profile("region-a")})


def test_request_rejects_unknown_fields_and_blank_purpose():
    with pytest.raises(ValidationError):
        RegionalTransferRequest(**request().model_dump(), legal_approval=True)
    with pytest.raises(ValidationError):
        request(purpose="not a valid purpose id")


def test_evaluation_timestamp_must_be_timezone_aware():
    engine = RegionalPolicyEngine({"region-a": profile("region-a")})
    with pytest.raises(ValueError, match="timezone"):
        engine.evaluate(request(), evaluated_at=datetime(2026, 11, 29, 12, 0))


def test_source_jurisdiction_must_belong_to_source_region():
    engine = RegionalPolicyEngine({"region-a": profile("region-a")})
    result = engine.evaluate(request(source_jurisdiction="US"), evaluated_at=NOW)

    assert result.decision is RegionalPolicyDecision.DENY
    assert result.reason is RegionalPolicyReason.SOURCE_JURISDICTION_NOT_IN_PROFILE


def test_destination_jurisdiction_must_belong_to_destination_region():
    engine = RegionalPolicyEngine({"region-a": profile("region-a")})
    result = engine.evaluate(request(destination_jurisdiction="EU"), evaluated_at=NOW)

    assert result.decision is RegionalPolicyDecision.DENY
    assert result.reason is RegionalPolicyReason.DESTINATION_JURISDICTION_NOT_IN_PROFILE


def test_same_region_cross_jurisdiction_requires_mutual_permission():
    region = profile(
        "region-a",
        jurisdictions=frozenset({"AZ", "EU"}),
        allowed_outbound_jurisdictions=frozenset({"EU"}),
        allowed_inbound_jurisdictions=frozenset({"AZ"}),
    )
    result = RegionalPolicyEngine({"region-a": region}).evaluate(
        request(destination_jurisdiction="EU"), evaluated_at=NOW
    )

    assert result.decision is RegionalPolicyDecision.ALLOW


def test_same_region_cross_jurisdiction_without_mutual_permission_is_denied():
    region = profile(
        "region-a",
        jurisdictions=frozenset({"AZ", "EU"}),
        allowed_outbound_jurisdictions=frozenset({"EU"}),
    )
    result = RegionalPolicyEngine({"region-a": region}).evaluate(
        request(destination_jurisdiction="EU"), evaluated_at=NOW
    )

    assert result.decision is RegionalPolicyDecision.DENY
    assert result.reason is RegionalPolicyReason.CROSS_JURISDICTION_NOT_ALLOWED


def test_review_with_future_effective_time_requires_review():
    future = profile(
        "region-a",
        reviewed_at=NOW + timedelta(days=1),
        review_expires_at=NOW + timedelta(days=31),
    )
    result = RegionalPolicyEngine({"region-a": future}).evaluate(
        request(), evaluated_at=NOW
    )

    assert result.decision is RegionalPolicyDecision.REQUIRE_REVIEW
    assert result.reason is RegionalPolicyReason.SOURCE_REVIEW_NOT_EFFECTIVE
