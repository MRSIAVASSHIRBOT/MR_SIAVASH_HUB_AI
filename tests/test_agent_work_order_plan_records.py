from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from mrhub.agents.plan_repository import (
    AgentWorkOrderPlanError,
    AgentWorkOrderPlanRepository,
)
from mrhub.domain.tasks import TaskRecord
from mrhub.infrastructure.database import TaskRepository
from mrhub.jobs.payload_envelope import (
    EncryptedPayload,
    PayloadEnvelopeError,
    decrypt_plan_payload,
    encrypt_payload,
    encrypt_plan_payload,
)
from mrhub.jobs.recovery import WorkflowRecoveryError, WorkflowRecoveryRepository

KEY = b"p" * 32


class MutableClock:
    def __init__(self):
        self.current = datetime(2026, 11, 22, 20, 0, tzinfo=UTC)

    def __call__(self):
        return self.current




class ClockAdvancingConnection:
    def __init__(self, connection, clock, after):
        self._connection = connection
        self._clock = clock
        self._after = after

    def execute(self, sql, parameters=()):
        cursor = self._connection.execute(sql, parameters)
        if sql.strip().upper() == "BEGIN IMMEDIATE":
            self._clock.current = self._after
        return cursor

    def __getattr__(self, name):
        return getattr(self._connection, name)


def create_owner(repository: TaskRepository, owner_user_id: str = "owner-plan-1"):
    repository.initialize()
    with repository._connection() as connection:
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
    return owner_user_id


def encrypted_plan(plan_id: str, owner_user_id: str):
    payload = {
        "work_order": {"goal": "private plan goal", "intent": "review"},
        "plan": {"steps": [{"step_id": "review"}]},
    }
    envelope = encrypt_plan_payload(
        payload,
        plan_id=plan_id,
        owner_user_id=owner_user_id,
        key=KEY,
    )
    return payload, envelope


def test_plan_payload_round_trip_and_resource_binding():
    plan_id = str(uuid4())
    owner = "owner-plan-1"
    payload, envelope = encrypted_plan(plan_id, owner)

    assert decrypt_plan_payload(
        envelope,
        plan_id=plan_id,
        owner_user_id=owner,
        key=KEY,
    ) == payload

    with pytest.raises(PayloadEnvelopeError, match="authentication failed"):
        decrypt_plan_payload(
            envelope,
            plan_id=str(uuid4()),
            owner_user_id=owner,
            key=KEY,
        )
    with pytest.raises(PayloadEnvelopeError, match="authentication failed"):
        decrypt_plan_payload(
            envelope,
            plan_id=plan_id,
            owner_user_id="other-owner",
            key=KEY,
        )


def test_workflow_ciphertext_cannot_be_reused_as_an_agent_plan_envelope():
    workflow_envelope = encrypt_payload(
        {"goal": "not a plan record"},
        workflow_id="workflow-1",
        task_id="task-1",
        owner_user_id="owner-plan-1",
        key=KEY,
    )

    with pytest.raises(PayloadEnvelopeError, match="authentication failed"):
        decrypt_plan_payload(
            workflow_envelope,
            plan_id=str(uuid4()),
            owner_user_id="owner-plan-1",
            key=KEY,
        )


def test_plan_record_is_owner_scoped_and_stores_only_ciphertext(tmp_path):
    database = TaskRepository(tmp_path / "plans.sqlite3")
    owner = create_owner(database)
    clock = MutableClock()
    plans = AgentWorkOrderPlanRepository(database.database_path, clock=clock)
    plan_id = str(uuid4())
    payload, envelope = encrypted_plan(plan_id, owner)

    record = plans.create(
        plan_id=plan_id,
        owner_user_id=owner,
        plan_digest="a" * 64,
        envelope=envelope,
        ttl_seconds=900,
    )

    assert record.status == "active"
    assert record.plan_id == plan_id
    assert plans.get(plan_id, owner_user_id="another-owner") is None

    loaded = plans.get(plan_id, owner_user_id=owner)
    assert loaded is not None
    assert loaded.envelope == envelope
    assert decrypt_plan_payload(
        loaded.envelope,
        plan_id=loaded.plan_id,
        owner_user_id=loaded.owner_user_id,
        key=KEY,
    ) == payload

    with database._connection() as connection:
        stored = connection.execute(
            "SELECT * FROM agent_work_order_plans WHERE plan_id = ?",
            (plan_id,),
        ).fetchone()
    assert "private plan goal" not in str(dict(stored))
    assert stored["ciphertext_b64"] == envelope.ciphertext_b64


def test_expired_plan_is_marked_and_never_returned_as_active(tmp_path):
    database = TaskRepository(tmp_path / "expired-plans.sqlite3")
    owner = create_owner(database)
    clock = MutableClock()
    plans = AgentWorkOrderPlanRepository(database.database_path, clock=clock)
    plan_id = str(uuid4())
    _payload, envelope = encrypted_plan(plan_id, owner)

    plans.create(
        plan_id=plan_id,
        owner_user_id=owner,
        plan_digest="b" * 64,
        envelope=envelope,
        ttl_seconds=60,
    )
    clock.current += timedelta(seconds=61)

    loaded = plans.get(plan_id, owner_user_id=owner)
    assert loaded is not None
    assert loaded.status == "expired"
    assert loaded.envelope.nonce_b64 == "expired"
    assert loaded.envelope.ciphertext_b64 == "expired"
    assert plans.get(plan_id, owner_user_id=owner).status == "expired"


@pytest.mark.parametrize(
    ("plan_id", "owner", "digest", "ttl"),
    [
        ("not-a-uuid", "owner-plan-1", "c" * 64, 900),
        (str(uuid4()), "", "c" * 64, 900),
        (str(uuid4()), "owner-plan-1", "not-a-digest", 900),
        (str(uuid4()), "owner-plan-1", "c" * 64, 30),
        (str(uuid4()), "owner-plan-1", "c" * 64, 86_401),
    ],
)
def test_invalid_plan_record_inputs_are_rejected(tmp_path, plan_id, owner, digest, ttl):
    database = TaskRepository(tmp_path / "invalid-plans.sqlite3")
    valid_owner = create_owner(database)
    clock = MutableClock()
    plans = AgentWorkOrderPlanRepository(database.database_path, clock=clock)
    actual_owner = valid_owner if owner == "owner-plan-1" else owner
    _payload, envelope = encrypted_plan(str(uuid4()), valid_owner)

    with pytest.raises(AgentWorkOrderPlanError):
        plans.create(
            plan_id=plan_id,
            owner_user_id=actual_owner,
            plan_digest=digest,
            envelope=envelope,
            ttl_seconds=ttl,
        )


def test_plan_record_rejects_unknown_or_noncanonical_plan_identifiers(tmp_path):
    database = TaskRepository(tmp_path / "missing-plan.sqlite3")
    create_owner(database)
    plans = AgentWorkOrderPlanRepository(database.database_path)

    assert plans.get("missing", owner_user_id="owner-plan-1") is None
    assert plans.get("AAAAAAAA-AAAA-4AAA-8AAA-AAAAAAAAAAAA", owner_user_id="owner-plan-1") is None


def test_plan_payload_rejects_non_json_and_oversized_values():
    plan_id = str(uuid4())
    with pytest.raises(PayloadEnvelopeError, match="finite JSON"):
        encrypt_plan_payload(
            {"value": float("nan")},
            plan_id=plan_id,
            owner_user_id="owner-plan-1",
            key=KEY,
        )
    with pytest.raises(PayloadEnvelopeError, match="size limit"):
        encrypt_plan_payload(
            {"value": "x" * 1_100_000},
            plan_id=plan_id,
            owner_user_id="owner-plan-1",
            key=KEY,
        )


def test_plan_envelope_rejects_tampered_ciphertext():
    plan_id = str(uuid4())
    _payload, envelope = encrypted_plan(plan_id, "owner-plan-1")
    tampered = EncryptedPayload(
        version=envelope.version,
        nonce_b64=envelope.nonce_b64,
        ciphertext_b64="dGFtcGVyZWQ=",
    )

    with pytest.raises(PayloadEnvelopeError, match="authentication failed"):
        decrypt_plan_payload(
            tampered,
            plan_id=plan_id,
            owner_user_id="owner-plan-1",
            key=KEY,
        )


def test_expiry_sweep_erases_only_a_bounded_batch(tmp_path):
    database = TaskRepository(tmp_path / "expiry-sweep.sqlite3")
    owner = create_owner(database)
    clock = MutableClock()
    plans = AgentWorkOrderPlanRepository(database.database_path, clock=clock)
    plan_ids = [str(uuid4()) for _ in range(3)]

    for plan_id in plan_ids:
        _payload, envelope = encrypted_plan(plan_id, owner)
        plans.create(
            plan_id=plan_id,
            owner_user_id=owner,
            plan_digest="d" * 64,
            envelope=envelope,
            ttl_seconds=60,
        )

    clock.current += timedelta(seconds=61)
    assert plans.expire_due(limit=2) == 2
    assert plans.expire_due(limit=2) == 1
    assert plans.expire_due(limit=2) == 0

    with database._connection() as connection:
        rows = connection.execute(
            "SELECT status, nonce_b64, ciphertext_b64 FROM agent_work_order_plans"
        ).fetchall()
    assert len(rows) == 3
    assert all(row["status"] == "expired" for row in rows)
    assert all(row["nonce_b64"] == "expired" for row in rows)
    assert all(row["ciphertext_b64"] == "expired" for row in rows)


@pytest.mark.parametrize("limit", [0, -1, 501, True, "100"])
def test_expiry_sweep_rejects_unbounded_or_invalid_limits(tmp_path, limit):
    database = TaskRepository(tmp_path / "expiry-sweep-limit.sqlite3")
    plans = AgentWorkOrderPlanRepository(database.database_path)

    with pytest.raises(AgentWorkOrderPlanError, match="Expiry sweep limit"):
        plans.expire_due(limit=limit)

def test_revoke_erases_ciphertext_and_is_idempotent_for_the_owner(tmp_path):
    database = TaskRepository(tmp_path / "revoke-plan.sqlite3")
    owner = create_owner(database)
    plans = AgentWorkOrderPlanRepository(database.database_path)
    plan_id = str(uuid4())
    _payload, envelope = encrypted_plan(plan_id, owner)
    plans.create(
        plan_id=plan_id,
        owner_user_id=owner,
        plan_digest="e" * 64,
        envelope=envelope,
        ttl_seconds=900,
    )

    revoked = plans.revoke(plan_id, owner_user_id=owner)
    assert revoked is not None
    assert revoked.status == "revoked"
    assert revoked.envelope.nonce_b64 == "revoked"
    assert revoked.envelope.ciphertext_b64 == "revoked"

    repeated = plans.revoke(plan_id, owner_user_id=owner)
    assert repeated is not None
    assert repeated.status == "revoked"
    assert repeated.envelope.ciphertext_b64 == "revoked"

    assert plans.revoke(plan_id, owner_user_id="another-owner") is None
    assert plans.get(plan_id, owner_user_id=owner).status == "revoked"

    with database._connection() as connection:
        stored = connection.execute(
            "SELECT status, nonce_b64, ciphertext_b64 FROM agent_work_order_plans WHERE plan_id = ?",
            (plan_id,),
        ).fetchone()
    assert tuple(stored) == ("revoked", "revoked", "revoked")


def test_revoke_does_not_change_an_expired_plan_to_revoked(tmp_path):
    database = TaskRepository(tmp_path / "revoke-expired-plan.sqlite3")
    owner = create_owner(database)
    clock = MutableClock()
    plans = AgentWorkOrderPlanRepository(database.database_path, clock=clock)
    plan_id = str(uuid4())
    _payload, envelope = encrypted_plan(plan_id, owner)
    plans.create(
        plan_id=plan_id,
        owner_user_id=owner,
        plan_digest="f" * 64,
        envelope=envelope,
        ttl_seconds=60,
    )
    clock.current += timedelta(seconds=61)

    record = plans.revoke(plan_id, owner_user_id=owner)
    assert record is not None
    assert record.status == "expired"
    assert record.envelope.ciphertext_b64 == "expired"




def test_consumed_plan_is_one_time_atomic_and_ciphertext_expires_without_losing_binding(tmp_path):
    database = TaskRepository(tmp_path / "consumed-plan.sqlite3")
    owner = create_owner(database)
    clock = MutableClock()
    plans = AgentWorkOrderPlanRepository(database.database_path, clock=clock)
    recovery = WorkflowRecoveryRepository(database.database_path, clock=clock)
    plan_id = str(uuid4())
    payload, envelope = encrypted_plan(plan_id, owner)
    plan_digest = "9" * 64
    plans.create(
        plan_id=plan_id,
        owner_user_id=owner,
        plan_digest=plan_digest,
        envelope=envelope,
        ttl_seconds=900,
    )

    workflow_id = recovery.create_run(
        "a" * 64,
        [{"step_number": 1, "kind": "tool", "name": "text.echo", "step_key": "step-2"}],
        task=TaskRecord(task_type="agent.workflow", description="Bound plan workflow"),
        owner_user_id=owner,
        work_order_plan_id=plan_id,
    )
    consumed = plans.get(plan_id, owner_user_id=owner)
    assert consumed is not None
    assert consumed.status == "consumed"
    assert consumed.workflow_id == str(workflow_id)
    assert decrypt_plan_payload(
        consumed.envelope,
        plan_id=plan_id,
        owner_user_id=owner,
        key=KEY,
    ) == payload

    with pytest.raises(WorkflowRecoveryError, match="already bound"):
        recovery.create_run(
            "b" * 64,
            [{"step_number": 1, "kind": "tool", "name": "text.echo", "step_key": "step-2"}],
            task=TaskRecord(task_type="agent.workflow", description="Duplicate plan workflow"),
            owner_user_id=owner,
            work_order_plan_id=plan_id,
        )

    with database._connection() as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM workflow_runs"
        ).fetchone()[0]
    assert count == 1

    clock.current += timedelta(seconds=901)
    assert plans.expire_due(limit=10) == 1
    expired = plans.get(plan_id, owner_user_id=owner)
    assert expired is not None
    assert expired.status == "consumed"
    assert expired.workflow_id == str(workflow_id)
    assert expired.envelope.nonce_b64 == "expired"
    assert expired.envelope.ciphertext_b64 == "expired"
    with pytest.raises(PayloadEnvelopeError):
        decrypt_plan_payload(
            expired.envelope,
            plan_id=plan_id,
            owner_user_id=owner,
            key=KEY,
        )


def test_workflow_creation_rejects_plan_expiring_during_write_lock_wait(
    tmp_path, monkeypatch
):
    database = TaskRepository(tmp_path / "plan-lock-expiry.sqlite3")
    owner = create_owner(database)
    clock = MutableClock()
    plans = AgentWorkOrderPlanRepository(database.database_path, clock=clock)
    recovery = WorkflowRecoveryRepository(database.database_path, clock=clock)
    plan_id = str(uuid4())
    _payload, envelope = encrypted_plan(plan_id, owner)
    plans.create(
        plan_id=plan_id,
        owner_user_id=owner,
        plan_digest="a" * 64,
        envelope=envelope,
        ttl_seconds=60,
    )

    after = clock.current + timedelta(seconds=61)
    original_connect = recovery._connect
    monkeypatch.setattr(
        recovery,
        "_connect",
        lambda: ClockAdvancingConnection(original_connect(), clock, after),
    )

    with pytest.raises(WorkflowRecoveryError, match="unavailable, expired"):
        recovery.create_run(
            "b" * 64,
            [{"step_number": 1, "kind": "tool", "name": "text.echo"}],
            task=TaskRecord(task_type="agent.workflow", description="expired plan"),
            owner_user_id=owner,
            work_order_plan_id=plan_id,
        )

    with database._connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM workflow_runs").fetchone()[0] == 0
        row = connection.execute(
            "SELECT status, workflow_id FROM agent_work_order_plans WHERE plan_id = ?",
            (plan_id,),
        ).fetchone()
    assert row["status"] == "active"
    assert row["workflow_id"] is None
