from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from mrhub.security.autonomy_evidence import (
    AutonomyEvidenceEnvelope,
    EcosystemEvidenceType,
    EvidenceProducer,
    verify_authenticated_producer,
)


def _envelope(**overrides):
    now = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
    values = {
        "evidence_type": EcosystemEvidenceType.CROSS_PROJECT_COORDINATION,
        "producer_product": EvidenceProducer.EL_AI,
        "owner_scope": "owner-123",
        "project_scope": "project-alpha",
        "related_project_scope": "project-hub",
        "correlation_id": "corr-123",
        "work_order_id": "wo-123",
        "workflow_id": "12345678-1234-4234-8234-123456789abc",
        "occurred_at": now - timedelta(minutes=1),
        "expires_at": now + timedelta(hours=1),
        "source_ref": "hub://evidence/123",
        "sha256": "a" * 64,
        "verifier_id": "hub.cross_project.v1",
    }
    values.update(overrides)
    return AutonomyEvidenceEnvelope(**values), now


def test_evidence_envelope_accepts_authenticated_matching_producer():
    envelope, now = _envelope()
    assert verify_authenticated_producer(
        envelope,
        authenticated_product=EvidenceProducer.EL_AI,
        now=now,
    )


def test_evidence_envelope_rejects_producer_identity_mismatch():
    envelope, now = _envelope()
    assert not verify_authenticated_producer(
        envelope,
        authenticated_product=EvidenceProducer.EL_AGENT,
        now=now,
    )


def test_evidence_envelope_rejects_expired_and_future_evidence():
    expired, now = _envelope(expires_at=datetime(2026, 11, 29, 11, 59, tzinfo=UTC))
    future, _ = _envelope(occurred_at=datetime(2026, 11, 29, 13, 0, tzinfo=UTC))
    assert not verify_authenticated_producer(
        expired, authenticated_product=EvidenceProducer.EL_AI, now=now
    )
    assert not verify_authenticated_producer(
        future, authenticated_product=EvidenceProducer.EL_AI, now=now
    )


def test_evidence_envelope_rejects_bad_digest_and_unknown_fields():
    with pytest.raises(ValidationError):
        _envelope(sha256="not-a-digest")
    with pytest.raises(ValidationError):
        _envelope(untrusted_autonomy_level=8)


def test_evidence_envelope_rejects_long_lifetime_and_naive_timestamps():
    with pytest.raises(ValidationError):
        _envelope(
            expires_at=datetime(2027, 1, 1, 0, 0, tzinfo=UTC)
        )
    with pytest.raises(ValidationError):
        _envelope(occurred_at=datetime(2026, 11, 29, 12, 0))



def test_l5_requires_two_distinct_authenticated_products_and_linked_work_order():
    from mrhub.security.autonomy import (
        AutonomyEvidence,
        autonomy_assessment_for_cross_project_evidence,
    )

    first, now = _envelope(producer_product=EvidenceProducer.EL_AI)
    second, _ = _envelope(
        producer_product=EvidenceProducer.EL_AGENT,
        project_scope="project-beta",
        source_ref="hub://evidence/456",
        sha256="b" * 64,
    )
    prior = AutonomyEvidence(
        recommendations_validated=True,
        single_step_execution_verified=True,
        bounded_workflow_verified=True,
        multi_step_recovery_verified=True,
    )
    assessment = autonomy_assessment_for_cross_project_evidence(
        prior_evidence=prior,
        evidence=[
            (first, EvidenceProducer.EL_AI),
            (second, EvidenceProducer.EL_AGENT),
        ],
        authenticated_owner_scope="owner-123",
        expected_project_scope="project-hub",
        cross_project_grants_verified=True,
        now=now,
    )
    assert assessment.current_level == 5
    assert assessment.evidence.cross_project_coordination_verified is True


def test_l5_rejects_duplicate_producer_and_mismatched_lineage():
    from mrhub.security.autonomy import (
        AutonomyEvidence,
        autonomy_assessment_for_cross_project_evidence,
    )

    first, now = _envelope(producer_product=EvidenceProducer.EL_AI)
    duplicate, _ = _envelope(
        producer_product=EvidenceProducer.EL_AI,
        source_ref="hub://evidence/789",
        sha256="c" * 64,
    )
    prior = AutonomyEvidence(
        recommendations_validated=True,
        single_step_execution_verified=True,
        bounded_workflow_verified=True,
        multi_step_recovery_verified=True,
    )
    duplicate_assessment = autonomy_assessment_for_cross_project_evidence(
        prior_evidence=prior,
        evidence=[
            (first, EvidenceProducer.EL_AI),
            (duplicate, EvidenceProducer.EL_AI),
        ],
        authenticated_owner_scope="owner-123",
        expected_project_scope="project-hub",
        cross_project_grants_verified=True,
        now=now,
    )
    assert duplicate_assessment.current_level == 4

    mismatched, _ = _envelope(
        producer_product=EvidenceProducer.EL_AGENT,
        project_scope="project-beta",
        correlation_id="different-correlation",
        source_ref="hub://evidence/987",
        sha256="d" * 64,
    )
    mismatch_assessment = autonomy_assessment_for_cross_project_evidence(
        prior_evidence=prior,
        evidence=[
            (first, EvidenceProducer.EL_AI),
            (mismatched, EvidenceProducer.EL_AGENT),
        ],
        authenticated_owner_scope="owner-123",
        expected_project_scope="project-hub",
        cross_project_grants_verified=True,
        now=now,
    )
    assert mismatch_assessment.current_level == 4


def test_l5_requires_server_verified_project_grants():
    from mrhub.security.autonomy import (
        AutonomyEvidence,
        autonomy_assessment_for_cross_project_evidence,
    )

    first, now = _envelope(producer_product=EvidenceProducer.EL_AI)
    second, _ = _envelope(
        producer_product=EvidenceProducer.EL_AGENT,
        project_scope="project-beta",
        source_ref="hub://evidence/456",
        sha256="b" * 64,
    )
    prior = AutonomyEvidence(
        recommendations_validated=True,
        single_step_execution_verified=True,
        bounded_workflow_verified=True,
        multi_step_recovery_verified=True,
    )
    assessment = autonomy_assessment_for_cross_project_evidence(
        prior_evidence=prior,
        evidence=[
            (first, EvidenceProducer.EL_AI),
            (second, EvidenceProducer.EL_AGENT),
        ],
        authenticated_owner_scope="owner-123",
        expected_project_scope="project-hub",
        cross_project_grants_verified=False,
        now=now,
    )
    assert assessment.current_level == 4
