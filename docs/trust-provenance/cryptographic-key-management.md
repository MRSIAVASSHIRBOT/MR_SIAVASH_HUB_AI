# Cryptographic Key Management Standard

## Key roles

- **Artifact signing key:** Ed25519 private key used only to sign provenance sidecars for approved documents and release artifacts.
- **Public verification key:** distributed public key used to check signatures. Its key ID is SHA-256 of the raw Ed25519 public key.
- **Git commit signing key:** separately managed by Git/GitHub; do not reuse the artifact-signing private key.
- **CI attestation identity:** ephemeral OIDC/Sigstore identity issued to the authorized workflow; it is not the same as the owner's long-lived Ed25519 key.

## Requirements

1. Generate the key on a trusted owner-controlled device. The CLI encrypts the PKCS#8 private key using a passphrase and creates the private file with owner-only permissions where supported.
2. Keep private keys, passphrases, recovery codes and backups outside Git, CI logs, issue comments, public artifacts and chat messages. Never put a private signing key into Actions secrets when Sigstore/OIDC attestation is sufficient.
3. Keep a protected offline backup. Test restoration in an isolated environment. The public key may be distributed, but the key-to-owner identity binding needs explicit owner approval and a dated record.
4. Limit signing access to the owner-approved release workflow. Separate development/test keys from production/official keys.
5. On suspected compromise, stop new signing, revoke/mark the key ID compromised in the registry, issue a replacement key, preserve old evidence, and record the effective compromise window. Do not delete historical signatures.
6. Rotate keys on compromise, loss of confidence, personnel/access change, or a documented periodic review. A signature remains evidence of a key operation, not a legal ownership statement.
7. Do not sign a file whose source, third-party content, reviewer or intended publication scope is unknown.

## CLI behavior

`mrhub-provenance keygen` refuses to overwrite existing files, prompts for a 12-character-minimum passphrase twice, writes the encrypted private key and public key, and reports a public-key fingerprint. File permissions are best-effort on Windows and POSIX; use OS account controls or hardware-backed storage for stronger custody.

The initial CLI does not implement online key revocation, HSM integration, hardware-token support, timestamp authority, multi-signature approval or secure key escrow. These remain explicit future controls.
