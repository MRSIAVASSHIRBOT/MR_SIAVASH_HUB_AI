import hashlib
import json

import pytest

from mrhub import source_inventory as inventory


def test_npm_package_lock_v3_records_exact_versions_and_defaults_to_unreviewed(tmp_path):
    lock = tmp_path / "package-lock.json"
    lock.write_text(json.dumps({
        "lockfileVersion": 3,
        "packages": {
            "": {"name": "sample-app", "version": "1.0.0"},
            "node_modules/example-lib": {
                "name": "example-lib", "version": "2.3.4", "license": "MIT"
            },
            "node_modules/@scope/widget": {
                "version": "5.6.7", "license": {"type": "Apache-2.0"}
            },
        },
    }), encoding="utf-8")

    records = inventory._package_lock(lock)
    assert [(item["name"], item["version"]) for item in records] == [
        ("@scope/widget", "5.6.7"),
        ("example-lib", "2.3.4"),
    ]
    assert all(item["review_status"] == "NOT_REVIEWED" for item in records)


def test_npm_legacy_dependency_tree_is_supported(tmp_path):
    lock = tmp_path / "package-lock.json"
    lock.write_text(json.dumps({
        "lockfileVersion": 1,
        "dependencies": {
            "parent": {
                "version": "1.0.0",
                "dependencies": {"child": {"version": "2.0.0", "license": "ISC"}},
            }
        },
    }), encoding="utf-8")
    records = inventory._package_lock(lock)
    assert {item["name"] for item in records} == {"parent", "child"}


def test_gradle_lockfile_parses_coordinates_and_ignores_comments(tmp_path):
    lock = tmp_path / "gradle.lockfile"
    lock.write_text(
        "# generated lock state\norg.example:codec:1.2.3=runtimeClasspath\n",
        encoding="utf-8",
    )
    records = inventory._gradle_lock(lock)
    assert len(records) == 1
    assert records[0]["coordinate"] == "org.example:codec:1.2.3"
    assert records[0]["review_status"] == "NOT_REVIEWED"


def test_source_inventory_hashes_assets_and_detects_unparsed_lockfiles(tmp_path):
    (tmp_path / "package-lock.json").write_text(json.dumps({
        "lockfileVersion": 3,
        "packages": {"node_modules/pkg": {"name": "pkg", "version": "1.0.0"}},
    }), encoding="utf-8")
    (tmp_path / "gradle.lockfile").write_text(
        "org.example:lib:2.0=runtimeClasspath\n", encoding="utf-8"
    )
    (tmp_path / "yarn.lock").write_text("# yarn lock v1\n", encoding="utf-8")
    (tmp_path / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")
    image = tmp_path / "logo.png"
    image.write_bytes(b"sample-image-bytes")

    report = inventory.build_source_inventory(tmp_path)
    assert report["legal_assessment"] is False
    assert report["dependency_counts_by_ecosystem"] == {"gradle": 1, "npm": 1}
    assert report["unparsed_lockfiles"] == ["pnpm-lock.yaml", "yarn.lock"]
    assert report["assets"][0]["sha256"] == hashlib.sha256(b"sample-image-bytes").hexdigest()
    assert report["assets"][0]["hash_status"] == "HASHED"


def test_inventory_prunes_node_modules_and_git_directories(tmp_path):
    (tmp_path / "node_modules" / "nested").mkdir(parents=True)
    (tmp_path / ".git" / "objects").mkdir(parents=True)
    (tmp_path / "node_modules" / "nested" / "hidden.png").write_bytes(b"not inventoried")
    (tmp_path / ".git" / "objects" / "hidden.png").write_bytes(b"not inventoried")
    (tmp_path / "public.png").write_bytes(b"visible")

    report = inventory.build_source_inventory(tmp_path)
    assert [item["path"] for item in report["assets"]] == ["public.png"]


def test_large_asset_is_recorded_without_claiming_a_digest(tmp_path):
    asset = tmp_path / "weights.safetensors"
    asset.write_bytes(b"0123456789")
    report = inventory.build_source_inventory(tmp_path, max_hash_bytes=4)
    assert report["assets"][0]["sha256"] is None
    assert report["assets"][0]["hash_status"] == "SKIPPED_SIZE_LIMIT"


def test_invalid_root_and_negative_hash_limit_are_rejected(tmp_path):
    with pytest.raises(inventory.InventoryError, match="not a directory"):
        inventory.build_source_inventory(tmp_path / "missing")
    with pytest.raises(inventory.InventoryError, match="zero or greater"):
        inventory.build_source_inventory(tmp_path, max_hash_bytes=-1)


def test_cli_refuses_to_overwrite_existing_report(tmp_path):
    output = tmp_path / "inventory.json"
    output.write_text("preserve", encoding="utf-8")
    result = inventory.main(["--root", str(tmp_path), "--output", str(output)])
    assert result == 2
    assert output.read_text(encoding="utf-8") == "preserve"

def test_npm_parser_rejects_non_object_json(tmp_path):
    lock = tmp_path / "package-lock.json"
    lock.write_text("[]", encoding="utf-8")
    with pytest.raises(inventory.InventoryError, match="JSON object"):
        inventory._package_lock(lock)



def test_inventory_fails_closed_when_directory_traversal_errors(tmp_path, monkeypatch):
    def failing_walk(root, topdown=True, onerror=None, followlinks=False):
        assert root == tmp_path
        assert topdown is True
        assert followlinks is False
        assert onerror is not None
        onerror(PermissionError(13, "permission denied", str(tmp_path / "private")))
        return iter(())

    monkeypatch.setattr(inventory.os, "walk", failing_walk)

    with pytest.raises(inventory.InventoryError, match="Cannot traverse source tree"):
        list(inventory._walk(tmp_path))
