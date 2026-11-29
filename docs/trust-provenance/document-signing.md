# Document and Content Signing

The initial signer creates a JSON sidecar next to the document. It records ecosystem, project, unique document ID, version, owner identity claim, source reference, file name, SHA-256 digest, Ed25519 algorithm, signer key ID and UTC creation time. The Ed25519 signature covers canonical JSON serialization of the complete payload.

Example:

```powershell
mrhub-provenance sign --artifact .\release-notes.pdf --private-key "$HOME/.mrsiavash/keys/provenance-ed25519.pem" --output .\release-notes.pdf.provenance.json --project MR_SIAVASH_HUB_AI --document-id DOC-2026-0001 --version 1.0.0 --source-reference "git:main@FULL_COMMIT_SHA"
mrhub-provenance verify --artifact .\release-notes.pdf --signature .\release-notes.pdf.provenance.json --public-key "$HOME/.mrsiavash/keys/provenance-ed25519.pub.pem"
```

The `verify` operation checks the artifact digest, public-key fingerprint and Ed25519 signature. A modified file or a different public key is rejected. Preserve the original sidecar and the public key used for verification.

Do not interpret `OWNER_IDENTITY` as independently verified identity. The key's identity binding must be owner-approved in a separate trusted register. Do not interpret a valid signature as proof of authorship, copyright title, licensing permission, factual accuracy or safety.

The sidecar format is intentionally separate from the user's human-readable document header. A printed text header is an attribution statement, SHA-256 is a content digest, and Ed25519 is a cryptographic signature. They are not interchangeable.
