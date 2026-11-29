import pytest

from mrhub.infrastructure.database import TaskRepository
from mrhub.security.regional_policy_store import (
    JurisdictionPolicyDraft,
    RegionalPolicyDraft,
    RegionalPolicyStore,
)


def draft(*, version: str = "v1", jurisdiction_id: str = "AZ") -> RegionalPolicyDraft:
    return RegionalPolicyDraft(
        region_id="region-west",
        policy_version=version,
        jurisdictions=(
            JurisdictionPolicyDraft(
                jurisdiction_id=jurisdiction_id,
                allowed_purposes=("public-content-summary",),
                allowed_data_classifications=("public",),
                allowed_providers=("local-provider",),
                allowed_models=("safe-model-v1",),
                max_retention_days=30,
                delete_on_expiry=True,
                allowed_storage_regions=("region-west",),
                allowed_processing_regions=("region-west",),
                cross_border_transfer_allowed=False,
                allowed_transfer_jurisdictions=(),
                obligation_evidence_refs=("evidence:privacy-review-1",),
            ),
        ),
    )


@pytest.fixture
def store(tmp_path):
    database_path = tmp_path / "regional-policy.sqlite3"
    repository = TaskRepository(database_path)
    repository.initialize()
    repository.create_auth_user("owner-1", "owner-one", "salt", "hash")
    repository.create_auth_user("owner-2", "owner-two", "salt", "hash")
    return RegionalPolicyStore(database_path)


def test_create_persists_immutable_owner_scoped_jurisdiction_draft(store):
    record = store.create("owner-1", draft())

    assert record["owner_user_id"] == "owner-1"
    assert record["region_id"] == "region-west"
    assert record["policy_version"] == "v1"
    assert record["status"] == "draft"
    assert len(record["policy_fingerprint"]) == 64
    assert record["jurisdictions"][0]["jurisdiction_id"] == "AZ"
    assert record["jurisdictions"][0]["retention_policy"] == {
        "max_retention_days": 30,
        "delete_on_expiry": True,
    }
    assert record["jurisdictions"][0]["residency_policy"] == {
        "allowed_storage_regions": ["region-west"],
        "allowed_processing_regions": ["region-west"],
        "cross_border_transfer_allowed": False,
        "allowed_transfer_jurisdictions": [],
    }
    assert store.get(record["profile_id"], owner_user_id="owner-2") is None
    assert store.get(record["profile_id"], owner_user_id="owner-1") == record


def test_list_is_owner_scoped_and_limit_is_bounded(store):
    first = store.create("owner-1", draft())
    store.create("owner-2", draft())

    records = store.list(owner_user_id="owner-1", limit=1000)

    assert [item["profile_id"] for item in records] == [first["profile_id"]]
    assert store.list(owner_user_id="owner-2")[0]["owner_user_id"] == "owner-2"


def test_policy_versions_are_unique_per_owner_and_region(store):
    store.create("owner-1", draft())

    with pytest.raises(ValueError, match="version already exists"):
        store.create("owner-1", draft())


def test_distinct_versions_are_immutable_snapshots(store):
    first = store.create("owner-1", draft(version="v1"))
    second = store.create("owner-1", draft(version="v2"))

    assert first["profile_id"] != second["profile_id"]
    assert first["policy_fingerprint"] != second["policy_fingerprint"]
    assert {item["policy_version"] for item in store.list(owner_user_id="owner-1")} == {
        "v1",
        "v2",
    }


def test_empty_allow_lists_are_preserved_as_deny_all(store):
    empty = RegionalPolicyDraft(
        region_id="region-west",
        policy_version="v1",
        jurisdictions=(JurisdictionPolicyDraft(jurisdiction_id="AZ"),),
    )
    record = store.create("owner-1", empty)

    controls = record["jurisdictions"][0]
    assert controls["allowed_purposes"] == []
    assert controls["allowed_data_classifications"] == []
    assert controls["allowed_providers"] == []
    assert controls["allowed_models"] == []


def test_duplicate_jurisdictions_and_duplicate_allowlist_entries_are_rejected():
    with pytest.raises(ValueError, match="repeat a jurisdiction"):
        RegionalPolicyDraft(
            region_id="region-west",
            policy_version="v1",
            jurisdictions=(
                JurisdictionPolicyDraft(jurisdiction_id="AZ"),
                JurisdictionPolicyDraft(jurisdiction_id="AZ"),
            ),
        )

    with pytest.raises(ValueError, match="unique, nonblank"):
        JurisdictionPolicyDraft(
            jurisdiction_id="AZ",
            allowed_purposes=("summary", "summary"),
        )


def test_retention_bounds_are_enforced():
    with pytest.raises(ValueError):
        JurisdictionPolicyDraft(jurisdiction_id="AZ", max_retention_days=0)
    with pytest.raises(ValueError):
        JurisdictionPolicyDraft(jurisdiction_id="AZ", max_retention_days=36501)


def test_drafts_never_become_approved_during_creation(store):
    record = store.create("owner-1", draft())

    assert record["status"] == "draft"
    assert store.get(record["profile_id"], owner_user_id="owner-1")["status"] == "draft"



def test_policy_identifiers_and_cross_border_flags_are_validated():
    with pytest.raises(ValueError, match="Invalid identifier"):
        JurisdictionPolicyDraft(
            jurisdiction_id="AZ",
            allowed_purposes=("not a purpose id",),
        )

    with pytest.raises(ValueError, match="Transfer jurisdictions"):
        JurisdictionPolicyDraft(
            jurisdiction_id="AZ",
            cross_border_transfer_allowed=False,
            allowed_transfer_jurisdictions=("EU",),
        )
