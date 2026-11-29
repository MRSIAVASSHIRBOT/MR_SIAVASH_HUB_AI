# Telegram personal Todo API

The paired Telegram integration exposes a personal Todo list backed by the canonical Hub `tasks` table.

## Endpoints

- `POST /integrations/telegram/todos` creates an owner-private Todo.
- `GET /integrations/telegram/todos?limit=20&status=queued` lists the exact paired client's Todo records.
- `POST /integrations/telegram/todos/{todo_id}/complete` marks an open Todo as completed.
- `POST /integrations/telegram/todos/{todo_id}/cancel` cancels an open Todo.

Creation accepts a title (stored as the task description), a priority (`low`, `normal`, `high`, `urgent`) and an optional timezone-aware deadline. The Telegram client sends an `Idempotency-Key`; retries of the same request return the original task, while reusing the key with different content returns HTTP 409.

## Scopes

- `tasks:create`: create a Todo.
- `tasks:read`: list Todos.
- `tasks:manage`: complete or cancel a Todo.

These scopes are independent. The owner must explicitly grant them to the paired Telegram client.

## Worker behavior

Todo records use the existing `tasks` table with task type `personal.todo`. The Worker claim query explicitly excludes this type, so Todo entries remain personal records and are never sent to executable task handlers. Completing an item changes its state from `queued` to `succeeded`; cancellation changes it to `cancelled`. Both are compare-and-set transitions and emit audit events.

A deadline is stored and shown as scheduling metadata only. This API does not yet schedule time-based Telegram notifications or interpret natural-language reminders.
