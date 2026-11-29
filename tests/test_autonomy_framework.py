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
