"""Server-owned Maximum Autonomy Framework (MAF-L0..MAF-L8).

Autonomy is an assessed capability ceiling, never an authorization grant.
The model, request payload, and workflow cannot raise this ceiling.
"""
from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from enum import IntEnum

from pydantic import BaseModel, ConfigDict, Field
from mrhub.security.autonomy_evidence import (
    AutonomyEvidenceEnvelope,
    EcosystemEvidenceType,
    EvidenceProducer,
    verify_authenticated_producer,
)


class AutonomyLevel(IntEnum):
    OBSERVATION = 0
    RECOMMENDATION = 1
    ASSISTED_EXECUTION = 2
    BOUNDED_WORKFLOW = 3
    MULTI_STEP_TASK = 4
    CROSS_PROJECT = 5
    ADAPTIVE_OPERATIONAL = 6
    RESEARCH_INVENTION = 7
    ECOSYSTEM_EVOLUTION = 8


class AutonomyEvidence(BaseModel):
    """Trusted server-computed evidence; callers must not populate from model output."""

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    recommendations_validated: bool = False
    single_step_execution_verified: bool = False
    bounded_workflow_verified: bool = False
    multi_step_recovery_verified: bool = False
    cross_project_coordination_verified: bool = False
    adaptive_replanning_verified: bool = False
    research_and_prototype_verified: bool = False
    ecosystem_evolution_verified: bool = False


class AutonomyAssessment(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    framework: str = "MAXIMUM_AUTONOMY_FRAMEWORK"
    framework_version: str = "1.0"
    level_id_prefix: str = "MAF-L"
    current_level: int = Field(ge=0, le=8)
    maximum_verified_level: int = Field(ge=0, le=8)
    current_level_name: str
    maximum_verified_level_name: str
    evidence: AutonomyEvidence
    authorization_note: str = (
        "Autonomy level is descriptive only; each action remains subject to "
        "server-side policy, owner grants, approval receipts, and tool allowlists."
    )


_LEVEL_NAMES = {
    0: "Observation",
    1: "Recommendation",
    2: "Assisted Execution",
    3: "Bounded Workflow Autonomy",
    4: "Multi-step Task Autonomy",
    5: "Cross-project Autonomy",
    6: "Adaptive Operational Autonomy",
    7: "Research & Invention Autonomy",
    8: "Autonomous Ecosystem Evolution",
}


def assess_autonomy(evidence: AutonomyEvidence) -> AutonomyAssessment:
    """Return the highest *verified* level; missing evidence fails closed.

    Higher levels require all lower-level gates, preventing a partial advanced
    feature from being mistaken for a complete autonomous operating capability.
    """
    gates = (
        evidence.recommendations_validated,
        evidence.single_step_execution_verified,
        evidence.bounded_workflow_verified,
        evidence.multi_step_recovery_verified,
        evidence.cross_project_coordination_verified,
        evidence.adaptive_replanning_verified,
        evidence.research_and_prototype_verified,
        evidence.ecosystem_evolution_verified,
    )
    level = 0
    for index, passed in enumerate(gates, start=1):
        if not passed:
            break
        level = index
    return AutonomyAssessment(
        current_level=level,
        maximum_verified_level=level,
        current_level_name=_LEVEL_NAMES[level],
        maximum_verified_level_name=_LEVEL_NAMES[level],
        evidence=evidence,
    )


def autonomy_assessment_for_plan(
    *,
    planning_completed: bool,
    all_requested_tools_registered: bool,
    execution_ready: bool,
) -> AutonomyAssessment:
    """Build an assessment from facts established by AgentCore, not user claims."""
    evidence = AutonomyEvidence(
        recommendations_validated=planning_completed,
        # Planning readiness is not proof that an execution has actually occurred.
        single_step_execution_verified=False,
        bounded_workflow_verified=False,
        multi_step_recovery_verified=False,
        cross_project_coordination_verified=False,
        adaptive_replanning_verified=False,
        research_and_prototype_verified=False,
        ecosystem_evolution_verified=False,
    )
    # Keep explicit arguments in the signature to make accidental conflation
    # of readiness, registration, and verified execution visible to reviewers.
    _ = (all_requested_tools_registered, execution_ready)
    return assess_autonomy(evidence)



def autonomy_assessment_for_verified_workflow_snapshot(
    workflow: dict[str, object] | None,
    *,
    expected_workflow_id: str,
    owner_user_id: str,
) -> AutonomyAssessment:
    """Assess a workflow snapshot fetched by the caller with an owner-scoped query.

    The caller MUST obtain this snapshot from WorkflowRecoveryRepository.get_run
    with owner_user_id set to the authenticated owner. This function rechecks
    identity, terminal state, digests, attempt metadata and dependency closure.
    It never infers recovery, cross-project, adaptive, research or release evidence.
    """
    if (
        not owner_user_id
        or not isinstance(expected_workflow_id, str)
        or not expected_workflow_id
        or not isinstance(workflow, dict)
        or workflow.get("workflow_id") != expected_workflow_id
        or workflow.get("status") != "succeeded"
    ):
        return assess_autonomy(AutonomyEvidence())

    steps = workflow.get("steps")
    if not isinstance(steps, list) or not steps:
        return assess_autonomy(AutonomyEvidence())

    valid_steps: list[dict[str, object]] = []
    seen_keys: set[str] = set()
    for step in steps:
        if not isinstance(step, dict):
            return assess_autonomy(AutonomyEvidence())
        key = step.get("step_key")
        if not isinstance(key, str) or not key or key in seen_keys:
            return assess_autonomy(AutonomyEvidence())
        seen_keys.add(key)
        valid_steps.append(step)

    tool_steps = [
        step for step in valid_steps
        if step.get("step_kind") in {"safe_tool", "external_tool", "non_replayable_tool"}
    ]
    raw_attempts = workflow.get("step_attempts")
    raw_lifecycle = workflow.get("tool_lifecycle_events")
    verified_tool_keys: set[str] = set()
    if isinstance(raw_attempts, list) and isinstance(raw_lifecycle, list):
        for step in tool_steps:
            step_id = step.get("step_id")
            step_key = step.get("step_key")
            tool_name = step.get("step_name")
            output_digest = step.get("output_digest")
            if (
                step.get("status") != "succeeded"
                or not isinstance(step_id, str)
                or not isinstance(step_key, str)
                or not isinstance(tool_name, str)
                or not isinstance(output_digest, str)
                or len(output_digest) != 64
            ):
                continue
            successful_attempts = [
                attempt for attempt in raw_attempts
                if isinstance(attempt, dict)
                and attempt.get("step_id") == step_id
                and attempt.get("step_key") == step_key
                and attempt.get("status") == "succeeded"
                and isinstance(attempt.get("attempt_id"), str)
            ]
            for attempt in successful_attempts:
                attempt_id = attempt["attempt_id"]
                attempt_number = attempt.get("attempt_number")
                matching_events = [
                    event for event in raw_lifecycle
                    if isinstance(event, dict)
                    and isinstance(event.get("metadata"), dict)
                    and event["metadata"].get("step_id") == step_id
                    and event["metadata"].get("attempt_id") == attempt_id
                    and event["metadata"].get("attempt_number") == attempt_number
                    and event["metadata"].get("tool_name") == tool_name
                ]
                authorization_events = [
                    event for event in matching_events
                    if event.get("event_type") == "agent.workflow.tool.authorization_granted"
                    and event.get("outcome") == "authorization_granted"
                    and isinstance(event["metadata"].get("input_digest"), str)
                    and len(event["metadata"]["input_digest"]) == 64
                ]
                success_events = [
                    event for event in matching_events
                    if event.get("event_type") == "agent.workflow.tool.succeeded"
                    and event.get("outcome") == "succeeded"
                    and isinstance(event["metadata"].get("input_digest"), str)
                    and len(event["metadata"]["input_digest"]) == 64
                    and event["metadata"].get("output_digest") == output_digest
                ]
                if any(
                    authorization_event["metadata"]["input_digest"]
                    == success_event["metadata"]["input_digest"]
                    and authorization_event.get("created_at", "")
                    <= success_event.get("created_at", "")
                    for authorization_event in authorization_events
                    for success_event in success_events
                ):
                    verified_tool_keys.add(step_key)
                    break

    single_step_verified = bool(verified_tool_keys)

    all_steps_succeeded = all(step.get("status") == "succeeded" for step in valid_steps)
    dependency_closed = True
    for step in valid_steps:
        dependencies = step.get("depends_on")
        if not isinstance(dependencies, list) or not all(
            isinstance(dependency, str) and dependency in seen_keys
            for dependency in dependencies
        ):
            dependency_closed = False
            break
        if any(
            next(item for item in valid_steps if item["step_key"] == dependency).get("status")
            != "succeeded"
            for dependency in dependencies
        ):
            dependency_closed = False
            break

    bounded_workflow_verified = (
        single_step_verified
        and len(verified_tool_keys) == len(tool_steps)
        and len(valid_steps) >= 2
        and all_steps_succeeded
        and dependency_closed
    )

    # L4 requires a complete, verifiable checkpoint digest chain and a durable
    # interrupted-attempt -> later-success lineage. A high attempt_count alone
    # is not recovery evidence.
    checkpoints = workflow.get("checkpoints")
    attempts = workflow.get("step_attempts")
    multi_step_recovery_verified = False
    if (
        bounded_workflow_verified
        and isinstance(checkpoints, list)
        and len(checkpoints) >= len(valid_steps)
        and isinstance(attempts, list)
    ):
        steps_by_key = {step["step_key"]: step for step in valid_steps}
        previous_digest = workflow.get("request_digest")
        checkpoint_keys: set[str] = set()
        checkpoint_chain_valid = isinstance(previous_digest, str) and len(previous_digest) == 64
        for expected_version, checkpoint in enumerate(checkpoints, start=1):
            if not isinstance(checkpoint, dict):
                checkpoint_chain_valid = False
                break
            key = checkpoint.get("step_key")
            step = steps_by_key.get(key) if isinstance(key, str) else None
            state_digest = checkpoint.get("state_digest")
            output_digest = step.get("output_digest") if step else None
            if (
                checkpoint.get("checkpoint_version") != expected_version
                or not isinstance(key, str)
                or key in checkpoint_keys
                or step is None
                or not isinstance(output_digest, str)
                or not isinstance(state_digest, str)
                or len(state_digest) != 64
            ):
                checkpoint_chain_valid = False
                break
            expected_digest = hashlib.sha256(
                f"{previous_digest}:{key}:{output_digest}".encode()
            ).hexdigest()
            if state_digest != expected_digest:
                checkpoint_chain_valid = False
                break
            checkpoint_keys.add(key)
            previous_digest = state_digest
        checkpoint_chain_valid = checkpoint_chain_valid and checkpoint_keys == seen_keys

        attempts_by_step: dict[str, list[dict[str, object]]] = {}
        for attempt in attempts:
            if not isinstance(attempt, dict):
                checkpoint_chain_valid = False
                break
            key = attempt.get("step_key")
            number = attempt.get("attempt_number")
            if (
                not isinstance(key, str)
                or key not in seen_keys
                or not isinstance(number, int)
                or isinstance(number, bool)
                or number < 1
            ):
                checkpoint_chain_valid = False
                break
            attempts_by_step.setdefault(key, []).append(attempt)

        recovered_step = False
        if checkpoint_chain_valid:
            for step_attempts in attempts_by_step.values():
                ordered = sorted(step_attempts, key=lambda item: item["attempt_number"])
                for prior, later in zip(ordered, ordered[1:]):
                    if (
                        prior.get("status") == "failed"
                        and prior.get("error_code") == "worker_interrupted"
                        and later.get("status") == "succeeded"
                        and later.get("attempt_number", 0) > prior.get("attempt_number", 0)
                    ):
                        recovered_step = True
                        break
                if recovered_step:
                    break
        reconciled_step = False
        raw_reconciliation_events = workflow.get("reconciliation_events")
        if checkpoint_chain_valid and isinstance(raw_reconciliation_events, list):
            for event in raw_reconciliation_events:
                if not isinstance(event, dict) or not isinstance(event.get("metadata"), dict):
                    continue
                metadata = event["metadata"]
                step_key = metadata.get("step_id")
                attempt_id = metadata.get("attempt_id")
                step = steps_by_key.get(step_key) if isinstance(step_key, str) else None
                if (
                    event.get("event_type") != "agent.workflow.step.reconciled"
                    or event.get("outcome") != "succeeded"
                    or event.get("actor_type") != "system"
                    or not isinstance(metadata.get("verifier_id"), str)
                    or event.get("actor_id") != metadata.get("verifier_id")
                    or not isinstance(metadata.get("verification_receipt_id"), str)
                    or not isinstance(metadata.get("evidence_digest"), str)
                    or len(metadata["evidence_digest"]) != 64
                    or step is None
                    or step.get("step_kind") not in {"external_tool", "non_replayable_tool"}
                    or metadata.get("output_digest") != step.get("output_digest")
                    or not isinstance(attempt_id, str)
                ):
                    continue
                if any(
                    attempt.get("attempt_id") == attempt_id
                    and attempt.get("status") == "succeeded"
                    for attempt in attempts_by_step.get(step_key, [])
                ):
                    reconciled_step = True
                    break
        multi_step_recovery_verified = (
            checkpoint_chain_valid and (recovered_step or reconciled_step)
        )

    return assess_autonomy(
        AutonomyEvidence(
            recommendations_validated=True,
            single_step_execution_verified=single_step_verified,
            bounded_workflow_verified=bounded_workflow_verified,
            multi_step_recovery_verified=multi_step_recovery_verified,
            cross_project_coordination_verified=False,
            adaptive_replanning_verified=False,
            research_and_prototype_verified=False,
            ecosystem_evolution_verified=False,
        )
    )



def autonomy_assessment_for_cross_project_evidence(
    *,
    prior_evidence: AutonomyEvidence,
    evidence: list[tuple[AutonomyEvidenceEnvelope, EvidenceProducer]],
    authenticated_owner_scope: str,
    expected_project_scope: str,
    cross_project_grants_verified: bool,
    now: datetime | None = None,
) -> AutonomyAssessment:
    """Promote to L5 only from linked, authenticated evidence across two products.

    The caller must obtain each EvidenceProducer from the authenticated service
    principal and compute the grant result from the server-owned project grant
    registry. Neither value may come from a request body or model output.
    """
    if (
        not authenticated_owner_scope
        or not expected_project_scope
        or not cross_project_grants_verified
        or not prior_evidence.multi_step_recovery_verified
        or len(evidence) < 2
    ):
        return assess_autonomy(prior_evidence)

    current = now or datetime.now(UTC)
    accepted: list[AutonomyEvidenceEnvelope] = []
    producers: set[EvidenceProducer] = set()
    source_projects: set[str] = set()
    for envelope, authenticated_product in evidence:
        try:
            producer_verified = verify_authenticated_producer(
                envelope,
                authenticated_product=authenticated_product,
                now=current,
            )
        except (TypeError, ValueError):
            return assess_autonomy(prior_evidence)
        if (
            envelope.evidence_type is not EcosystemEvidenceType.CROSS_PROJECT_COORDINATION
            or envelope.owner_scope != authenticated_owner_scope
            or envelope.related_project_scope != expected_project_scope
            or envelope.project_scope == expected_project_scope
            or not producer_verified
        ):
            return assess_autonomy(prior_evidence)
        accepted.append(envelope)
        producers.add(authenticated_product)
        source_projects.add(envelope.project_scope)

    if len(producers) < 2 or len(source_projects) < 2:
        return assess_autonomy(prior_evidence)

    first = accepted[0]
    if any(
        item.correlation_id != first.correlation_id
        or item.work_order_id != first.work_order_id
        or item.owner_scope != first.owner_scope
        or item.related_project_scope != first.related_project_scope
        for item in accepted[1:]
    ):
        return assess_autonomy(prior_evidence)

    return assess_autonomy(
        prior_evidence.model_copy(update={"cross_project_coordination_verified": True})
    )
