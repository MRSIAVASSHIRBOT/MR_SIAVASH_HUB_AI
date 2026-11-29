from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from mrhub.agents.plan_repository import AgentWorkOrderPlanRepository
from mrhub.agents.telegram_task_plan_bindings import (
    TelegramTaskPlanBindingConflict,
    TelegramTaskPlanBindingError,
    TelegramTaskPlanBindingRepository,
)
from mrhub.domain.tasks import TaskRecord
from mrhub.infrastructure.database import TaskRepository
from mrhub.jobs.payload_envelope import encrypt_plan_payload

KEY = b"t" * 32
STEP_DESCRIPTION = "Inspect the saved output and report its verified digest"


class MutableClock:
    def __init__(self):
        self.current = datetime(2026, 11, 22, 20, 0, tzinfo=UTC)

    def __call__(self):
        return self.current


def _create_owner(database: TaskRepository, owner_user_id: str) -> None:
    with database._connection() as connection:
        connection.execute(
            """
            INSERT INTO auth_users (
                user_id, username, salt, password_hash, created_at
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                owner_user_id,
                f"{owner_user_id}@example.test",
                "salt",
                "hash",
                "2026-11-22T20:00:00+00:00",
            ),
        )


def _create_client(database: TaskRepository, owner_user_id: str, client_id: str) -> None:
    with database._connection() as connection:
        connection.execute(
            """
            INSERT INTO telegram_clients (
                client_id, owner_user_id, telegram_user_id, label,
                scopes_json, status, created_at, last_seen_at, revoked_at
            ) VALUES (?, ?, ?, ?, ?, 'active', ?, NULL, NULL)
            """,
            (
                client_id,
                owner_user_id,
                123456789,
                "EL_AI test client",
                '["tasks:create","tasks:read","tasks:result"]',
                "2026-11-22T20:00:00+00:00",
            ),
        )


def _create_plan(
    database: TaskRepository,
    owner_user_id: str,
    plan_id: str,
    clock: MutableClock,
    *,
    ttl_seconds: int = 900,
) -> None:
    payload = {
        "work_order": {"goal": "Inspect one bounded output", "acceptance_criteria": ["ac_001"]},
        "plan": {
            "steps": [
                {
                    "step_id": "inspect-output",
                    "description": STEP_DESCRIPTION,
                    "required_capabilities": ["text.echo"],
                    "verifies_criteria": ["ac_001"],
                }
            ]
        },
    }
    envelope = encrypt_plan_payload(
        payload,
        plan_id=plan_id,
        owner_user_id=owner_user_id,
        key=KEY,
    )
    AgentWorkOrderPlanRepository(database.database_path, clock=clock).create(
        plan_id=plan_id,
        owner_user_id=owner_user_id,
        plan_digest="a" * 64,
        envelope=envelope,
        ttl_seconds=ttl_seconds,
    )


def _create_task(
    database: TaskRepository,
    client_id: str,
    clock: MutableClock,
    *,
    description: str = STEP_DESCRIPTION,
) -> str:
    task = TaskRecord(
        task_type="text.echo",
        description=description,
        created_at=clock.current,
        updated_at=clock.current,
    )
    database.create(task)
    database.record_audit(
        {
            "event_id": str(uuid4()),
            "event_type": "task.submitted",
            "outcome": "queued",
            "subject_type": "task",
            "subject_id": str(task.task_id),
            "actor_type": "telegram_client",
            "actor_id": client_id,
            "created_at": clock.current.isoformat(),
            "metadata": {"task_type": task.task_type},
        }
    )
    return str(task.task_id)


def _bind(repository, *, owner, client, hub_plan, local_plan, task_id):
    return repository.create(
        owner_user_id=owner,
        telegram_client_id=client,
        hub_plan_id=hub_plan,
        el_ai_plan_id=local_plan,
        step_id="inspect-output",
        task_id=task_id,
        expected_step_description=STEP_DESCRIPTION,
        required_capabilities=["text.echo"],
        verifies_criteria=["ac_001"],
    )


def _fixture(tmp_path):
    database = TaskRepository(tmp_path / "telegram-taskplan-bindings.sqlite3")
    database.initialize()
    clock = MutableClock()
    owner = "owner-binding-test"
    _create_owner(database, owner)
    client = str(uuid4())
    _create_client(database, owner, client)
    hub_plan = str(uuid4())
    _create_plan(database, owner, hub_plan, clock)
    repository = TelegramTaskPlanBindingRepository(database.database_path, clock=clock)
    return database, clock, repository, owner, client, hub_plan


def test_binding_is_owner_and_client_scoped_persistent_and_idempotent(tmp_path):
    database, clock, bindings, owner, client, hub_plan = _fixture(tmp_path)
    local_plan = str(uuid4())
    task_id = _create_task(database, client, clock)

    binding, created = _bind(
        bindings,
        owner=owner,
        client=client,
        hub_plan=hub_plan,
        local_plan=local_plan,
        task_id=task_id,
    )

    assert created is True
    assert binding.owner_user_id == owner
    assert binding.telegram_client_id == client
    assert binding.hub_plan_id == hub_plan
    assert binding.el_ai_plan_id == local_plan
    assert binding.step_id == "inspect-output"
    assert binding.task_id == task_id
    assert binding.task_type == "text.echo"
    assert binding.required_capabilities == ("text.echo",)
    assert binding.verifies_criteria == ("ac_001",)
    assert len(binding.step_digest) == 64
    assert len(binding.task_description_digest) == 64

    replay, replay_created = _bind(
        bindings,
        owner=owner,
        client=client,
        hub_plan=hub_plan,
        local_plan=local_plan,
        task_id=task_id,
    )
    assert replay_created is False
    assert replay == binding

    listed = bindings.list_for_plan(
        owner_user_id=owner,
        telegram_client_id=client,
        hub_plan_id=hub_plan,
        el_ai_plan_id=local_plan,
    )
    assert listed == (binding,)

    with database._connection() as connection:
        stored = connection.execute(
            "SELECT * FROM telegram_task_plan_bindings WHERE binding_id = ?",
            (binding.binding_id,),
        ).fetchone()
    assert STEP_DESCRIPTION not in str(dict(stored))
    assert stored["task_description_digest"] == binding.task_description_digest

    clock.current += timedelta(seconds=901)
    assert bindings.list_for_plan(
        owner_user_id=owner,
        telegram_client_id=client,
        hub_plan_id=hub_plan,
        el_ai_plan_id=local_plan,
    ) == ()


def test_revoked_client_cannot_read_existing_bindings(tmp_path):
    database, clock, bindings, owner, client, hub_plan = _fixture(tmp_path)
    local_plan = str(uuid4())
    task_id = _create_task(database, client, clock)
    _bind(
        bindings,
        owner=owner,
        client=client,
        hub_plan=hub_plan,
        local_plan=local_plan,
        task_id=task_id,
    )
    with database._connection() as connection:
        connection.execute(
            "UPDATE telegram_clients SET status = 'revoked' WHERE client_id = ?",
            (client,),
        )

    assert bindings.list_for_plan(
        owner_user_id=owner,
        telegram_client_id=client,
        hub_plan_id=hub_plan,
        el_ai_plan_id=local_plan,
    ) == ()


def test_task_from_another_paired_client_cannot_be_bound(tmp_path):
    database, clock, bindings, owner, client, hub_plan = _fixture(tmp_path)
    other_client = str(uuid4())
    _create_client(database, owner, other_client)
    task_id = _create_task(database, client, clock)

    with pytest.raises(TelegramTaskPlanBindingError, match="paired Telegram client"):
        _bind(
            bindings,
            owner=owner,
            client=other_client,
            hub_plan=hub_plan,
            local_plan=str(uuid4()),
            task_id=task_id,
        )


def test_plan_cannot_be_bound_by_another_owner(tmp_path):
    database, clock, bindings, _owner, _client, hub_plan = _fixture(tmp_path)
    other_owner = "another-binding-owner"
    _create_owner(database, other_owner)
    other_client = str(uuid4())
    _create_client(database, other_owner, other_client)
    task_id = _create_task(database, other_client, clock)

    with pytest.raises(TelegramTaskPlanBindingError, match="unavailable for this owner"):
        _bind(
            bindings,
            owner=other_owner,
            client=other_client,
            hub_plan=hub_plan,
            local_plan=str(uuid4()),
            task_id=task_id,
        )


def test_step_cannot_be_rebound_to_a_different_task_or_task_replayed(tmp_path):
    database, clock, bindings, owner, client, hub_plan = _fixture(tmp_path)
    local_plan = str(uuid4())
    first_task = _create_task(database, client, clock)
    _bind(
        bindings,
        owner=owner,
        client=client,
        hub_plan=hub_plan,
        local_plan=local_plan,
        task_id=first_task,
    )

    second_task = _create_task(database, client, clock)
    with pytest.raises(TelegramTaskPlanBindingConflict, match="already bound differently"):
        _bind(
            bindings,
            owner=owner,
            client=client,
            hub_plan=hub_plan,
            local_plan=local_plan,
            task_id=second_task,
        )

    with pytest.raises(TelegramTaskPlanBindingConflict, match="already bound"):
        bindings.create(
            owner_user_id=owner,
            telegram_client_id=client,
            hub_plan_id=hub_plan,
            el_ai_plan_id=str(uuid4()),
            step_id="different-step",
            task_id=first_task,
            expected_step_description=STEP_DESCRIPTION,
            required_capabilities=["text.echo"],
            verifies_criteria=["ac_001"],
        )


def test_task_description_must_match_exact_persisted_plan_step(tmp_path):
    database, clock, bindings, owner, client, hub_plan = _fixture(tmp_path)
    task_id = _create_task(database, client, clock, description="Different task description")

    with pytest.raises(TelegramTaskPlanBindingError, match="does not match"):
        _bind(
            bindings,
            owner=owner,
            client=client,
            hub_plan=hub_plan,
            local_plan=str(uuid4()),
            task_id=task_id,
        )


def test_expired_plan_and_invalid_capability_or_criteria_fail_closed(tmp_path):
    database, clock, bindings, owner, client, hub_plan = _fixture(tmp_path)
    local_plan = str(uuid4())
    task_id = _create_task(database, client, clock)
    with pytest.raises(TelegramTaskPlanBindingError, match="unique"):
        bindings.create(
            owner_user_id=owner,
            telegram_client_id=client,
            hub_plan_id=hub_plan,
            el_ai_plan_id=local_plan,
            step_id="inspect-output",
            task_id=task_id,
            expected_step_description=STEP_DESCRIPTION,
            required_capabilities=["text.echo", "text.echo"],
            verifies_criteria=["ac_001"],
        )
    with pytest.raises(TelegramTaskPlanBindingError, match="criterion"):
        bindings.create(
            owner_user_id=owner,
            telegram_client_id=client,
            hub_plan_id=hub_plan,
            el_ai_plan_id=local_plan,
            step_id="inspect-output",
            task_id=task_id,
            expected_step_description=STEP_DESCRIPTION,
            required_capabilities=["text.echo"],
            verifies_criteria=["accept-all"],
        )

    clock.current += timedelta(seconds=901)
    with pytest.raises(TelegramTaskPlanBindingError, match="expired"):
        _bind(
            bindings,
            owner=owner,
            client=client,
            hub_plan=hub_plan,
            local_plan=local_plan,
            task_id=task_id,
        )
