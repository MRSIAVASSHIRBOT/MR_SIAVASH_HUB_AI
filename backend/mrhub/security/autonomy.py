"""Server-owned Maximum Autonomy Framework (MAF-L0..MAF-L8).

Autonomy is an assessed capability ceiling, never an authorization grant.
The model, request payload, and workflow cannot raise this ceiling.
"""
from __future__ import annotations

from enum import IntEnum

from pydantic import BaseModel, ConfigDict, Field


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
    single_step_verified = any(
        step.get("status") == "succeeded"
        and isinstance(step.get("input_digest"), str)
        and len(step["input_digest"]) == 64
        and isinstance(step.get("output_digest"), str)
        and len(step["output_digest"]) == 64
        and isinstance(step.get("attempt_count"), int)
        and not isinstance(step.get("attempt_count"), bool)
        and step["attempt_count"] >= 1
        for step in tool_steps
    )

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
        and len(valid_steps) >= 2
        and all_steps_succeeded
        and dependency_closed
    )
    return assess_autonomy(
        AutonomyEvidence(
            recommendations_validated=True,
            single_step_execution_verified=single_step_verified,
            bounded_workflow_verified=bounded_workflow_verified,
            # Recovery requires explicit checkpoint/reconciliation lineage, not
            # merely a successful final status or attempt_count > 1.
            multi_step_recovery_verified=False,
            cross_project_coordination_verified=False,
            adaptive_replanning_verified=False,
            research_and_prototype_verified=False,
            ecosystem_evolution_verified=False,
        )
    )
