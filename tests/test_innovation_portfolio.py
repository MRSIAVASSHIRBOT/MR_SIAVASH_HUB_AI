from fastapi.testclient import TestClient

from client_helpers import authenticated_client
from mrhub.main import create_app


def _idea(client, title):
    response = client.post("/innovation/ideas", json={
        "title": title,
        "problem_statement": "A measurable engineering opportunity.",
        "concept": "A bounded, evidence-backed improvement.",
        "domains": ["engineering"],
    })
    assert response.status_code == 201, response.text
    return response.json()["idea_id"]


def test_innovation_portfolio_ranks_reviews_and_preserves_history():
    client = authenticated_client()
    high_priority_id = _idea(client, "High priority")
    lower_priority_id = _idea(client, "Lower priority")

    high = client.post("/innovation/portfolio/reviews", json={
        "idea_id": high_priority_id,
        "strategic_fit": 5,
        "expected_impact": 5,
        "feasibility": 5,
        "confidence": 5,
        "urgency": 5,
        "effort_points": 0,
        "risk_points": 0,
        "rationale": "Strong strategic alignment and high expected value.",
        "dependencies": [],
    })
    assert high.status_code == 201, high.text
    assert high.json()["priority_score"] == 100.0

    lower = client.post("/innovation/portfolio/reviews", json={
        "idea_id": lower_priority_id,
        "strategic_fit": 3,
        "expected_impact": 3,
        "feasibility": 2,
        "confidence": 2,
        "urgency": 1,
        "effort_points": 60,
        "risk_points": 3,
        "rationale": "Useful, but costly and comparatively uncertain.",
        "dependencies": ["platform-foundation"],
    })
    assert lower.status_code == 201, lower.text
    assert lower.json()["priority_score"] < high.json()["priority_score"]

    portfolio = client.get("/innovation/portfolio")
    assert portfolio.status_code == 200, portfolio.text
    items = portfolio.json()["items"]
    assert items[0]["idea_id"] == high_priority_id
    assert items[0]["priority_score"] == 100.0
    assert items[1]["idea_id"] == lower_priority_id
    assert items[1]["dependencies"] == ["platform-foundation"]

    revised = client.post("/innovation/portfolio/reviews", json={
        "idea_id": lower_priority_id,
        "strategic_fit": 4,
        "expected_impact": 4,
        "feasibility": 4,
        "confidence": 4,
        "urgency": 4,
        "effort_points": 10,
        "risk_points": 1,
        "rationale": "A new review supersedes the previous ranking for current portfolio view.",
    })
    assert revised.status_code == 201
    refreshed = client.get("/innovation/portfolio").json()["items"]
    assert refreshed[0]["idea_id"] == lower_priority_id


def test_innovation_portfolio_rejects_invalid_scores_and_self_dependencies():
    client = authenticated_client()
    idea_id = _idea(client, "Portfolio validation")
    invalid_score = client.post("/innovation/portfolio/reviews", json={
        "idea_id": idea_id,
        "strategic_fit": 6,
        "expected_impact": 5,
        "feasibility": 5,
        "confidence": 5,
        "urgency": 5,
        "effort_points": 0,
        "risk_points": 0,
        "rationale": "Invalid score must be rejected.",
    })
    assert invalid_score.status_code == 422

    self_dependency = client.post("/innovation/portfolio/reviews", json={
        "idea_id": idea_id,
        "strategic_fit": 5,
        "expected_impact": 5,
        "feasibility": 5,
        "confidence": 5,
        "urgency": 5,
        "effort_points": 0,
        "risk_points": 0,
        "rationale": "Self-dependencies are invalid.",
        "dependencies": [idea_id],
    })
    assert self_dependency.status_code == 422


def test_innovation_portfolio_requires_authentication():
    client = TestClient(create_app())
    assert client.get("/innovation/portfolio").status_code in (401, 403)


def test_v63_creates_owner_scoped_portfolio_review_table(tmp_path):
    import sqlite3

    from mrhub.infrastructure.database import TaskRepository
    from mrhub.infrastructure.migrations import MIGRATIONS

    database_path = tmp_path / "innovation-portfolio.sqlite3"
    TaskRepository(database_path).initialize()
    connection = sqlite3.connect(database_path)
    try:
        version = connection.execute(
            "SELECT MAX(version) FROM schema_migrations"
        ).fetchone()[0]
        assert version == 63
        columns = {
            row[1] for row in connection.execute(
                "PRAGMA table_info(innovation_portfolio_reviews)"
            )
        }
        assert {
            "owner_user_id", "idea_id", "priority_score", "dependencies_json",
            "reviewer_user_id",
        } <= columns
        assert MIGRATIONS[-1].version == 63
    finally:
        connection.close()
