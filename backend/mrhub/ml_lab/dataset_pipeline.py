"""Offline, bounded JSONL dataset inspection for ML3.

The inspector reads a dataset once, computes a content digest and structural quality
signals, and emits metadata only. It never uploads, copies, modifies, or persists records.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import stat
import sys
from collections import Counter
from pathlib import Path
from typing import Any


DEFAULT_MAX_BYTES = 512 * 1024 * 1024
DEFAULT_MAX_RECORD_BYTES = 1024 * 1024
DEFAULT_MAX_RECORDS = 100_000
DEFAULT_MAX_FIELDS = 4_096
DEFAULT_MAX_REQUIRED_FIELDS = 256


class DatasetInspectionError(ValueError):
    """Raised when a dataset violates the bounded JSONL inspection contract."""


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DatasetInspectionError("record contains a duplicate JSON object key")
        result[key] = value
    return result


def _reject_non_finite(value: str) -> None:
    raise DatasetInspectionError("record contains a non-finite JSON number")


def _value_type(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "unknown"


def inspect_jsonl(
    source: str | Path,
    *,
    required_fields: tuple[str, ...] = (),
    max_bytes: int = DEFAULT_MAX_BYTES,
    max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES,
    max_records: int = DEFAULT_MAX_RECORDS,
) -> dict[str, object]:
    """Inspect UTF-8 JSONL without retaining or returning record contents."""
    path = Path(source).expanduser()
    if path.is_symlink():
        raise DatasetInspectionError("symbolic links are not accepted")
    try:
        before = path.stat()
    except OSError as exc:
        raise DatasetInspectionError("dataset file cannot be accessed") from exc
    if not stat.S_ISREG(before.st_mode):
        raise DatasetInspectionError("dataset source must be a regular file")
    limits = (max_bytes, max_record_bytes, max_records)
    if any(not isinstance(limit, int) or isinstance(limit, bool) for limit in limits):
        raise DatasetInspectionError("inspection limits must be integers")
    if min(limits) < 1:
        raise DatasetInspectionError("inspection limits must be positive")
    if before.st_size > max_bytes:
        raise DatasetInspectionError(f"dataset exceeds the {max_bytes}-byte limit")
    if max_bytes > DEFAULT_MAX_BYTES or max_record_bytes > DEFAULT_MAX_RECORD_BYTES:
        raise DatasetInspectionError("inspection byte limits cannot exceed the built-in safety caps")
    if max_records > DEFAULT_MAX_RECORDS:
        raise DatasetInspectionError("record limit cannot exceed the built-in safety cap")
    if len(required_fields) > DEFAULT_MAX_REQUIRED_FIELDS:
        raise DatasetInspectionError(
            f"required field count cannot exceed {DEFAULT_MAX_REQUIRED_FIELDS}"
        )
    if not isinstance(required_fields, (tuple, list)) or any(
        not isinstance(field, str) or not field or len(field) > 128
        for field in required_fields
    ):
        raise DatasetInspectionError("required fields must be a list or tuple of 1-128 character names")
    if len(set(required_fields)) != len(required_fields):
        raise DatasetInspectionError("required field names must be unique")

    digest = hashlib.sha256()
    schema: dict[str, set[str]] = {}
    seen_record_hashes: set[bytes] = set()
    duplicate_records = 0
    record_count = 0
    byte_count = 0
    missing_required: Counter[str] = Counter()

    try:
        with path.open("rb") as stream:
            line_number = 0
            while raw_line := stream.readline(max_record_bytes + 1):
                line_number += 1
                byte_count += len(raw_line)
                if byte_count > max_bytes:
                    raise DatasetInspectionError(f"dataset exceeds the {max_bytes}-byte limit")
                digest.update(raw_line)
                if len(raw_line) > max_record_bytes:
                    raise DatasetInspectionError(
                        f"record at line {line_number} exceeds the {max_record_bytes}-byte limit"
                    )
                if not raw_line.strip():
                    raise DatasetInspectionError(f"blank line at line {line_number}")
                record_count += 1
                if record_count > max_records:
                    raise DatasetInspectionError(f"dataset exceeds the {max_records}-record limit")
                try:
                    text = raw_line.decode("utf-8", errors="strict")
                    record = json.loads(
                        text,
                        object_pairs_hook=_reject_duplicate_keys,
                        parse_constant=_reject_non_finite,
                    )
                except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
                    raise DatasetInspectionError(
                        f"invalid or excessively nested JSON at line {line_number}"
                    ) from exc
                if not isinstance(record, dict) or not record:
                    raise DatasetInspectionError(
                        f"record at line {line_number} must be a non-empty JSON object"
                    )
                record_digest = hashlib.sha256(raw_line.rstrip(b"\r\n")).digest()
                if record_digest in seen_record_hashes:
                    duplicate_records += 1
                else:
                    seen_record_hashes.add(record_digest)
                keys = set(record)
                for field in required_fields:
                    if field not in keys:
                        missing_required[field] += 1
                for key, value in record.items():
                    if not isinstance(key, str) or not key or len(key) > 128:
                        raise DatasetInspectionError(
                            f"record at line {line_number} has an invalid field name"
                        )
                    if key not in schema and len(schema) >= DEFAULT_MAX_FIELDS:
                        raise DatasetInspectionError(
                            f"dataset exceeds the {DEFAULT_MAX_FIELDS}-field schema limit"
                        )
                    schema.setdefault(key, set()).add(_value_type(value))
    except OSError as exc:
        raise DatasetInspectionError("dataset could not be read completely") from exc

    try:
        after = path.stat()
    except OSError as exc:
        raise DatasetInspectionError("dataset changed or disappeared during inspection") from exc
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (
        after.st_size,
        after.st_mtime_ns,
        after.st_ino,
    ):
        raise DatasetInspectionError("dataset changed while it was being inspected")
    if byte_count != before.st_size:
        raise DatasetInspectionError("dataset size changed during inspection")
    if record_count == 0:
        raise DatasetInspectionError("dataset contains no records")

    missing = dict(sorted(missing_required.items()))
    type_conflicts = sorted(field for field, kinds in schema.items() if len(kinds) > 1)
    quality_passed = duplicate_records == 0 and not missing and not type_conflicts
    return {
        "format": "jsonl",
        "content_sha256": digest.hexdigest(),
        "record_count": record_count,
        "byte_count": byte_count,
        "duplicate_record_count": duplicate_records,
        "field_count": len(schema),
        "fields": sorted(schema),
        "field_types": {key: sorted(value) for key, value in sorted(schema.items())},
        "missing_required_field_counts": missing,
        "field_type_conflicts": type_conflicts,
        "quality_status": "passed" if quality_passed else "needs_review",
        "raw_records_persisted": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Inspect a JSONL dataset locally; only structural metadata is emitted."
    )
    parser.add_argument("dataset", type=Path, help="Path to a UTF-8 JSONL file")
    parser.add_argument(
        "--required-field", action="append", default=[], help="Required JSON object field (repeatable)"
    )
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    parser.add_argument("--max-record-bytes", type=int, default=DEFAULT_MAX_RECORD_BYTES)
    parser.add_argument("--max-records", type=int, default=DEFAULT_MAX_RECORDS)
    args = parser.parse_args(argv)
    try:
        report = inspect_jsonl(
            args.dataset,
            required_fields=tuple(args.required_field),
            max_bytes=args.max_bytes,
            max_record_bytes=args.max_record_bytes,
            max_records=args.max_records,
        )
    except DatasetInspectionError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
