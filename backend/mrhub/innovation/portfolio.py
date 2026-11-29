"""Owner-scoped portfolio prioritization for the Innovation Engine.

Scores are decision-support signals, not autonomous approval or objective truth.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from mrhub.infrastructure.database import TaskRepository


class PortfolioValidationError(ValueError):
    """A portfolio review violates its input contract."""


class PortfolioNotFound(LookupError):
    """An owner-scoped idea does not exist."""


def _bounded_score(value: int, label: str, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= maximum:
        raise PortfolioValidationError(f"{label} must be an integer from 0 to {maximum}")
    return value


class InnovationPortfolioRepository:
    """Persist portfolio review history and return ranked owner-scoped ideas."""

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

    def create_review(
        self, *, owner_user_id: str, idea_id: str, strategic_fit: int,
        expected_impact: int, feasibility: int, confidence: int, urgency: int,
        effort_points: int, risk_points: int, rationale: str,
        dependencies: list[str] | None = None,
    ) -> dict[str, object]:
        if not isinstance(owner_user_id, str) or not owner_user_id.strip():
            raise PortfolioValidationError("Owner ID is required")
        if not isinstance(idea_id, str) or not idea_id.strip():
            raise PortfolioValidationError("Idea ID is required")
        scores = {
            "strategic_fit": _bounded_score(strategic_fit, "Strategic fit", 5),
            "expected_impact": _bounded_score(expected_impact, "Expected impact", 5),
            "feasibility": _bounded_score(feasibility, "Feasibility", 5),
            "confidence": _bounded_score(confidence, "Confidence", 5),
            "urgency": _bounded_score(urgency, "Urgency", 5),
        }
        effort = _bounded_score(effort_points, "Effort points", 100)
        risk = _bounded_score(risk_points, "Risk points", 5)
        if not isinstance(rationale, str) or not rationale.strip() or len(rationale.strip()) > 3000:
            raise PortfolioValidationError("Rationale must contain 1 to 3000 characters")
        if dependencies is None:
            dependencies = []
        if not isinstance(dependencies, list) or len(dependencies) > 20:
            raise PortfolioValidationError("Dependencies must contain at most 20 idea references")
        normalized_dependencies = []
        for item in dependencies:
            if not isinstance(item, str) or not item.strip() or len(item.strip()) > 100:
                raise PortfolioValidationError("Each dependency must be a non-empty reference of at most 100 characters")
            if item.strip() == idea_id:
                raise PortfolioValidationError("An idea cannot depend on itself")
            normalized_dependencies.append(item.strip())
        if len(set(normalized_dependencies)) != len(normalized_dependencies):
            raise PortfolioValidationError("Dependencies must be unique")

        weighted = (
            scores["strategic_fit"] * 0.30
            + scores["expected_impact"] * 0.25
            + scores["feasibility"] * 0.20
            + scores["confidence"] * 0.15
            + scores["urgency"] * 0.10
        ) * 20.0
        priority_score = round(weighted * (1.0 - effort / 200.0) * (1.0 - risk / 20.0), 2)
        review_id = str(uuid4())
        now = datetime.now(UTC).isoformat()
        with self._connection() as connection:
            idea = connection.execute(
                "SELECT idea_id FROM innovation_ideas WHERE idea_id=? AND owner_user_id=?",
                (idea_id, owner_user_id),
            ).fetchone()
            if idea is None:
                raise PortfolioNotFound("Innovation idea not found")
            connection.execute(
                """INSERT INTO innovation_portfolio_reviews
                   (review_id, owner_user_id, idea_id, strategic_fit, expected_impact,
                    feasibility, confidence, urgency, effort_points, risk_points,
                    priority_score, rationale, dependencies_json, reviewer_user_id, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    review_id, owner_user_id, idea_id, scores["strategic_fit"],
                    scores["expected_impact"], scores["feasibility"], scores["confidence"],
                    scores["urgency"], effort, risk, priority_score, rationale.strip(),
                    json.dumps(normalized_dependencies), owner_user_id, now,
                ),
            )
            row = connection.execute(
                "SELECT * FROM innovation_portfolio_reviews WHERE review_id=? AND owner_user_id=?",
                (review_id, owner_user_id),
            ).fetchone()
        return self._serialize(row)

    @staticmethod
    def _serialize(row: sqlite3.Row) -> dict[str, object]:
        result = dict(row)
        result["dependencies"] = json.loads(result.pop("dependencies_json"))
        return result

    def list_portfolio(self, *, owner_user_id: str, limit: int = 50) -> list[dict[str, object]]:
        bounded_limit = max(1, min(int(limit), 100))
        with self._connection() as connection:
            rows = connection.execute(
                """SELECT i.idea_id, i.title, i.lifecycle_status, i.prior_art_status,
                          i.created_at AS idea_created_at, i.updated_at AS idea_updated_at,
                          r.review_id, r.strategic_fit, r.expected_impact, r.feasibility,
                          r.confidence, r.urgency, r.effort_points, r.risk_points,
                          r.priority_score, r.rationale, r.dependencies_json, r.created_at AS reviewed_at
                   FROM innovation_ideas AS i
                   LEFT JOIN innovation_portfolio_reviews AS r
                     ON r.review_id = (
                         SELECT latest.review_id FROM innovation_portfolio_reviews AS latest
                         WHERE latest.owner_user_id=i.owner_user_id AND latest.idea_id=i.idea_id
                         ORDER BY latest.created_at DESC, latest.rowid DESC LIMIT 1
                     )
                   WHERE i.owner_user_id=?
                   ORDER BY CASE WHEN r.priority_score IS NULL THEN 1 ELSE 0 END,
                            r.priority_score DESC, i.updated_at DESC
                   LIMIT ?""",
                (owner_user_id, bounded_limit),
            ).fetchall()
        results = []
        for row in rows:
            item = dict(row)
            raw_dependencies = item.pop("dependencies_json", None)
            item["dependencies"] = json.loads(raw_dependencies) if raw_dependencies else []
            results.append(item)
        return results
