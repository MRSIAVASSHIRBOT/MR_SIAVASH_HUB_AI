"""Owner-scoped immutable drafts for regional and jurisdiction policy controls.

Drafts are evidence containers, not legal approvals. This module never changes a
profile to approved and never authorizes or performs data processing.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator, model_validator

from mrhub.infrastructure.database import TaskRepository
from mrhub.security.audit import AuditLogger

_SHA256 = set("0123456789abcdef")


def _canonical_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


class StrictPolicyModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)


class JurisdictionPolicyDraft(StrictPolicyModel):
    jurisdiction_id: str = Field(min_length=2, max_length=32, pattern=r"^[A-Z0-9][A-Z0-9_-]*$")
    allowed_purposes: tuple[str, ...] = Field(default=(), max_length=64)
    allowed_data_classifications: tuple[str, ...] = Field(default=(), max_length=32)
    allowed_providers: tuple[str, ...] = Field(default=(), max_length=64)
    allowed_models: tuple[str, ...] = Field(default=(), max_length=128)
    max_retention_days: int | None = Field(default=None, ge=1, le=36500, strict=True)
    delete_on_expiry: bool = True
    allowed_storage_regions: tuple[str, ...] = Field(default=(), max_length=64)
    allowed_processing_regions: tuple[str, ...] = Field(default=(), max_length=64)
    cross_border_transfer_allowed: bool = False
    allowed_transfer_jurisdictions: tuple[str, ...] = Field(default=(), max_length=64)
    obligation_evidence_refs: tuple[str, ...] = Field(default=(), max_length=128)

    @field_validator(
        "allowed_purposes",
        "allowed_data_classifications",
        "allowed_providers",
        "allowed_models",
        "allowed_storage_regions",
        "allowed_processing_regions",
        "allowed_transfer_jurisdictions",
        "obligation_evidence_refs",
    )
    @classmethod
    def require_unique_valid_items(
        cls, value: tuple[str, ...], info: ValidationInfo
    ) -> tuple[str, ...]:
        normalized = tuple(item.strip() for item in value)
        if any(not item for item in normalized) or len(set(normalized)) != len(normalized):
            raise ValueError("Policy allow-lists must contain unique, nonblank values")
        patterns = {
            "allowed_purposes": r"^[a-z][a-z0-9-]{2,79}$",
            "allowed_data_classifications": r"^[a-z][a-z0-9_-]{1,31}$",
            "allowed_providers": r"^[a-z][a-z0-9_.:-]{1,79}$",
            "allowed_models": r"^[a-z][a-z0-9_.:/-]{1,119}$",
            "allowed_storage_regions": r"^[a-z][a-z0-9-]{1,31}$",
            "allowed_processing_regions": r"^[a-z][a-z0-9-]{1,31}$",
            "allowed_transfer_jurisdictions": r"^[A-Z0-9][A-Z0-9_-]{1,31}$",
            "obligation_evidence_refs": r"^[A-Za-z0-9][A-Za-z0-9_.:/@#-]{2,499}$",
        }
        pattern = patterns[info.field_name]
        if any(re.fullmatch(pattern, item) is None for item in normalized):
            raise ValueError(f"Invalid identifier in {info.field_name}")
        return normalized

    @model_validator(mode="after")
    def enforce_transfer_allowlist_consistency(self) -> JurisdictionPolicyDraft:
        if not self.cross_border_transfer_allowed and self.allowed_transfer_jurisdictions:
            raise ValueError(
                "Transfer jurisdictions require cross-border transfer to be enabled"
            )
        return self


class RegionalPolicyDraft(StrictPolicyModel):
    region_id: str = Field(min_length=2, max_length=32, pattern=r"^[a-z][a-z0-9-]*$")
    policy_version: str = Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9][A-Za-z0-9._+-]*$")
    jurisdictions: tuple[JurisdictionPolicyDraft, ...] = Field(min_length=1, max_length=64)

    @model_validator(mode="after")
    def require_unique_jurisdictions(self) -> RegionalPolicyDraft:
        ids = [item.jurisdiction_id for item in self.jurisdictions]
        if len(ids) != len(set(ids)):
            raise ValueError("A regional policy draft cannot repeat a jurisdiction")
        return self


class RegionalPolicyStore:
    """Persist immutable, owner-scoped policy drafts; never approve them."""

    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.audit = AuditLogger(TaskRepository(database_path))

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
        TaskRepository(self.database_path).initialize()

    @staticmethod
    def _serialize(profile: sqlite3.Row, controls: list[sqlite3.Row]) -> dict[str, object]:
        return {
            "profile_id": profile["profile_id"],
            "owner_user_id": profile["owner_user_id"],
            "region_id": profile["region_id"],
            "policy_version": profile["policy_version"],
            "status": profile["status"],
            "policy_fingerprint": profile["policy_fingerprint"],
            "created_at": profile["created_at"],
            "updated_at": profile["updated_at"],
            "jurisdictions": [
                {
                    "jurisdiction_id": row["jurisdiction_id"],
                    "allowed_purposes": json.loads(row["allowed_purposes_json"]),
                    "allowed_data_classifications": json.loads(row["allowed_data_classifications_json"]),
                    "allowed_providers": json.loads(row["allowed_providers_json"]),
                    "allowed_models": json.loads(row["allowed_models_json"]),
                    "retention_policy": json.loads(row["retention_policy_json"]),
                    "residency_policy": json.loads(row["residency_policy_json"]),
                    "obligation_evidence_refs": json.loads(row["obligations_json"]),
                    "control_fingerprint": row["control_fingerprint"],
                    "created_at": row["created_at"],
                }
                for row in controls
            ],
        }

    def create(self, owner_user_id: str, draft: RegionalPolicyDraft) -> dict[str, object]:
        self.initialize()
        profile_id = str(uuid4())
        now = datetime.now(UTC).isoformat()
        payload = draft.model_dump(mode="json")
        fingerprint = _digest(payload)
        audit_event = self.audit.build_event(
            event_type="regional_policy.draft_created",
            outcome="draft",
            subject_type="regional_policy_profile",
            subject_id=profile_id,
            actor_type="user",
            actor_id=owner_user_id,
            metadata={"jurisdiction_count": len(draft.jurisdictions), "status": "draft"},
        ).model_dump(mode="json")
        try:
            with self._connection() as connection:
                connection.execute(
                    """INSERT INTO regional_policy_profiles (
                        profile_id, owner_user_id, region_id, policy_version,
                        status, policy_fingerprint, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, 'draft', ?, ?, ?)""",
                    (profile_id, owner_user_id, draft.region_id, draft.policy_version,
                     fingerprint, now, now),
                )
                for jurisdiction in draft.jurisdictions:
                    item = jurisdiction.model_dump(mode="json")
                    control_id = str(uuid4())
                    retention = {
                        "max_retention_days": item["max_retention_days"],
                        "delete_on_expiry": item["delete_on_expiry"],
                    }
                    residency = {
                        "allowed_storage_regions": item["allowed_storage_regions"],
                        "allowed_processing_regions": item["allowed_processing_regions"],
                        "cross_border_transfer_allowed": item["cross_border_transfer_allowed"],
                        "allowed_transfer_jurisdictions": item["allowed_transfer_jurisdictions"],
                    }
                    connection.execute(
                        """INSERT INTO regional_jurisdiction_controls (
                            control_id, profile_id, owner_user_id, jurisdiction_id,
                            allowed_purposes_json, allowed_data_classifications_json,
                            allowed_providers_json, allowed_models_json,
                            retention_policy_json, residency_policy_json,
                            obligations_json, control_fingerprint, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (
                            control_id, profile_id, owner_user_id, item["jurisdiction_id"],
                            _canonical_json(item["allowed_purposes"]),
                            _canonical_json(item["allowed_data_classifications"]),
                            _canonical_json(item["allowed_providers"]),
                            _canonical_json(item["allowed_models"]),
                            _canonical_json(retention), _canonical_json(residency),
                            _canonical_json(item["obligation_evidence_refs"]),
                            _digest(item), now,
                        ),
                    )
                TaskRepository._insert_audit_event(connection, audit_event)
        except sqlite3.IntegrityError as exc:
            raise ValueError("Regional policy version already exists or owner is invalid") from exc
        result = self.get(profile_id, owner_user_id=owner_user_id)
        if result is None:
            raise RuntimeError("Created regional policy draft could not be retrieved")
        return result

    def get(self, profile_id: str, *, owner_user_id: str) -> dict[str, object] | None:
        self.initialize()
        with self._connection() as connection:
            profile = connection.execute(
                """SELECT * FROM regional_policy_profiles
                   WHERE profile_id = ? AND owner_user_id = ?""",
                (profile_id, owner_user_id),
            ).fetchone()
            if profile is None:
                return None
            controls = connection.execute(
                """SELECT * FROM regional_jurisdiction_controls
                   WHERE profile_id = ? AND owner_user_id = ?
                   ORDER BY jurisdiction_id""",
                (profile_id, owner_user_id),
            ).fetchall()
        return self._serialize(profile, controls)

    def list(self, *, owner_user_id: str, limit: int = 50) -> list[dict[str, object]]:
        self.initialize()
        bounded_limit = max(1, min(limit, 100))
        with self._connection() as connection:
            profiles = connection.execute(
                """SELECT * FROM regional_policy_profiles
                   WHERE owner_user_id = ?
                   ORDER BY created_at DESC, profile_id DESC LIMIT ?""",
                (owner_user_id, bounded_limit),
            ).fetchall()
            results = []
            for profile in profiles:
                controls = connection.execute(
                    """SELECT * FROM regional_jurisdiction_controls
                       WHERE profile_id = ? AND owner_user_id = ?
                       ORDER BY jurisdiction_id""",
                    (profile["profile_id"], owner_user_id),
                ).fetchall()
                results.append(self._serialize(profile, controls))
        return results
