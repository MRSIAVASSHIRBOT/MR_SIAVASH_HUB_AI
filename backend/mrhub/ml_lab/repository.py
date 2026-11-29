"""Owner-scoped metadata registry for governed ML research.

This module records provenance and reproducibility metadata only. It never ingests
raw datasets, downloads model files, starts training, or dispatches inference.
"""
from __future__ import annotations  # noqa: I001

import hashlib
import ipaddress
import json
import math
import re
import sqlite3
from contextlib import contextmanager
from datetime import UTC, date, datetime
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4


PHASES = frozenset(f"ML{index}" for index in range(18))
DATASET_SOURCE_KINDS = frozenset({"synthetic", "public", "licensed", "owner_provided"})
LICENSE_STATUSES = frozenset({"needs_review", "approved", "restricted", "prohibited"})
CONSENT_STATUSES = frozenset({"missing", "documented", "not_required", "withdrawn"})
QUALITY_STATUSES = frozenset({"not_assessed", "passed", "failed", "needs_review"})
DATASET_STATUSES = frozenset({"pending_review", "approved", "rejected", "withdrawn"})
EXPERIMENT_KINDS = frozenset({
    "research", "pretraining", "fine_tuning", "post_training", "benchmark",
    "safety", "inference", "architecture", "tokenizer", "multilingual", "multimodal",
})
EXPERIMENT_STATUSES = frozenset({"registered", "completed", "failed", "blocked"})
MODEL_ORIGINS = frozenset({"external", "base", "pretrained", "fine_tuned", "adapter", "quantized"})
EVALUATION_STATUSES = frozenset({"not_evaluated", "passed", "failed"})
SAFETY_STATUSES = frozenset({"not_assessed", "passed", "failed"})
MODEL_STATUSES = frozenset({"candidate", "released", "retired"})
BENCHMARK_STATUSES = frozenset({"reported", "verified", "rejected"})
TRAINED_MODEL_ORIGINS = frozenset({"pretrained", "fine_tuned", "adapter", "quantized"})
SENSITIVE_KEY = re.compile(
    r"(^|[_-])(secret|password|passwd|token|api[_-]?key|access[_-]?key|credential|private[_-]?key)([_-]|$)",
    re.IGNORECASE,
)
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")


class MLLabError(RuntimeError):
    """Base class for governed ML registry failures."""


class MLLabValidationError(MLLabError, ValueError):
    """A submitted ML record violates its contract."""


class MLLabConflictError(MLLabValidationError):
    """A requested transition conflicts with stored state or evidence."""


class MLLabNotFound(MLLabError, LookupError):
    """An owner-scoped ML record does not exist."""


def _text(value: str, field: str, limit: int, *, empty: bool = False) -> str:
    if not isinstance(value, str):
        raise MLLabValidationError(f"{field} must be text")
    normalized = value.strip()
    if (not normalized and not empty) or len(normalized) > limit:
        raise MLLabValidationError(f"{field} must contain 1 to {limit} characters")
    return normalized


def _sha256(value: str, field: str) -> str:
    normalized = _text(value, field, 64)
    if not SHA256_PATTERN.fullmatch(normalized):
        raise MLLabValidationError(f"{field} must be a lowercase SHA-256 digest")
    return normalized


def _safe_https_uri(value: str | None, field: str) -> str | None:
    if value is None or value == "":
        return None
    uri = _text(value, field, 2048)
    try:
        parsed = urlsplit(uri)
        host = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise MLLabValidationError(f"{field} is malformed") from exc
    if parsed.scheme.lower() != "https" or not host:
        raise MLLabValidationError(f"{field} must be an HTTPS URL with a hostname")
    if parsed.username is not None or parsed.password is not None:
        raise MLLabValidationError(f"{field} must not contain embedded credentials")
    if parsed.query or parsed.fragment or port not in (None, 443):
        raise MLLabValidationError(f"{field} must not contain query, fragment, or non-standard port")
    normalized_host = host.lower().rstrip(".")
    if normalized_host in {"localhost", "localhost.localdomain"} or normalized_host.endswith(".local"):
        raise MLLabValidationError(f"{field} must reference a public hostname")
    try:
        address = ipaddress.ip_address(normalized_host)
    except ValueError:
        address = None
    if address is not None and not address.is_global:
        raise MLLabValidationError(f"{field} must not reference a private or non-global IP")
    return uri


def _json_object(value: object, field: str, *, limit: int = 32768) -> tuple[str, str]:
    if not isinstance(value, dict):
        raise MLLabValidationError(f"{field} must be a JSON object")

    def inspect(item: object, path: str) -> None:
        if isinstance(item, dict):
            for key, child in item.items():
                if not isinstance(key, str):
                    raise MLLabValidationError(f"{field} keys must be text")
                if SENSITIVE_KEY.search(key):
                    raise MLLabValidationError(f"{field} must not contain credentials or secret fields")
                inspect(child, f"{path}.{key}")
        elif isinstance(item, list):
            if len(item) > 500:
                raise MLLabValidationError(f"{field} arrays are too large")
            for index, child in enumerate(item):
                inspect(child, f"{path}[{index}]")
        elif isinstance(item, float) and not math.isfinite(item):
            raise MLLabValidationError(f"{field} numbers must be finite")
        elif item is not None and not isinstance(item, (str, int, float, bool)):
            raise MLLabValidationError(f"{field} contains a non-JSON value")
        elif isinstance(item, str) and len(item) > 4000:
            raise MLLabValidationError(f"{field} contains an oversized string")

    inspect(value, field)
    try:
        encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise MLLabValidationError(f"{field} is not valid finite JSON") from exc
    if len(encoded.encode("utf-8")) > limit:
        raise MLLabValidationError(f"{field} exceeds the {limit}-byte limit")
    return encoded, hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _reference(value: str | None, field: str, limit: int = 500) -> str | None:
    if value is None:
        return None
    return _text(value, field, limit)


class MLLabRepository:
    """SQLite repository with owner-scoped queries and fail-closed release gates."""

    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat()

    @contextmanager
    def _connection(self):
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database_path, timeout=5.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _owner(owner_user_id: str) -> str:
        return _text(owner_user_id, "Owner ID", 200)

    @staticmethod
    def _assert_dataset_usable(dataset: dict[str, object], *, purpose: str) -> None:
        if dataset["lifecycle_status"] != "approved":
            raise MLLabConflictError(f"{purpose} requires an approved dataset")
        retention = dataset.get("retention_until")
        if retention and date.fromisoformat(str(retention)) < date.today():
            raise MLLabConflictError(f"{purpose} cannot use a dataset past its retention date")

    def create_dataset(
        self, *, owner_user_id: str, name: str, version: str, source_kind: str,
        source_uri: str | None, license_id: str, provenance_note: str,
        content_sha256: str, record_count: int, retention_until: str | None = None,
    ) -> dict[str, object]:
        owner = self._owner(owner_user_id)
        name = _text(name, "Dataset name", 160)
        version = _text(version, "Dataset version", 80)
        if source_kind not in DATASET_SOURCE_KINDS:
            raise MLLabValidationError("Unsupported dataset source kind")
        uri = _safe_https_uri(source_uri, "Source URI")
        if source_kind in {"public", "licensed"} and uri is None:
            raise MLLabValidationError("Public and licensed datasets require a source URI")
        if source_kind == "synthetic" and uri is not None:
            raise MLLabValidationError("Synthetic datasets must not claim an external source URI")
        license_id = _text(license_id, "License identifier", 160)
        provenance_note = _text(provenance_note, "Provenance note", 2000)
        digest = _sha256(content_sha256, "Dataset SHA-256")
        if isinstance(record_count, bool) or not isinstance(record_count, int) or not 0 <= record_count <= 10**12:
            raise MLLabValidationError("Record count must be an integer from 0 to 1000000000000")
        if retention_until is not None:
            try:
                parsed_retention = date.fromisoformat(_text(retention_until, "Retention date", 10))
            except ValueError as exc:
                raise MLLabValidationError("Retention date must use YYYY-MM-DD") from exc
            retention_until = parsed_retention.isoformat()
        dataset_id = str(uuid4())
        now = self._now()
        try:
            with self._connection() as connection:
                connection.execute(
                    """INSERT INTO ml_datasets (
                        dataset_id, owner_user_id, name, version, source_kind, source_uri,
                        license_id, provenance_note, content_sha256, record_count,
                        retention_until, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (dataset_id, owner, name, version, source_kind, uri, license_id,
                     provenance_note, digest, record_count, retention_until, now, now),
                )
        except sqlite3.IntegrityError as exc:
            raise MLLabConflictError("Dataset name and version already exist for this owner") from exc
        return self.get_dataset(owner_user_id=owner, dataset_id=dataset_id)

    def get_dataset(self, *, owner_user_id: str, dataset_id: str) -> dict[str, object]:
        with self._connection() as connection:
            row = connection.execute(
                """SELECT dataset_id, name, version, source_kind, source_uri, license_id,
                          license_status, license_evidence_ref, consent_status, consent_evidence_ref,
                          provenance_note, content_sha256, record_count, quality_status,
                          lifecycle_status, retention_until, created_at, updated_at
                   FROM ml_datasets WHERE dataset_id = ? AND owner_user_id = ?""",
                (dataset_id, owner_user_id),
            ).fetchone()
        if row is None:
            raise MLLabNotFound("Dataset not found")
        return dict(row)

    def list_datasets(self, *, owner_user_id: str, limit: int = 50) -> list[dict[str, object]]:
        owner = self._owner(owner_user_id)
        bounded = self._limit(limit)
        with self._connection() as connection:
            rows = connection.execute(
                """SELECT dataset_id, name, version, source_kind, license_id, license_status,
                          consent_status, content_sha256, record_count, quality_status,
                          lifecycle_status, retention_until, created_at, updated_at
                   FROM ml_datasets WHERE owner_user_id = ?
                   ORDER BY updated_at DESC, dataset_id DESC LIMIT ?""",
                (owner, bounded),
            ).fetchall()
        return [dict(row) for row in rows]

    def review_dataset(
        self, *, owner_user_id: str, dataset_id: str, license_status: str,
        license_evidence_ref: str | None, consent_status: str,
        consent_evidence_ref: str | None, quality_status: str, lifecycle_status: str,
    ) -> dict[str, object]:
        if license_status not in LICENSE_STATUSES or consent_status not in CONSENT_STATUSES:
            raise MLLabValidationError("Unsupported license or consent status")
        if quality_status not in QUALITY_STATUSES or lifecycle_status not in DATASET_STATUSES:
            raise MLLabValidationError("Unsupported quality or dataset lifecycle status")
        license_evidence = _reference(license_evidence_ref, "License evidence reference")
        consent_evidence = _reference(consent_evidence_ref, "Consent evidence reference")
        owner = self._owner(owner_user_id)
        current = self.get_dataset(owner_user_id=owner, dataset_id=dataset_id)
        if lifecycle_status == "approved":
            if license_status != "approved" or not license_evidence:
                raise MLLabConflictError("Dataset approval requires approved licensing and a license evidence reference")
            if consent_status not in {"documented", "not_required"}:
                raise MLLabConflictError("Dataset approval requires documented consent or an explicit not-required decision")
            if consent_status == "documented" and not consent_evidence:
                raise MLLabConflictError("Documented consent requires an evidence reference")
            if current["source_kind"] == "owner_provided" and consent_status != "documented":
                raise MLLabConflictError("Owner-provided datasets require documented consent")
            if quality_status != "passed":
                raise MLLabConflictError("Dataset approval requires a passing data-quality assessment")
            retention = current["retention_until"]
            if retention and date.fromisoformat(str(retention)) < date.today():
                raise MLLabConflictError("Expired datasets cannot be approved")
        now = self._now()
        with self._connection() as connection:
            cursor = connection.execute(
                """UPDATE ml_datasets SET license_status = ?, license_evidence_ref = ?,
                          consent_status = ?, consent_evidence_ref = ?, quality_status = ?,
                          lifecycle_status = ?, updated_at = ?
                   WHERE dataset_id = ? AND owner_user_id = ?""",
                (license_status, license_evidence, consent_status, consent_evidence,
                 quality_status, lifecycle_status, now, dataset_id, owner),
            )
        if cursor.rowcount != 1:
            raise MLLabNotFound("Dataset not found")
        return self.get_dataset(owner_user_id=owner, dataset_id=dataset_id)

    def create_experiment(
        self, *, owner_user_id: str, phase: str, experiment_kind: str, name: str,
        hypothesis: str, model_ref: str | None, tokenizer_ref: str | None,
        base_model_sha256: str | None, code_revision: str | None,
        random_seed: int | None, config: dict[str, object],
        environment: dict[str, object], dataset_ids: list[str],
    ) -> dict[str, object]:
        owner = self._owner(owner_user_id)
        if phase not in PHASES:
            raise MLLabValidationError("Phase must be one of ML0 through ML17")
        if experiment_kind not in EXPERIMENT_KINDS:
            raise MLLabValidationError("Unsupported experiment kind")
        name = _text(name, "Experiment name", 160)
        hypothesis = _text(hypothesis, "Hypothesis", 2000)
        model_ref = _reference(model_ref, "Model reference")
        tokenizer_ref = _reference(tokenizer_ref, "Tokenizer reference")
        base_digest = _sha256(base_model_sha256, "Base model SHA-256") if base_model_sha256 else None
        code_revision = _reference(code_revision, "Code revision", 200)
        if random_seed is not None and (
            isinstance(random_seed, bool) or not isinstance(random_seed, int)
            or not 0 <= random_seed <= 2147483647
        ):
            raise MLLabValidationError("Random seed must be an integer from 0 to 2147483647")
        config_json, config_digest = _json_object(config, "Experiment config")
        environment_json, _ = _json_object(environment, "Experiment environment", limit=12000)
        if not isinstance(dataset_ids, list) or len(dataset_ids) > 50:
            raise MLLabValidationError("Dataset IDs must be a list of at most 50 entries")
        if any(not isinstance(item, str) for item in dataset_ids):
            raise MLLabValidationError("Dataset IDs must be text")
        normalized_ids = list(dict.fromkeys(_text(item, "Dataset ID", 80) for item in dataset_ids))
        snapshots: list[dict[str, str]] = []
        now = self._now()
        experiment_id = str(uuid4())
        try:
            with self._connection() as connection:
                for dataset_id in normalized_ids:
                    row = connection.execute(
                        """SELECT dataset_id, version, content_sha256, lifecycle_status, retention_until
                           FROM ml_datasets WHERE dataset_id = ? AND owner_user_id = ?""",
                        (dataset_id, owner),
                    ).fetchone()
                    if row is None:
                        raise MLLabNotFound("Dataset not found")
                    self._assert_dataset_usable(
                        dict(row), purpose="Experiment registration"
                    )
                    snapshots.append({
                        "dataset_id": str(row["dataset_id"]),
                        "version": str(row["version"]),
                        "sha256": str(row["content_sha256"]),
                    })
                snapshot_json, snapshot_digest = _json_object(
                    {"datasets": snapshots}, "Dataset snapshot", limit=16000
                )
                connection.execute(
                    """INSERT INTO ml_experiments (
                        experiment_id, owner_user_id, phase, experiment_kind, name, hypothesis,
                        model_ref, tokenizer_ref, base_model_sha256, code_revision, random_seed,
                        config_json, config_sha256, environment_json, dataset_snapshot_json,
                        dataset_snapshot_sha256, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (experiment_id, owner, phase, experiment_kind, name, hypothesis, model_ref,
                     tokenizer_ref, base_digest, code_revision, random_seed, config_json,
                     config_digest, environment_json, snapshot_json, snapshot_digest, now),
                )
                for snapshot in snapshots:
                    connection.execute(
                        """INSERT INTO ml_experiment_datasets (
                            experiment_id, dataset_id, owner_user_id, dataset_sha256
                        ) VALUES (?, ?, ?, ?)""",
                        (experiment_id, snapshot["dataset_id"], owner, snapshot["sha256"]),
                    )
        except sqlite3.IntegrityError as exc:
            raise MLLabConflictError("Experiment could not be registered because of a data conflict") from exc
        return self.get_experiment(owner_user_id=owner, experiment_id=experiment_id)

    def get_experiment(self, *, owner_user_id: str, experiment_id: str) -> dict[str, object]:
        with self._connection() as connection:
            row = connection.execute(
                """SELECT experiment_id, phase, experiment_kind, name, hypothesis, model_ref,
                          tokenizer_ref, base_model_sha256, code_revision, random_seed,
                          config_json, config_sha256, environment_json, dataset_snapshot_json,
                          dataset_snapshot_sha256, status, metrics_json, artifact_sha256,
                          created_at, completed_at
                   FROM ml_experiments WHERE experiment_id = ? AND owner_user_id = ?""",
                (experiment_id, owner_user_id),
            ).fetchone()
        if row is None:
            raise MLLabNotFound("Experiment not found")
        result = dict(row)
        for key in ("config_json", "environment_json", "dataset_snapshot_json", "metrics_json"):
            value = result.pop(key)
            result[key.removesuffix("_json")] = json.loads(value) if value is not None else None
        return result

    def list_experiments(self, *, owner_user_id: str, limit: int = 50) -> list[dict[str, object]]:
        owner = self._owner(owner_user_id)
        bounded = self._limit(limit)
        with self._connection() as connection:
            rows = connection.execute(
                """SELECT experiment_id, phase, experiment_kind, name, model_ref, code_revision,
                          config_sha256, dataset_snapshot_sha256, status, artifact_sha256,
                          created_at, completed_at
                   FROM ml_experiments WHERE owner_user_id = ?
                   ORDER BY created_at DESC, experiment_id DESC LIMIT ?""",
                (owner, bounded),
            ).fetchall()
        return [dict(row) for row in rows]

    def complete_experiment(
        self, *, owner_user_id: str, experiment_id: str, status: str,
        metrics: dict[str, object], artifact_sha256: str | None,
    ) -> dict[str, object]:
        if status not in {"completed", "failed", "blocked"}:
            raise MLLabValidationError("Experiment completion status must be completed, failed, or blocked")
        metrics_json, _ = _json_object(metrics, "Experiment metrics", limit=16000)
        artifact_digest = _sha256(artifact_sha256, "Artifact SHA-256") if artifact_sha256 else None
        if status == "completed" and artifact_digest is None and not metrics:
            raise MLLabValidationError("A completed experiment requires metrics or an artifact digest")
        if status != "completed" and artifact_digest is not None:
            raise MLLabValidationError("Failed or blocked experiments cannot register an output artifact")
        owner = self._owner(owner_user_id)
        now = self._now()
        with self._connection() as connection:
            cursor = connection.execute(
                """UPDATE ml_experiments SET status = ?, metrics_json = ?,
                          artifact_sha256 = ?, completed_at = ?
                   WHERE experiment_id = ? AND owner_user_id = ? AND status = 'registered'""",
                (status, metrics_json, artifact_digest, now, experiment_id, owner),
            )
        if cursor.rowcount != 1:
            self.get_experiment(owner_user_id=owner, experiment_id=experiment_id)
            raise MLLabConflictError("Only registered experiments can be completed once")
        return self.get_experiment(owner_user_id=owner, experiment_id=experiment_id)

    def create_model_artifact(
        self, *, owner_user_id: str, name: str, version: str, origin: str,
        artifact_sha256: str, model_ref: str | None, tokenizer_ref: str | None,
        experiment_id: str | None, license_id: str,
    ) -> dict[str, object]:
        owner = self._owner(owner_user_id)
        name = _text(name, "Model name", 160)
        version = _text(version, "Model version", 80)
        if origin not in MODEL_ORIGINS:
            raise MLLabValidationError("Unsupported model origin")
        digest = _sha256(artifact_sha256, "Model artifact SHA-256")
        model_ref = _reference(model_ref, "Model reference")
        tokenizer_ref = _reference(tokenizer_ref, "Tokenizer reference")
        experiment_id = _reference(experiment_id, "Experiment ID", 80)
        license_id = _text(license_id, "Model license identifier", 160)
        if origin in TRAINED_MODEL_ORIGINS:
            if not experiment_id:
                raise MLLabConflictError("Trained model artifacts must reference a completed experiment")
            experiment = self.get_experiment(owner_user_id=owner, experiment_id=experiment_id)
            if experiment["status"] != "completed" or experiment["artifact_sha256"] != digest:
                raise MLLabConflictError("Model artifact must match the completed experiment output digest")
        elif experiment_id:
            self.get_experiment(owner_user_id=owner, experiment_id=experiment_id)
        artifact_id = str(uuid4())
        now = self._now()
        try:
            with self._connection() as connection:
                connection.execute(
                    """INSERT INTO ml_model_artifacts (
                        artifact_id, owner_user_id, name, version, origin, artifact_sha256,
                        model_ref, tokenizer_ref, experiment_id, license_id, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (artifact_id, owner, name, version, origin, digest, model_ref,
                     tokenizer_ref, experiment_id, license_id, now, now),
                )
        except sqlite3.IntegrityError as exc:
            raise MLLabConflictError("Model name and version already exist for this owner") from exc
        return self.get_model_artifact(owner_user_id=owner, artifact_id=artifact_id)

    def get_model_artifact(self, *, owner_user_id: str, artifact_id: str) -> dict[str, object]:
        with self._connection() as connection:
            row = connection.execute(
                """SELECT artifact_id, name, version, origin, artifact_sha256, model_ref,
                          tokenizer_ref, experiment_id, license_id, license_status,
                          license_evidence_ref, evaluation_status, evaluation_evidence_ref,
                          safety_status, safety_evidence_ref, lifecycle_status,
                          release_evidence_ref, created_at, updated_at
                   FROM ml_model_artifacts WHERE artifact_id = ? AND owner_user_id = ?""",
                (artifact_id, owner_user_id),
            ).fetchone()
        if row is None:
            raise MLLabNotFound("Model artifact not found")
        return dict(row)

    def list_model_artifacts(self, *, owner_user_id: str, limit: int = 50) -> list[dict[str, object]]:
        owner = self._owner(owner_user_id)
        bounded = self._limit(limit)
        with self._connection() as connection:
            rows = connection.execute(
                """SELECT artifact_id, name, version, origin, artifact_sha256, experiment_id,
                          license_status, evaluation_status, safety_status, lifecycle_status,
                          created_at, updated_at
                   FROM ml_model_artifacts WHERE owner_user_id = ?
                   ORDER BY updated_at DESC, artifact_id DESC LIMIT ?""",
                (owner, bounded),
            ).fetchall()
        return [dict(row) for row in rows]

    def create_benchmark(
        self, *, owner_user_id: str, artifact_id: str, dataset_id: str,
        task_name: str, metric_name: str, metric_value: float, metric_unit: str,
        evaluator_version: str, config_sha256: str, random_seed: int,
    ) -> dict[str, object]:
        owner = self._owner(owner_user_id)
        task_name = _text(task_name, "Benchmark task", 160)
        metric_name = _text(metric_name, "Metric name", 100)
        metric_unit = _text(metric_unit, "Metric unit", 40)
        evaluator_version = _text(evaluator_version, "Evaluator version", 80)
        config_digest = _sha256(config_sha256, "Benchmark config SHA-256")
        if isinstance(metric_value, bool) or not isinstance(metric_value, (int, float)) or not math.isfinite(metric_value):
            raise MLLabValidationError("Benchmark metric value must be a finite number")
        if abs(metric_value) > 1e12:
            raise MLLabValidationError("Benchmark metric value is outside the supported range")
        if isinstance(random_seed, bool) or not isinstance(random_seed, int) or not 0 <= random_seed <= 2147483647:
            raise MLLabValidationError("Random seed must be an integer from 0 to 2147483647")
        dataset = self.get_dataset(owner_user_id=owner, dataset_id=dataset_id)
        self._assert_dataset_usable(dataset, purpose="Benchmarking")
        artifact = self.get_model_artifact(owner_user_id=owner, artifact_id=artifact_id)
        if artifact["lifecycle_status"] == "retired":
            raise MLLabConflictError("Retired model artifacts cannot be benchmarked")
        benchmark_id = str(uuid4())
        now = self._now()
        with self._connection() as connection:
            connection.execute(
                """INSERT INTO ml_benchmark_results (
                    benchmark_id, owner_user_id, artifact_id, dataset_id, task_name,
                    metric_name, metric_value, metric_unit, evaluator_version, config_sha256,
                    random_seed, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (benchmark_id, owner, artifact_id, dataset_id, task_name, metric_name,
                 float(metric_value), metric_unit, evaluator_version, config_digest,
                 random_seed, now),
            )
        return self.get_benchmark(owner_user_id=owner, benchmark_id=benchmark_id)

    def get_benchmark(self, *, owner_user_id: str, benchmark_id: str) -> dict[str, object]:
        with self._connection() as connection:
            row = connection.execute(
                """SELECT benchmark_id, artifact_id, dataset_id, task_name, metric_name,
                          metric_value, metric_unit, evaluator_version, config_sha256,
                          random_seed, verification_status, verification_evidence_ref,
                          created_at, verified_at
                   FROM ml_benchmark_results
                   WHERE benchmark_id = ? AND owner_user_id = ?""",
                (benchmark_id, owner_user_id),
            ).fetchone()
        if row is None:
            raise MLLabNotFound("Benchmark result not found")
        return dict(row)

    def list_benchmarks(
        self, *, owner_user_id: str, artifact_id: str | None = None, limit: int = 50,
    ) -> list[dict[str, object]]:
        owner = self._owner(owner_user_id)
        bounded = self._limit(limit)
        with self._connection() as connection:
            rows = connection.execute(
                """SELECT benchmark_id, artifact_id, dataset_id, task_name, metric_name,
                          metric_value, metric_unit, evaluator_version, config_sha256,
                          random_seed, verification_status, created_at, verified_at
                   FROM ml_benchmark_results
                   WHERE owner_user_id = ? AND (? IS NULL OR artifact_id = ?)
                   ORDER BY created_at DESC, benchmark_id DESC LIMIT ?""",
                (owner, artifact_id, artifact_id, bounded),
            ).fetchall()
        return [dict(row) for row in rows]

    def verify_benchmark(
        self, *, owner_user_id: str, benchmark_id: str, evidence_ref: str,
    ) -> dict[str, object]:
        owner = self._owner(owner_user_id)
        evidence = _text(evidence_ref, "Benchmark evidence reference", 500)
        now = self._now()
        with self._connection() as connection:
            cursor = connection.execute(
                """UPDATE ml_benchmark_results SET verification_status = 'verified',
                          verification_evidence_ref = ?, verified_at = ?
                   WHERE benchmark_id = ? AND owner_user_id = ? AND verification_status = 'reported'
                     AND EXISTS (
                        SELECT 1 FROM ml_datasets AS dataset
                        WHERE dataset.dataset_id = ml_benchmark_results.dataset_id
                          AND dataset.owner_user_id = ml_benchmark_results.owner_user_id
                          AND dataset.lifecycle_status = 'approved'
                          AND (dataset.retention_until IS NULL OR dataset.retention_until >= ?)
                     )""",
                (evidence, now, benchmark_id, owner, date.today().isoformat()),
            )
        if cursor.rowcount != 1:
            self.get_benchmark(owner_user_id=owner, benchmark_id=benchmark_id)
            raise MLLabConflictError("Only reported benchmark results can be verified")
        return self.get_benchmark(owner_user_id=owner, benchmark_id=benchmark_id)

    def review_model_artifact(
        self, *, owner_user_id: str, artifact_id: str, license_status: str,
        license_evidence_ref: str | None, evaluation_status: str,
        evaluation_evidence_ref: str | None, safety_status: str,
        safety_evidence_ref: str | None,
    ) -> dict[str, object]:
        if license_status not in LICENSE_STATUSES:
            raise MLLabValidationError("Unsupported model license status")
        if evaluation_status not in EVALUATION_STATUSES or safety_status not in SAFETY_STATUSES:
            raise MLLabValidationError("Unsupported evaluation or safety status")
        license_evidence = _reference(license_evidence_ref, "Model license evidence")
        evaluation_evidence = _reference(evaluation_evidence_ref, "Evaluation evidence")
        safety_evidence = _reference(safety_evidence_ref, "Safety evidence")
        owner = self._owner(owner_user_id)
        self.get_model_artifact(owner_user_id=owner, artifact_id=artifact_id)
        if license_status == "approved" and not license_evidence:
            raise MLLabConflictError("Approved model licensing requires an evidence reference")
        if evaluation_status == "passed":
            if not evaluation_evidence:
                raise MLLabConflictError("Passing evaluation requires an evidence reference")
            with self._connection() as connection:
                verified = connection.execute(
                    """SELECT COUNT(*) AS count
                       FROM ml_benchmark_results AS benchmark
                       JOIN ml_datasets AS dataset
                         ON dataset.dataset_id = benchmark.dataset_id
                        AND dataset.owner_user_id = benchmark.owner_user_id
                       WHERE benchmark.owner_user_id = ? AND benchmark.artifact_id = ?
                         AND benchmark.verification_status = 'verified'
                         AND dataset.lifecycle_status = 'approved'
                         AND (dataset.retention_until IS NULL OR dataset.retention_until >= ?)""",
                    (owner, artifact_id, date.today().isoformat()),
                ).fetchone()["count"]
            if verified < 1:
                raise MLLabConflictError("Passing evaluation requires at least one evidence-backed benchmark")
        if safety_status == "passed" and not safety_evidence:
            raise MLLabConflictError("Passing safety review requires an evidence reference")
        now = self._now()
        with self._connection() as connection:
            cursor = connection.execute(
                """UPDATE ml_model_artifacts SET license_status = ?, license_evidence_ref = ?,
                          evaluation_status = ?, evaluation_evidence_ref = ?,
                          safety_status = ?, safety_evidence_ref = ?, updated_at = ?
                   WHERE artifact_id = ? AND owner_user_id = ? AND lifecycle_status = 'candidate'""",
                (license_status, license_evidence, evaluation_status, evaluation_evidence,
                 safety_status, safety_evidence, now, artifact_id, owner),
            )
        if cursor.rowcount != 1:
            raise MLLabConflictError("Only candidate model artifacts can be reviewed")
        return self.get_model_artifact(owner_user_id=owner, artifact_id=artifact_id)

    def release_model_artifact(
        self, *, owner_user_id: str, artifact_id: str, release_evidence_ref: str,
    ) -> dict[str, object]:
        owner = self._owner(owner_user_id)
        evidence = _text(release_evidence_ref, "Release evidence reference", 500)
        artifact = self.get_model_artifact(owner_user_id=owner, artifact_id=artifact_id)
        if artifact["lifecycle_status"] != "candidate":
            raise MLLabConflictError("Only candidate model artifacts can be released")
        if (
            artifact["license_status"] != "approved" or not artifact["license_evidence_ref"]
            or artifact["evaluation_status"] != "passed" or not artifact["evaluation_evidence_ref"]
            or artifact["safety_status"] != "passed" or not artifact["safety_evidence_ref"]
        ):
            raise MLLabConflictError(
                "Release requires approved licensing, passing evaluation, and passing safety evidence"
            )
        with self._connection() as connection:
            verified = connection.execute(
                """SELECT COUNT(*) AS count
                   FROM ml_benchmark_results AS benchmark
                   JOIN ml_datasets AS dataset
                     ON dataset.dataset_id = benchmark.dataset_id
                    AND dataset.owner_user_id = benchmark.owner_user_id
                   WHERE benchmark.owner_user_id = ? AND benchmark.artifact_id = ?
                     AND benchmark.verification_status = 'verified'
                     AND dataset.lifecycle_status = 'approved'
                     AND (dataset.retention_until IS NULL OR dataset.retention_until >= ?)""",
                (owner, artifact_id, date.today().isoformat()),
            ).fetchone()["count"]
            if verified < 1:
                raise MLLabConflictError("Release requires an evidence-backed benchmark")
            cursor = connection.execute(
                """UPDATE ml_model_artifacts SET lifecycle_status = 'released',
                          release_evidence_ref = ?, updated_at = ?
                   WHERE artifact_id = ? AND owner_user_id = ? AND lifecycle_status = 'candidate'""",
                (evidence, self._now(), artifact_id, owner),
            )
        if cursor.rowcount != 1:
            raise MLLabConflictError("Model artifact release transition was not applied")
        return self.get_model_artifact(owner_user_id=owner, artifact_id=artifact_id)

    def retire_model_artifact(self, *, owner_user_id: str, artifact_id: str) -> dict[str, object]:
        owner = self._owner(owner_user_id)
        with self._connection() as connection:
            cursor = connection.execute(
                """UPDATE ml_model_artifacts SET lifecycle_status = 'retired', updated_at = ?
                   WHERE artifact_id = ? AND owner_user_id = ?
                     AND lifecycle_status IN ('candidate', 'released')""",
                (self._now(), artifact_id, owner),
            )
        if cursor.rowcount != 1:
            self.get_model_artifact(owner_user_id=owner, artifact_id=artifact_id)
            raise MLLabConflictError("Model artifact is already retired or cannot be retired")
        return self.get_model_artifact(owner_user_id=owner, artifact_id=artifact_id)

    @staticmethod
    def _limit(value: int) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise MLLabValidationError("Limit must be an integer")
        return max(1, min(value, 100))
