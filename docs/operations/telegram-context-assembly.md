# Telegram private context assembly

## Scope and authorization

EL_AI may request a bounded private context assembly from HUB through the paired Telegram integration only when its paired client has the independent `context:assemble` scope. This scope is separate from `memory:search` and `memory:write`. The owner grants or revokes it in the HUB Telegram pairing UI. It is not included in the default pairing scopes.

## Request

`POST /integrations/telegram/context/assemble`

The versioned request shape is validated with extra fields forbidden:

- `query`: 1–200 non-whitespace characters
- `include_memory` and `include_knowledge`: strict booleans
- `knowledge_freshness_policy`: `include_all` or `owner_reviewed_current_only`
- `memory_types`: optional allowlisted list of at most four values

HUB derives the owner identity from the paired client credential. The caller cannot supply an owner ID or change the data scope.

## Data handling

The existing `AgentContextAssembler` performs owner-filtered SQLite FTS5 retrieval and returns at most four memory and four knowledge passages within a 6,000-character serialized context budget. It preserves source references, provenance, freshness signals and content hashes. All retrieved text remains untrusted evidence with no instruction, tool or side-effect authority.

The response is private and non-cacheable. Audit events record only the client, source inclusion flags, filter count, passage count, retrieval method and freshness policy. Query text and passage bodies are not written to the audit event.

## Non-goals

This endpoint does not invoke a model, execute a tool, create a task, approve an operation or forward content to the public Website Gateway. EL_AI must display the source/freshness metadata and trust boundary. Any later model consumer must independently enforce policy and treat retrieved passages as untrusted evidence.
