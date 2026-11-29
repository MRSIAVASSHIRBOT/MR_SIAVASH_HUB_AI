#!/usr/bin/env python3
"""Validate the repository-backed X0–X23 ownership and X1 contract registries."""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OWNERSHIP_PATH = ROOT / "contracts/registry/v1/phase-ownership.json"
CATALOG_PATH = ROOT / "contracts/registry/v1/contract-catalog.json"
PROJECTS = {"MR_SIAVASH_HUB_AI", "MR_SIAVASH_EL_AI", "MR_SIAVASH_EL_AGENT", "MR_SIAVASH_AI"}
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
PHASE_RE = re.compile(r"^X(?:[0-9]|1[0-9]|2[0-3])$")

class RegistryValidationError(ValueError):
    """Raised when registry metadata violates its contract."""

def require(condition: bool, message: str) -> None:
    if not condition:
        raise RegistryValidationError(message)

def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RegistryValidationError(f"{path}: cannot read valid JSON: {exc}") from exc
    require(isinstance(value, dict), f"{path}: root must be an object")
    return value

def validate_acyclic(phases: dict[str, dict[str, Any]]) -> None:
    visiting: set[str] = set()
    visited: set[str] = set()
    def visit(phase_id: str) -> None:
        if phase_id in visiting:
            raise RegistryValidationError(f"dependency cycle detected at {phase_id}")
        if phase_id in visited:
            return
        visiting.add(phase_id)
        for dependency in phases[phase_id]["dependencies"]:
            visit(dependency)
        visiting.remove(phase_id)
        visited.add(phase_id)
    for phase_id in phases:
        visit(phase_id)

def validate_ownership(registry: dict[str, Any]) -> None:
    require(registry.get("registry_id") == "mr-siavash.shared-infrastructure.phase-ownership", "unexpected ownership registry_id")
    require(registry.get("authority") == "MR_SIAVASH_HUB_AI", "HUB must own the registry authority")
    products = registry.get("products")
    require(isinstance(products, list) and len(products) == len(PROJECTS) and set(products) == PROJECTS, "products must be exactly the four unique ADR-0051 repositories")
    raw = registry.get("phases")
    require(isinstance(raw, list) and len(raw) == 24, "exactly 24 X phases are required")
    phases: dict[str, dict[str, Any]] = {}
    for phase in raw:
        require(isinstance(phase, dict), "each phase must be an object")
        phase_id = phase.get("phase_id")
        require(isinstance(phase_id, str) and PHASE_RE.fullmatch(phase_id), f"invalid phase_id: {phase_id!r}")
        require(phase_id not in phases, f"duplicate phase_id: {phase_id}")
        require(bool(phase.get("title")), f"{phase_id}: title is required")
        require(phase.get("accountable_owner") in PROJECTS, f"{phase_id}: owner must be an active product")
        deps = phase.get("dependencies")
        require(isinstance(deps, list), f"{phase_id}: dependencies must be a list")
        require(len(deps) == len(set(deps)), f"{phase_id}: duplicate dependencies")
        phases[phase_id] = phase
    require(set(phases) == {f"X{i}" for i in range(24)}, "phase IDs must be exactly X0 through X23")
    for phase_id, phase in phases.items():
        for dependency in phase["dependencies"]:
            require(dependency in phases, f"{phase_id}: unknown dependency {dependency}")
            require(dependency != phase_id, f"{phase_id}: self-dependency is prohibited")
    validate_acyclic(phases)
    rules = registry.get("rules", {})
    require(rules.get("accountable_owner_count") == 1, "exactly one accountable owner is required")
    require(rules.get("dependencies_must_be_acyclic") is True, "acyclic dependency rule must be enabled")
    require(rules.get("participation_does_not_transfer_ownership") is True, "ownership boundary rule must be enabled")
    require(rules.get("phase_completion_requires_evidence") is True, "evidence-based completion rule must be enabled")

def validate_catalog(catalog: dict[str, Any]) -> None:
    require(catalog.get("registry_id") == "mr-siavash.shared-contracts.catalog", "unexpected contract registry_id")
    require(catalog.get("authority") == "MR_SIAVASH_HUB_AI", "HUB must own the contract catalogue")
    policy = catalog.get("revision_policy", {})
    require(policy.get("source_revisions") == "immutable_git_commit_sha", "contract sources must be commit-pinned")
    require(policy.get("unknown_versions") == "reject", "unknown contract versions must be rejected")
    require(policy.get("runtime_main_branch_fetch") == "prohibited", "runtime main-branch schema fetch must be prohibited")
    contracts = catalog.get("contracts")
    require(isinstance(contracts, list) and bool(contracts), "at least one contract entry is required")
    seen: set[str] = set()
    for contract in contracts:
        require(isinstance(contract, dict), "each contract entry must be an object")
        contract_id = contract.get("contract_id")
        require(isinstance(contract_id, str) and len(contract_id) >= 3, "contract_id is required")
        require(contract_id not in seen, f"duplicate contract_id: {contract_id}")
        seen.add(contract_id)
        require(bool(contract.get("version")), f"{contract_id}: version is required")
        require(contract.get("lifecycle") in {"proposed", "implemented", "approved", "deprecated", "retired"}, f"{contract_id}: invalid lifecycle")
        owner = contract.get("owner_project")
        require(owner in PROJECTS, f"{contract_id}: invalid owner_project")
        providers, consumers = contract.get("provider_projects"), contract.get("consumers")
        require(isinstance(providers, list) and bool(providers), f"{contract_id}: provider is required")
        require(isinstance(consumers, list), f"{contract_id}: consumers must be a list")
        for label, projects in (("provider", providers), ("consumer", consumers)):
            require(all(isinstance(project, str) and project in PROJECTS for project in projects), f"{contract_id}: unknown or invalid {label} project")
            require(len(projects) == len(set(projects)), f"{contract_id}: duplicate {label} project")
        require(owner in providers, f"{contract_id}: accountable owner must be a provider")
        require(contract.get("format") in {"json-manifest", "json-schema-2020-12", "openapi-3.1", "openapi-3.0"}, f"{contract_id}: unsupported format")
        source = contract.get("canonical_source", {})
        require(isinstance(source, dict), f"{contract_id}: canonical_source must be an object")
        repository = source.get("repository", "")
        require(repository == f"MRSIAVASSHIRBOT/{owner}", f"{contract_id}: canonical source must be in the accountable owner's repository")
        require(bool(source.get("path")) and not source["path"].startswith("/"), f"{contract_id}: source path must be repository-relative")
        require(bool(SHA_RE.fullmatch(source.get("revision", ""))), f"{contract_id}: source revision must be a full immutable commit SHA")
        require(bool(SHA_RE.fullmatch(source.get("blob_sha", ""))), f"{contract_id}: source blob must be pinned")
        require(bool(contract.get("compatibility")), f"{contract_id}: compatibility policy is required")
    gaps = catalog.get("coverage_gaps")
    require(isinstance(gaps, list), "coverage_gaps must be a list")
    gap_ids: set[str] = set()
    for gap in gaps:
        gap_id = gap.get("gap_id")
        require(isinstance(gap_id, str) and gap_id not in gap_ids, f"duplicate or invalid gap_id: {gap_id!r}")
        gap_ids.add(gap_id)
        require(gap.get("product") in PROJECTS and gap.get("owner") in PROJECTS, f"{gap_id}: gap owner/product must be active")
        require(gap.get("status") == "not_registered", f"{gap_id}: unsupported gap status")
        require(bool(gap.get("evidence_path")) and bool(gap.get("reason")), f"{gap_id}: evidence and reason are required")

def validate_files(ownership_path: Path = OWNERSHIP_PATH, catalog_path: Path = CATALOG_PATH) -> None:
    validate_ownership(load_json(ownership_path))
    validate_catalog(load_json(catalog_path))

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ownership", type=Path, default=OWNERSHIP_PATH)
    parser.add_argument("--catalog", type=Path, default=CATALOG_PATH)
    args = parser.parse_args()
    try:
        validate_files(args.ownership, args.catalog)
    except RegistryValidationError as exc:
        print(f"Registry validation failed: {exc}", file=sys.stderr)
        return 1
    print("Shared registry validation passed: 24 unique phases, acyclic dependencies, pinned contract sources.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
