"""Read-only source-tree inventory for dependency and asset provenance.

The report is discovery evidence only. It never grants approval or makes a
license-compatibility/legal-compliance determination.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".git", ".venv", "venv", "env", "node_modules", ".gradle", "build",
    "dist", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".tox", ".next", ".cache",
}
ASSET_TYPES = {
    ".png": "image", ".jpg": "image", ".jpeg": "image", ".gif": "image",
    ".webp": "image", ".svg": "image", ".ico": "image",
    ".mp4": "video", ".mov": "video", ".webm": "video", ".mkv": "video",
    ".mp3": "audio", ".wav": "audio", ".ogg": "audio", ".flac": "audio",
    ".ttf": "font", ".otf": "font", ".woff": "font", ".woff2": "font",
    ".onnx": "model", ".safetensors": "model", ".pt": "model",
    ".pth": "model", ".gguf": "model", ".tflite": "model",
    ".csv": "dataset", ".tsv": "dataset", ".jsonl": "dataset",
    ".parquet": "dataset", ".feather": "dataset", ".arrow": "dataset",
}
LOCK_NAMES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "gradle.lockfile"}


class InventoryError(Exception):
    """Expected inventory input/output error."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as exc:
        raise InventoryError(f"Cannot hash '{path}': {exc}") from exc
    return digest.hexdigest()


def _walk(root: Path):
    # Prune excluded directories before descent; filtering yielded paths alone
    # would still traverse huge node_modules, .git and build trees.
    # os.walk silently skips unreadable directories unless onerror is supplied;
    # an incomplete provenance inventory must fail rather than look complete.
    def raise_walk_error(error: OSError) -> None:
        failed_path = error.filename or root
        raise InventoryError(
            f"Cannot traverse source tree at '{failed_path}': {error}"
        ) from error

    for current, directories, filenames in os.walk(
        root,
        topdown=True,
        onerror=raise_walk_error,
        followlinks=False,
    ):
        current_path = Path(current)
        directories[:] = sorted(
            name for name in directories
            if name not in SKIP_DIRS and not (current_path / name).is_symlink()
        )
        for filename in sorted(filenames):
            path = current_path / filename
            if not path.is_symlink() and path.is_file():
                yield path

def _package_lock(path: Path) -> list[dict[str, Any]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise InventoryError(f"Invalid npm package lock '{path}': {exc}") from exc
    found: dict[tuple[str, str], dict[str, Any]] = {}
    if not isinstance(data, dict):
        raise InventoryError(f"npm package lock must contain a JSON object: {path}")
    packages = data.get("packages", {})
    if isinstance(packages, dict):
        for lock_path, item in packages.items():
            if not lock_path or not isinstance(item, dict):
                continue
            if not lock_path.startswith("node_modules/"):
                continue
            name = item.get("name")
            if not name:
                tail = lock_path.rsplit("node_modules/", 1)[-1]
                name = tail
            version = item.get("version")
            if isinstance(name, str) and isinstance(version, str) and version:
                key = (name, version)
                found[key] = {
                    "ecosystem": "npm",
                    "name": name,
                    "version": version,
                    "license_metadata": item.get("license"),
                    "source_lockfile": path.as_posix(),
                    "review_status": "NOT_REVIEWED",
                }
    if not found and isinstance(data.get("dependencies"), dict):
        def visit(dependencies: dict[str, Any]):
            for name, item in dependencies.items():
                if not isinstance(item, dict):
                    continue
                version = item.get("version")
                if isinstance(version, str) and version:
                    found[(name, version)] = {
                        "ecosystem": "npm",
                        "name": name,
                        "version": version,
                        "license_metadata": item.get("license"),
                        "source_lockfile": path.as_posix(),
                        "review_status": "NOT_REVIEWED",
                    }
                children = item.get("dependencies")
                if isinstance(children, dict):
                    visit(children)
        visit(data["dependencies"])
    return [found[key] for key in sorted(found)]


def _gradle_lock(path: Path) -> list[dict[str, Any]]:
    result = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        raise InventoryError(f"Cannot read Gradle lockfile '{path}': {exc}") from exc
    for number, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        coordinate = line.split("=", 1)[0].strip()
        parts = coordinate.split(":")
        if len(parts) < 3 or not all(parts[:3]):
            continue
        group, name, version = parts[:3]
        result.append({
            "ecosystem": "gradle",
            "group": group,
            "name": name,
            "version": version,
            "coordinate": f"{group}:{name}:{version}",
            "source_lockfile": path.as_posix(),
            "source_line": number,
            "license_metadata": None,
            "review_status": "NOT_REVIEWED",
        })
    return result


def build_source_inventory(root: Path, *, max_hash_bytes: int = 50 * 1024 * 1024) -> dict[str, Any]:
    """Inventory recognized lockfiles and selected static/model/data assets."""
    root = root.expanduser().resolve()
    if not root.is_dir():
        raise InventoryError(f"Source root is not a directory: {root}")
    if max_hash_bytes < 0:
        raise InventoryError("max_hash_bytes must be zero or greater")

    dependencies: list[dict[str, Any]] = []
    assets: list[dict[str, Any]] = []
    detected_unparsed: list[str] = []
    detected_lockfiles: list[str] = []

    for path in _walk(root):
        relative = path.relative_to(root).as_posix()
        if path.name in LOCK_NAMES:
            detected_lockfiles.append(relative)
            if path.name == "package-lock.json":
                dependencies.extend(_package_lock(path))
            elif path.name == "gradle.lockfile":
                dependencies.extend(_gradle_lock(path))
            else:
                detected_unparsed.append(relative)
        asset_type = ASSET_TYPES.get(path.suffix.lower())
        if asset_type:
            try:
                size = path.stat().st_size
            except OSError as exc:
                raise InventoryError(f"Cannot stat asset '{path}': {exc}") from exc
            record = {
                "path": relative,
                "asset_type": asset_type,
                "size_bytes": size,
                "review_status": "NOT_REVIEWED",
            }
            if size <= max_hash_bytes:
                record["sha256"] = _sha256(path)
                record["hash_status"] = "HASHED"
            else:
                record["sha256"] = None
                record["hash_status"] = "SKIPPED_SIZE_LIMIT"
            assets.append(record)

    dependencies.sort(key=lambda item: (
        item["ecosystem"], item.get("group", ""), item["name"], item["version"],
        item["source_lockfile"],
    ))
    assets.sort(key=lambda item: item["path"])
    counts: dict[str, int] = {}
    for item in dependencies:
        key = item["ecosystem"]
        counts[key] = counts.get(key, 0) + 1
    asset_counts: dict[str, int] = {}
    for item in assets:
        key = item["asset_type"]
        asset_counts[key] = asset_counts.get(key, 0) + 1

    return {
        "schema_version": "1.0",
        "inventory_id": "MR-SIAVASH-SOURCE-INVENTORY",
        "generated_at": datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "source_root_name": root.name,
        "inventory_scope": (
            "recognized npm package-lock.json and Gradle gradle.lockfile dependencies "
            "plus selected static, model and dataset file extensions"
        ),
        "legal_assessment": False,
        "dependency_counts_by_ecosystem": counts,
        "asset_counts_by_type": asset_counts,
        "detected_lockfiles": sorted(detected_lockfiles),
        "unparsed_lockfiles": sorted(detected_unparsed),
        "dependencies": dependencies,
        "assets": assets,
        "limitations": [
            ("Every dependency and asset defaults to NOT_REVIEWED; "
             "metadata is not license approval."),
            "yarn.lock and pnpm-lock.yaml are detected but not parsed by this version.",
            ("Python installed-distribution inventory remains a separate command and "
             "must be run in the target build environment."),
            ("Gradle lockfiles do not contain authoritative license data; dependency "
             "coordinates require separate license research."),
            ("Assets above max_hash_bytes are recorded without a digest and must be "
             "hashed in a suitable controlled process."),
            "Files outside the recognized extensions and lockfile formats are not represented.",
            "This report is discovery evidence, not a legal opinion or proof of ownership.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mrhub-source-inventory",
        description=(
            "Create a read-only dependency and asset inventory; "
            "no legal approval is inferred."
        ),
    )
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-hash-bytes", type=int, default=50 * 1024 * 1024)
    args = parser.parse_args(argv)
    try:
        report = build_source_inventory(args.root, max_hash_bytes=args.max_hash_bytes)
        output = args.output.expanduser()
        try:
            output.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise InventoryError(f"Cannot create inventory directory '{output.parent}': {exc}") from exc
        try:
            with output.open("x", encoding="utf-8", newline="\n") as stream:
                json.dump(report, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
        except FileExistsError as exc:
            raise InventoryError(f"Refusing to overwrite existing inventory: {output}") from exc
        except OSError as exc:
            raise InventoryError(f"Cannot write inventory '{output}': {exc}") from exc
        print(json.dumps({
            "written": True,
            "output": str(output),
            "dependencies": len(report["dependencies"]),
            "assets": len(report["assets"]),
            "legal_assessment": False,
        }))
        return 0
    except InventoryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
