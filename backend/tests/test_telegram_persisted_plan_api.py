"""Telegram GPI/AWI plan persistence and owner-scoped TaskPlan binding API tests."""

from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException, Response

from mrhub.agents.plan_repository import AgentWorkOrderPlanRepository
from mrhub.api.routes import telegram_integration as telegram_routes
from mrhub.domain.tasks import TaskRecord
from mrhub.infrastructure.database import TaskRepository
from mrhub.jobs.payload_envelope import decrypt_plan_payload

KEY = b"p" * 32
STEP_ONE = "Collect the approved input and record its identifier"
STEP_TWO = "Review the collected input and map it to the acceptance criterion"


def _contract(*, planning_status: str = "ready_for_review") -> dict[str, object]:
    return {
        "contract_version": "telegram_agent_plan.v1",
        "planning_status": planning_status,
        "evaluation_scope": "planning_only",
        "goal_satisfaction": "not_evaluated",
        "goal": "Prepare a bounded review plan",
        "intent": "Collect and review a user-authorized input",
        "scope": "Planning and task binding only",
        "assumptions": [],
        "constraints": ["Do not publish or change permissions"],
        "dependencies": [],
        "required_capabilities": ["text.echo"],
        "capability_availability": "not_assessed",
        "authorization_checked": False,
        "estimated_complexity": "low",
        "missing_information": [],
        "clarification_questions": [],
        "research_required": False,
        "research_questions": [],
        "risk_class": "low",
        "risk_class_is_authoritative": False,
        "acceptance_criteria": [
            {"criterion_id": "ac_001", "statement": "The input is recorded with a stable identifier"},
            {"criterion_id": "ac_002", "statement": "The review is bound to the recorded input"},
        ],
        "verification_steps": ["Check the task result digest", "Verify the review linkage"],
        "steps": [
            {
                "step_id": "collect",
                "description": STEP_ONE,
                "depends_on": [],
                "required_capabilities": ["text.echo"],
                "verifies_criteria": ["ac_001"],
                "verification": "Inspect the submitted task record",
            },
            {
                "step_id": "review",
                "description": STEP_TWO,
                "depends_on": ["collect"],
                "required_capabilities": ["text.echo"],
                "verifies_criteria": ["ac_002"],
                "verification": "Verify that the review references the collected input",
            },
        ],
        "execution_ready": False,
        "execution_started": False,
        "tools_executed": False,
        "tasks_created": 0,
    }


def _preview(*, planning_status: str = "ready_for_review") -> dict[str, object]:
    return {
        "provider_mode": "local",
        "provider": "test-local",
        "model": "test-model",
        "steps": [{"description": STEP_ONE}, {"description": STEP_TWO}],
        "plan_contract": _contract(planning_status=planning_status),
        "execution_started": False,
        "tasks_created": 0,
    }


def _database(tmp_path: Path, owner: str, client_id: str) -> TaskRepository:
    repository = TaskRepository(tmp_path / "telegram-persisted-plan.sqlite3")
    repository.initialize()
    with repository._connection() as connection:
        connection.execute(
            """
            INSERT INTO auth_users (
                user_id, username, salt, password_hash, created_at
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (owner, f"{owner}@example.test", "salt", "hash", datetime.now(UTC).isoformat()),
        )
        connection.execute(
            """
            INSERT INTO telegram_clients (
                client_id, owner_user_id, telegram_user_id, label,
                scopes_json, status, created_at, last_seen_at, revoked_at
            ) VALUES (?, ?, ?, ?, ?, 'active', ?, NULL, NULL)
            """,
            (
                client_id,
                owner,
                123456789,
                "EL_AI integration test",
                '["tasks:create","tasks:read","tasks:result"]',
                datetime.now(UTC).isoformat(),
            ),
        )
    return repository


def _create_telegram_task(
    repository: TaskRepository,
    client_id: str,
    description: str,
) -> TaskRecord:
    now = datetime.now(UTC)
    task = TaskRecord(
        task_type="text.echo",
        description=description,
        created_at=now,
        updated_at=now,
    )
    repository.create(task)
    repository.record_audit(
        {
            "event_id": str(uuid4()),
            "event_type": "task.submitted",
            "outcome": "queued",
            "subject_type": "task",
            "subject_id": str(task.task_id),
            "actor_type": "telegram_client",
            "actor_id": client_id,
            "created_at": now.isoformat(),
            "metadata": {"task_type": task.task_type},
        }
    )
    return task


def test_execution_evidence_is_server_derived_and_private(tmp_path, monkeypatch):
    owner = "telegram-execution-evidence-owner"
    client_id = str(uuid4())
    repository = _database(tmp_path, owner, client_id)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=repository.database_path),
    )
    monkeypatch.setattr(telegram_routes, "load_payload_key", lambda: KEY)
    monkeypatch.setattr(telegram_routes, "preview_telegram_agent_plan", lambda *_args: _preview())
    monkeypatch.setattr(telegram_routes, "_tasks_repository", lambda: repository)
    identity = SimpleNamespace(owner_user_id=owner, client_id=client_id)
    plan = telegram_routes.create_telegram_agent_plan(
        telegram_routes.TelegramAgentPlanPersistRequest(goal="Prepare a bounded review plan"),
        identity,
        Response(),
    )
    task = _create_telegram_task(repository, client_id, STEP_ONE)
    el_plan_id = uuid4()
    telegram_routes.bind_telegram_agent_plan_task(
        UUID(str(plan.hub_plan_id)),
        telegram_routes.TelegramAgentPlanTaskBindingRequest(
            el_ai_plan_id=el_plan_id,
            step_id="collect",
            task_id=task.task_id,
        ),
        identity,
        Response(),
    )
    with repository._connection() as connection:
        connection.execute(
            "UPDATE tasks SET status = 'succeeded' WHERE task_id = ?",
            (str(task.task_id),),
        )

    class FakeWorker:
        def __init__(self, _repository):
            pass

        def get_result(self, _task_id):
            return {
                "result": {"private_payload": "must-not-leak"},
                "error_code": None,
                "attempt_count": 1,
                "started_at": datetime.now(UTC).isoformat(),
                "finished_at": datetime.now(UTC).isoformat(),
                "recovered_at": None,
                "next_attempt_at": None,
            }

    monkeypatch.setattr(telegram_routes, "WorkerEngine", FakeWorker)
    result = telegram_routes.get_telegram_agent_plan_execution_evidence(
        UUID(str(plan.hub_plan_id)),
        el_plan_id,
        identity,
        Response(),
    )

    step = next(item for item in result["steps"] if item["step_id"] == "collect")
    assert result["contract_version"] == "telegram_task_execution_evidence.v1"
    assert result["goal_satisfaction"] == "not_evaluated"
    assert step["binding_status"] == "verified"
    assert step["execution_status"] == "succeeded"
    assert len(step["result_digest"]) == 64
    assert "private_payload" not in str(result)
    assert "must-not-leak" not in str(result)


def test_execution_evidence_marks_task_description_drift_as_conflicting(tmp_path, monkeypatch):
    owner = "telegram-execution-evidence-drift"
    client_id = str(uuid4())
    repository = _database(tmp_path, owner, client_id)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=repository.database_path),
    )
    monkeypatch.setattr(telegram_routes, "load_payload_key", lambda: KEY)
    monkeypatch.setattr(telegram_routes, "preview_telegram_agent_plan", lambda *_args: _preview())
    monkeypatch.setattr(telegram_routes, "_tasks_repository", lambda: repository)
    identity = SimpleNamespace(owner_user_id=owner, client_id=client_id)
    plan = telegram_routes.create_telegram_agent_plan(
        telegram_routes.TelegramAgentPlanPersistRequest(goal="Prepare a bounded review plan"),
        identity,
        Response(),
    )
    task = _create_telegram_task(repository, client_id, STEP_ONE)
    el_plan_id = uuid4()
    telegram_routes.bind_telegram_agent_plan_task(
        UUID(str(plan.hub_plan_id)),
        telegram_routes.TelegramAgentPlanTaskBindingRequest(
            el_ai_plan_id=el_plan_id,
            step_id="collect",
            task_id=task.task_id,
        ),
        identity,
        Response(),
    )
    with repository._connection() as connection:
        connection.execute(
            "UPDATE tasks SET description = ? WHERE task_id = ?",
            ("description changed after binding", str(task.task_id)),
        )

    result = telegram_routes.get_telegram_agent_plan_execution_evidence(
        UUID(str(plan.hub_plan_id)),
        el_plan_id,
        identity,
        Response(),
    )
    step = next(item for item in result["steps"] if item["step_id"] == "collect")
    assert step["binding_status"] == "conflicting"
    assert step["reason_code"] == "task_binding_integrity_mismatch"
    assert step["execution_status"] == "not_trusted"


def test_execution_evidence_requires_a_persisted_worker_result(tmp_path, monkeypatch):
    owner = "telegram-execution-evidence-missing-result"
    client_id = str(uuid4())
    repository = _database(tmp_path, owner, client_id)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=repository.database_path),
    )
    monkeypatch.setattr(telegram_routes, "load_payload_key", lambda: KEY)
    monkeypatch.setattr(telegram_routes, "preview_telegram_agent_plan", lambda *_args: _preview())
    monkeypatch.setattr(telegram_routes, "_tasks_repository", lambda: repository)
    identity = SimpleNamespace(owner_user_id=owner, client_id=client_id)
    plan = telegram_routes.create_telegram_agent_plan(
        telegram_routes.TelegramAgentPlanPersistRequest(goal="Prepare a bounded review plan"),
        identity,
        Response(),
    )
    task = _create_telegram_task(repository, client_id, STEP_ONE)
    el_plan_id = uuid4()
    telegram_routes.bind_telegram_agent_plan_task(
        UUID(str(plan.hub_plan_id)),
        telegram_routes.TelegramAgentPlanTaskBindingRequest(
            el_ai_plan_id=el_plan_id, step_id="collect", task_id=task.task_id
        ),
        identity,
        Response(),
    )
    with repository._connection() as connection:
        connection.execute(
            "UPDATE tasks SET status = 'succeeded' WHERE task_id = ?",
            (str(task.task_id),),
        )

    result = telegram_routes.get_telegram_agent_plan_execution_evidence(
        UUID(str(plan.hub_plan_id)), el_plan_id, identity, Response()
    )
    step = next(item for item in result["steps"] if item["step_id"] == "collect")
    assert step["binding_status"] == "unknown"
    assert step["execution_status"] == "unknown"
    assert step["task_status"] == "succeeded"
    assert step["result_digest"] is None

def test_telegram_plan_is_encrypted_persisted_and_bound_to_exact_paired_client(tmp_path, monkeypatch):
    owner = "telegram-plan-owner"
    client_id = str(uuid4())
    repository = _database(tmp_path, owner, client_id)
    preview = _preview()
    settings = SimpleNamespace(database_path=repository.database_path)
    monkeypatch.setattr(telegram_routes, "get_settings", lambda: settings)
    monkeypatch.setattr(telegram_routes, "load_payload_key", lambda: KEY)
    monkeypatch.setattr(telegram_routes, "preview_telegram_agent_plan", lambda *_args: preview)
    monkeypatch.setattr(telegram_routes, "_tasks_repository", lambda: repository)
    identity = SimpleNamespace(owner_user_id=owner, client_id=client_id)

    accepted = telegram_routes.create_telegram_agent_plan(
        telegram_routes.TelegramAgentPlanPersistRequest(
            goal="Prepare a bounded review plan",
            provider_mode="local",
            expires_in_seconds=900,
        ),
        identity,
        Response(),
    )

    assert accepted.contract_version == "telegram_persisted_agent_plan.v1"
    assert accepted.hub_plan_id
    assert len(accepted.hub_plan_digest) == 64
    assert accepted.work_order_revision == 1
    assert accepted.plan_revision == 1
    assert accepted.execution_started is False
    assert accepted.tasks_created == 0

    record = AgentWorkOrderPlanRepository(repository.database_path).get(
        str(accepted.hub_plan_id),
        owner_user_id=owner,
    )
    assert record is not None
    assert record.status == "active"
    stored = decrypt_plan_payload(
        record.envelope,
        plan_id=record.plan_id,
        owner_user_id=owner,
        key=KEY,
    )
    assert stored["telegram_integration_context"] == {
        "contract_version": "telegram_persisted_agent_plan.v1",
        "client_id": client_id,
    }
    assert stored["work_order_digest"] == accepted.work_order_digest
    assert STEP_ONE not in record.envelope.ciphertext_b64
    assert STEP_TWO not in record.envelope.ciphertext_b64


def test_task_binding_is_derived_from_encrypted_plan_and_idempotent(tmp_path, monkeypatch):
    owner = "telegram-binding-owner"
    client_id = str(uuid4())
    repository = _database(tmp_path, owner, client_id)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=repository.database_path),
    )
    monkeypatch.setattr(telegram_routes, "load_payload_key", lambda: KEY)
    monkeypatch.setattr(telegram_routes, "preview_telegram_agent_plan", lambda *_args: _preview())
    monkeypatch.setattr(telegram_routes, "_tasks_repository", lambda: repository)
    identity = SimpleNamespace(owner_user_id=owner, client_id=client_id)

    plan = telegram_routes.create_telegram_agent_plan(
        telegram_routes.TelegramAgentPlanPersistRequest(goal="Prepare a bounded review plan"),
        identity,
        Response(),
    )
    task = _create_telegram_task(repository, client_id, STEP_ONE)
    request = telegram_routes.TelegramAgentPlanTaskBindingRequest(
        el_ai_plan_id=uuid4(),
        step_id="collect",
        task_id=task.task_id,
    )

    first = telegram_routes.bind_telegram_agent_plan_task(
        UUID(str(plan.hub_plan_id)),
        request,
        identity,
        Response(),
    )
    replay = telegram_routes.bind_telegram_agent_plan_task(
        UUID(str(plan.hub_plan_id)),
        request,
        identity,
        Response(),
    )

    assert first.created is True
    assert replay.created is False
    assert replay.binding_id == first.binding_id
    assert first.step_id == "collect"
    assert first.task_id == task.task_id
    assert len(first.step_digest) == 64

    listed = telegram_routes.list_telegram_agent_plan_bindings(
        UUID(str(plan.hub_plan_id)),
        request.el_ai_plan_id,
        identity,
        Response(),
    )
    assert listed["count"] == 1
    assert listed["bindings"][0]["step_id"] == "collect"
    assert len(listed["hub_plan_digest"]) == 64
    assert len(listed["bindings"][0]["task_description_digest"]) == 64
    assert listed["goal_satisfaction"] == "not_evaluated"


def test_task_binding_rejects_another_paired_client_even_for_same_owner(tmp_path, monkeypatch):
    owner = "telegram-binding-isolation"
    client_id = str(uuid4())
    repository = _database(tmp_path, owner, client_id)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=repository.database_path),
    )
    monkeypatch.setattr(telegram_routes, "load_payload_key", lambda: KEY)
    monkeypatch.setattr(telegram_routes, "preview_telegram_agent_plan", lambda *_args: _preview())
    monkeypatch.setattr(telegram_routes, "_tasks_repository", lambda: repository)
    identity = SimpleNamespace(owner_user_id=owner, client_id=client_id)
    plan = telegram_routes.create_telegram_agent_plan(
        telegram_routes.TelegramAgentPlanPersistRequest(goal="Prepare a bounded review plan"),
        identity,
        Response(),
    )
    task = _create_telegram_task(repository, client_id, STEP_ONE)
    other_identity = SimpleNamespace(owner_user_id=owner, client_id=str(uuid4()))

    with pytest.raises(HTTPException) as error:
        telegram_routes.bind_telegram_agent_plan_task(
            UUID(str(plan.hub_plan_id)),
            telegram_routes.TelegramAgentPlanTaskBindingRequest(
                el_ai_plan_id=uuid4(),
                step_id="collect",
                task_id=task.task_id,
            ),
            other_identity,
            Response(),
        )

    assert error.value.status_code == 409


def test_plan_that_needs_clarification_cannot_accept_task_bindings(tmp_path, monkeypatch):
    owner = "telegram-binding-clarification"
    client_id = str(uuid4())
    repository = _database(tmp_path, owner, client_id)
    pending = _preview(planning_status="needs_clarification")
    pending["plan_contract"]["missing_information"] = ["Target environment is not known"]
    pending["plan_contract"]["clarification_questions"] = ["Which environment is in scope?"]
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=repository.database_path),
    )
    monkeypatch.setattr(telegram_routes, "load_payload_key", lambda: KEY)
    monkeypatch.setattr(telegram_routes, "preview_telegram_agent_plan", lambda *_args: pending)
    monkeypatch.setattr(telegram_routes, "_tasks_repository", lambda: repository)
    identity = SimpleNamespace(owner_user_id=owner, client_id=client_id)

    plan = telegram_routes.create_telegram_agent_plan(
        telegram_routes.TelegramAgentPlanPersistRequest(goal="Prepare a bounded review plan"),
        identity,
        Response(),
    )
    task = _create_telegram_task(repository, client_id, STEP_ONE)

    with pytest.raises(HTTPException) as error:
        telegram_routes.bind_telegram_agent_plan_task(
            UUID(str(plan.hub_plan_id)),
            telegram_routes.TelegramAgentPlanTaskBindingRequest(
                el_ai_plan_id=uuid4(),
                step_id="collect",
                task_id=task.task_id,
            ),
            identity,
            Response(),
        )

    assert error.value.status_code == 409



def test_persisted_telegram_plan_endpoints_publish_separate_versioned_contracts():
    from mrhub.main import create_app

    schema = create_app().openapi()
    paths = schema["paths"]
    create_operation = paths["/integrations/telegram/agent/plans"]["post"]
    bind_operation = paths["/integrations/telegram/agent/plans/{plan_id}/bindings"]["post"]
    list_operation = paths["/integrations/telegram/agent/plans/{plan_id}/bindings"]["get"]
    evidence_operation = paths["/integrations/telegram/agent/plans/{plan_id}/evidence"]["get"]

    create_response = create_operation["responses"]["201"]["content"]["application/json"]["schema"]
    bind_response = bind_operation["responses"]["201"]["content"]["application/json"]["schema"]
    assert create_response["$ref"].endswith("/TelegramAgentPersistedPlanResponse")
    assert bind_response["$ref"].endswith("/TelegramAgentPlanTaskBindingResponse")
    assert list_operation["responses"]["200"]["content"]["application/json"]["schema"]["type"] == "object"
    assert evidence_operation["responses"]["200"]["content"]["application/json"]["schema"]["type"] == "object"
    components = schema["components"]["schemas"]
    assert (
        components["TelegramAgentPersistedPlanResponse"]["properties"]["contract_version"]["const"]
        == "telegram_persisted_agent_plan.v1"
    )
    assert (
        components["TelegramAgentPlanTaskBindingResponse"]["properties"]["contract_version"]["const"]
        == "telegram_task_plan_binding.v1"
    )


def test_binding_reconciliation_rejects_an_expired_persisted_plan(tmp_path, monkeypatch):
    from datetime import UTC, datetime, timedelta

    owner = "telegram-binding-expired"
    client_id = str(uuid4())
    repository = _database(tmp_path, owner, client_id)
    monkeypatch.setattr(
        telegram_routes,
        "get_settings",
        lambda: SimpleNamespace(database_path=repository.database_path),
    )
    monkeypatch.setattr(telegram_routes, "load_payload_key", lambda: KEY)
    monkeypatch.setattr(telegram_routes, "preview_telegram_agent_plan", lambda *_args: _preview())
    identity = SimpleNamespace(owner_user_id=owner, client_id=client_id)
    plan = telegram_routes.create_telegram_agent_plan(
        telegram_routes.TelegramAgentPlanPersistRequest(goal="Prepare a bounded review plan"),
        identity,
        Response(),
    )
    now = datetime.now(UTC)
    created_at = (now - timedelta(seconds=2)).isoformat()
    expired_at = (now - timedelta(seconds=1)).isoformat()
    with repository._connection() as connection:
        connection.execute(
            """
            UPDATE agent_work_order_plans
            SET created_at = ?, expires_at = ?
            WHERE plan_id = ?
            """,
            (created_at, expired_at, str(plan.hub_plan_id)),
        )

    with pytest.raises(HTTPException) as error:
        telegram_routes.list_telegram_agent_plan_bindings(
            UUID(str(plan.hub_plan_id)),
            uuid4(),
            identity,
            Response(),
        )

    assert error.value.status_code == 410
