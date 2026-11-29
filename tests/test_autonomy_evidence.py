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
