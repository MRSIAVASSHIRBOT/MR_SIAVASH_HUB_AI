import re
from pathlib import Path

ROADMAP = (
    Path(__file__).resolve().parents[1]
    / "docs"
    / "roadmap"
    / "GLOBAL_AI_PLATFORM_W0_W15.md"
)


def test_global_platform_registry_contains_each_phase_exactly_once():
    content = ROADMAP.read_text(encoding="utf-8")
    inventory = content.split("## 3. Canonical W0–W15 phase inventory", 1)[1].split(
        "## 4. Phase scope", 1
    )[0]
    actual = re.findall(r"^\| (W\d{1,2}) \|", inventory, re.MULTILINE)
    assert len(actual) == 16
    assert len(actual) == len(set(actual))
    assert set(actual) == {f"W{index}" for index in range(16)}


def test_w10_preserves_existing_identifier_title_and_expands_acceptance_scope():
    content = ROADMAP.read_text(encoding="utf-8")
    assert "V6.0 already defines W10 as Global Security Assurance" in content
    assert "| W10 | Global Security Assurance |" in content
    assert "missing-W10 finding was not reproduced" in content
    assert "do not create a second phase" in content


def test_w3_data_governance_and_w11_compliance_are_distinct():
    content = ROADMAP.read_text(encoding="utf-8")
    assert "Boundary with W3" in content
    assert "W11 determines and records which obligations apply" in content
    assert "W3 implements the technical/data-governance controls" in content


def test_global_baseline_does_not_claim_legal_or_runtime_approval():
    content = ROADMAP.read_text(encoding="utf-8")
    assert "no W phase is declared complete" in content
    assert "does not contain country-specific legal rules" in content
    assert "execution_authorized=false" in content
    assert "transfer_executed=false" in content
    assert "No jurisdiction, country, hosting region, provider, model, market" in content


def test_global_program_uses_the_authoritative_g11_work_order_registry():
    root = ROADMAP.parents[2]
    registry = root / "docs" / "management" / "ECOSYSTEM_WORK_ORDERS.md"
    roadmap_content = ROADMAP.read_text(encoding="utf-8")
    registry_content = registry.read_text(encoding="utf-8")

    assert "| WO-GOV-014 | G11 / W0–W15 |" in registry_content
    assert "GT-001" in roadmap_content
    assert "not formal G11 Work Orders" in roadmap_content
    assert "WO-GLOBAL-" not in roadmap_content



def test_first_slice_discloses_jurisdiction_subprofile_limitations():
    content = ROADMAP.read_text(encoding="utf-8")
    assert "Migration 62 now persists owner-scoped, versioned regional policy drafts" in content
    assert "current API intentionally cannot approve, activate, suspend or revoke a policy" in content
    assert "| GT-003 | Versioned region and jurisdiction subprofiles" in content



def test_global_platform_work_order_id_is_unique_and_does_not_reuse_g5_identifier():
    root = ROADMAP.parents[2]
    registry = (root / "docs" / "management" / "ECOSYSTEM_WORK_ORDERS.md").read_text(
        encoding="utf-8"
    )
    ids = re.findall(r"^\| (WO-GOV-\d{3}) \|", registry, re.MULTILINE)

    assert len(ids) == len(set(ids))
    assert "| WO-GOV-013 | G5 |" in registry
    assert "| WO-GOV-014 | G11 / W0–W15 |" in registry
