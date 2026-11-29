import json
from email.message import Message
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from mrhub import trust_provenance as tp


def _keys(tmp_path: Path):
    private = Ed25519PrivateKey.generate()
    private_path = tmp_path / "private.pem"
    public_path = tmp_path / "public.pem"
    private_path.write_bytes(private.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ))
    public_path.write_bytes(private.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ))
    return private_path, public_path


def _sign(monkeypatch, artifact, private_path, envelope_path):
    monkeypatch.setattr(tp.getpass, "getpass", lambda _prompt: "test-passphrase")
    original = tp.serialization.load_pem_private_key
    monkeypatch.setattr(
        tp.serialization, "load_pem_private_key",
        lambda data, password=None: original(data, password=None),
    )
    return tp.sign_artifact(
        artifact, private_path, envelope_path,
        project="MR_SIAVASH_HUB_AI", document_id="DOC-TEST-001",
        version="1.0.0", source_reference="git:main@abc123",
    )


def test_sign_and_verify_round_trip(tmp_path, monkeypatch):
    artifact = tmp_path / "policy.md"
    artifact.write_text("first version", encoding="utf-8")
    private, public = _keys(tmp_path)
    envelope = tmp_path / "policy.md.provenance.json"
    signed = _sign(monkeypatch, artifact, private, envelope)
    assert signed["payload"]["artifact_sha256"] == tp._sha256_file(artifact)
    assert tp.verify_artifact(artifact, envelope, public)["verified"] is True


def test_verification_rejects_artifact_tampering(tmp_path, monkeypatch):
    artifact = tmp_path / "artifact.bin"
    artifact.write_bytes(b"original")
    private, public = _keys(tmp_path)
    envelope = tmp_path / "artifact.provenance.json"
    _sign(monkeypatch, artifact, private, envelope)
    artifact.write_bytes(b"modified")
    with pytest.raises(tp.ProvenanceError, match="SHA-256 mismatch"):
        tp.verify_artifact(artifact, envelope, public)


def test_verification_rejects_wrong_public_key(tmp_path, monkeypatch):
    artifact = tmp_path / "artifact.bin"
    artifact.write_bytes(b"original")
    private, _ = _keys(tmp_path)
    wrong_key = Ed25519PrivateKey.generate().public_key()
    wrong_public = tmp_path / "wrong-public.pem"
    wrong_public.write_bytes(wrong_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ))
    envelope = tmp_path / "artifact.provenance.json"
    _sign(monkeypatch, artifact, private, envelope)
    with pytest.raises(tp.ProvenanceError, match="fingerprint"):
        tp.verify_artifact(artifact, envelope, wrong_public)


def test_signature_sidecar_never_overwrites(tmp_path, monkeypatch):
    artifact = tmp_path / "artifact.bin"
    artifact.write_bytes(b"original")
    private, _ = _keys(tmp_path)
    envelope = tmp_path / "artifact.provenance.json"
    envelope.write_text("keep", encoding="utf-8")
    with pytest.raises(tp.ProvenanceError, match="overwrite"):
        _sign(monkeypatch, artifact, private, envelope)
    assert envelope.read_text(encoding="utf-8") == "keep"


def test_license_inventory_requires_exact_review_and_is_not_legal_advice(tmp_path, monkeypatch):
    policy = tmp_path / "policy.json"
    policy.write_text(json.dumps({"policy_status": "OWNER_REVIEW_REQUIRED", "reviews": []}), encoding="utf-8")
    fake_metadata = Message()
    fake_metadata["Name"] = "Example_Lib"
    fake_metadata["License"] = "MIT"
    fake_metadata["Classifier"] = "License :: OSI Approved :: MIT License"
    fake_dist = type("Dist", (), {"metadata": fake_metadata, "version": "1.2.3"})()
    monkeypatch.setattr(tp.metadata, "distributions", lambda: [fake_dist])
    report = tp.build_license_inventory(policy)
    assert report["legal_assessment"] is False
    assert report["distributions"][0]["review_status"] == "NOT_REVIEWED"
    policy.write_text(json.dumps({"reviews": [{
        "name": "example-lib", "version": "1.2.3", "status": "APPROVED",
        "reviewer": "owner", "review_date": "2026-11-29",
        "decision": "reviewed", "evidence": "record-1",
    }]}), encoding="utf-8")
    report = tp.build_license_inventory(policy)
    assert report["distributions"][0]["review_status"] == "APPROVED"


def test_package_name_normalization_matches_pep503_separators():
    names = ["Example_Lib", "example.lib", "EXAMPLE---LIB", "example.._lib"]
    normalized = {tp._normalize_name(name) for name in names}
    assert normalized == {"example-lib"}

def test_approved_license_record_requires_reviewer_and_evidence(tmp_path, monkeypatch):
    policy = tmp_path / "policy.json"
    policy.write_text(json.dumps({"reviews": [{
        "name": "demo", "version": "1.0", "status": "APPROVED",
    }]}), encoding="utf-8")
    monkeypatch.setattr(tp.metadata, "distributions", list)
    with pytest.raises(tp.ProvenanceError, match="requires reviewer"):
        tp.build_license_inventory(policy)


def test_keygen_writes_encrypted_private_key_and_refuses_overwrite(tmp_path, monkeypatch):
    values = iter(["long-test-passphrase", "long-test-passphrase"])
    monkeypatch.setattr(tp.getpass, "getpass", lambda _prompt: next(values))
    private = tmp_path / "key.pem"
    public = tmp_path / "key.pub.pem"
    key_id = tp.generate_keypair(private, public)
    assert len(key_id) == 64
    assert private.stat().st_mode & 0o077 == 0
    with pytest.raises(ValueError):
        serialization.load_pem_private_key(private.read_bytes(), password=b"wrong-passphrase")
    with pytest.raises(tp.ProvenanceError, match="overwrite"):
        tp._write_new_file(private, b"replacement")


def test_verification_rejects_undeclared_envelope_payload_and_signature_fields(
    tmp_path, monkeypatch
):
    artifact = tmp_path / "artifact.bin"
    artifact.write_bytes(b"original")
    private, public = _keys(tmp_path)
    envelope = tmp_path / "artifact.provenance.json"
    _sign(monkeypatch, artifact, private, envelope)

    original = json.loads(envelope.read_text(encoding="utf-8"))
    extra_top_level = {**original, "untrusted_metadata": "not in schema"}
    envelope.write_text(json.dumps(extra_top_level), encoding="utf-8")
    with pytest.raises(tp.ProvenanceError, match="Unsupported provenance envelope fields"):
        tp.verify_artifact(artifact, envelope, public)

    extra_payload = json.loads(json.dumps(original))
    extra_payload["payload"]["untrusted_metadata"] = "not in schema"
    envelope.write_text(json.dumps(extra_payload), encoding="utf-8")
    with pytest.raises(tp.ProvenanceError, match="Unsupported provenance payload fields"):
        tp.verify_artifact(artifact, envelope, public)

    extra_signature = json.loads(json.dumps(original))
    extra_signature["signature"]["algorithm_override"] = "none"
    envelope.write_text(json.dumps(extra_signature), encoding="utf-8")
    with pytest.raises(tp.ProvenanceError, match="Unsupported signature fields"):
        tp.verify_artifact(artifact, envelope, public)


def test_verification_rejects_malformed_signed_payload(tmp_path, monkeypatch):
    artifact = tmp_path / "artifact.bin"
    artifact.write_bytes(b"original")
    private, public = _keys(tmp_path)
    envelope = tmp_path / "artifact.provenance.json"
    _sign(monkeypatch, artifact, private, envelope)
    data = json.loads(envelope.read_text(encoding="utf-8"))
    data["payload"].pop("source_reference")
    envelope.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(tp.ProvenanceError, match="missing required fields"):
        tp.verify_artifact(artifact, envelope, public)
