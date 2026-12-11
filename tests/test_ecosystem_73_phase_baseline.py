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
        "2a7d0fc80748e6bbb4d957aa8a1b787bc0d6fa86",
        "1b91c6737565d9b83f1905e0fbfb0bbebc0631db",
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


def test_g2_g3_traceability_uses_root_relative_source_and_test_paths() -> None:
    """Prevent ambiguous basename-only paths in the cross-product traceability matrix."""
    docs = ROADMAP.parents[1]
    traceability = (docs / "traceability" / "REQUIREMENT_USECASE_TRACEABILITY.md").read_text(
        encoding="utf-8"
    )
    section = traceability.split(
        "## 7. Implementation-path reconciliation — 2026-11-29", 1
    )[1]
    root_level_files = {
        "index.html",
        "app.js",
        "styles.css",
        "modules.json",
        "hub-status.json",
        "academy.js",
    }
    path_pattern = re.compile(
        r"[A-Za-z0-9_./-]+\.(?:py|kt|mjs|js|sql|json|css|html)\b"
    )
    file_refs = []
    for line in section.splitlines():
        if not line.startswith(("| FR-", "| NFR-")):
            continue
        columns = line.split("|")
        for column_index in (2, 3):
            file_refs.extend(path_pattern.findall(columns[column_index]))

    assert len(file_refs) >= 300
    assert all("/" in path or path in root_level_files for path in file_refs)
    assert "479d5e26f4287638ddee349e2fff95c4bf0ad033" in section
    assert "be5eb388cfca7da5ef0ada0b3177cd51e7fac406" in section
    assert "2a7d0fc80748e6bbb4d957aa8a1b787bc0d6fa86" in section
    assert "1b91c6737565d9b83f1905e0fbfb0bbebc0631db" in section


def test_g4_four_product_integration_matrix_preserves_provider_consumer_boundaries() -> None:
    """Record actual platform differences; do not promote proposed relays to live integrations."""
    docs = ROADMAP.parents[1]
    matrix = (docs / "architecture" / "FOUR_PRODUCT_INTEGRATION_MATRIX_G4.md").read_text(
        encoding="utf-8"
    )
    work_orders = (docs / "management" / "ECOSYSTEM_WORK_ORDERS.md").read_text(
        encoding="utf-8"
    )
    use_cases = (docs / "architecture" / "USE_CASE_SEQUENCE_DIAGRAMS.md").read_text(
        encoding="utf-8"
    )

    for product in (
        "MR_SIAVASH_HUB_AI",
        "MR_SIAVASH_EL_AI",
        "MR_SIAVASH_EL_AGENT",
        "MRSIAVASSHIRBOT/MR_SIAVASH_AI",
    ):
        assert product in matrix

    assert "HUB ↔ EL_AGENT Windows companion" in matrix
    assert "TASK CONSUMER IMPLEMENTED IN SOURCE; STAGING/DEVICE ACCEPTANCE PENDING" in matrix
    assert "Pairing defaults to `device.heartbeat` only" in matrix
    assert "HUB ↔ EL_AGENT Android companion" in matrix
    assert "LIMITED CONSUMER IMPLEMENTED; PREVIEW" in matrix
    assert "HubClient.claimTask()" in matrix
    assert "HubClient.completeTask()" in matrix
    assert "foreground-only" in matrix
    assert "screen.capture" in matrix
    assert "Website private-HUB relay" in matrix
    assert "NOT IMPLEMENTED" in matrix
    assert "1.0.0" in matrix and "1.1.0" in matrix
    assert "Approved baseline" in matrix and "proposed" in matrix
    assert "does **not** choose which version/status is authoritative" in matrix
    assert "WO-GOV-014" in matrix
    assert "WO-GOV-014" in work_orders
    assert "EL_AGENT PR #25" in matrix
    assert "physical Android acceptance" in matrix
    assert "Windows" in use_cases and "Android" in use_cases
    assert "does not prove" in matrix or "does not claim" in matrix
    assert "2a7d0fc80748e6bbb4d957aa8a1b787bc0d6fa86" in matrix
    assert "1b91c6737565d9b83f1905e0fbfb0bbebc0631db" in matrix
    assert "PR #39" in matrix and "scheduler-log redaction tests" in matrix
    assert "PR #337" in matrix and "semantic design tokens" in matrix

def test_a0_cloudflare_readback_preserves_preview_provenance_and_privacy_gates() -> None:
    """A green CI snapshot must not imply Cloudflare Production/Preview source or D1 acceptance."""
    docs = ROADMAP.parents[1]
    matrix = (docs / "architecture" / "FOUR_PRODUCT_INTEGRATION_MATRIX_G4.md").read_text(
        encoding="utf-8"
    )

    assert "Query-string redaction | Enabled | **Disabled**" in matrix
    assert "Repository source SHA in active deployment metadata | Not supplied | Not supplied" in matrix
    assert "neither remote migration ledger was queried" in matrix
    assert "The readback was read-only; no Worker upload" in matrix
    assert "A0 remains **EVIDENCE / ACCEPTANCE PENDING**" in matrix
    assert "1b91c6737565d9b83f1905e0fbfb0bbebc0631db" in matrix
    assert "WO-GOV-015" in matrix
    assert "https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_AI/blob/main/docs/audits/CLOUDFLARE_LIVE_READBACK_2026-11-29.md" in matrix
    assert "MR_SIAVASH_AI/blob/main/docs/audits/CLOUDFLARE_LIVE_READBACK_2026-11-29.md" in matrix
