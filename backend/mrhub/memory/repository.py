"""Owner-scoped memory persistence and FTS5 retrieval."""
from __future__ import annotations

import json
import math
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import ClassVar
from uuid import UUID, uuid4

from mrhub.infrastructure.database import TaskRepository


class MemoryIdempotencyConflict(ValueError):
    """Raised when one idempotency identity is reused with different note data."""


class MemoryRepository:
    """Store explicit memory records and search only the authenticated owner's data."""

    MEMORY_TYPES = frozenset({"unspecified", "episodic", "semantic", "procedural"})
    MEMORY_STAGES = frozenset({"working", "lesson_candidate", "retained"})
    MEMORY_STAGE_MAX_TTL_SECONDS: ClassVar[dict[str, int]] = {
        "working": 7 * 24 * 60 * 60,
        "lesson_candidate": 30 * 24 * 60 * 60,
    }

    _SECRET_PATTERNS = (
        re.compile(r"(?i)\b(?:password|passwd|api[_ -]?key|access[_ -]?token|refresh[_ -]?token|secret)\s*[:=]\s*\S+"),
        re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
        re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
        re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{16,}\b"),
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{20,}"),
    )

    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.tasks = TaskRepository(database_path)
        self.tasks.initialize()

    @staticmethod
    def validate_memory_text(value: object | None) -> str | None:
        """Reject obvious credential patterns as defense-in-depth.

        This heuristic cannot guarantee that every credential format is detected.
        """
        if value is None:
            return None
        if not isinstance(value, str):
            raise TypeError("Memory fields must be text")
        if any(pattern.search(value) for pattern in MemoryRepository._SECRET_PATTERNS):
            raise ValueError("Memory must not contain credentials or authentication secrets")
        return value

    @staticmethod
    def _validate_confidence(value: object) -> float:
        """Validate owner-supplied confidence at the persistence boundary."""
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("Confidence must be a numeric value")
        try:
            numeric = float(value)
        except (OverflowError, TypeError, ValueError) as exc:
            raise ValueError("Confidence must be a finite number between 0 and 1") from exc
        if not math.isfinite(numeric) or not 0.0 <= numeric <= 1.0:
            raise ValueError("Confidence must be a finite number between 0 and 1")
        return numeric

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat()

    @staticmethod
    def _serialize_expiry(value: datetime | None) -> str | None:
        if value is None:
            return None
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Expiry timestamps must include a timezone")
        return value.astimezone(UTC).isoformat()

    @classmethod
    def _validate_lifecycle_expiry(
        cls, memory_stage: object, expires_at: object | None
    ) -> str | None:
        """Validate ephemeral-stage retention without allowing indefinite drafts."""
        if not isinstance(memory_stage, str) or memory_stage not in cls.MEMORY_STAGES:
            raise ValueError("Unsupported memory lifecycle stage")
        if expires_at is None:
            if memory_stage != "retained":
                raise ValueError("Working memory and lesson candidates require an expiry")
            return None
        if isinstance(expires_at, datetime):
            parsed = expires_at
        elif isinstance(expires_at, str):
            try:
                parsed = datetime.fromisoformat(expires_at)
            except ValueError as exc:
                raise ValueError("Expiry timestamp is invalid") from exc
        else:
            raise TypeError("Expiry timestamp must be a datetime or ISO-8601 string")
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("Expiry timestamps must include a timezone")
        parsed = parsed.astimezone(UTC)
        if memory_stage in cls.MEMORY_STAGE_MAX_TTL_SECONDS:
            remaining = (parsed - datetime.now(UTC)).total_seconds()
            if remaining <= 0:
                raise ValueError("Ephemeral memory expiry must be in the future")
            if remaining > cls.MEMORY_STAGE_MAX_TTL_SECONDS[memory_stage]:
                raise ValueError("Ephemeral memory retention exceeds its stage limit")
        return parsed.isoformat()

    @staticmethod
    def _record(row) -> dict[str, object]:
        return {
            "memory_id": row["memory_id"],
            "owner_user_id": row["owner_user_id"],
            "scope": row["scope"],
            "memory_type": row["memory_type"],
            "memory_stage": row["memory_stage"],
            "category": row["category"],
            "content": row["content"],
            "provenance": row["provenance"],
            "confidence": row["confidence"],
            "verification_status": row["verification_status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "expires_at": row["expires_at"],
        }

    def create(self, owner_user_id: str, values: dict[str, object]) -> dict[str, object]:
        self.validate_memory_text(values.get("content"))
        self.validate_memory_text(values.get("provenance"))
        memory_type = values.get("memory_type", "unspecified")
        if not isinstance(memory_type, str) or memory_type not in self.MEMORY_TYPES:
            raise ValueError("Unsupported memory type")
        memory_stage = values.get("memory_stage", "retained")
        confidence = self._validate_confidence(values.get("confidence", 0.7))
        memory_id = str(uuid4())
        now = self._now()
        expires_at = self._validate_lifecycle_expiry(memory_stage, values.get("expires_at"))
        self.delete_expired(owner_user_id, limit=100)
        with self.tasks._connection() as connection:
            connection.execute(
                """
                INSERT INTO memory_entries (
                    memory_id, owner_user_id, scope, memory_type, memory_stage,
                    category, content, provenance, confidence, verification_status,
                    created_at, updated_at, expires_at
                ) VALUES (?, ?, 'private', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    memory_id,
                    owner_user_id,
                    memory_type,
                    memory_stage,
                    values["category"],
                    values["content"],
                    values.get("provenance", "user-authored"),
                    confidence,
                    values.get("verification_status", "user_authored"),
                    now,
                    now,
                    expires_at,
                ),
            )
            row = connection.execute(
                "SELECT * FROM memory_entries WHERE memory_id = ? AND owner_user_id = ?",
                (memory_id, owner_user_id),
            ).fetchone()
        assert row is not None
        return self._record(row)

    def create_idempotent(
        self,
        owner_user_id: str,
        values: dict[str, object],
        memory_id: UUID,
    ) -> tuple[dict[str, object], bool]:
        """Create one private memory entry under a stable caller-supplied UUID.

        A matching replay returns the original record. Reusing the same UUID for
        different content is a conflict, never an overwrite.
        """
        self.validate_memory_text(values.get("content"))
        self.validate_memory_text(values.get("provenance"))
        memory_type = values.get("memory_type", "unspecified")
        if not isinstance(memory_type, str) or memory_type not in self.MEMORY_TYPES:
            raise ValueError("Unsupported memory type")
        memory_stage = values.get("memory_stage", "retained")
        confidence = self._validate_confidence(values.get("confidence", 0.7))
        if not isinstance(memory_id, UUID):
            raise TypeError("Idempotent memory ID must be a UUID")
        now = self._now()
        expires_at = self._validate_lifecycle_expiry(memory_stage, values.get("expires_at"))
        provenance = values.get("provenance", "telegram-owner-authored")
        verification_status = values.get("verification_status", "user_authored")
        category = values.get("category")
        content = values.get("content")
        if (\n            not isinstance(category, str)\n            or not category.strip()\n            or len(category) > 80\n            or any(ord(character) < 0x20 or ord(character) == 0x7F for character in category)\n        ):
            raise ValueError("Memory category must contain 1 to 80 characters")
        if not isinstance(content, str) or not content.strip() or len(content) > 2000:
            raise ValueError("Memory content must contain 1 to 2000 characters")
        if not isinstance(provenance, str) or not provenance.strip() or len(provenance) > 300:
            raise ValueError("Memory provenance must contain 1 to 300 characters")
        if verification_status != "user_authored":
            raise ValueError("Telegram-created memory must remain user_authored")

        self.delete_expired(owner_user_id, limit=100)
        canonical_id = str(memory_id)
        with self.tasks._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            existing_row = connection.execute(
                "SELECT * FROM memory_entries WHERE memory_id = ?",
                (canonical_id,),
            ).fetchone()
            if existing_row is not None:
                existing = self._record(existing_row)
                same_request = (
                    existing["owner_user_id"] == owner_user_id
                    and existing["scope"] == "private"
                    and existing["memory_type"] == memory_type
                    and existing["memory_stage"] == memory_stage
                    and existing["category"] == category
                    and existing["content"] == content
                    and existing["provenance"] == provenance
                    and existing["confidence"] == confidence
                    and existing["verification_status"] == verification_status
                    and existing["expires_at"] == expires_at
                )
                if not same_request:
                    raise MemoryIdempotencyConflict(
                        "Idempotency key was already used for a different memory request"
                    )
                return existing, False

            connection.execute(
                """
                INSERT INTO memory_entries (
                    memory_id, owner_user_id, scope, memory_type, memory_stage,
                    category, content, provenance, confidence, verification_status,
                    created_at, updated_at, expires_at
                ) VALUES (?, ?, 'private', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    canonical_id,
                    owner_user_id,
                    memory_type,
                    memory_stage,
                    category,
                    content,
                    provenance,
                    confidence,
                    verification_status,
                    now,
                    now,
                    expires_at,
                ),
            )
            row = connection.execute(
                "SELECT * FROM memory_entries WHERE memory_id = ? AND owner_user_id = ?",
                (canonical_id, owner_user_id),
            ).fetchone()
        assert row is not None
        return self._record(row), True

    def get(self, owner_user_id: str, memory_id: UUID, *, include_expired: bool = False):
        query = "SELECT * FROM memory_entries WHERE memory_id = ? AND owner_user_id = ?"
        params: tuple[object, ...] = (str(memory_id), owner_user_id)
        if not include_expired:
            query += " AND (expires_at IS NULL OR expires_at > ?)"
            params += (self._now(),)
        with self.tasks._connection() as connection:
            row = connection.execute(query, params).fetchone()
        return self._record(row) if row is not None else None

    def list_entries(
        self,
        owner_user_id: str,
        limit: int = 50,
        *,
        include_expired: bool = False,
        memory_stages: list[str] | tuple[str, ...] | set[str] | frozenset[str] | None = None,
    ) -> list[dict[str, object]]:
        bounded_limit = max(1, min(limit, 100))
        query = "SELECT * FROM memory_entries WHERE owner_user_id = ?"
        params: tuple[object, ...] = (owner_user_id,)
        if not include_expired:
            query += " AND (expires_at IS NULL OR expires_at > ?)"
            params += (self._now(),)
        if memory_stages is not None:
            selected = tuple(sorted(set(memory_stages)))
            if not selected:
                return []
            if any(not isinstance(stage, str) or stage not in self.MEMORY_STAGES for stage in selected):
                raise ValueError("Unsupported memory lifecycle stage")
            encoded = json.dumps(selected, separators=(",", ":"))
            query += " AND memory_stage IN (SELECT value FROM json_each(?))"
            params += (encoded,)
        query += " ORDER BY updated_at DESC LIMIT ?"
        params += (bounded_limit,)
        with self.tasks._connection() as connection:
            rows = connection.execute(query, params).fetchall()
        return [self._record(row) for row in rows]

    def update(
        self, owner_user_id: str, memory_id: UUID, changes: dict[str, object]
    ) -> dict[str, object] | None:
        self.validate_memory_text(changes.get("content"))
        self.validate_memory_text(changes.get("provenance"))
        allowed = {
            "memory_type",
            "memory_stage",
            "category",
            "content",
            "provenance",
            "confidence",
            "verification_status",
            "expires_at",
        }
        if not changes:
            raise ValueError("At least one field must be updated")
        if any(key not in allowed for key in changes):
            raise ValueError("Unsupported memory field")

        self.delete_expired(owner_user_id, limit=100)
        with self.tasks._connection() as connection:
            current = connection.execute(
                "SELECT memory_stage, expires_at FROM memory_entries "
                "WHERE memory_id = ? AND owner_user_id = ? "
                "AND (expires_at IS NULL OR expires_at > ?)",
                (str(memory_id), owner_user_id, self._now()),
            ).fetchone()
            if current is None:
                return None
            target_stage = changes.get("memory_stage", current["memory_stage"])
            target_expiry = changes.get("expires_at", current["expires_at"])
            validated_expiry = self._validate_lifecycle_expiry(target_stage, target_expiry)

            assignments: list[str] = []
            values: list[object] = []
            for key, value in changes.items():
                if key == "memory_type" and (
                    not isinstance(value, str) or value not in self.MEMORY_TYPES
                ):
                    raise ValueError("Unsupported memory type")
                if key == "memory_stage" and (
                    not isinstance(value, str) or value not in self.MEMORY_STAGES
                ):
                    raise ValueError("Unsupported memory lifecycle stage")
                if key == "confidence":
                    value = self._validate_confidence(value)
                if key == "expires_at":
                    value = validated_expiry
                assignments.append(f"{key} = ?")
                values.append(value)
            assignments.append("updated_at = ?")
            values.append(self._now())
            values.extend((str(memory_id), owner_user_id))
            cursor = connection.execute(
                f"UPDATE memory_entries SET {', '.join(assignments)} "  # nosec B608 -- column identifiers come only from the fixed allowlist; values are bound.
                "WHERE memory_id = ? AND owner_user_id = ? "
                "AND (expires_at IS NULL OR expires_at > ?)",
                (*values, self._now()),
            )
            if cursor.rowcount != 1:
                return None
            row = connection.execute(
                "SELECT * FROM memory_entries WHERE memory_id = ? AND owner_user_id = ?",
                (str(memory_id), owner_user_id),
            ).fetchone()
        return self._record(row) if row is not None else None

    def delete(self, owner_user_id: str, memory_id: UUID) -> bool:
        with self.tasks._connection() as connection:
            cursor = connection.execute(
                "DELETE FROM memory_entries WHERE memory_id = ? AND owner_user_id = ?",
                (str(memory_id), owner_user_id),
            )
        return cursor.rowcount == 1

    def delete_expired(self, owner_user_id: str, *, limit: int = 100) -> int:
        """Delete a bounded batch of this owner's expired memories.

        Expired records are also excluded from reads immediately. This bounded
        cleanup physically removes ciphertext/content and lets FTS delete triggers
        clean the matching index rows without an unbounded request-time sweep.
        """
        if (
            not isinstance(owner_user_id, str)
            or not owner_user_id.strip()
            or len(owner_user_id) > 200
        ):
            raise ValueError("Memory owner identifier is invalid")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("Memory expiry cleanup limit must be between 1 and 500")

        now = self._now()
        with self.tasks._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            cursor = connection.execute(
                """
                DELETE FROM memory_entries
                WHERE memory_id IN (
                    SELECT memory_id
                    FROM memory_entries
                    WHERE owner_user_id = ?
                      AND expires_at IS NOT NULL
                      AND expires_at <= ?
                    ORDER BY expires_at ASC, memory_id ASC
                    LIMIT ?
                )
                  AND owner_user_id = ?
                """,
                (owner_user_id, now, limit, owner_user_id),
            )
        return cursor.rowcount

    @staticmethod
    def _freshness_score(updated_at: object, now: datetime) -> float:
        """Return a bounded 90-day exponential freshness signal."""
        if not isinstance(updated_at, str) or not updated_at:
            return 0.0
        try:
            parsed = datetime.fromisoformat(updated_at)
        except ValueError:
            return 0.0
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            return 0.0
        age_seconds = max(0.0, (now - parsed.astimezone(UTC)).total_seconds())
        return math.exp(-age_seconds / (90 * 24 * 60 * 60))

    def search(
        self,
        owner_user_id: str,
        query: str,
        limit: int = 10,
        *,
        memory_types: list[str] | tuple[str, ...] | set[str] | frozenset[str] | None = None,
        memory_stages: list[str] | tuple[str, ...] | set[str] | frozenset[str] | None = None,
    ) -> list[dict[str, object]]:
        """Rerank owner-scoped lexical candidates with typed filtering and trust signals.

        Owner and expiry restrictions, plus optional memory-type filters, are
        applied in SQL before any ranking. Scores order retrieval relevance only;
        they never establish truth, independently verify content, or grant authority.
        """
        if type(limit) is not int or limit < 1:
            raise ValueError("Memory search limit must be a positive integer")
        terms = re.findall(r"[^\W_]+", query, flags=re.UNICODE)
        if not terms:
            return []
        # Token extraction removes FTS operators and syntax supplied by callers.
        match_expression = " AND ".join(
            f'"{term.replace(chr(34), chr(34) * 2)}"' for term in terms[:12]
        )
        bounded_limit = max(1, min(limit, 25))
        candidate_limit = 100
        selected_types: tuple[str, ...] | None = None
        if memory_types is not None:
            if any(not isinstance(memory_type, str) for memory_type in memory_types):
                raise ValueError("Unsupported memory type")
            selected_types = tuple(sorted(set(memory_types)))
            if not selected_types:
                return []
            if any(memory_type not in self.MEMORY_TYPES for memory_type in selected_types):
                raise ValueError("Unsupported memory type")

        selected_stages: tuple[str, ...] | None = None
        if memory_stages is not None:
            if any(not isinstance(stage, str) for stage in memory_stages):
                raise ValueError("Unsupported memory lifecycle stage")
            selected_stages = tuple(sorted(set(memory_stages)))
            if not selected_stages:
                return []
            if any(stage not in self.MEMORY_STAGES for stage in selected_stages):
                raise ValueError("Unsupported memory lifecycle stage")

        type_filter_json = (
            json.dumps(selected_types, separators=(",", ":"))
            if selected_types is not None
            else None
        )
        stage_filter_json = (
            json.dumps(selected_stages, separators=(",", ":"))
            if selected_stages is not None
            else None
        )
        now = datetime.now(UTC)
        query_params: tuple[object, ...] = (
            match_expression,
            owner_user_id,
            now.isoformat(),
            type_filter_json,
            type_filter_json,
            stage_filter_json,
            stage_filter_json,
            candidate_limit,
        )

        with self.tasks._connection() as connection:
            rows = connection.execute(
                """
                SELECT m.*, bm25(memory_entries_fts) AS lexical_rank
                FROM memory_entries_fts
                JOIN memory_entries AS m ON m.memory_id = memory_entries_fts.memory_id
                WHERE memory_entries_fts MATCH ?
                  AND m.owner_user_id = ?
                  AND (m.expires_at IS NULL OR m.expires_at > ?)
                  AND (
                      ? IS NULL
                      OR m.memory_type IN (SELECT value FROM json_each(?))
                  )
                  AND (
                      ? IS NULL
                      OR m.memory_stage IN (SELECT value FROM json_each(?))
                  )
                ORDER BY lexical_rank ASC, m.updated_at DESC, m.memory_id ASC LIMIT ?
                """,
                query_params,
            ).fetchall()

        if not rows:
            return []

        lexical_ranks = [float(row["lexical_rank"]) for row in rows]
        best_rank = min(lexical_ranks)
        worst_rank = max(lexical_ranks)
        rank_span = worst_rank - best_rank
        ranked: list[
            tuple[float, float, float, float, float, str, dict[str, object]]
        ] = []
        for row in rows:
            lexical_rank = float(row["lexical_rank"])
            lexical_score = (
                1.0
                if rank_span <= 1e-12
                else (worst_rank - lexical_rank) / rank_span
            )
            confidence_value = row["confidence"]
            confidence_score = (
                min(1.0, max(0.0, float(confidence_value)))
                if isinstance(confidence_value, (int, float))
                and not isinstance(confidence_value, bool)
                else 0.0
            )
            owner_approval_score = (
                1.0 if row["verification_status"] == "user_approved" else 0.0
            )
            freshness_score = self._freshness_score(row["updated_at"], now)
            total_score = (
                0.70 * lexical_score
                + 0.15 * confidence_score
                + 0.10 * owner_approval_score
                + 0.05 * freshness_score
            )
            record = self._record(row)
            record["retrieval"] = {
                "scheme": "hybrid_fts5_owner_attestation_freshness_v1",
                "score": round(total_score, 6),
                "signals": {
                    "lexical": round(lexical_score, 6),
                    "confidence": round(confidence_score, 6),
                    "owner_approved": round(owner_approval_score, 6),
                    "freshness": round(freshness_score, 6),
                },
            }
            try:
                updated = datetime.fromisoformat(str(row["updated_at"]))
                updated_timestamp = (
                    updated.astimezone(UTC).timestamp()
                    if updated.tzinfo is not None and updated.utcoffset() is not None
                    else 0.0
                )
            except ValueError:
                updated_timestamp = 0.0
            ranked.append(
                (
                    total_score,
                    lexical_score,
                    confidence_score,
                    owner_approval_score,
                    updated_timestamp,
                    str(row["memory_id"]),
                    record,
                )
            )

        ranked.sort(
            key=lambda item: (
                -item[0],
                -item[1],
                -item[2],
                -item[3],
                -item[4],
                item[5],
            )
        )
        return [item[6] for item in ranked[:bounded_limit]]

    def export(self, owner_user_id: str) -> dict[str, object]:
        """Export all owned entries, including expired records, for user-controlled cleanup."""
        with self.tasks._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM memory_entries WHERE owner_user_id = ? ORDER BY created_at ASC",
                (owner_user_id,),
            ).fetchall()
        return {
            "export_version": 1,
            "exported_at": self._now(),
            "entries": [self._record(row) for row in rows],
        }
