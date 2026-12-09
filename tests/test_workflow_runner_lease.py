import sqlite3
from datetime import UTC, datetime, timedelta
from threading import Event

import pytest
from pydantic import BaseModel

from mrhub.agents.core import AgentCore, AgentPlanRequest
import mrhub.agents.workflow_runner as workflow_runner_module
from mrhub.agents.workflow_runner import AgentWorkflowRunner, _failure_trace_for_tool
from mrhub.domain.tasks import RiskClass, TaskRecord, TaskStatus
from mrhub.infrastructure.database import TaskRepository
from mrhub.jobs.engine import JobEngine
from mrhub.jobs.leases import LeaseManager
from mrhub.jobs.recovery import WorkflowRecoveryRepository
from mrhub.jobs.leases import LeaseError, WorkerLease
from mrhub.providers.router import ModelRouter
from mrhub.providers.stub import StubProvider
from mrhub.tools.registry import ReplaySafety, ToolDefinition, ToolRegistry


class ClockAdvancingConnection:
    def __init__(self, connection, clock, after):
        self._connection = connection
        self._clock = clock
        self._after = after

    def execute(self, sql, parameters=()):
        cursor = self._connection.execute(sql, parameters)
        if sql.strip().upper() == "BEGIN IMMEDIATE":
            self._clock["now"] = self._after
        return cursor

    def __getattr__(self, name):
        return getattr(self._connection, name)


@pytest.mark.parametrize(
    "heartbeat_error",
    [
        sqlite3.OperationalError("database is locked"),
        LeaseError("lease clock is invalid"),
    ],
)
def test_local_workflow_runner_fails_closed_when_heartbeat_raises(
    tmp_path, monkeypatch, heartbeat_error
):
    repository = TaskRepository(tmp_path / "workflow-runner.sqlite3")
    repository.initialize()
    runner = AgentWorkflowRunner(repository, core=None, lease_seconds=1)
    lease = WorkerLease(
        task_id="task-1",
        owner="worker-1",
        fencing_token=1,
        expires_at="2026-11-03T00:01:00+00:00",
    )
    lease_lost = Event()

    class FailingLeaseManager:
        def heartbeat(self, _lease):
            raise heartbeat_error

    monkeypatch.setattr(runner, "lease_manager", FailingLeaseManager())
    runner._heartbeat_loop(lease, Event(), lease_lost)

    assert lease_lost.is_set()



def test_durable_step_metadata_tracks_topological_order_and_external_tool_identity():
    class EmptyInput(BaseModel):
        pass

    class EmptyOutput(BaseModel):
        accepted: bool

    registry = ToolRegistry()
    registry.register(
        ToolDefinition(
            name="publish.external",
            description="Publish one external action",
            input_model=EmptyInput,
            output_model=EmptyOutput,
            handler=lambda _payload: {"accepted": True},
            risk_class=RiskClass.LOW,
            external_side_effect=True,
        )
    )
    registry.register(
        ToolDefinition(
            name="state.read",
            description="Read one safe state value",
            input_model=EmptyInput,
            output_model=EmptyOutput,
            handler=lambda _payload: {"accepted": True},
            replay_safety=ReplaySafety.RETRY_SAFE,
        )
    )
    router = ModelRouter()
    router.register_provider(StubProvider())
    core = AgentCore(router, registry)
    request = AgentPlanRequest(
        goal="Run the safe read before the external publish",
        tools=[
            {
                "name": "publish.external",
                "payload": {},
                "depends_on": ["step-3"],
            },
            {
                "name": "state.read",
                "payload": {},
                "depends_on": [],
            },
        ],
    )
    plan = core.plan(request)

    runner = object.__new__(AgentWorkflowRunner)
    runner.core = core
    step_specs, tools_by_execution_step = runner._durable_step_metadata(
        request, plan
    )

    assert step_specs == [
        {
            "step_number": 1,
            "step_key": "step-1",
            "depends_on": [],
            "kind": "provider_selection",
            "name": "provider_selection",
            "input_digest": None,
        },
        {
            "step_number": 2,
            "step_key": "step-3",
            "depends_on": ["step-1"],
            "kind": "safe_tool",
            "name": "state.read",
            "input_digest": core.workflow_step_input_digest(
                3, request.tools[1], step_id="step-3"
            ),
        },
        {
            "step_number": 3,
            "step_key": "step-2",
            "depends_on": ["step-1", "step-3"],
            "kind": "external_tool",
            "name": "publish.external",
            "input_digest": core.workflow_step_input_digest(
                2, request.tools[0], step_id="step-2"
            ),
        },
    ]
    assert tools_by_execution_step[2].name == "state.read"
    assert tools_by_execution_step[2].external_side_effect is False
    assert tools_by_execution_step[3].name == "publish.external"
    assert tools_by_execution_step[3].external_side_effect is True



def test_local_state_mutating_tool_defaults_to_non_replayable_durable_step():
    class EmptyInput(BaseModel):
        pass

    class EmptyOutput(BaseModel):
        accepted: bool

    registry = ToolRegistry()
    registry.register(
        ToolDefinition(
            name="local.state.mutate",
            description="Mutate one local state value",
            input_model=EmptyInput,
            output_model=EmptyOutput,
            handler=lambda _payload: {"accepted": True},
            risk_class=RiskClass.LOW,
            external_side_effect=False,
        )
    )
    assert registry.get("local.state.mutate").replay_safety is ReplaySafety.RECONCILE_REQUIRED

    router = ModelRouter()
    router.register_provider(StubProvider())
    core = AgentCore(router, registry)
    request = AgentPlanRequest(
        goal="Mutate a local state value",
        tools=[{"name": "local.state.mutate", "payload": {}}],
    )
    plan = core.plan(request)
    runner = object.__new__(AgentWorkflowRunner)
    runner.core = core

    step_specs, _ = runner._durable_step_metadata(request, plan)

    assert step_specs[1]["kind"] == "non_replayable_tool"



@pytest.mark.parametrize(
    ("replay_safety", "expected"),
    [
        (
            ReplaySafety.RETRY_SAFE,
            ("agent.workflow.step.failed", "failed"),
        ),
        (
            ReplaySafety.RECONCILE_REQUIRED,
            ("agent.workflow.step.unknown_outcome", "unknown_outcome"),
        ),
    ],
)
def test_failure_trace_event_and_outcome_follow_replay_safety(replay_safety, expected):
    assert _failure_trace_for_tool(replay_safety) == expected


def test_execution_start_rejects_lease_expiring_during_write_lock_wait(
    tmp_path, monkeypatch
):
    repository = TaskRepository(tmp_path / "workflow-execution-start-lock-expiry.sqlite3")
    repository.initialize()
    task = TaskRecord(task_type="agent.workflow", description="execution start lease fence")
    WorkflowRecoveryRepository(repository.database_path).create_run(
        "a" * 64,
        [{"step_number": 1, "kind": "tool", "name": "text.echo"}],
        task=task,
    )
    JobEngine(repository).transition(task.task_id, TaskStatus.RUNNING)

    before = datetime.now(UTC)
    after = before + timedelta(seconds=10)
    clock = {"now": before}
    leases = LeaseManager(repository.database_path, clock=lambda: clock["now"])
    lease = leases.acquire(str(task.task_id), "execution-start-worker")
    assert lease is not None
    expired_at = (before + timedelta(seconds=5)).isoformat()
    with repository._connection() as connection:
        connection.execute(
            "UPDATE worker_executions SET lease_expires_at = ? WHERE task_id = ?",
            (expired_at, str(task.task_id)),
        )

    original_connect = repository._connect
    monkeypatch.setattr(
        repository,
        "_connect",
        lambda: ClockAdvancingConnection(original_connect(), clock, after),
    )

    class FakeDateTime:
        @staticmethod
        def now(_timezone):
            return clock["now"]

    monkeypatch.setattr(workflow_runner_module, "datetime", FakeDateTime)
    runner = object.__new__(AgentWorkflowRunner)
    runner.repository = repository

    with pytest.raises(RuntimeError, match="Workflow lease was lost before execution began"):
        runner._record_execution_start(lease)

    with repository._connection() as connection:
        row = connection.execute(
            "SELECT attempt_count, started_at FROM worker_executions WHERE task_id = ?",
            (str(task.task_id),),
        ).fetchone()
    assert row["attempt_count"] == 0
    assert row["started_at"] is None
