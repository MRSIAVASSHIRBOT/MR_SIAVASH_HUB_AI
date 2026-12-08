from mrhub.security.autonomy import (
    AutonomyEvidence,
    AutonomyLevel,
    assess_autonomy,
    autonomy_assessment_for_plan,
)


def test_autonomy_defaults_to_observation_without_verified_evidence():
    assessment = assess_autonomy(AutonomyEvidence())
    assert assessment.current_level == AutonomyLevel.OBSERVATION
    assert assessment.maximum_verified_level == 0


def test_autonomy_requires_contiguous_verified_gates():
    assessment = assess_autonomy(
        AutonomyEvidence(
            recommendations_validated=True,
            single_step_execution_verified=True,
            bounded_workflow_verified=True,
            multi_step_recovery_verified=True,
            cross_project_coordination_verified=True,
            adaptive_replanning_verified=True,
            research_and_prototype_verified=True,
            ecosystem_evolution_verified=True,
        )
    )
    assert assessment.current_level == 8
    assert assessment.current_level_name == "Autonomous Ecosystem Evolution"


def test_autonomy_does_not_skip_missing_lower_level_gate():
    assessment = assess_autonomy(
        AutonomyEvidence(
            recommendations_validated=True,
            single_step_execution_verified=True,
            bounded_workflow_verified=False,
            multi_step_recovery_verified=True,
            ecosystem_evolution_verified=True,
        )
    )
    assert assessment.current_level == 2


def test_plan_readiness_is_not_execution_evidence():
    assessment = autonomy_assessment_for_plan(
        planning_completed=True,
        all_requested_tools_registered=True,
        execution_ready=True,
    )
    assert assessment.current_level == 1
    assert assessment.evidence.single_step_execution_verified is False
    assert assessment.evidence.bounded_workflow_verified is False


def _workflow_snapshot(*, status="succeeded", tool_status="succeeded"):
    return {
        "workflow_id": "12345678-1234-4234-8234-123456789abc",
        "status": status,
        "steps": [
            {
                "step_id": "step-id-1",
                "step_key": "step-1",
                "step_kind": "provider_selection",
                "status": "succeeded",
                "depends_on": [],
                "input_digest": None,
                "output_digest": "a" * 64,
                "attempt_count": 1,
            },
            {
                "step_id": "step-id-2",
                "step_key": "tool-1",
                "step_kind": "safe_tool",
                "step_name": "text.echo",
                "status": tool_status,
                "depends_on": ["step-1"],
                "input_digest": "b" * 64,
                "output_digest": "c" * 64 if tool_status == "succeeded" else None,
                "attempt_count": 1,
            },
        ],
        "step_attempts": [
            {
                "attempt_id": "tool-attempt-1",
                "step_id": "step-id-2",
                "step_key": "tool-1",
                "attempt_number": 1,
                "status": "succeeded",
                "error_code": None,
            },
        ],
        "tool_lifecycle_events": [
            {
                "event_type": "agent.workflow.tool.authorization_granted",
                "outcome": "authorization_granted",
                "metadata": {
                    "step_id": "step-id-2",
                    "attempt_id": "tool-attempt-1",
                    "attempt_number": 1,
                    "tool_name": "text.echo",
                    "input_digest": "b" * 64,
                },
            },
            {
                "event_type": "agent.workflow.tool.succeeded",
                "outcome": "succeeded",
                "metadata": {
                    "step_id": "step-id-2",
                    "attempt_id": "tool-attempt-1",
                    "attempt_number": 1,
                    "tool_name": "text.echo",
                    "input_digest": "b" * 64,
                    "output_digest": "c" * 64,
                },
            },
        ],
    }


def test_verified_single_tool_workflow_promotes_to_l3():
    from mrhub.security.autonomy import (
        autonomy_assessment_for_verified_workflow_snapshot,
    )

    assessment = autonomy_assessment_for_verified_workflow_snapshot(
        _workflow_snapshot(),
        expected_workflow_id="12345678-1234-4234-8234-123456789abc",
        owner_user_id="owner-1",
    )
    assert assessment.current_level == 3
    assert assessment.evidence.single_step_execution_verified is True
    assert assessment.evidence.bounded_workflow_verified is True
    assert assessment.evidence.multi_step_recovery_verified is False


def test_verified_single_step_requires_terminal_success_and_digests():
    from mrhub.security.autonomy import (
        autonomy_assessment_for_verified_workflow_snapshot,
    )

    assessment = autonomy_assessment_for_verified_workflow_snapshot(
        _workflow_snapshot(tool_status="failed"),
        expected_workflow_id="12345678-1234-4234-8234-123456789abc",
        owner_user_id="owner-1",
    )
    assert assessment.current_level == 1
    assert assessment.evidence.single_step_execution_verified is False


def test_workflow_assessment_rejects_wrong_owner_context_or_workflow_id():
    from mrhub.security.autonomy import (
        autonomy_assessment_for_verified_workflow_snapshot,
    )

    snapshot = _workflow_snapshot()
    wrong_id = autonomy_assessment_for_verified_workflow_snapshot(
        snapshot,
        expected_workflow_id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
        owner_user_id="owner-1",
    )
    missing_owner = autonomy_assessment_for_verified_workflow_snapshot(
        snapshot,
        expected_workflow_id=snapshot["workflow_id"],
        owner_user_id="",
    )
    assert wrong_id.current_level == 0
    assert missing_owner.current_level == 0


def test_workflow_assessment_rejects_incomplete_dependency_closure():
    from mrhub.security.autonomy import (
        autonomy_assessment_for_verified_workflow_snapshot,
    )

    snapshot = _workflow_snapshot()
    snapshot["steps"][1]["depends_on"] = ["missing-step"]
    assessment = autonomy_assessment_for_verified_workflow_snapshot(
        snapshot,
        expected_workflow_id=snapshot["workflow_id"],
        owner_user_id="owner-1",
    )
    assert assessment.current_level == 2
    assert assessment.evidence.bounded_workflow_verified is False



def _recovered_workflow_snapshot():
    import hashlib

    snapshot = _workflow_snapshot()
    snapshot["request_digest"] = "d" * 64
    snapshot["steps"][1]["attempt_count"] = 2
    first_digest = hashlib.sha256(
        f"{snapshot['request_digest']}:step-1:{'a' * 64}".encode()
    ).hexdigest()
    second_digest = hashlib.sha256(
        f"{first_digest}:tool-1:{'c' * 64}".encode()
    ).hexdigest()
    snapshot["checkpoints"] = [
        {
            "checkpoint_id": "checkpoint-1",
            "checkpoint_version": 1,
            "step_number": 1,
            "step_key": "step-1",
            "state_digest": first_digest,
        },
        {
            "checkpoint_id": "checkpoint-2",
            "checkpoint_version": 2,
            "step_number": 2,
            "step_key": "tool-1",
            "state_digest": second_digest,
        },
    ]
    snapshot["step_attempts"] = [
        {
            "attempt_id": "attempt-1",
            "step_id": "step-id-1",
            "step_key": "step-1",
            "attempt_number": 1,
            "status": "succeeded",
            "error_code": None,
        },
        {
            "attempt_id": "tool-attempt-1",
            "step_id": "step-id-2",
            "step_key": "tool-1",
            "attempt_number": 1,
            "status": "failed",
            "error_code": "worker_interrupted",
        },
        {
            "attempt_id": "tool-attempt-2",
            "step_id": "step-id-2",
            "step_key": "tool-1",
            "attempt_number": 2,
            "status": "succeeded",
            "error_code": None,
        },
    ]
    for event in snapshot["tool_lifecycle_events"]:
        event["metadata"]["attempt_id"] = "tool-attempt-2"
        event["metadata"]["attempt_number"] = 2
    return snapshot


def test_verified_checkpoint_and_recovery_lineage_promotes_to_l4():
    from mrhub.security.autonomy import (
        autonomy_assessment_for_verified_workflow_snapshot,
    )

    snapshot = _recovered_workflow_snapshot()
    assessment = autonomy_assessment_for_verified_workflow_snapshot(
        snapshot,
        expected_workflow_id=snapshot["workflow_id"],
        owner_user_id="owner-1",
    )
    assert assessment.current_level == 4
    assert assessment.evidence.multi_step_recovery_verified is True


def test_l4_rejects_tampered_checkpoint_digest_chain():
    from mrhub.security.autonomy import (
        autonomy_assessment_for_verified_workflow_snapshot,
    )

    snapshot = _recovered_workflow_snapshot()
    snapshot["checkpoints"][1]["state_digest"] = "e" * 64
    assessment = autonomy_assessment_for_verified_workflow_snapshot(
        snapshot,
        expected_workflow_id=snapshot["workflow_id"],
        owner_user_id="owner-1",
    )
    assert assessment.current_level == 3
    assert assessment.evidence.multi_step_recovery_verified is False


def test_l4_requires_prior_interruption_and_later_success_attempt():
    from mrhub.security.autonomy import (
        autonomy_assessment_for_verified_workflow_snapshot,
    )

    snapshot = _recovered_workflow_snapshot()
    snapshot["step_attempts"][1]["error_code"] = "ordinary_failure"
    assessment = autonomy_assessment_for_verified_workflow_snapshot(
        snapshot,
        expected_workflow_id=snapshot["workflow_id"],
        owner_user_id="owner-1",
    )
    assert assessment.current_level == 3
    assert assessment.evidence.multi_step_recovery_verified is False


def test_workflow_without_policy_grant_lifecycle_cannot_reach_l2():
    from mrhub.security.autonomy import (
        autonomy_assessment_for_verified_workflow_snapshot,
    )

    snapshot = _workflow_snapshot()
    snapshot["tool_lifecycle_events"] = [
        event for event in snapshot["tool_lifecycle_events"]
        if event["event_type"] != "agent.workflow.tool.authorization_granted"
    ]
    assessment = autonomy_assessment_for_verified_workflow_snapshot(
        snapshot,
        expected_workflow_id=snapshot["workflow_id"],
        owner_user_id="owner-1",
    )
    assert assessment.current_level == 1
    assert assessment.evidence.single_step_execution_verified is False


def test_l4_accepts_independently_verified_external_reconciliation_receipt():
    from mrhub.security.autonomy import (
        autonomy_assessment_for_verified_workflow_snapshot,
    )

    snapshot = _recovered_workflow_snapshot()
    snapshot["steps"][1]["step_kind"] = "external_tool"
    snapshot["step_attempts"] = [
        {
            "attempt_id": "tool-attempt-1",
            "step_id": "step-id-2",
            "step_key": "tool-1",
            "attempt_number": 1,
            "status": "succeeded",
            "error_code": None,
        },
    ]
    for event in snapshot["tool_lifecycle_events"]:
        event["metadata"]["attempt_id"] = "tool-attempt-1"
        event["metadata"]["attempt_number"] = 1
    snapshot["reconciliation_events"] = [
        {
            "event_type": "agent.workflow.step.reconciled",
            "outcome": "succeeded",
            "actor_type": "system",
            "actor_id": "external.receipt.verifier",
            "metadata": {
                "workflow_id": snapshot["workflow_id"],
                "step_id": "tool-1",
                "attempt_id": "tool-attempt-1",
                "attempt_number": 1,
                "output_digest": "c" * 64,
                "verifier_id": "external.receipt.verifier",
                "verification_receipt_id": "receipt-123",
                "evidence_digest": "f" * 64,
            },
        },
    ]
    assessment = autonomy_assessment_for_verified_workflow_snapshot(
        snapshot,
        expected_workflow_id=snapshot["workflow_id"],
        owner_user_id="owner-1",
    )
    assert assessment.current_level == 4
    assert assessment.evidence.multi_step_recovery_verified is True


def test_l4_rejects_reconciliation_claim_from_wrong_actor():
    from mrhub.security.autonomy import (
        autonomy_assessment_for_verified_workflow_snapshot,
    )

    snapshot = _recovered_workflow_snapshot()
    snapshot["steps"][1]["step_kind"] = "external_tool"
    snapshot["step_attempts"] = [
        {
            "attempt_id": "tool-attempt-1",
            "step_id": "step-id-2",
            "step_key": "tool-1",
            "attempt_number": 1,
            "status": "succeeded",
            "error_code": None,
        },
    ]
    for event in snapshot["tool_lifecycle_events"]:
        event["metadata"]["attempt_id"] = "tool-attempt-1"
        event["metadata"]["attempt_number"] = 1
    snapshot["reconciliation_events"] = [
        {
            "event_type": "agent.workflow.step.reconciled",
            "outcome": "succeeded",
            "actor_type": "system",
            "actor_id": "untrusted.verifier",
            "metadata": {
                "workflow_id": snapshot["workflow_id"],
                "step_id": "tool-1",
                "attempt_id": "tool-attempt-1",
                "attempt_number": 1,
                "output_digest": "c" * 64,
                "verifier_id": "external.receipt.verifier",
                "verification_receipt_id": "receipt-123",
                "evidence_digest": "f" * 64,
            },
        },
    ]
    assessment = autonomy_assessment_for_verified_workflow_snapshot(
        snapshot,
        expected_workflow_id=snapshot["workflow_id"],
        owner_user_id="owner-1",
    )
    assert assessment.current_level == 3
    assert assessment.evidence.multi_step_recovery_verified is False


def test_l4_does_not_treat_owner_attestation_as_independent_verification():
    from mrhub.security.autonomy import (
        autonomy_assessment_for_verified_workflow_snapshot,
    )

    snapshot = _recovered_workflow_snapshot()
    snapshot["steps"][1]["step_kind"] = "external_tool"
    snapshot["step_attempts"] = [
        {
            "attempt_id": "tool-attempt-1",
            "step_id": "step-id-2",
            "step_key": "tool-1",
            "attempt_number": 1,
            "status": "succeeded",
            "error_code": None,
        },
    ]
    for event in snapshot["tool_lifecycle_events"]:
        event["metadata"]["attempt_id"] = "tool-attempt-1"
        event["metadata"]["attempt_number"] = 1
    snapshot["reconciliation_events"] = [
        {
            "event_type": "agent.workflow.step.reconciled",
            "outcome": "succeeded",
            "actor_type": "user",
            "actor_id": "owner-1",
            "metadata": {
                "workflow_id": snapshot["workflow_id"],
                "step_id": "tool-1",
                "attempt_id": "tool-attempt-1",
                "attempt_number": 1,
                "output_digest": "c" * 64,
            },
        },
    ]
    assessment = autonomy_assessment_for_verified_workflow_snapshot(
        snapshot,
        expected_workflow_id=snapshot["workflow_id"],
        owner_user_id="owner-1",
    )
    assert assessment.current_level == 3
    assert assessment.evidence.multi_step_recovery_verified is False
