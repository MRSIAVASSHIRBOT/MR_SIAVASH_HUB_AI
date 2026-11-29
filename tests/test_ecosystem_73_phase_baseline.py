import re
from pathlib import Path

ROADMAP = Path(__file__).resolve().parents[1] / "docs" / "roadmap" / "ECOSYSTEM_73_PHASE_BASELINE.md"


def test_ecosystem_baseline_lists_each_phase_exactly_once() -> None:
    """Prevent phase identifiers from drifting or being silently dropped."""
    content = ROADMAP.read_text(encoding="utf-8")
    inventory = content.split("## 2. Phase inventory", 1)[1].split(
        "## 3. Parallelization policy", 1
    )[0]
    actual = re.findall(r"^\| `([A-Z]\d{1,2})` \|", inventory, re.MULTILINE)
    expected = {
        *(f"H{index}" for index in range(21)),
        *(f"E{index}" for index in range(15)),
        *(f"A{index}" for index in range(15)),
        *(f"B{index}" for index in range(12)),
        *(f"X{index}" for index in range(1, 11)),
    }

    assert len(actual) == 73
    assert len(actual) == len(set(actual))
    assert set(actual) == expected


def test_ecosystem_baseline_requires_integration_and_evidence_for_completion() -> None:
    """Ensure the baseline never equates phase presence or CI with completion."""
    content = ROADMAP.read_text(encoding="utf-8")

    assert "Definition of Done" in content
    assert "at least one dependent phase" in content.lower()
    assert "exact-head ci is green" in content.lower()
    assert "Runtime, Telegram, device, remote database and deployment acceptance" in content
    assert "This is a dated GitHub source/CI snapshot, not a deployment claim." in content
    assert "EL_AGENT" in content


def test_legacy_73_phase_scope_is_explicitly_historical() -> None:
    """The 73-phase plan is retained for history, not as the active portfolio."""
    content = ROADMAP.read_text(encoding="utf-8")
    assert "Historical baseline — active scope superseded 2026-11-27" in content
    assert "Do not use B0–B11 as active scope" in content
    governance = ROADMAP.parents[1] / "GOVERNANCE_PRODUCT_STRATEGY_G0_G12.md"
    active = governance.read_text(encoding="utf-8")
    assert "ADR-0051" in active
    assert "MR_SIAVASH_EL_AGENT" in active
    assert "MR_SIAVASH_EL_IR_BOT" in active


def test_current_governance_contains_all_thirteen_phases_and_g10_g11_registers() -> None:
    """Protect the canonical G0-G12 baseline and its portfolio/delivery indexes."""
    governance = ROADMAP.parents[1] / "GOVERNANCE_PRODUCT_STRATEGY_G0_G12.md"
    content = governance.read_text(encoding="utf-8")
    phase_table = content.split("| Phase | Title | Current status |", 1)[1].split("\n\n", 1)[0]
    actual = re.findall(r"^\| (G\d+) \|", phase_table, re.MULTILINE)
    assert actual == [f"G{index}" for index in range(13)]
    assert "product/PRODUCT_PORTFOLIO_CATALOG_G10.md" in content
    assert "management/PORTFOLIO_MILESTONE_REGISTER_G11.md" in content
    assert (ROADMAP.parents[1] / "product" / "PRODUCT_PORTFOLIO_CATALOG_G10.md").is_file()
    assert (ROADMAP.parents[1] / "management" / "PORTFOLIO_MILESTONE_REGISTER_G11.md").is_file()
    assert "G0–G12 are not collectively complete" in content


def test_active_telegram_docs_do_not_reintroduce_the_legacy_bridge_scope() -> None:
    """Keep operational and hybrid-contract docs aligned with ADR-0051."""
    docs = ROADMAP.parents[1]
    operations = (docs / "operations" / "telegram-integration.md").read_text(encoding="utf-8")
    contract = (docs / "integrations" / "hybrid-integration-contract-v1.md").read_text(encoding="utf-8")
    status = (docs / "PROJECT_STATUS.md").read_text(encoding="utf-8")

    assert "historical only" in operations.lower()
    assert "Historical only — separate Cloudflare Edge + Local Bridge transport" in operations
    assert "Consumer-side alignment in EL_AI and the public Website" in contract
    assert "EL_IR_BOT is outside the active portfolio and is not a contract consumer" in contract
    assert "Consumer-side alignment in EL_AI, Website, and EL_IR_BOT" not in contract
    assert "Project Status Snapshot — 2026-11-29 (pre-governance merge)" in status
    assert "four active products" in status


def test_g0_g12_audit_and_work_order_registry_are_linked() -> None:
    """Keep the audit and its delivery backlog discoverable from the canonical tree."""
    docs = ROADMAP.parents[1]
    audit = (docs / "governance" / "G0_G12_AUDIT_2026-11-29.md").read_text(encoding="utf-8")
    work_orders = (docs / "management" / "ECOSYSTEM_WORK_ORDERS.md").read_text(encoding="utf-8")
    sequences = (docs / "architecture" / "USE_CASE_SEQUENCE_DIAGRAMS.md").read_text(encoding="utf-8")
    sequences = (docs / "architecture" / "USE_CASE_SEQUENCE_DIAGRAMS.md").read_text(encoding="utf-8")
    assert "no G phase is declared DONE" in audit
    assert "WO-GOV-012" in work_orders
    assert "PORTFOLIO_MILESTONE_REGISTER_G11.md" in work_orders

def test_g2_g3_traceability_maps_every_requirement_to_source_and_test_paths() -> None:
    """Every catalogue requirement must have concrete source/test path references."""
    docs = ROADMAP.parents[1]
    requirements = (docs / "requirements" / "ECOSYSTEM_REQUIREMENTS.md").read_text(encoding="utf-8")
    traceability = (docs / "traceability" / "REQUIREMENT_USECASE_TRACEABILITY.md").read_text(
        encoding="utf-8"
    )
    section = traceability.split(
        "## 7. Implementation-path reconciliation — 2026-11-29", 1
    )[1]

    expected = set(re.findall(r"^\| ((?:FR|NFR)-[A-Z0-9-]+) \|", requirements, re.MULTILINE))
    actual = set(re.findall(r"^\| ((?:FR|NFR)-[A-Z0-9-]+) \|", section, re.MULTILINE))
    assert len(expected) >= 40
    assert actual == expected

    for sha in (
        "479d5e26f4287638ddee349e2fff95c4bf0ad033",
        "be5eb388cfca7da5ef0ada0b3177cd51e7fac406",
        "d3262894ce51e52d34c04b18090a2e3c3e1c9dd2",
        "65dfc5b693280c752e5a2aebe0b6a82421917fcc",
    ):
        assert sha in section

    assert "not a claim that every listed test was executed successfully" in section
    assert "Physical Windows/Android offline acceptance" in section
    assert "production/Preview" in section or "Production/Preview" in section


def test_g3_has_sequence_diagrams_for_all_twelve_use_cases_and_verified_routes() -> None:
    """Keep all catalogue use cases represented and tie implemented paths to source."""
    docs = ROADMAP.parents[1]
    diagrams = (docs / "architecture" / "USE_CASE_SEQUENCE_DIAGRAMS.md").read_text(
        encoding="utf-8"
    )
    actual = sorted(re.findall(r"^## UC-(\d{2}) ", diagrams, re.MULTILINE))
    assert actual == [f"{index:02d}" for index in range(1, 13)]
    for route in (
        "/agent/work-orders/analyze",
        "/agent/workflows/{workflow_id}/resume-check",
        "/integrations/telegram/exchange",
        "/devices/pairing-challenges",
        "/v1/assistant/chat",
        "/capabilities/candidates",
        "/tools/{tool_name}/invoke",
        "/agent/work-orders/plans/{plan_id}/evidence/evaluate",
    ):
        assert route in diagrams
    assert "Missing or stale evidence is never interpreted as success" in diagrams


def test_g6_post_merge_snapshot_records_current_exact_main_heads() -> None:
    """Prevent the G6 evidence table from silently reverting to pre-merge heads."""
    docs = ROADMAP.parents[1]
    baseline = (docs / "governance" / "REPOSITORY_BASELINE_G6.md").read_text(encoding="utf-8")
    assert "Post-governance-merge exact-main checkpoint — 2026-11-29" in baseline
    for sha in (
        "479d5e26f4287638ddee349e2fff95c4bf0ad033",
        "be5eb388cfca7da5ef0ada0b3177cd51e7fac406",
        "d3262894ce51e52d34c04b18090a2e3c3e1c9dd2",
        "65dfc5b693280c752e5a2aebe0b6a82421917fcc",
    ):
        assert sha in baseline
    assert "10 success; 4 queued; 3 cancelled" in baseline
    assert "7/7 success" in baseline
    assert "8/8 success" in baseline
    assert "8 success; 2 queued" in baseline

def test_post_merge_governance_evidence_is_current_and_scoped() -> None:
    """Guard the G5-G12 evidence refresh and keep proposals separate from accepted scope."""
    docs = ROADMAP.parents[1]
    audit = (docs / "governance" / "G0_G12_AUDIT_2026-11-29.md").read_text(encoding="utf-8")
    raci = (docs / "governance" / "OWNERSHIP_RACI.md").read_text(encoding="utf-8")
    g6 = (docs / "governance" / "REPOSITORY_BASELINE_G6.md").read_text(encoding="utf-8")
    g7 = (docs / "governance" / "ENGINEERING_STANDARDS_MATRIX_G7.md").read_text(encoding="utf-8")
    risks = (docs / "governance" / "ECOSYSTEM_RISK_DEPENDENCY_REGISTER.md").read_text(encoding="utf-8")
    g10 = (docs / "product" / "PRODUCT_PORTFOLIO_CATALOG_G10.md").read_text(encoding="utf-8")
    g11 = (docs / "management" / "PORTFOLIO_MILESTONE_REGISTER_G11.md").read_text(encoding="utf-8")
    g12 = (docs / "governance" / "LEGAL_OPERATIONAL_READINESS_CHECKLIST.md").read_text(encoding="utf-8")
    phase_crosswalk = (docs / "roadmap" / "WEBSITE_EXPANDED_AUDIT_TO_TECHNICAL_PHASE_CROSSWALK_2026-11-29.md").read_text(encoding="utf-8")
    adr_index = (docs / "architecture" / "ADR_INDEX.md").read_text(encoding="utf-8")
    work_orders = (docs / "management" / "ECOSYSTEM_WORK_ORDERS.md").read_text(encoding="utf-8")

    assert "10 success; 4 queued; 3 cancelled" in audit
    assert "7/7 success" in audit
    assert "8/8 success" in audit
    assert "| HUB |" in audit and "| EL_AGENT |" in audit
    assert "EL_AGENT PR #37" in audit and "1 commit behind/diverged" in audit
    assert "62282a88ba8c772482d272621296815c01d6587e" in raci
    assert "fb230fe9746167dfe27540d92ca0ac7506221e15" in raci
    assert "10 successful, 4 queued and 3 cancelled checks" in g6
    assert "HUB #683 passed 14/14" in g7
    assert "PR #36 merged" in g7
    assert "Keep #670 on HOLD" in risks
    assert "R-16" in risks and "canonical technical-phase inventory" in risks
    assert "Default accountable owner:" in g10
    assert "A12 admin control center audit via #334" in g10
    assert "A14 AI/developer tools audit via #336" in g10
    assert "A2 semantic design-token foundation via #337" in g10
    assert "Android foreground consumer merged via EL_AGENT PR #25" in g10
    assert "Draft PR #37" in g10 and "1 commit behind current main" in g10
    assert "Post-merge exact-main checkpoint — 2026-11-29" in g11
    assert "X0–X23 registry PR #696 is proposed only" in g11
    assert "EL_AGENT PR #37" in g11 and "6/6 checks on its stale head" in g11
    assert "65dfc5b693280c752e5a2aebe0b6a82421917fcc" in g11
    assert "Website `main` includes A11 agent/task dashboard readiness PR #333" in g11
    assert "PR #3" in adr_index and "PR #15" in adr_index and "PR #4" in adr_index
    assert "PR #627" in adr_index and "PR #634" in adr_index
    assert "PR #639" in adr_index and "Issue #512" in adr_index
    assert "Complete comment/external-citation inventory" in work_orders
    assert "WO-GOV-014" in work_orders and "WO-GOV-015" in work_orders
    assert "canonical technical phase" in phase_crosswalk
    assert "Learning/knowledge center" in phase_crosswalk
    assert "Secure public Gateway" in phase_crosswalk
    assert "A11" in phase_crosswalk and "A13" in phase_crosswalk and "A14" in phase_crosswalk
    assert "R-16" in risks and "R-17" in risks
    assert "IP0–IP12 Trust & Provenance Audit" in g12
    assert "CLOUDFLARE_LIVE_READBACK_2026-11-29.md" in g12
    assert "query-string redaction **disabled**" in g12
    assert "companion PR #693" in g12
    assert "HubClient.preview_agent_plan()" in sequences
    assert "tests/test_telegram_pairing.py" in sequences
    assert "backend/tests/test_gpi_awi_api.py" in sequences
    assert "remote-provider quota" in sequences
    assert "ProviderRouter.chat(..., mode=LOCAL)" in sequences
    assert "tests/test_providers.py" in sequences
    assert "no direct native inference test" in sequences
    assert "A4 Learning/Knowledge Center" in sequences and "canonical A5 is public assistant UX" in sequences
    assert "canonical A6 is Secure Public Gateway" in sequences
    assert "academy-progress.test.mjs" in sequences
    assert "tests/test_telegram_delivery.py" in sequences
    assert "tests/test_telegram_bridge_worker.py" in sequences
    assert "tests/test_device_tasks.py" in sequences
    assert "tests/assistant-api-contract.test.mjs" in sequences
    assert "tests/support-ticket-history.test.mjs" in sequences
    assert "tests/test_capability_api.py" in sequences
    assert "tests/test_agent_workflow_evidence_verifier_api.py" in sequences
    assert "UC-02 durable workflow" in sequences
    work_order_ids = [line.split("|")[1].strip() for line in work_orders.splitlines() if line.startswith("| WO-GOV-")]
    assert len(work_order_ids) == len(set(work_order_ids))
    assert len([line for line in audit.splitlines() if line.startswith("| G") and " — " in line]) == 13
    use_case_rows = [line for line in sequences.splitlines() if line.startswith("| UC-")]
    assert len(use_case_rows) == 11 and any("UC-05/UC-07" in line for line in use_case_rows)
    canonical_phase_rows = [line for line in phase_crosswalk.splitlines() if line.startswith("| A") and " | " in line]
    assert len(canonical_phase_rows) == 15

