"""Owner-scoped persistence for Telegram TaskPlan-to-Task evidence bindings.

The route layer must decrypt and validate the persisted WorkOrder plan before
calling this repository. This module independently re-checks owner, client,
plan, task, time-window, and replay invariants against SQLite.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4


class TelegramTaskPlanBindingError(RuntimeError):
    """Raised when a Telegram TaskPlan binding is invalid or not verifiable."""


class TelegramTaskPlanBindingConflict(TelegramTaskPlanBindingError):
    """Raised when an existing step or task is already bound differently."""


@dataclass(frozen=True)
class TelegramTaskPlanBinding:
    binding_id: str
    owner_user_id: str
    telegram_client_id: str
    hub_plan_id: str
    el_ai_plan_id: str
    step_id: str
    task_id: str
    task_type: str
    required_capabilities: tuple[str, ...]
    verifies_criteria: tuple[str, ...]
    step_digest: str
    task_description_digest: str
    created_at: str
    expires_at: str


class TelegramTaskPlanBindingRepository:
    """Persist one-to-one, short-lived, owner- and Telegram-client-scoped step bindings."""

    MAX_TTL_SECONDS = 86_400
    _STEP_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,119}$")
    _CAPABILITY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,119}$")
    _TASK_TYPE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")

    def __init__(self, database_path: Path, clock=None) -> None:
        self.database_path = database_path
        self._clock = clock or (lambda: datetime.now(UTC))

    def _now(self) -> datetime:
        value = self._clock()
        if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
            raise TelegramTaskPlanBindingError("Binding clock must return a timezone-aware datetime")
        return value.astimezone(UTC)

    def _connect(self) -> sqlite3.Connection:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database_path, timeout=5.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _canonical_uuid(value: str, label: str) -> str:
        try:
            parsed = str(UUID(value))
        except (TypeError, ValueError, AttributeError) as exc:
            raise TelegramTaskPlanBindingError(f"{label} must be a UUID") from exc
        if parsed != value:
            raise TelegramTaskPlanBindingError(f"{label} must use canonical UUID format")
        return parsed

    @classmethod
    def _validate_capabilities(cls, values: Sequence[str]) -> tuple[str, ...]:
        if isinstance(values, (str, bytes)) or not isinstance(values, Sequence) or len(values) > 12:
            raise TelegramTaskPlanBindingError("Required capabilities must be a bounded list")
        normalized: list[str] = []
        for value in values:
            if not isinstance(value, str) or not cls._CAPABILITY_RE.fullmatch(value):
                raise TelegramTaskPlanBindingError("A required capability identifier is invalid")
            normalized.append(value)
        if len(normalized) != len(set(normalized)):
            raise TelegramTaskPlanBindingError("Required capability identifiers must be unique")
        return tuple(sorted(normalized))

    @staticmethod
    def _validate_criteria(values: Sequence[str]) -> tuple[str, ...]:
        if isinstance(values, (str, bytes)) or not isinstance(values, Sequence) or len(values) > 12:
            raise TelegramTaskPlanBindingError("Verified criteria must be a bounded list")
        normalized: list[str] = []
        for value in values:
            if not isinstance(value, str) or not re.fullmatch(r"ac_[0-9]{3}", value):
                raise TelegramTaskPlanBindingError("A WorkOrder criterion identifier is invalid")
            normalized.append(value)
        if len(normalized) != len(set(normalized)):
            raise TelegramTaskPlanBindingError("WorkOrder criterion identifiers must be unique")
        return tuple(sorted(normalized))

    @staticmethod
    def _step_digest(
        *,
        step_id: str,
        description: str,
        required_capabilities: tuple[str, ...],
        verifies_criteria: tuple[str, ...],
    ) -> str:
        payload = {
            "step_id": step_id,
            "description": description,
            "required_capabilities": list(required_capabilities),
            "verifies_criteria": list(verifies_criteria),
        }
        canonical = json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    @staticmethod
    def _row_to_binding(row: sqlite3.Row) -> TelegramTaskPlanBinding:
        return TelegramTaskPlanBinding(
            binding_id=row["binding_id"],
            owner_user_id=row["owner_user_id"],
            telegram_client_id=row["telegram_client_id"],
            hub_plan_id=row["hub_plan_id"],
            el_ai_plan_id=row["el_ai_plan_id"],
            step_id=row["step_id"],
            task_id=row["task_id"],
            task_type=row["task_type"],
            required_capabilities=tuple(json.loads(row["required_capabilities_json"])),
            verifies_criteria=tuple(json.loads(row["verifies_criteria_json"])),
            step_digest=row["step_digest"],
            task_description_digest=row["task_description_digest"],
            created_at=row["created_at"],
            expires_at=row["expires_at"],
        )

    def create(
        self,
        *,
        owner_user_id: str,
        telegram_client_id: str,
        hub_plan_id: str,
        el_ai_plan_id: str,
        step_id: str,
        task_id: str,
        expected_step_description: str,
        required_capabilities: Sequence[str],
        verifies_criteria: Sequence[str],
    ) -> tuple[TelegramTaskPlanBinding, bool]:
        """Create an idempotent binding after the route validates the decrypted plan step.

        Step description, capability and criterion values MUST come from the
        owner-scoped decrypted HUB plan, not from request JSON. The repository
        independently proves plan ownership, paired-client ownership, task
        submission ownership, task-description equality and the plan lifetime.
        """
        if not isinstance(owner_user_id, str) or not owner_user_id.strip() or len(owner_user_id) > 200:
            raise TelegramTaskPlanBindingError("Owner identifier is invalid")
        client_id = self._canonical_uuid(telegram_client_id, "Telegram client identifier")
        plan_id = self._canonical_uuid(hub_plan_id, "HUB WorkOrder plan identifier")
        local_plan_id = self._canonical_uuid(el_ai_plan_id, "EL_AI TaskPlan identifier")
        normalized_task_id = self._canonical_uuid(task_id, "Task identifier")
        if not isinstance(step_id, str) or not self._STEP_ID_RE.fullmatch(step_id):
            raise TelegramTaskPlanBindingError("Plan step identifier is invalid")
        if (
            not isinstance(expected_step_description, str)
            or not expected_step_description.strip()
            or len(expected_step_description) > 400
        ):
            raise TelegramTaskPlanBindingError("Expected step description is invalid")
        capabilities = self._validate_capabilities(required_capabilities)
        criteria = self._validate_criteria(verifies_criteria)
        step_digest = self._step_digest(
            step_id=step_id,
            description=expected_step_description,
            required_capabilities=capabilities,
            verifies_criteria=criteria,
        )
        description_digest = hashlib.sha256(expected_step_description.encode("utf-8")).hexdigest()
        now = self._now()
        now_text = now.isoformat()

        with self._connection() as connection:
            # Serialize plan-to-TaskPlan binding checks before any insert so
            # concurrent step submissions cannot claim one HUB plan twice.
            connection.execute("BEGIN IMMEDIATE")
            plan = connection.execute(
                """
                SELECT owner_user_id, status, created_at, expires_at
                FROM agent_work_order_plans
                WHERE plan_id = ?
                """,
                (plan_id,),
            ).fetchone()
            if plan is None or plan["owner_user_id"] != owner_user_id:
                raise TelegramTaskPlanBindingError("WorkOrder plan is unavailable for this owner")
            if plan["status"] != "active":
                raise TelegramTaskPlanBindingError("WorkOrder plan is not active")
            try:
                plan_created = datetime.fromisoformat(plan["created_at"])
                plan_expires = datetime.fromisoformat(plan["expires_at"])
            except (TypeError, ValueError) as exc:
                raise TelegramTaskPlanBindingError("WorkOrder plan timestamps are invalid") from exc
            if (
                plan_created.tzinfo is None
                or plan_created.utcoffset() is None
                or plan_expires.tzinfo is None
                or plan_expires.utcoffset() is None
                or now >= plan_expires.astimezone(UTC)
            ):
                raise TelegramTaskPlanBindingError("WorkOrder plan has expired or has invalid timestamps")

            client = connection.execute(
                """
                SELECT owner_user_id, status
                FROM telegram_clients
                WHERE client_id = ?
                """,
                (client_id,),
            ).fetchone()
            if (
                client is None
                or client["owner_user_id"] != owner_user_id
                or client["status"] != "active"
            ):
                raise TelegramTaskPlanBindingError("Telegram client is not active for this owner")

            existing_plan_binding = connection.execute(
                """
                SELECT telegram_client_id, el_ai_plan_id
                FROM telegram_task_plan_bindings
                WHERE hub_plan_id = ?
                LIMIT 1
                """,
                (plan_id,),
            ).fetchone()
            if existing_plan_binding is not None and (
                existing_plan_binding["telegram_client_id"] != client_id
                or existing_plan_binding["el_ai_plan_id"] != local_plan_id
            ):
                raise TelegramTaskPlanBindingConflict(
                    "WorkOrder plan is already bound to a different EL_AI TaskPlan or Telegram client"
                )

            task = connection.execute(
                """
                SELECT t.task_type, t.description, t.created_at
                FROM tasks AS t
                WHERE t.task_id = ?
                  AND EXISTS (
                    SELECT 1
                    FROM audit_events AS a
                    WHERE a.event_type = 'task.submitted'
                      AND a.subject_type = 'task'
                      AND a.subject_id = t.task_id
                      AND a.actor_type = 'telegram_client'
                      AND a.actor_id = ?
                  )
                """,
                (normalized_task_id, client_id),
            ).fetchone()
            if task is None:
                raise TelegramTaskPlanBindingError("Task was not submitted by this paired Telegram client")
            if task["description"] != expected_step_description:
                raise TelegramTaskPlanBindingError("Task description does not match the persisted plan step")
            if not isinstance(task["task_type"], str) or not self._TASK_TYPE_RE.fullmatch(task["task_type"]):
                raise TelegramTaskPlanBindingError("Task type is invalid")
            try:
                task_created = datetime.fromisoformat(task["created_at"])
            except (TypeError, ValueError) as exc:
                raise TelegramTaskPlanBindingError("Task creation timestamp is invalid") from exc
            if task_created.tzinfo is None or task_created.utcoffset() is None:
                raise TelegramTaskPlanBindingError("Task creation timestamp must include a timezone")
            task_created = task_created.astimezone(UTC)
            if task_created < plan_created.astimezone(UTC) or task_created > plan_expires.astimezone(UTC):
                raise TelegramTaskPlanBindingError("Task is outside the persisted WorkOrder plan lifetime")

            existing_step = connection.execute(
                """
                SELECT * FROM telegram_task_plan_bindings
                WHERE owner_user_id = ? AND telegram_client_id = ?
                  AND hub_plan_id = ? AND el_ai_plan_id = ? AND step_id = ?
                """,
                (owner_user_id, client_id, plan_id, local_plan_id, step_id),
            ).fetchone()
            if existing_step is not None:
                binding = self._row_to_binding(existing_step)
                same = (
                    binding.task_id == normalized_task_id
                    and binding.step_digest == step_digest
                    and binding.task_description_digest == description_digest
                    and binding.task_type == task["task_type"]
                )
                if same:
                    return binding, False
                raise TelegramTaskPlanBindingConflict("This TaskPlan step is already bound differently")

            existing_task = connection.execute(
                "SELECT binding_id FROM telegram_task_plan_bindings WHERE task_id = ?",
                (normalized_task_id,),
            ).fetchone()
            if existing_task is not None:
                raise TelegramTaskPlanBindingConflict("This Telegram task is already bound to another plan step")

            binding_id = str(uuid4())
            expires_at = min(
                plan_expires.astimezone(UTC),
                now.replace(microsecond=0) + timedelta(seconds=self.MAX_TTL_SECONDS),
            )
            expires_text = expires_at.isoformat()
            connection.execute(
                """
                INSERT INTO telegram_task_plan_bindings (
                    binding_id, owner_user_id, telegram_client_id, hub_plan_id,
                    el_ai_plan_id, step_id, task_id, task_type,
                    required_capabilities_json, verifies_criteria_json,
                    step_digest, task_description_digest, created_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    binding_id,
                    owner_user_id,
                    client_id,
                    plan_id,
                    local_plan_id,
                    step_id,
                    normalized_task_id,
                    task["task_type"],
                    json.dumps(list(capabilities), separators=(",", ":")),
                    json.dumps(list(criteria), separators=(",", ":")),
                    step_digest,
                    description_digest,
                    now_text,
                    expires_text,
                ),
            )
            row = connection.execute(
                "SELECT * FROM telegram_task_plan_bindings WHERE binding_id = ?",
                (binding_id,),
            ).fetchone()
            if row is None:
                raise TelegramTaskPlanBindingError("Binding could not be persisted")
            return self._row_to_binding(row), True

    def list_for_plan(
        self,
        *,
        owner_user_id: str,
        telegram_client_id: str,
        hub_plan_id: str,
        el_ai_plan_id: str,
        limit: int = 8,
    ) -> tuple[TelegramTaskPlanBinding, ...]:
        """Read only the caller's exact bound TaskPlan; never broaden to owner-wide scope."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 8:
            raise TelegramTaskPlanBindingError("Binding list limit must be between 1 and 8")
        if not isinstance(owner_user_id, str) or not owner_user_id.strip() or len(owner_user_id) > 200:
            raise TelegramTaskPlanBindingError("Owner identifier is invalid")
        client_id = self._canonical_uuid(telegram_client_id, "Telegram client identifier")
        plan_id = self._canonical_uuid(hub_plan_id, "HUB WorkOrder plan identifier")
        local_plan_id = self._canonical_uuid(el_ai_plan_id, "EL_AI TaskPlan identifier")
        with self._connection() as connection:
            now_text = self._now().isoformat()
            rows = connection.execute(
                """
                SELECT binding.*
                FROM telegram_task_plan_bindings AS binding
                INNER JOIN telegram_clients AS client
                    ON client.client_id = binding.telegram_client_id
                INNER JOIN agent_work_order_plans AS plan
                    ON plan.plan_id = binding.hub_plan_id
                WHERE binding.owner_user_id = ?
                  AND binding.telegram_client_id = ?
                  AND binding.hub_plan_id = ?
                  AND binding.el_ai_plan_id = ?
                  AND binding.expires_at > ?
                  AND client.owner_user_id = binding.owner_user_id
                  AND client.status = 'active'
                  AND plan.owner_user_id = binding.owner_user_id
                  AND plan.status = 'active'
                  AND plan.expires_at > ?
                ORDER BY binding.created_at, binding.step_id
                LIMIT ?
                """,
                (owner_user_id, client_id, plan_id, local_plan_id, now_text, now_text, limit),
            ).fetchall()
        return tuple(self._row_to_binding(row) for row in rows)
