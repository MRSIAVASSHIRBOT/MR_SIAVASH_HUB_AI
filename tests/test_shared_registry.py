"""Tests for the repository-backed shared registries."""
import copy
import importlib.util
import json
import jsonschema
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("validate_shared_registry", ROOT / "scripts/validate_shared_registry.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)

def load_registry(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

def test_checked_in_registries_are_valid():
    MODULE.validate_files()

def test_ownership_registry_has_exactly_24_unique_phases():
    registry = load_registry("contracts/registry/v1/phase-ownership.json")
    MODULE.validate_ownership(registry)
    assert len({phase["phase_id"] for phase in registry["phases"]}) == 24
    assert all(phase["accountable_owner"] for phase in registry["phases"])

def test_duplicate_phase_is_rejected():
    registry = load_registry("contracts/registry/v1/phase-ownership.json")
    registry["phases"][1]["phase_id"] = registry["phases"][0]["phase_id"]
    try:
        MODULE.validate_ownership(registry)
    except MODULE.RegistryValidationError as exc:
        assert "duplicate phase_id" in str(exc)
    else:
        raise AssertionError("duplicate phase ID was accepted")

def test_dependency_cycle_is_rejected():
    registry = load_registry("contracts/registry/v1/phase-ownership.json")
    phases = {phase["phase_id"]: phase for phase in registry["phases"]}
    phases["X0"]["dependencies"] = ["X1"]
    try:
        MODULE.validate_ownership(registry)
    except MODULE.RegistryValidationError as exc:
        assert "cycle" in str(exc)
    else:
        raise AssertionError("dependency cycle was accepted")

def test_unpinned_contract_revision_is_rejected():
    catalog = load_registry("contracts/registry/v1/contract-catalog.json")
    catalog["contracts"][0]["canonical_source"]["revision"] = "main"
    try:
        MODULE.validate_catalog(catalog)
    except MODULE.RegistryValidationError as exc:
        assert "immutable commit SHA" in str(exc)
    else:
        raise AssertionError("mutable branch reference was accepted")

def test_contract_source_must_belong_to_accountable_owner():
    catalog = load_registry("contracts/registry/v1/contract-catalog.json")
    catalog["contracts"][0]["canonical_source"]["repository"] = "MRSIAVASSHIRBOT/MR_SIAVASH_EL_AI"
    try:
        MODULE.validate_catalog(catalog)
    except MODULE.RegistryValidationError as exc:
        assert "accountable owner's repository" in str(exc)
    else:
        raise AssertionError("contract source outside its accountable owner's repository was accepted")

def test_duplicate_contract_id_is_rejected():
    catalog = load_registry("contracts/registry/v1/contract-catalog.json")
    catalog["contracts"].append(copy.deepcopy(catalog["contracts"][0]))
    try:
        MODULE.validate_catalog(catalog)
    except MODULE.RegistryValidationError as exc:
        assert "duplicate contract_id" in str(exc)
    else:
        raise AssertionError("duplicate contract ID was accepted")

def test_json_schemas_are_valid_and_accept_the_checked_in_registries():
    ownership_schema = load_registry("contracts/registry/v1/phase-ownership.schema.json")
    catalog_schema = load_registry("contracts/registry/v1/contract-catalog.schema.json")
    ownership = load_registry("contracts/registry/v1/phase-ownership.json")
    catalog = load_registry("contracts/registry/v1/contract-catalog.json")
    jsonschema.Draft202012Validator.check_schema(ownership_schema)
    jsonschema.Draft202012Validator.check_schema(catalog_schema)
    jsonschema.validate(ownership, ownership_schema)
    jsonschema.validate(catalog, catalog_schema)
