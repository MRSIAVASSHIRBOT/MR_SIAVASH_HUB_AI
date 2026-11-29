"""Server-owned Maximum Autonomy Framework (MAF-L0..MAF-L8).

Autonomy is an assessed capability ceiling, never an authorization grant.
The model, request payload, and workflow cannot raise this ceiling.
"""
from __future__ import annotations

from enum import IntEnum
from typing import Mapping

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
