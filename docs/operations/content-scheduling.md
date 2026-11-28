# Durable content scheduling (v2)

This capability now includes authenticated owner-scoped schedule records for approved Instagram and Telegram drafts plus the pull-driven v2 dispatcher described in [content-scheduling-dispatcher.md](content-scheduling-dispatcher.md).

## API

- `POST /content/drafts/{draft_id}/schedule` with `{"scheduled_at":"<timezone-aware ISO-8601 timestamp>"}`
- `GET /content/schedules?status=scheduled&limit=50`
- `POST /content/schedules/{schedule_id}/cancel`

Only approved drafts can be scheduled, the scheduled time must be in the future, and generic drafts are rejected. A draft can have only one active schedule. Schedule rows capture the approved draft version and content hash so later delivery can detect stale approvals. Records are owner-scoped and audit events contain reason codes and IDs, not post bodies.

## Important runtime boundary

**A scheduled record is not a published post.** The separate pull-driven dispatcher is integrated into `WorkerEngine`; each explicit `run_once()` processes at most one due content schedule and application startup does not start a background publishing loop. Provider adapters are registered only when their complete credentials are configured. Without an adapter, the schedule fails closed with `provider_not_configured`. Before any external call, the dispatcher rechecks approval, version and content hash. Unknown external outcomes are quarantined and must not be retried blindly because that could duplicate a post.

## Delivery states reserved in the schema

- `scheduled`: waiting for a due-schedule dispatcher.
- `publishing`: claimed for a delivery attempt.
- `published`: provider confirmed success.
- `failed`: known failure.
- `unknown_outcome`: the provider may have accepted the post, but confirmation was lost; requires reconciliation before retry.
- `cancelled`: cancelled before a delivery claim.

Migration 14 introduced the durable scheduling schema. Released migration definitions are immutable; future schema changes require a new additive migration.
