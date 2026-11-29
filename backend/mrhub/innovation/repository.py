"""Owner-scoped, evidence-gated innovation lifecycle.

This module records ideas, reproducible experiments, isolated prototype metadata,
benchmarks, adoption decisions and invention provenance. It never executes prototype
code, deploys extensions, or makes legal novelty/patent determinations.
"""
from __future__ import annotations

import hashlib
import json
import math
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from mrhub.infrastructure.database import TaskRepository


class InnovationError(RuntimeError):
    """Base innovation workflow error."""


class InnovationValidationError(InnovationError, ValueError):
    """An innovation request violates its contract."""


class InnovationConflictError(InnovationValidationError):
    """A requested lifecycle transition is not currently allowed."""


class InnovationNotFound(InnovationError, LookupError):
    """An owner-scoped innovation resource was not found."""


def _text(value: str, label: str, maximum: int, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise InnovationValidationError(f"{label} must be text")
    normalized = value.strip()
    if (not normalized and not allow_empty) or len(normalized) > maximum:
        raise InnovationValidationError(f"{label} must contain 1 to {maximum} characters")
    return normalized


def _digest(value: str, label: str = "SHA-256") -> str:
    value = _text(value, label, 64).lower()
    if len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value):
        raise InnovationValidationError(f"{label} must be a 64-character hexadecimal digest")
    return value


def _now() -> str:
    return datetime.now(UTC).isoformat()


_OWNED_QUERIES = {
    ("research_opportunities", "opportunity_id"): "SELECT * FROM research_opportunities WHERE opportunity_id = ? AND owner_user_id = ?",
    ("innovation_ideas", "idea_id"): "SELECT * FROM innovation_ideas WHERE idea_id = ? AND owner_user_id = ?",
    ("innovation_experiments", "experiment_id"): "SELECT * FROM innovation_experiments WHERE experiment_id = ? AND owner_user_id = ?",
    ("innovation_prototypes", "prototype_id"): "SELECT * FROM innovation_prototypes WHERE prototype_id = ? AND owner_user_id = ?",
    ("innovation_benchmarks", "benchmark_id"): "SELECT * FROM innovation_benchmarks WHERE benchmark_id = ? AND owner_user_id = ?",
    ("innovation_adoption_decisions", "decision_id"): "SELECT * FROM innovation_adoption_decisions WHERE decision_id = ? AND owner_user_id = ?",
    ("innovation_invention_records", "record_id"): "SELECT * FROM innovation_invention_records WHERE record_id = ? AND owner_user_id = ?",
}


class InnovationRepository:
    """Persist a bounded, owner-isolated innovation portfolio."""

    def __init__(self, database_path: Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        TaskRepository(self.database_path).initialize()

    @contextmanager
    def _connection(self):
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
    def _owned(connection: sqlite3.Connection, table: str, key: str, value: str, owner: str):
        query = _OWNED_QUERIES.get((table, key))
        if query is None:
            raise RuntimeError("Unsupported internal innovation lookup")
        row = connection.execute(query, (value, owner)).fetchone()
        if row is None:
            raise InnovationNotFound("Innovation resource not found")
        return row

    def create_idea(
        self, *, owner_user_id: str, title: str, problem_statement: str,
        concept: str, domains: list[str], opportunity_id: str | None = None,
        novelty_claim: str = "",
    ) -> dict[str, object]:
        owner = _text(owner_user_id, "Owner ID", 200)
        title = _text(title, "Title", 180)
        problem = _text(problem_statement, "Problem statement", 4000)
        concept = _text(concept, "Concept", 4000)
        novelty = _text(novelty_claim, "Novelty claim", 2000, allow_empty=True)
        if not isinstance(domains, list) or not domains or len(domains) > 8:
            raise InnovationValidationError("Domains must contain 1 to 8 entries")
        normalized_domains = sorted({_text(item, "Domain", 80).lower() for item in domains})
        if len(normalized_domains) != len(domains):
            raise InnovationValidationError("Domains must be unique")
        if opportunity_id is not None:
            opportunity_id = _text(opportunity_id, "Opportunity ID", 80)
            with self._connection() as connection:
                self._owned(connection, "research_opportunities", "opportunity_id", opportunity_id, owner)
        idea_id, now = str(uuid4()), _now()
        with self._connection() as connection:
            connection.execute(
                """INSERT INTO innovation_ideas
                   (idea_id, owner_user_id, opportunity_id, title, problem_statement,
                    concept, domains_json, novelty_claim, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (idea_id, owner, opportunity_id, title, problem, concept,
                 json.dumps(normalized_domains), novelty, now, now),
            )
        return self.get_idea(owner_user_id=owner, idea_id=idea_id)

    def get_idea(self, *, owner_user_id: str, idea_id: str) -> dict[str, object]:
        with self._connection() as connection:
            row = self._owned(connection, "innovation_ideas", "idea_id", idea_id, owner_user_id)
            result = dict(row)
        result["domains"] = json.loads(result.pop("domains_json"))
        return result

    def list_ideas(self, *, owner_user_id: str, limit: int = 50) -> list[dict[str, object]]:
        owner = _text(owner_user_id, "Owner ID", 200)
        bounded = max(1, min(int(limit), 100))
        with self._connection() as connection:
            rows = connection.execute(
                """SELECT idea_id FROM innovation_ideas WHERE owner_user_id = ?
                   ORDER BY updated_at DESC LIMIT ?""", (owner, bounded)
            ).fetchall()
        return [self.get_idea(owner_user_id=owner, idea_id=row["idea_id"]) for row in rows]

    def create_experiment(
        self, *, owner_user_id: str, idea_id: str, hypothesis: str,
        protocol: str, acceptance_criteria: str, config_sha256: str,
        random_seed: int,
    ) -> dict[str, object]:
        owner = _text(owner_user_id, "Owner ID", 200)
        hypothesis = _text(hypothesis, "Hypothesis", 3000)
        protocol = _text(protocol, "Protocol", 8000)
        criteria = _text(acceptance_criteria, "Acceptance criteria", 4000)
        digest = _digest(config_sha256, "Configuration digest")
        if isinstance(random_seed, bool) or not isinstance(random_seed, int) or not 0 <= random_seed <= 2147483647:
            raise InnovationValidationError("Random seed must be an integer from 0 to 2147483647")
        experiment_id, now = str(uuid4()), _now()
        with self._connection() as connection:
            self._owned(connection, "innovation_ideas", "idea_id", idea_id, owner)
            connection.execute(
                """INSERT INTO innovation_experiments
                   (experiment_id, owner_user_id, idea_id, hypothesis, protocol,
                    acceptance_criteria, config_sha256, random_seed, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (experiment_id, owner, idea_id, hypothesis, protocol, criteria,
                 digest, random_seed, now, now),
            )
            connection.execute(
                "UPDATE innovation_ideas SET lifecycle_status='experimenting', updated_at=? WHERE idea_id=? AND owner_user_id=?",
                (now, idea_id, owner),
            )
            row = self._owned(connection, "innovation_experiments", "experiment_id", experiment_id, owner)
        return dict(row)

    def complete_experiment(
        self, *, owner_user_id: str, experiment_id: str,
        result_summary: str, result_evidence_ref: str,
        succeeded: bool = True,
    ) -> dict[str, object]:
        owner = _text(owner_user_id, "Owner ID", 200)
        summary = _text(result_summary, "Result summary", 4000)
        evidence = _text(result_evidence_ref, "Result evidence reference", 500)
        now = _now()
        with self._connection() as connection:
            current = self._owned(connection, "innovation_experiments", "experiment_id", experiment_id, owner)
            if current["status"] not in {"planned", "running"}:
                raise InnovationConflictError("Only planned or running experiments can be completed")
            status = "completed" if succeeded else "failed"
            connection.execute(
                """UPDATE innovation_experiments SET status=?, result_summary=?,
                   result_evidence_ref=?, started_at=COALESCE(started_at, ?),
                   completed_at=?, updated_at=? WHERE experiment_id=? AND owner_user_id=?""",
                (status, summary, evidence, now, now, now, experiment_id, owner),
            )
            row = self._owned(connection, "innovation_experiments", "experiment_id", experiment_id, owner)
        return dict(row)

    def create_prototype(
        self, *, owner_user_id: str, idea_id: str, name: str, version: str,
        artifact_ref: str, artifact_sha256: str, isolation_notes: str,
        experiment_id: str | None = None,
    ) -> dict[str, object]:
        owner = _text(owner_user_id, "Owner ID", 200)
        name = _text(name, "Prototype name", 160)
        version = _text(version, "Prototype version", 80)
        artifact = _text(artifact_ref, "Artifact reference", 500)
        if artifact.startswith("/") or artifact.startswith(chr(92)) or (len(artifact) > 1 and artifact[1] == ":") or "://" in artifact or ".." in artifact.replace(chr(92), "/").split("/"):
            raise InnovationValidationError("Artifact reference must be a relative, non-traversing reference")
        digest = _digest(artifact_sha256, "Artifact digest")
        notes = _text(isolation_notes, "Isolation notes", 2000)
        prototype_id, now = str(uuid4()), _now()
        with self._connection() as connection:
            self._owned(connection, "innovation_ideas", "idea_id", idea_id, owner)
            if experiment_id is not None:
                experiment = self._owned(connection, "innovation_experiments", "experiment_id", experiment_id, owner)
                if experiment["idea_id"] != idea_id:
                    raise InnovationConflictError("Prototype experiment must belong to the same idea")
                if experiment["status"] != "completed":
                    raise InnovationConflictError("Prototype requires a completed experiment")
            connection.execute(
                """INSERT INTO innovation_prototypes
                   (prototype_id, owner_user_id, idea_id, experiment_id, name, version,
                    artifact_ref, artifact_sha256, isolation_notes, lifecycle_status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'isolated', ?, ?)""",
                (prototype_id, owner, idea_id, experiment_id, name, version, artifact,
                 digest, notes, now, now),
            )
            connection.execute(
                "UPDATE innovation_ideas SET lifecycle_status='prototyping', updated_at=? WHERE idea_id=? AND owner_user_id=?",
                (now, idea_id, owner),
            )
            row = self._owned(connection, "innovation_prototypes", "prototype_id", prototype_id, owner)
        return dict(row)

    def record_benchmark(
        self, *, owner_user_id: str, idea_id: str, metric_name: str,
        baseline_value: float, observed_value: float, unit: str,
        sample_size: int, evaluator_version: str, config_sha256: str,
        evidence_ref: str, prototype_id: str | None = None,
    ) -> dict[str, object]:
        owner = _text(owner_user_id, "Owner ID", 200)
        metric = _text(metric_name, "Metric name", 100)
        unit = _text(unit, "Metric unit", 40)
        evaluator = _text(evaluator_version, "Evaluator version", 80)
        evidence = _text(evidence_ref, "Evidence reference", 500)
        digest = _digest(config_sha256, "Configuration digest")
        for label, value in (("Baseline", baseline_value), ("Observed", observed_value)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or abs(value) > 1e12:
                raise InnovationValidationError(f"{label} value must be finite and within supported bounds")
        if isinstance(sample_size, bool) or not isinstance(sample_size, int) or not 1 <= sample_size <= 1_000_000:
            raise InnovationValidationError("Sample size must be an integer from 1 to 1000000")
        benchmark_id, now = str(uuid4()), _now()
        with self._connection() as connection:
            self._owned(connection, "innovation_ideas", "idea_id", idea_id, owner)
            if prototype_id is not None:
                prototype = self._owned(connection, "innovation_prototypes", "prototype_id", prototype_id, owner)
                if prototype["idea_id"] != idea_id:
                    raise InnovationConflictError("Benchmark prototype must belong to the same idea")
            connection.execute(
                """INSERT INTO innovation_benchmarks
                   (benchmark_id, owner_user_id, idea_id, prototype_id, metric_name,
                    baseline_value, observed_value, unit, sample_size, evaluator_version,
                    config_sha256, evidence_ref, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (benchmark_id, owner, idea_id, prototype_id, metric, float(baseline_value),
                 float(observed_value), unit, sample_size, evaluator, digest, evidence, now),
            )
            row = self._owned(connection, "innovation_benchmarks", "benchmark_id", benchmark_id, owner)
        return dict(row)

    def verify_benchmark(
        self, *, owner_user_id: str, benchmark_id: str, verification_evidence_ref: str
    ) -> dict[str, object]:
        owner = _text(owner_user_id, "Owner ID", 200)
        evidence = _text(verification_evidence_ref, "Verification evidence", 500)
        with self._connection() as connection:
            row = self._owned(connection, "innovation_benchmarks", "benchmark_id", benchmark_id, owner)
            if row["verification_status"] != "reported":
                raise InnovationConflictError("Only reported benchmarks can be verified")
            connection.execute(
                "UPDATE innovation_benchmarks SET verification_status='verified', verification_evidence_ref=? WHERE benchmark_id=? AND owner_user_id=?",
                (evidence, benchmark_id, owner),
            )
            result = self._owned(connection, "innovation_benchmarks", "benchmark_id", benchmark_id, owner)
            return dict(result)

    def accept_prototype(self, *, owner_user_id: str, prototype_id: str) -> dict[str, object]:
        owner = _text(owner_user_id, "Owner ID", 200)
        with self._connection() as connection:
            prototype = self._owned(connection, "innovation_prototypes", "prototype_id", prototype_id, owner)
            if prototype["lifecycle_status"] != "isolated":
                raise InnovationConflictError("Only isolated prototypes can be evaluated")
            verified = connection.execute(
                """SELECT 1 FROM innovation_benchmarks WHERE owner_user_id=? AND idea_id=?
                   AND prototype_id=? AND verification_status='verified' LIMIT 1""",
                (owner, prototype["idea_id"], prototype_id),
            ).fetchone()
            if verified is None:
                raise InnovationConflictError("Prototype acceptance requires at least one verified benchmark")
            now = _now()
            connection.execute(
                "UPDATE innovation_prototypes SET lifecycle_status='accepted', updated_at=? WHERE prototype_id=? AND owner_user_id=?",
                (now, prototype_id, owner),
            )
            connection.execute(
                "UPDATE innovation_ideas SET lifecycle_status='validated', updated_at=? WHERE idea_id=? AND owner_user_id=?",
                (now, prototype["idea_id"], owner),
            )
            return dict(self._owned(connection, "innovation_prototypes", "prototype_id", prototype_id, owner))

    def propose_adoption(
        self, *, owner_user_id: str, idea_id: str, rationale: str,
        rollback_plan: str, adr_ref: str, acceptance_evidence_ref: str,
    ) -> dict[str, object]:
        owner = _text(owner_user_id, "Owner ID", 200)
        rationale = _text(rationale, "Rationale", 3000)
        rollback = _text(rollback_plan, "Rollback plan", 3000)
        adr = _text(adr_ref, "ADR reference", 500)
        evidence = _text(acceptance_evidence_ref, "Acceptance evidence", 500)
        decision_id, now = str(uuid4()), _now()
        with self._connection() as connection:
            idea = self._owned(connection, "innovation_ideas", "idea_id", idea_id, owner)
            if idea["lifecycle_status"] != "validated":
                raise InnovationConflictError("Only validated ideas can enter adoption review")
            accepted = connection.execute(
                "SELECT 1 FROM innovation_prototypes WHERE owner_user_id=? AND idea_id=? AND lifecycle_status='accepted' LIMIT 1",
                (owner, idea_id),
            ).fetchone()
            benchmark = connection.execute(
                "SELECT 1 FROM innovation_benchmarks WHERE owner_user_id=? AND idea_id=? AND verification_status='verified' LIMIT 1",
                (owner, idea_id),
            ).fetchone()
            if accepted is None or benchmark is None:
                raise InnovationConflictError("Adoption requires an accepted prototype and verified benchmark")
            connection.execute(
                """INSERT INTO innovation_adoption_decisions
                   (decision_id, owner_user_id, idea_id, adr_ref, acceptance_evidence_ref,
                    rollback_plan, rationale, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (decision_id, owner, idea_id, adr, evidence, rollback, rationale, now, now),
            )
            return dict(self._owned(connection, "innovation_adoption_decisions", "decision_id", decision_id, owner))

    def decide_adoption(
        self, *, owner_user_id: str, decision_id: str, approved: bool,
    ) -> dict[str, object]:
        owner = _text(owner_user_id, "Owner ID", 200)
        if not isinstance(approved, bool):
            raise InnovationValidationError("Approval decision must be boolean")
        with self._connection() as connection:
            decision = self._owned(connection, "innovation_adoption_decisions", "decision_id", decision_id, owner)
            if decision["decision"] != "proposed":
                raise InnovationConflictError("Only proposed adoption decisions can be decided")
            now = _now()
            status = "approved" if approved else "rejected"
            connection.execute(
                """UPDATE innovation_adoption_decisions SET decision=?, decided_by=?,
                   decided_at=?, updated_at=? WHERE decision_id=? AND owner_user_id=?""",
                (status, owner, now, now, decision_id, owner),
            )
            connection.execute(
                "UPDATE innovation_ideas SET lifecycle_status=?, updated_at=? WHERE idea_id=? AND owner_user_id=?",
                ("adopted" if approved else "validated", now, decision["idea_id"], owner),
            )
            return dict(self._owned(connection, "innovation_adoption_decisions", "decision_id", decision_id, owner))

    def add_invention_record(
        self, *, owner_user_id: str, idea_id: str, record_type: str,
        content: str, evidence_ref: str | None = None,
    ) -> dict[str, object]:
        owner = _text(owner_user_id, "Owner ID", 200)
        allowed = {"concept", "prior_art_review", "experiment_log", "prototype", "disclosure", "authorship"}
        if record_type not in allowed:
            raise InnovationValidationError("Unsupported invention record type")
        body = _text(content, "Record content", 10000)
        evidence = _text(evidence_ref or "", "Evidence reference", 500, allow_empty=True) or None
        record_id, now = str(uuid4()), _now()
        digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
        with self._connection() as connection:
            self._owned(connection, "innovation_ideas", "idea_id", idea_id, owner)
            connection.execute(
                """INSERT INTO innovation_invention_records
                   (record_id, owner_user_id, idea_id, record_type, content,
                    evidence_ref, content_sha256, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (record_id, owner, idea_id, record_type, body, evidence, digest, now),
            )
            return dict(self._owned(connection, "innovation_invention_records", "record_id", record_id, owner))


    def update_prior_art_status(
        self, *, owner_user_id: str, idea_id: str, status: str,
    ) -> dict[str, object]:
        owner = _text(owner_user_id, "Owner ID", 200)
        if status not in {"reviewing", "reviewed", "unclear"}:
            raise InnovationValidationError("Unsupported prior-art review status")
        with self._connection() as connection:
            self._owned(connection, "innovation_ideas", "idea_id", idea_id, owner)
            if status == "reviewed":
                evidence = connection.execute(
                    """SELECT 1 FROM innovation_invention_records
                       WHERE owner_user_id=? AND idea_id=? AND record_type='prior_art_review'
                         AND evidence_ref IS NOT NULL LIMIT 1""",
                    (owner, idea_id),
                ).fetchone()
                if evidence is None:
                    raise InnovationConflictError(
                        "A reviewed prior-art status requires a documented review record with evidence"
                    )
            connection.execute(
                "UPDATE innovation_ideas SET prior_art_status=?, updated_at=? WHERE idea_id=? AND owner_user_id=?",
                (status, _now(), idea_id, owner),
            )
        return self.get_idea(owner_user_id=owner, idea_id=idea_id)
