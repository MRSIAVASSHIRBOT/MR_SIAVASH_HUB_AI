# Website Gateway public-query connector

Status: opt-in implementation; Preview end-to-end acceptance is still required.

## Trust boundary

The connector is outbound-only. The local HUB never opens a public listener for this integration and the Cloudflare Gateway never calls the HUB API.

The only accepted scope is \`public_assistant:process\`. The connector receives a public question, explicit consent, and up to five public-context strings. It does not call private memory, files, owner conversations, tasks, approvals, registered tools, devices, or private knowledge repositories. The supplied text and context are untrusted input.

Processing requires a local Ollama endpoint on loopback. If the local provider is not configured or cannot be constructed, the connector reports itself as \`offline\` and the Gateway leaves requests on the public fallback path.

## Configuration

Keep the connector disabled until the matching Gateway Preview deployment and public-site consent UI are available.

Set these variables in the local HUB environment only:

- \`MRH_WEBSITE_GATEWAY_CONNECTOR_ENABLED=false\` initially; set to \`true\` only for an owner-approved Preview test.
- \`MRH_WEBSITE_GATEWAY_BASE_URL=https://<preview-gateway-origin>\`
- \`MRH_WEBSITE_GATEWAY_SITE_ORIGIN=https://<preview-site-origin>\`
- \`MRH_WEBSITE_GATEWAY_ENVIRONMENT=preview\`
- \`MRH_WEBSITE_GATEWAY_KEY_PASSPHRASE\`: a locally generated secret with at least 32 characters. Do not put it in source control, the public website, Cloudflare variables, Telegram, or chat messages.
- \`MRH_WEBSITE_GATEWAY_POLL_INTERVAL_SECONDS=5\`
- \`MRH_WEBSITE_GATEWAY_HEARTBEAT_INTERVAL_SECONDS=30\`
- \`MRH_LOCAL_INFERENCE_ENABLED=true\`
- \`MRH_LOCAL_INFERENCE_MODEL=<an-installed-local-Ollama-model>\`
- \`MRH_LOCAL_INFERENCE_BASE_URL=http://127.0.0.1:11434\`

The connector validates the Ollama URL as HTTP loopback only. Public or LAN model endpoints are rejected.

## Pairing

1. Start HUB with the connector disabled and verify its local health check.
2. Call the owner-authenticated \`POST /integrations/website-gateway/prepare\`. The response contains a connector UUID and public Ed25519 key. The private key is persisted only in encrypted form in the local HUB database.
3. Through the Cloudflare Access-protected Gateway administrator surface, create a five-minute challenge:
   \`POST /v1/admin/hub-connectors/challenges\` with \`connector_id\`, the exact HTTPS \`site_origin\`, and \`requested_scopes: ["public_assistant:process"]\`.
4. Send the returned challenge fields to the owner-authenticated HUB \`POST /integrations/website-gateway/pair\`. HUB verifies the challenge envelope and signs proof-of-possession locally, then sends the exchange request outbound to the Gateway.
5. Verify \`GET /integrations/website-gateway/status\`. The Gateway administrator list should show the same connector, Preview environment, exact origin, and one public-only scope.
6. Only after the public-site consent UI and fallback behavior have passed Preview tests should the opt-in connector flag be enabled for that Preview instance.

A challenge is single-use and expires after five minutes. The private key never leaves HUB. The connector signs each heartbeat, pull, completion, and self-revocation request with Ed25519 and a fresh timestamp/nonce.

## Request lifecycle and privacy

- The Gateway accepts only an explicit \`consent.public_query_processing: true\` request from the exact allowed site origin.
- A request expires after 90 seconds. Poll credentials expire after 120 seconds; the Gateway stores only their SHA-256 hash.
- HUB pulls at most five requests in a batch and receives a 60-second lease. It never receives owner identity, private data, tools, or device capabilities.
- Local inference is bounded to 40 seconds and uses a prompt that treats request/context as untrusted data. No sources are fabricated; the connector returns an empty source list unless a future public-source implementation is separately reviewed.
- A completion is encrypted locally before submission so a retry does not regenerate a different response for the same request.
- Gateway audit records contain metadata only, not request text, responses, private keys, poll credentials, lease tokens, or signatures.
- The public poll credential is delivered in a request-specific HTTP header, not a URL or browser storage.

## Revocation

Call the owner-authenticated HUB \`POST /integrations/website-gateway/revoke\`. HUB sends a signed self-revocation request to the Gateway, then erases its encrypted private key and pending encrypted completions locally. Confirm that the Gateway reports the connector as revoked.

## Acceptance gates

Do not enable the connector in Production until all of these are evidenced:

- Gateway and HUB Preview migrations/CI pass.
- The public website has an explicit consent explanation, request/poll implementation, timeout behavior, and fallback to its existing public assistant.
- Pairing, wrong-origin rejection, challenge expiry/replay, signature/nonce replay, lease expiry/retry, completion idempotency, and revocation tests pass.
- HUB remains loopback-only and no cross-project database access or public tunnel is introduced.
- The public UI and API never send private HUB context.
