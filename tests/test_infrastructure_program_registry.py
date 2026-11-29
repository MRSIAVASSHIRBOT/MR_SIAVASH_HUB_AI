import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "infrastructure" / "INFRASTRUCTURE_ACCEPTANCE_MATRIX.json"
PROGRAM = ROOT / "docs" / "infrastructure" / "INFRASTRUCTURE_PROGRAM_INF0_INF16.md"


def test_infrastructure_registry_covers_all_seventeen_phases_in_order() -> None:
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    phases = data["phases"]

    assert data["program_id"] == "INFRASTRUCTURE_PROGRAM"
    assert data["schema_version"] == 1
    assert len(phases) == 17
    assert [phase["id"] for phase in phases] == [f"INF{i}" for i in range(17)]


def test_each_phase_has_status_evidence_gaps_and_acceptance_criteria() -> None:
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    allowed_statuses = {"PARTIAL", "GATED", "OWNER_GATE"}

    for phase in data["phases"]:
        assert phase["status"] in allowed_statuses
        assert phase["owner"]
        assert isinstance(phase["depends_on"], list)
        assert phase["existing_evidence"]
        assert phase["remaining_gaps"]
        assert len(phase["acceptance_criteria"]) >= 3
        assert phase["promotion_rule"]


def test_phase_dependencies_are_known_and_do_not_self_reference() -> None:
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    phase_ids = {phase["id"] for phase in data["phases"]}

    for phase in data["phases"]:
        assert phase["id"] not in phase["depends_on"]
        assert set(phase["depends_on"]) <= phase_ids


def test_program_document_and_registry_stay_in_sync() -> None:
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    document = PROGRAM.read_text(encoding="utf-8")
    normalized_document = " ".join(document.replace("&", "and").casefold().split())

    for phase in data["phases"]:
        assert re.search(rf"\b{phase['id']}\b", document)
        normalized_title = " ".join(phase["title"].replace("&", "and").casefold().split())
        assert normalized_title in normalized_document

    assert "Completion rule" in document
    assert "No production capacity" in document
    assert "SQLite" in document


def test_unaccepted_phases_cannot_be_marked_done_without_evidence_fields() -> None:
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))

    for phase in data["phases"]:
        if phase["status"] == "DONE":
            assert phase.get("accepted_at")
            assert phase.get("accepted_by")
            assert phase.get("acceptance_evidence")
