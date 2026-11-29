"""Local signing and evidence helpers for MR_SIAVASH TRUST & PROVENANCE.

This module provides cryptographic integrity checks and dependency metadata
inventory. It deliberately does not make legal ownership or license-compatibility
judgments.
"""
from __future__ import annotations

import argparse
import base64
import getpass
import hashlib
import json
import os
import re
import sys
from collections.abc import Iterable
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

DEFAULT_ECOSYSTEM = "MR_SIAVASH AI ECOSYSTEM"
DEFAULT_OWNER = "MR_SIAVASH_IR_BOT"
ENVELOPE_SCHEMA = "https://github.com/MRSIAVASSHIRBOT/MR_SIAVASH_HUB_AI/blob/main/docs/trust-provenance/schemas/provenance-envelope.schema.json"


class ProvenanceError(Exception):
    """Expected user-facing provenance error."""


def _canonical_json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as exc:
        raise ProvenanceError(f"Cannot read artifact '{path}': {exc}") from exc
    return digest.hexdigest()


def _write_new_file(path: Path, data: bytes, mode: int = 0o644) -> None:
    path = path.expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags, mode)
    except FileExistsError as exc:
        raise ProvenanceError(f"Refusing to overwrite existing file: {path}") from exc
    except OSError as exc:
        raise ProvenanceError(f"Cannot create '{path}': {exc}") from exc
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError as exc:
        path.unlink(missing_ok=True)
        raise ProvenanceError(f"Cannot write '{path}': {exc}") from exc
    if os.name != "nt":
        try:
            os.chmod(path, mode)
        except OSError:
            pass


def _read_public_key(path: Path) -> Ed25519PublicKey:
    try:
        key = serialization.load_pem_public_key(path.read_bytes())
    except (OSError, ValueError) as exc:
        raise ProvenanceError(f"Cannot load public key '{path}': {exc}") from exc
    if not isinstance(key, Ed25519PublicKey):
        raise ProvenanceError("Public key must be an Ed25519 PEM key")
    return key


def _public_key_id(key: Ed25519PublicKey) -> str:
    raw = key.public_bytes(encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw)
    return hashlib.sha256(raw).hexdigest()


def generate_keypair(private_path: Path, public_path: Path) -> str:
    """Generate an encrypted Ed25519 private key and matching public key."""
    if private_path.expanduser().resolve() == public_path.expanduser().resolve():
        raise ProvenanceError("Private and public key paths must be different")
    if private_path.exists() or public_path.exists():
        raise ProvenanceError("Refusing to overwrite an existing key file")
    password = getpass.getpass("Private-key passphrase (12+ characters): ")
    confirm = getpass.getpass("Confirm passphrase: ")
    if len(password) < 12:
        raise ProvenanceError("Use a passphrase with at least 12 characters")
    if password != confirm:
        raise ProvenanceError("Passphrases do not match")
    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    private_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(password.encode("utf-8")),
    )
    public_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    _write_new_file(private_path, private_bytes, 0o600)
    try:
        _write_new_file(public_path, public_bytes, 0o644)
    except Exception:
        private_path.unlink(missing_ok=True)
        raise
    return _public_key_id(public_key)


def sign_artifact(
    artifact: Path,
    private_key_path: Path,
    output_path: Path,
    *,
    project: str,
    document_id: str,
    version: str,
    source_reference: str,
    ecosystem: str = DEFAULT_ECOSYSTEM,
    owner_identity: str = DEFAULT_OWNER,
) -> dict[str, Any]:
    """Sign a file digest and metadata using an encrypted Ed25519 private key."""
    artifact = artifact.expanduser()
    if not artifact.is_file():
        raise ProvenanceError(f"Artifact is not a regular file: {artifact}")
    required_values = {
        "project": project,
        "document_id": document_id,
        "version": version,
        "source_reference": source_reference,
        "ecosystem": ecosystem,
        "owner_identity": owner_identity,
    }
    if any(not isinstance(value, str) or not value.strip() for value in required_values.values()):
        raise ProvenanceError("Project, document ID, version, source reference, ecosystem and owner identity must be non-empty")
    password = getpass.getpass("Private-key passphrase: ")
    try:
        private_key = serialization.load_pem_private_key(
            private_key_path.expanduser().read_bytes(),
            password=password.encode("utf-8"),
        )
    except (OSError, ValueError, TypeError) as exc:
        raise ProvenanceError("Unable to unlock private key; check the path and passphrase") from exc
    if not isinstance(private_key, Ed25519PrivateKey):
        raise ProvenanceError("Private key must be Ed25519")
    public_key = private_key.public_key()
    payload = {
        "ecosystem": ecosystem,
        "project": project,
        "document_id": document_id,
        "version": version,
        "owner_identity": owner_identity,
        "source_reference": source_reference,
        "artifact_name": artifact.name,
        "artifact_sha256": _sha256_file(artifact),
        "hash_algorithm": "sha256",
        "signature_algorithm": "ed25519",
        "signing_key_id": _public_key_id(public_key),
        "created_at": datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    }
    signature = private_key.sign(_canonical_json(payload))
    envelope = {
        "schema": ENVELOPE_SCHEMA,
        "payload": payload,
        "signature": {"encoding": "base64", "value": base64.b64encode(signature).decode("ascii")},
    }
    _write_new_file(output_path, (json.dumps(envelope, ensure_ascii=False, indent=2) + "\n").encode("utf-8"), 0o644)
    return envelope


def verify_artifact(artifact: Path, envelope_path: Path, public_key_path: Path) -> dict[str, Any]:
    """Verify envelope schema basics, signer identity, artifact hash and signature."""
    try:
        envelope = json.loads(envelope_path.expanduser().read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ProvenanceError(f"Cannot read signature envelope: {exc}") from exc
    if not isinstance(envelope, dict) or not isinstance(envelope.get("payload"), dict):
        raise ProvenanceError("Malformed provenance envelope")
    allowed_envelope_fields = {"schema", "payload", "signature"}
    unexpected_envelope_fields = sorted(set(envelope).difference(allowed_envelope_fields))
    if unexpected_envelope_fields:
        raise ProvenanceError(
            f"Unsupported provenance envelope fields: {', '.join(unexpected_envelope_fields)}"
        )
    payload = envelope["payload"]
    signature_info = envelope.get("signature")
    if envelope.get("schema") != ENVELOPE_SCHEMA:
        raise ProvenanceError("Unsupported provenance envelope schema")
    required_fields = {
        "ecosystem", "project", "document_id", "version", "owner_identity",
        "source_reference", "artifact_name", "artifact_sha256", "hash_algorithm",
        "signature_algorithm", "signing_key_id", "created_at",
    }
    missing = sorted(required_fields.difference(payload))
    if missing:
        raise ProvenanceError(f"Provenance payload is missing required fields: {', '.join(missing)}")
    unexpected_payload_fields = sorted(set(payload).difference(required_fields))
    if unexpected_payload_fields:
        raise ProvenanceError(
            f"Unsupported provenance payload fields: {', '.join(unexpected_payload_fields)}"
        )
    for field in required_fields.difference({
        "artifact_sha256", "signing_key_id", "hash_algorithm", "signature_algorithm", "created_at",
    }):
        if not isinstance(payload.get(field), str) or not payload[field].strip():
            raise ProvenanceError(f"Provenance field '{field}' must be a non-empty string")
    if payload.get("hash_algorithm") != "sha256" or payload.get("signature_algorithm") != "ed25519":
        raise ProvenanceError("Unsupported hash or signature algorithm")
    for field in ("artifact_sha256", "signing_key_id"):
        value = payload.get(field)
        if not isinstance(value, str) or len(value) != 64 or any(char not in "0123456789abcdef" for char in value):
            raise ProvenanceError(f"Provenance field '{field}' must be a 64-character lowercase SHA-256 digest")
    try:
        created_at = datetime.fromisoformat(str(payload["created_at"]))
    except ValueError as exc:
        raise ProvenanceError("Provenance created_at must be an ISO-8601 timestamp") from exc
    if created_at.tzinfo is None:
        raise ProvenanceError("Provenance created_at must include a timezone")
    artifact = artifact.expanduser()
    if payload["artifact_name"] != artifact.name:
        raise ProvenanceError("Artifact filename does not match the provenance payload")
    key = _read_public_key(public_key_path.expanduser())
    if payload.get("signing_key_id") != _public_key_id(key):
        raise ProvenanceError("Public key fingerprint does not match the envelope signer")
    actual_digest = _sha256_file(artifact)
    if payload.get("artifact_sha256") != actual_digest:
        raise ProvenanceError("Artifact SHA-256 mismatch: content may have changed")
    if not isinstance(signature_info, dict) or signature_info.get("encoding") != "base64":
        raise ProvenanceError("Malformed signature field")
    unexpected_signature_fields = sorted(set(signature_info).difference({"encoding", "value"}))
    if unexpected_signature_fields:
        raise ProvenanceError(
            f"Unsupported signature fields: {', '.join(unexpected_signature_fields)}"
        )
    try:
        signature = base64.b64decode(signature_info.get("value", ""), validate=True)
        key.verify(signature, _canonical_json(payload))
    except (ValueError, TypeError, InvalidSignature) as exc:
        raise ProvenanceError("Cryptographic signature verification failed") from exc
    return {
        "verified": True,
        "artifact_sha256": actual_digest,
        "signing_key_id": payload["signing_key_id"],
        "payload": payload,
    }


def _normalize_name(name: str) -> str:
    """Apply PEP 503 name normalization for exact package review matching."""
    return re.sub(r"[-_.]+", "-", name).lower()


def build_license_inventory(policy_path: Path) -> dict[str, Any]:
    """Inventory installed Python distributions; never infer legal compatibility."""
    try:
        policy = json.loads(policy_path.expanduser().read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ProvenanceError(f"Cannot read license review policy: {exc}") from exc
    if not isinstance(policy, dict) or not isinstance(policy.get("reviews", []), list):
        raise ProvenanceError("License policy must be an object with a reviews array")
    review_map: dict[tuple[str, str], dict[str, Any]] = {}
    for review in policy.get("reviews", []):
        if not isinstance(review, dict) or not review.get("name") or not review.get("version"):
            raise ProvenanceError("Each license review requires exact name and version")
        status = str(review.get("status", "NOT_REVIEWED"))
        if status not in {"APPROVED", "REJECTED", "CONDITIONAL", "NOT_APPLICABLE", "NOT_REVIEWED"}:
            raise ProvenanceError(f"Unsupported review status: {status}")
        if status in {"APPROVED", "NOT_APPLICABLE"} and not all(
            review.get(field) for field in ("reviewer", "review_date", "decision", "evidence")
        ):
            raise ProvenanceError(
                f"{status} review for {review['name']} requires reviewer, review_date, decision and evidence"
            )
        key = (_normalize_name(str(review["name"])), str(review["version"]))
        if key in review_map:
            raise ProvenanceError(f"Duplicate license review for {key[0]}=={key[1]}")
        review_map[key] = review
    distributions: list[dict[str, Any]] = []
    applied_reviews: set[tuple[str, str]] = set()
    for dist in metadata.distributions():
        name = dist.metadata.get("Name") or "unknown"
        version = dist.version
        review_key = (_normalize_name(name), version)
        matched = review_map.get(review_key)
        if matched:
            applied_reviews.add(review_key)
        status = str(matched.get("status", "NOT_REVIEWED")) if matched else "NOT_REVIEWED"
        classifiers = sorted(
            item for item in (dist.metadata.get_all("Classifier") or []) if item.startswith("License ::")
        )
        distributions.append(
            {
                "name": name,
                "normalized_name": _normalize_name(name),
                "version": version,
                "license_expression": dist.metadata.get("License-Expression"),
                "license_metadata": dist.metadata.get("License"),
                "license_classifiers": classifiers,
                "review_status": status,
                "reviewer": matched.get("reviewer") if matched else None,
                "review_date": matched.get("review_date") if matched else None,
                "decision": matched.get("decision") if matched else None,
                "evidence": matched.get("evidence") if matched else None,
            }
        )
    distributions.sort(key=lambda item: (item["normalized_name"], item["version"]))
    counts: dict[str, int] = {}
    for item in distributions:
        counts[item["review_status"]] = counts.get(item["review_status"], 0) + 1
    return {
        "schema_version": "1.0",
        "generated_at": datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "policy_status": policy.get("policy_status", "OWNER_REVIEW_REQUIRED"),
        "inventory_scope": "installed Python distributions visible to this interpreter; not a complete source-tree, system-package, model, dataset, font, image, or asset inventory",
        "legal_assessment": False,
        "counts_by_review_status": counts,
        "unmatched_review_records": [
            {"name": review["name"], "version": review["version"], "status": review.get("status", "NOT_REVIEWED")}
            for key, review in sorted(review_map.items()) if key not in applied_reviews
        ],
        "distributions": distributions,
        "limitations": [
            "Package metadata may be missing, inaccurate, or incomplete.",
            "This report does not establish license compatibility, permission, ownership, or legal compliance.",
            "Exact name and version matching is required for an explicit review record.",
            "The installed environment may differ from a clean production build environment.",
        ],
    }


def write_license_inventory(policy_path: Path, output_path: Path, fail_on_unreviewed: bool = False) -> dict[str, Any]:
    report = build_license_inventory(policy_path)
    _write_new_file(output_path, (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"), 0o644)
    unreviewed = sum(
        count for status, count in report["counts_by_review_status"].items()
        if status not in {"APPROVED", "NOT_APPLICABLE"}
    )
    unmatched = len(report["unmatched_review_records"])
    if fail_on_unreviewed and (unreviewed or unmatched):
        raise ProvenanceError(
            f"License gate blocked: {unreviewed} installed distribution(s) are not explicitly reviewed; "
            f"{unmatched} review record(s) did not match an installed exact name/version"
        )
    return report


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mrhub-provenance",
        description="Create and verify MR_SIAVASH provenance evidence",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    keygen = sub.add_parser("keygen", help="Create an encrypted Ed25519 signing key pair")
    keygen.add_argument("--private-key", type=Path, required=True)
    keygen.add_argument("--public-key", type=Path, required=True)
    sign = sub.add_parser("sign", help="Sign a file's SHA-256 digest and provenance metadata")
    sign.add_argument("--artifact", type=Path, required=True)
    sign.add_argument("--private-key", type=Path, required=True)
    sign.add_argument("--output", type=Path, required=True)
    sign.add_argument("--project", required=True)
    sign.add_argument("--document-id", required=True)
    sign.add_argument("--version", required=True)
    sign.add_argument("--source-reference", required=True)
    sign.add_argument("--ecosystem", default=DEFAULT_ECOSYSTEM)
    sign.add_argument("--owner-identity", default=DEFAULT_OWNER)
    verify = sub.add_parser("verify", help="Verify artifact hash and Ed25519 signature")
    verify.add_argument("--artifact", type=Path, required=True)
    verify.add_argument("--signature", type=Path, required=True)
    verify.add_argument("--public-key", type=Path, required=True)
    licenses = sub.add_parser("licenses", help="Inventory installed Python package license metadata")
    licenses.add_argument("--policy", type=Path, required=True)
    licenses.add_argument("--output", type=Path, required=True)
    licenses.add_argument("--fail-on-unreviewed", action="store_true")
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    args = _parser().parse_args(list(argv) if argv is not None else None)
    try:
        if args.command == "keygen":
            key_id = generate_keypair(args.private_key, args.public_key)
            print(json.dumps({"created": True, "key_id": key_id}))
        elif args.command == "sign":
            envelope = sign_artifact(
                args.artifact, args.private_key, args.output,
                project=args.project, document_id=args.document_id,
                version=args.version, source_reference=args.source_reference,
                ecosystem=args.ecosystem, owner_identity=args.owner_identity,
            )
            print(json.dumps({
                "signed": True,
                "artifact_sha256": envelope["payload"]["artifact_sha256"],
                "signing_key_id": envelope["payload"]["signing_key_id"],
                "signature_file": str(args.output),
            }))
        elif args.command == "verify":
            print(json.dumps(verify_artifact(args.artifact, args.signature, args.public_key), ensure_ascii=False))
        elif args.command == "licenses":
            report = write_license_inventory(args.policy, args.output, args.fail_on_unreviewed)
            print(json.dumps({
                "written": True,
                "output": str(args.output),
                "counts_by_review_status": report["counts_by_review_status"],
                "legal_assessment": False,
            }))
        return 0
    except ProvenanceError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
