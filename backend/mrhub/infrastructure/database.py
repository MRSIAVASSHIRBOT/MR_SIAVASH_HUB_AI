"""SQLite persistence for the initial local-first runtime."""

import json
import sqlite3
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from mrhub.domain.tasks import RiskClass, TaskPriority, TaskRecord, TaskStatus


class TaskRepository:
    """Small repository abstraction; each operation owns its connection."""

    def __init__(
        self,
        database_path: Path,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.database_path = database_path
        self._clock = clock or (lambda: datetime.now(UTC))

    def _now(self) -> datetime:
        value = self._clock()
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Repository clock must return a timezone-aware datetime")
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

    def initialize(self) -> None:
        """Apply all pending, versioned schema migrations."""
        from mrhub.infrastructure.migrations import SchemaMigrator

        with self._connection() as connection:
            SchemaMigrator(connection).migrate()

    def create(self, task: TaskRecord) -> TaskRecord:
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO tasks (
                    task_id, task_type, status, risk_class,
                    created_at, updated_at, description, priority, deadline_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(task.task_id),
                    task.task_type,
                    task.status.value,
                    task.risk_class.value,
                    task.created_at.isoformat(),
                    task.updated_at.isoformat(),
                    task.description,
                    task.priority.value,
                    task.deadline_at.isoformat() if task.deadline_at is not None else None,
                ),
            )
        return task

    def get(self, task_id: UUID) -> TaskRecord | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (str(task_id),)
            ).fetchone()
        if row is None:
            return None
        return TaskRecord(
            task_id=UUID(row["task_id"]),
            task_type=row["task_type"],
            status=TaskStatus(row["status"]),
            risk_class=RiskClass(row["risk_class"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            description=row["description"],
            priority=TaskPriority(row["priority"]),
            deadline_at=row["deadline_at"],
        )

    def get_for_user(self, owner_user_id: str, task_id: UUID) -> TaskRecord | None:
        """Return a task only when its submission audit binds it to this user."""
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT t.*
                FROM tasks AS t
                WHERE t.task_id = ?
                  AND EXISTS (
                    SELECT 1
                    FROM audit_events AS a
                    WHERE a.event_type = 'task.submitted'
                      AND a.subject_type = 'task'
                      AND a.subject_id = t.task_id
                      AND a.actor_type = 'user'
                      AND a.actor_id = ?
                  )
                LIMIT 1
                """,
                (str(task_id), owner_user_id),
            ).fetchone()
        if row is None:
            return None
        return TaskRecord(
            task_id=UUID(row["task_id"]),
            task_type=row["task_type"],
            status=TaskStatus(row["status"]),
            risk_class=RiskClass(row["risk_class"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            description=row["description"],
            priority=TaskPriority(row["priority"]),
            deadline_at=row["deadline_at"],
        )

    def list_recent_for_user(
        self, owner_user_id: str, limit: int = 50
    ) -> list[TaskRecord]:
        """List only tasks submitted by the authenticated owner, newest first."""
        bounded_limit = max(1, min(limit, 100))
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT t.*
                FROM tasks AS t
                WHERE t.task_type <> ?
                  AND EXISTS (
                    SELECT 1
                    FROM audit_events AS a
                    WHERE a.event_type = 'task.submitted'
                      AND a.subject_type = 'task'
                      AND a.subject_id = t.task_id
                      AND a.actor_type = 'user'
                      AND a.actor_id = ?
                  )
                ORDER BY t.created_at DESC, t.task_id DESC
                LIMIT ?
                """,
                ("video.scene_detection", owner_user_id, bounded_limit),
            ).fetchall()
        return [
            TaskRecord(
                task_id=UUID(row["task_id"]),
                task_type=row["task_type"],
                status=TaskStatus(row["status"]),
                risk_class=RiskClass(row["risk_class"]),
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                description=row["description"],
                priority=TaskPriority(row["priority"]),
                deadline_at=row["deadline_at"],
            )
            for row in rows
        ]

    def list_task_audit_event_page_for_user(
        self,
        task_id: UUID,
        owner_user_id: str,
        limit: int = 20,
        *,
        before: tuple[str, str] | None = None,
    ) -> dict[str, object] | None:
        """Return a bounded task history page only after proving task ownership."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 50:
            raise ValueError("Task audit page limit must be between 1 and 50")
        if before is None:
            query = """
                SELECT event.event_id, event.event_type, event.outcome,
                       event.created_at, event.metadata_json
                FROM audit_events AS event
                WHERE event.subject_type = 'task'
                  AND event.subject_id = ?
                  AND EXISTS (
                    SELECT 1
                    FROM audit_events AS owner_event
                    WHERE owner_event.event_type = 'task.submitted'
                      AND owner_event.subject_type = 'task'
                      AND owner_event.subject_id = event.subject_id
                      AND owner_event.actor_type = 'user'
                      AND owner_event.actor_id = ?
                  )
                ORDER BY event.created_at DESC, event.event_id DESC
                LIMIT ?
            """
            parameters: tuple[object, ...] = (str(task_id), owner_user_id, limit + 1)
        else:
            created_at, event_id = before
            query = """
                SELECT event.event_id, event.event_type, event.outcome,
                       event.created_at, event.metadata_json
                FROM audit_events AS event
                WHERE event.subject_type = 'task'
                  AND event.subject_id = ?
                  AND (event.created_at < ?
                       OR (event.created_at = ? AND event.event_id < ?))
                  AND EXISTS (
                    SELECT 1
                    FROM audit_events AS owner_event
                    WHERE owner_event.event_type = 'task.submitted'
                      AND owner_event.subject_type = 'task'
                      AND owner_event.subject_id = event.subject_id
                      AND owner_event.actor_type = 'user'
                      AND owner_event.actor_id = ?
                  )
                ORDER BY event.created_at DESC, event.event_id DESC
                LIMIT ?
            """
            parameters = (
                str(task_id), created_at, created_at, event_id,
                owner_user_id, limit + 1,
            )
        with self._connection() as connection:
            rows = connection.execute(query, parameters).fetchall()
        if not rows:
            # Distinguish an owned task with no history from a foreign/missing task.
            if self.get_for_user(owner_user_id, task_id) is None:
                return None
            return {"events": [], "has_more": False}
        page = rows[:limit]
        return {
            "events": [
                {
                    "event_id": row["event_id"],
                    "event_type": row["event_type"],
                    "outcome": row["outcome"],
                    "created_at": row["created_at"],
                    "metadata": json.loads(row["metadata_json"]),
                }
                for row in page
            ],
            "has_more": len(rows) > limit,
        }

    def list_recent(self, limit: int = 50) -> Iterable[TaskRecord]:
        bounded_limit = max(1, min(limit, 100))
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?",
                (bounded_limit,),
            ).fetchall()
        return [
            TaskRecord(
                task_id=UUID(row["task_id"]),
                task_type=row["task_type"],
                status=TaskStatus(row["status"]),
                risk_class=RiskClass(row["risk_class"]),
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                description=row["description"],
                priority=TaskPriority(row["priority"]),
                deadline_at=row["deadline_at"],
            )
            for row in rows
        ]


    def list_recent_for_dashboard(self, limit: int = 50) -> Iterable[TaskRecord]:
        """Return visible dashboard tasks without internal scene-worker records.

        Filtering happens in SQLite before LIMIT so a busy scene-analysis queue
        cannot starve ordinary user-visible tasks from the dashboard.
        """
        bounded_limit = max(1, min(limit, 100))
        with self._connection() as connection:
            rows = connection.execute(
                """SELECT * FROM tasks
                   WHERE task_type <> ?
                   ORDER BY created_at DESC, task_id DESC
                   LIMIT ?""",
                ("video.scene_detection", bounded_limit),
            ).fetchall()
        return [
            TaskRecord(
                task_id=UUID(row["task_id"]),
                task_type=row["task_type"],
                status=TaskStatus(row["status"]),
                risk_class=RiskClass(row["risk_class"]),
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                description=row["description"],
                priority=TaskPriority(row["priority"]),
                deadline_at=row["deadline_at"],
            )
            for row in rows
        ]

    def list_recent_for_telegram_client(
        self,
        client_id: str,
        limit: int = 20,
        *,
        before: tuple[str, str] | None = None,
        status: TaskStatus | None = None,
    ) -> tuple[list[TaskRecord], bool, tuple[str, str] | None]:
        """Return one bounded, cursor-addressable page for the exact paired Telegram client."""
        bounded_limit = max(1, min(limit, 50))
        before_created_at, before_task_id = before if before is not None else (None, None)
        parameters: list[object] = [
            client_id,
            status is None,
            status.value if status is not None else None,
            before is None,
            before_created_at,
            before_created_at,
            before_task_id,
            bounded_limit + 1,
        ]
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT t.*
                FROM tasks AS t
                WHERE EXISTS (
                    SELECT 1
                    FROM audit_events AS a
                    WHERE a.subject_id = t.task_id
                      AND a.event_type = 'task.submitted'
                      AND a.subject_type = 'task'
                      AND a.actor_type = 'telegram_client'
                      AND a.actor_id = ?
                )
                  AND (? OR t.status = ?)
                  AND (
                    ? OR t.created_at < ?
                    OR (t.created_at = ? AND t.task_id < ?)
                  )
                ORDER BY t.created_at DESC, t.task_id DESC
                LIMIT ?
                """,
                parameters,
            ).fetchall()
        has_more = len(rows) > bounded_limit
        page = rows[:bounded_limit]
        cursor_after = (
            (str(page[-1]["created_at"]), str(page[-1]["task_id"]))
            if has_more and page
            else None
        )
        return [
            TaskRecord(
                task_id=UUID(row["task_id"]),
                task_type=row["task_type"],
                status=TaskStatus(row["status"]),
                risk_class=RiskClass(row["risk_class"]),
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                description=row["description"],
                priority=TaskPriority(row["priority"]),
                deadline_at=row["deadline_at"],
            )
            for row in page
        ], has_more, cursor_after

    def list_personal_todos_for_telegram_client(
        self,
        client_id: str,
        limit: int = 20,
        *,
        status: TaskStatus | None = None,
    ) -> list[TaskRecord]:
        """List private Todo items submitted by one exact paired Telegram client."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 50:
            raise ValueError("Todo list limit must be between 1 and 50")
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT t.*
                FROM tasks AS t
                WHERE t.task_type = 'personal.todo'
                  AND EXISTS (
                    SELECT 1
                    FROM audit_events AS a
                    WHERE a.subject_id = t.task_id
                      AND a.event_type = 'task.submitted'
                      AND a.subject_type = 'task'
                      AND a.actor_type = 'telegram_client'
                      AND a.actor_id = ?
                  )
                  AND (? OR t.status = ?)
                ORDER BY
                    CASE WHEN t.deadline_at IS NULL THEN 1 ELSE 0 END,
                    t.deadline_at ASC,
                    t.created_at DESC,
                    t.task_id DESC
                LIMIT ?
                """,
                (
                    client_id,
                    status is None,
                    status.value if status is not None else None,
                    limit,
                ),
            ).fetchall()
        return [
            TaskRecord(
                task_id=UUID(row["task_id"]),
                task_type=row["task_type"],
                status=TaskStatus(row["status"]),
                risk_class=RiskClass(row["risk_class"]),
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                description=row["description"],
                priority=TaskPriority(row["priority"]),
                deadline_at=row["deadline_at"],
            )
            for row in rows
        ]

    def get_for_telegram_client(self, client_id: str, task_id: UUID) -> TaskRecord | None:
        """Return a task only when its submission audit belongs to this exact bot client."""
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT t.*
                FROM tasks AS t
                INNER JOIN audit_events AS a
                    ON a.subject_id = t.task_id
                   AND a.event_type = 'task.submitted'
                   AND a.subject_type = 'task'
                   AND a.actor_type = 'telegram_client'
                   AND a.actor_id = ?
                WHERE t.task_id = ?
                LIMIT 1
                """,
                (client_id, str(task_id)),
            ).fetchone()
        if row is None:
            return None
        return TaskRecord(
            task_id=UUID(row["task_id"]),
            task_type=row["task_type"],
            status=TaskStatus(row["status"]),
            risk_class=RiskClass(row["risk_class"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            description=row["description"],
            priority=TaskPriority(row["priority"]),
            deadline_at=row["deadline_at"],
        )

    def get_owned_task_trace(
        self, task_id: UUID, owner_user_id: str
    ) -> dict[str, str | None] | None:
        """Verify trace ownership through the user's task submission event."""
        with self._connection() as connection:
            root = connection.execute(
                """
                SELECT 1 FROM audit_events
                WHERE event_type = 'task.submitted'
                  AND subject_type = 'task'
                  AND subject_id = ?
                  AND actor_type = 'user'
                  AND actor_id = ?
                ORDER BY created_at ASC, event_id ASC
                LIMIT 1
                """,
                (str(task_id), owner_user_id),
            ).fetchone()
            if root is None:
                return None
            workflow = connection.execute(
                """
                SELECT workflow_id FROM workflow_runs
                WHERE task_id = ? AND owner_user_id = ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (str(task_id), owner_user_id),
            ).fetchone()
        return {
            "task_id": str(task_id),
            "workflow_id": str(workflow["workflow_id"]) if workflow is not None else None,
        }

    def list_task_audit_events(
        self, task_id: UUID, limit: int = 20
    ) -> list[dict[str, object]]:
        """Return a bounded, sanitized task lifecycle timeline."""
        bounded_limit = max(1, min(limit, 50))
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT event_id, event_type, outcome, created_at, metadata_json
                FROM audit_events
                WHERE subject_type = 'task' AND subject_id = ?
                ORDER BY created_at DESC, event_id DESC
                LIMIT ?
                """,
                (str(task_id), bounded_limit),
            ).fetchall()
        return [
            {
                "event_id": row["event_id"],
                "event_type": row["event_type"],
                "outcome": row["outcome"],
                "created_at": row["created_at"],
                "metadata": json.loads(row["metadata_json"]),
            }
            for row in rows
        ]

    def list_task_audit_event_page(
        self,
        task_id: UUID,
        limit: int = 20,
        *,
        before: tuple[str, str] | None = None,
    ) -> dict[str, object]:
        """Return one stable keyset page of sanitized task lifecycle events."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 50:
            raise ValueError("Task audit page limit must be between 1 and 50")
        if before is None:
            query = """
                SELECT event_id, event_type, outcome, created_at, metadata_json
                FROM audit_events
                WHERE subject_type = 'task' AND subject_id = ?
                ORDER BY created_at DESC, event_id DESC
                LIMIT ?
            """
            parameters: tuple[object, ...] = (str(task_id), limit + 1)
        else:
            created_at, event_id = before
            query = """
                SELECT event_id, event_type, outcome, created_at, metadata_json
                FROM audit_events
                WHERE subject_type = 'task' AND subject_id = ?
                  AND (created_at < ? OR (created_at = ? AND event_id < ?))
                ORDER BY created_at DESC, event_id DESC
                LIMIT ?
            """
            parameters = (
                str(task_id), created_at, created_at, event_id, limit + 1
            )
        with self._connection() as connection:
            rows = connection.execute(query, parameters).fetchall()
        has_more = len(rows) > limit
        page = rows[:limit]
        return {
            "events": [
                {
                    "event_id": row["event_id"],
                    "event_type": row["event_type"],
                    "outcome": row["outcome"],
                    "created_at": row["created_at"],
                    "metadata": json.loads(row["metadata_json"]),
                }
                for row in page
            ],
            "has_more": has_more,
        }

    def update_status(
        self,
        task_id: UUID,
        expected: TaskStatus,
        updated: TaskRecord,
        *,
        lease_owner: str | None = None,
        fencing_token: int | None = None,
        lease_now: str | None = None,
    ) -> TaskRecord:
        """Compare-and-set status update, optionally fenced by durable worker ownership."""
        lease_fenced = (
            lease_owner is not None or fencing_token is not None or lease_now is not None
        )
        if lease_fenced and (
            lease_owner is None or fencing_token is None or lease_now is None
        ):
            raise ValueError("All lease fencing fields are required together")

        query = """
            UPDATE tasks
            SET status = ?, updated_at = ?
            WHERE task_id = ? AND status = ?
        """
        with self._connection() as connection:
            if lease_fenced:
                # Acquire the write lock before reading time or validating lease expiry.
                connection.execute("BEGIN IMMEDIATE")
                now = self._now()
                updated = updated.model_copy(update={"updated_at": now})
                lease_now = now.isoformat()
                query += """
                    AND EXISTS (
                        SELECT 1 FROM worker_executions AS e
                        WHERE e.task_id = tasks.task_id AND e.lease_owner = ?
                          AND e.execution_token = ? AND e.lease_expires_at > ?
                    )
                """
                parameters: tuple[object, ...] = (
                    updated.status.value,
                    updated.updated_at.isoformat(),
                    str(task_id),
                    expected.value,
                    lease_owner,
                    fencing_token,
                    lease_now,
                )
            else:
                parameters = (
                    updated.status.value,
                    updated.updated_at.isoformat(),
                    str(task_id),
                    expected.value,
                )
            cursor = connection.execute(query, parameters)
            if cursor.rowcount != 1:
                raise RuntimeError("Task state or lease changed concurrently; reload before retrying")
        return updated

    @staticmethod
    def _insert_audit_event(
        connection: sqlite3.Connection, event: dict[str, object]
    ) -> None:
        """Insert a pre-sanitized audit event within the caller's transaction."""
        connection.execute(
            """
            INSERT INTO audit_events (
                event_id, event_type, outcome, subject_type,
                subject_id, actor_type, actor_id, created_at, metadata_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event["event_id"],
                event["event_type"],
                event["outcome"],
                event["subject_type"],
                event["subject_id"],
                event["actor_type"],
                event.get("actor_id"),
                event["created_at"],
                json.dumps(event["metadata"], ensure_ascii=False, sort_keys=True),
            ),
        )

    def record_audit(self, event: dict[str, object]) -> None:
        """Persist a sanitized audit event."""
        with self._connection() as connection:
            self._insert_audit_event(connection, event)

    def upsert_tool_permission_grant(
        self, grant: dict[str, str], audit_event: dict[str, object]
    ) -> None:
        """Grant or renew one owner permission and its audit event atomically."""
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO tool_permission_grants (
                    grant_id, owner_user_id, permission, granted_at, expires_at
                ) VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(owner_user_id, permission) DO UPDATE SET
                    grant_id = excluded.grant_id,
                    granted_at = excluded.granted_at,
                    expires_at = excluded.expires_at
                """,
                (
                    grant["grant_id"],
                    grant["owner_user_id"],
                    grant["permission"],
                    grant["granted_at"],
                    grant["expires_at"],
                ),
            )
            self._insert_audit_event(connection, audit_event)

    def revoke_tool_permission_grant(
        self,
        owner_user_id: str,
        permission: str,
        audit_event: dict[str, object],
    ) -> bool:
        """Revoke one owner permission and record the decision atomically."""
        with self._connection() as connection:
            cursor = connection.execute(
                """
                DELETE FROM tool_permission_grants
                WHERE owner_user_id = ? AND permission = ?
                """,
                (owner_user_id, permission),
            )
            if cursor.rowcount != 1:
                return False
            self._insert_audit_event(connection, audit_event)
            return True

    def list_tool_permission_grants(
        self, owner_user_id: str, now: str
    ) -> list[dict[str, str]]:
        """Return only active grants belonging to the specified owner."""
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT grant_id, permission, granted_at, expires_at
                FROM tool_permission_grants
                WHERE owner_user_id = ? AND expires_at > ?
                ORDER BY permission
                """,
                (owner_user_id, now),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_active_tool_permissions(self, owner_user_id: str, now: str) -> frozenset[str]:
        """Return active permission names for one authenticated owner only."""
        return frozenset(
            grant["permission"]
            for grant in self.list_tool_permission_grants(owner_user_id, now)
        )

    def list_audit(self, limit: int = 100) -> list[dict[str, object]]:
        """Return recent audit events for internal diagnostics."""
        bounded_limit = max(1, min(limit, 500))
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM audit_events ORDER BY created_at DESC LIMIT ?",
                (bounded_limit,),
            ).fetchall()
        return [
            {
                "event_id": row["event_id"],
                "event_type": row["event_type"],
                "outcome": row["outcome"],
                "subject_type": row["subject_type"],
                "subject_id": row["subject_id"],
                "actor_type": row["actor_type"],
                "actor_id": row["actor_id"],
                "created_at": row["created_at"],
                "metadata": json.loads(row["metadata_json"]),
            }
            for row in rows
        ]

    @staticmethod
    def _agent_model_run_record(row: sqlite3.Row) -> dict[str, object]:
        return {
            "run_id": row["subject_id"],
            "outcome": row["outcome"],
            "created_at": row["created_at"],
            "metadata": json.loads(row["metadata_json"]),
        }

    def list_agent_model_runs(
        self, owner_user_id: str, limit: int = 20
    ) -> list[dict[str, object]]:
        """Return only model-run audit records belonging to the authenticated owner."""
        bounded_limit = max(1, min(limit, 100))
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT subject_id, outcome, created_at, metadata_json
                FROM audit_events
                WHERE event_type = 'agent.model_run'
                  AND subject_type = 'agent_run'
                  AND actor_type = 'user'
                  AND actor_id = ?
                ORDER BY created_at DESC, event_id DESC
                LIMIT ?
                """,
                (owner_user_id, bounded_limit),
            ).fetchall()
        return [self._agent_model_run_record(row) for row in rows]

    def get_agent_model_run(
        self, owner_user_id: str, run_id: str
    ) -> dict[str, object] | None:
        """Return one model-run record only when it belongs to the authenticated owner."""
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT subject_id, outcome, created_at, metadata_json
                FROM audit_events
                WHERE event_type = 'agent.model_run'
                  AND subject_type = 'agent_run'
                  AND actor_type = 'user'
                  AND actor_id = ?
                  AND subject_id = ?
                ORDER BY created_at DESC, event_id DESC
                LIMIT 1
                """,
                (owner_user_id, run_id),
            ).fetchone()
        return self._agent_model_run_record(row) if row is not None else None

    def auth_user_exists(self) -> bool:
        with self._connection() as connection:
            return connection.execute("SELECT 1 FROM auth_users LIMIT 1").fetchone() is not None

    def create_auth_user(
        self, user_id: str, username: str, salt: str, password_hash: str
    ) -> None:
        from datetime import UTC, datetime

        with self._connection() as connection:
            connection.execute(
                "INSERT INTO auth_users (user_id, username, salt, password_hash, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, username, salt, password_hash, datetime.now(UTC).isoformat()),
            )

    def get_auth_user(self, username: str) -> dict[str, str] | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT user_id, username, salt, password_hash FROM auth_users WHERE username = ?",
                (username,),
            ).fetchone()
        return dict(row) if row is not None else None

    def create_auth_session(
        self, session_id: str, user_id: str, token_hash: str, expires_at: str
    ) -> None:
        from datetime import UTC, datetime

        now = datetime.now(UTC).isoformat()
        with self._connection() as connection:
            # Expired bearer-token hashes are no longer useful; prune them on
            # session creation so abandoned sessions cannot accumulate forever.
            connection.execute(
                "DELETE FROM auth_sessions WHERE expires_at <= ?",
                (now,),
            )
            connection.execute(
                "INSERT INTO auth_sessions (session_id, user_id, token_hash, expires_at, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (session_id, user_id, token_hash, expires_at, now),
            )

    def get_auth_session(self, token_hash: str) -> dict[str, str] | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT s.user_id, s.expires_at, u.username
                FROM auth_sessions AS s
                JOIN auth_users AS u ON u.user_id = s.user_id
                WHERE s.token_hash = ?
                """,
                (token_hash,),
            ).fetchone()
        return dict(row) if row is not None else None

    def delete_auth_session(self, token_hash: str) -> None:
        with self._connection() as connection:
            connection.execute("DELETE FROM auth_sessions WHERE token_hash = ?", (token_hash,))


    def record_task_approval(
        self,
        approval: dict[str, str],
        expected_status: TaskStatus,
        target_status: TaskStatus,
    ) -> None:
        """Persist one immutable, action-bound decision and transition atomically."""
        with self._connection() as connection:
            cursor = connection.execute(
                """
                UPDATE tasks SET status = ?, updated_at = ?
                WHERE task_id = ? AND status = ?
                """,
                (
                    target_status.value,
                    approval["created_at"],
                    approval["task_id"],
                    expected_status.value,
                ),
            )
            if cursor.rowcount != 1:
                raise RuntimeError("Task is no longer awaiting this approval")
            connection.execute(
                """
                INSERT INTO task_approvals (
                    approval_id, task_id, decision, approver_id,
                    action_fingerprint, reason, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    approval["approval_id"],
                    approval["task_id"],
                    approval["decision"],
                    approval["approver_id"],
                    approval["action_fingerprint"],
                    approval["reason"],
                    approval["created_at"],
                ),
            )

    def get_task_approval(self, task_id: UUID) -> dict[str, str] | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM task_approvals WHERE task_id = ?",
                (str(task_id),),
            ).fetchone()
        return dict(row) if row is not None else None
