import sqlite3
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest

from mrhub.infrastructure.migrations import MIGRATIONS, MigrationError, SchemaMigrator


def connect(path):
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def test_fresh_database_applies_all_migrations_and_is_idempotent(tmp_path):
    connection = connect(tmp_path / "fresh.sqlite3")
    migrator = SchemaMigrator(connection)

    assert migrator.migrate() == [migration.version for migration in MIGRATIONS]
    assert migrator.migrate() == []
    versions = connection.execute(
        "SELECT version FROM schema_migrations ORDER BY version"
    ).fetchall()
    assert [row["version"] for row in versions] == [migration.version for migration in MIGRATIONS]
    worker_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(worker_executions)")
    }
    generation_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(video_generation_jobs)")
    }
    assert "cancellation_requested_at" in generation_columns
    device_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(personal_devices)")
    }
    assert {"runtime_state", "app_uptime_seconds", "last_task_id"} <= device_columns
    assert {
        "attempt_count", "recovered_at", "next_attempt_at",
        "lease_owner", "lease_expires_at", "heartbeat_at", "execution_token",
    } <= worker_columns
    assert {
        "workflow_runs", "workflow_steps", "workflow_step_attempts",
        "workflow_checkpoints", "idempotency_records", "agent_runs", "workflow_payloads", "capability_candidates",
        "memory_entries", "knowledge_sources", "knowledge_documents", "knowledge_chunks",
        "memory_entries_fts", "knowledge_chunks_fts", "content_drafts", "content_draft_versions", "content_assets",
        "content_publish_schedules", "media_file_cleanup", "media_asset_analysis_leases",
        "video_render_runs", "video_render_timeline_snapshots", "video_generation_reconciliation_limits",
        "tool_permission_grants",
        "kimi_request_events", "telegram_pairing_challenges", "telegram_clients",
        "telegram_access_tokens", "research_opportunities", "research_evidence",
        "research_discovery_requests", "research_discovery_provider_backoff",
        "resource_reply_configs", "research_sources", "video_scene_jobs", "personal_devices",
        "personal_device_tasks",
    } <= {
        row["name"]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )
    }
    kimi_request_columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(kimi_request_events)")
    }
    assert {"event_id", "owner_user_id", "requested_at"} <= kimi_request_columns
    assert connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'index' "
        "AND name = 'idx_kimi_request_events_owner_time'"
    ).fetchone() is not None
    assert connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'index' "
        "AND name = 'idx_audit_task_timeline'"
    ).fetchone() is not None
    render_history_index = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'index' "
        "AND name = 'idx_video_render_owner_history'"
    ).fetchone()
    assert render_history_index is not None
    assert (
        "owner_user_id, created_at DESC, render_id DESC"
        in render_history_index["sql"]
    )
    source_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(knowledge_sources)")
    }
    assert {"freshness_status", "freshness_checked_at", "freshness_checked_by"} <= source_columns
    draft_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(content_drafts)")
    }
    version_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(content_draft_versions)")
    }
    assert "media_asset_id" in draft_columns
    assert "media_asset_id" in version_columns

    workflow_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(workflow_runs)")
    }
    assert "owner_user_id" in workflow_columns
    cleanup_columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(media_file_cleanup)")
    }
    assert {
        "cleanup_id", "owner_user_id", "storage_key", "attempt_count",
        "created_at", "updated_at"
    } <= cleanup_columns
    # Cleanup intents must survive account deletion, so this table intentionally
    # has no cascading foreign key to auth_users.
    assert connection.execute(
        "PRAGMA foreign_key_list(media_file_cleanup)"
    ).fetchall() == []
    cleanup_index = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'index' "
        "AND name = 'idx_media_file_cleanup_owner_retry'"
    ).fetchone()
    assert cleanup_index is not None
    assert "owner_user_id, attempt_count, updated_at, created_at" in cleanup_index["sql"]
    connection.close()


def test_legacy_schema_is_upgraded_without_losing_rows(tmp_path):
    connection = connect(tmp_path / "legacy.sqlite3")
    connection.execute(
        """CREATE TABLE audit_events (
            event_id TEXT PRIMARY KEY,
            event_type TEXT NOT NULL,
            outcome TEXT NOT NULL,
            subject_type TEXT NOT NULL,
            subject_id TEXT,
            actor_type TEXT NOT NULL,
            created_at TEXT NOT NULL,
            metadata_json TEXT NOT NULL
        )"""
    )
    connection.execute(
        """INSERT INTO audit_events VALUES
        ('event-1', 'legacy.event', 'ok', 'task', 'task-1', 'system',
         '2026-01-01T00:00:00+00:00', '{}')"""
    )
    connection.commit()

    assert SchemaMigrator(connection).migrate() == [migration.version for migration in MIGRATIONS]
    row = connection.execute(
        "SELECT event_id, actor_id FROM audit_events WHERE event_id = 'event-1'"
    ).fetchone()
    assert row["event_id"] == "event-1"
    assert row["actor_id"] is None
    connection.close()


def test_v3_preserves_legacy_agent_workflow_rows(tmp_path):
    connection = connect(tmp_path / "legacy-workflow.sqlite3")
    connection.execute(
        """CREATE TABLE agent_workflows (
            workflow_id TEXT PRIMARY KEY,
            status TEXT NOT NULL,
            request_digest TEXT NOT NULL,
            plan_json TEXT NOT NULL,
            steps_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )"""
    )
    connection.execute(
        """INSERT INTO agent_workflows VALUES
        ('legacy-1', 'succeeded', 'digest', '{}', '[]',
         '2026-01-01T00:00:00+00:00', '2026-01-01T00:00:00+00:00')"""
    )
    connection.commit()

    SchemaMigrator(connection).migrate()

    row = connection.execute(
        "SELECT workflow_id, status FROM agent_workflows WHERE workflow_id = 'legacy-1'"
    ).fetchone()
    assert tuple(row) == ("legacy-1", "succeeded")
    assert connection.execute(
        "SELECT 1 FROM workflow_runs WHERE workflow_id = 'legacy-1'"
    ).fetchone() is None
    # Historical rows have no trustworthy owner identity. Migration must preserve
    # them without guessing an owner or making them visible to arbitrary users.
    columns = {
        item["name"] for item in connection.execute("PRAGMA table_info(agent_workflows)")
    }
    assert "owner_user_id" in columns
    assert connection.execute(
        "SELECT owner_user_id FROM agent_workflows WHERE workflow_id = 'legacy-1'"
    ).fetchone()["owner_user_id"] is None
    connection.close()


def test_migration_checksum_drift_fails_closed(tmp_path, monkeypatch):
    from mrhub.infrastructure import migrations

    connection = connect(tmp_path / "drift.sqlite3")
    SchemaMigrator(connection).migrate()
    original = migrations.MIGRATIONS
    changed = original[0].__class__.build(
        1, "core_schema", original[0].statements + ("CREATE TABLE drift_probe (id INTEGER)",)
    )
    monkeypatch.setattr(migrations, "MIGRATIONS", (changed, *original[1:]))

    with pytest.raises(MigrationError, match="checksum"):
        SchemaMigrator(connection).migrate()
    connection.close()


def test_failed_migration_rolls_back_schema_and_version(tmp_path, monkeypatch):
    from mrhub.infrastructure import migrations

    connection = connect(tmp_path / "rollback.sqlite3")
    original = migrations.MIGRATIONS
    broken = original[0].__class__.build(
        1,
        "broken_core",
        ("CREATE TABLE rollback_probe (id INTEGER)", "INVALID SQL"),
    )
    monkeypatch.setattr(migrations, "MIGRATIONS", (broken,))

    with pytest.raises(sqlite3.OperationalError):
        SchemaMigrator(connection).migrate()

    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='rollback_probe'"
    ).fetchone() is None
    assert connection.execute(
        "SELECT version FROM schema_migrations"
    ).fetchall() == []
    monkeypatch.setattr(migrations, "MIGRATIONS", original)
    connection.close()


def test_unknown_future_migration_version_fails_closed(tmp_path):
    connection = connect(tmp_path / "unknown-version.sqlite3")
    SchemaMigrator(connection).migrate()
    connection.execute(
        """INSERT INTO schema_migrations (version, name, checksum, applied_at)
        VALUES (99, 'future_schema', 'future-checksum', '2026-01-01T00:00:00+00:00')"""
    )
    connection.commit()

    with pytest.raises(MigrationError, match="unsupported migration versions"):
        SchemaMigrator(connection).migrate()
    connection.close()


def test_agent_repositories_delegate_schema_to_versioned_migrations(tmp_path):
    from mrhub.agents.repository import AgentRunRepository
    from mrhub.agents.workflow_repository import AgentWorkflowRepository

    database_path = tmp_path / "agent-repositories.sqlite3"
    AgentRunRepository(database_path).initialize()
    AgentWorkflowRepository(database_path).initialize()

    connection = connect(database_path)
    versions = connection.execute(
        "SELECT version FROM schema_migrations ORDER BY version"
    ).fetchall()
    assert [row["version"] for row in versions] == [migration.version for migration in MIGRATIONS]
    tables = {
        row["name"]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )
    }
    assert {"agent_runs", "agent_workflows"} <= tables
    agent_run_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(agent_runs)")
    }
    assert "owner_user_id" in agent_run_columns
    connection.close()


def test_v6_preserves_historical_agent_runs_as_unowned(tmp_path, monkeypatch):
    from mrhub.infrastructure import migrations

    connection = connect(tmp_path / "historical-agent-runs.sqlite3")
    original = migrations.MIGRATIONS
    monkeypatch.setattr(migrations, "MIGRATIONS", original[:5])
    SchemaMigrator(connection).migrate()
    connection.execute(
        """INSERT INTO agent_runs (
            run_id, request_digest, status, provider_name, model_name,
            plan_json, tool_names_json, executed_tool_count, error_code, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            "historical-run", "a" * 64, "succeeded", None, None,
            "{}", "[]", 0, None, "2026-01-01T00:00:00+00:00",
        ),
    )
    connection.commit()

    monkeypatch.setattr(migrations, "MIGRATIONS", original)
    SchemaMigrator(connection).migrate()

    row = connection.execute(
        "SELECT owner_user_id FROM agent_runs WHERE run_id = 'historical-run'"
    ).fetchone()
    assert row["owner_user_id"] is None
    connection.close()



def test_migrations_19_to_29_upgrade_an_existing_v18_database(tmp_path, monkeypatch):
    from mrhub.infrastructure import migrations

    connection = connect(tmp_path / "version-18.sqlite3")
    original = migrations.MIGRATIONS
    baseline = tuple(migration for migration in original if migration.version <= 18)
    pending = tuple(migration for migration in original if migration.version > 18)
    assert baseline and baseline[-1].version == 18
    assert pending and pending[0].version == 19

    monkeypatch.setattr(migrations, "MIGRATIONS", baseline)
    applied = SchemaMigrator(connection).migrate()

    assert applied == [migration.version for migration in baseline]
    assert connection.execute(
        "SELECT MAX(version) FROM schema_migrations"
    ).fetchone()[0] == 18
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name = 'media_file_cleanup'"
    ).fetchone() is None
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name = 'video_brand_profiles'"
    ).fetchone() is None

    monkeypatch.setattr(migrations, "MIGRATIONS", original)
    assert SchemaMigrator(connection).migrate() == [
        migration.version for migration in pending
    ]
    assert connection.execute(
        "SELECT MAX(version) FROM schema_migrations"
    ).fetchone()[0] == pending[-1].version
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name = 'media_file_cleanup'"
    ).fetchone() is not None
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'index' "
        "AND name = 'idx_media_file_cleanup_owner_retry'"
    ).fetchone() is not None
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name = 'video_brand_profiles'"
    ).fetchone() is not None
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name = 'video_analysis_runs'"
    ).fetchone() is not None
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name = 'video_analysis_payloads'"
    ).fetchone() is not None
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name = 'video_generation_jobs'"
    ).fetchone() is not None
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name = 'video_generation_payloads'"
    ).fetchone() is not None
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name = 'video_generation_idempotency'"
    ).fetchone() is not None
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name = 'media_asset_analysis_leases'"
    ).fetchone() is not None
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'index' "
        "AND name = 'idx_media_asset_analysis_leases_asset'"
    ).fetchone() is not None
    lease_foreign_keys = {
        row["table"]: row["on_delete"]
        for row in connection.execute(
            "PRAGMA foreign_key_list(media_asset_analysis_leases)"
        )
    }
    assert lease_foreign_keys == {
        "content_assets": "RESTRICT",
        "auth_users": "RESTRICT",
        "tasks": "RESTRICT",
    }
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name = 'video_timeline_drafts'"
    ).fetchone() is not None
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'index' "
        "AND name = 'idx_video_timeline_drafts_owner_updated'"
    ).fetchone() is not None
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name = 'video_generation_task_links'"
    ).fetchone() is not None
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'index' "
        "AND name = 'idx_video_generation_task_links_task'"
    ).fetchone() is not None
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name = 'video_render_runs'"
    ).fetchone() is not None
    render_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(video_render_runs)")
    }
    assert {
        "render_id", "task_id", "owner_user_id", "analysis_id",
        "output_asset_id", "output_storage_key", "status",
    } <= render_columns
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'index' "
        "AND name = 'idx_video_render_owner_created'"
    ).fetchone() is not None
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'index' "
        "AND name = 'idx_video_render_analysis'"
    ).fetchone() is not None
    render_snapshot_columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(video_render_runs)")
    }
    assert "snapshot_id" in render_snapshot_columns
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'index' "
        "AND name = 'idx_video_render_runs_snapshot'"
    ).fetchone() is not None
    render_snapshot_foreign_keys = {
        row["table"]: row["on_delete"]
        for row in connection.execute("PRAGMA foreign_key_list(video_render_runs)")
    }
    assert render_snapshot_foreign_keys["video_render_timeline_snapshots"] == "RESTRICT"
    draft_renderer_columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(video_timeline_drafts)")
    }
    assert {"renderer_timeline_json", "renderer_timeline_sha256"} <= draft_renderer_columns
    snapshot_columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(video_render_timeline_snapshots)")
    }
    assert {
        "snapshot_id", "owner_user_id", "analysis_id", "draft_id",
        "draft_version", "snapshot_version", "timeline_json",
        "timeline_sha256", "created_at",
    } <= snapshot_columns
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'trigger' "
        "AND name = 'trg_video_render_snapshots_immutable'"
    ).fetchone() is not None
    assert SchemaMigrator(connection).migrate() == []
    connection.close()




def test_v28_renderer_snapshot_schema_enforces_pair_and_retention_policy(tmp_path):
    connection = connect(tmp_path / "renderer-snapshot-schema.sqlite3")
    try:
        SchemaMigrator(connection).migrate()

        triggers = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'trigger'"
            )
        }
        assert "trg_video_timeline_draft_renderer_pair" in triggers
        assert "trg_video_timeline_draft_renderer_pair_insert" in triggers
        assert "trg_video_render_snapshots_immutable" in triggers

        foreign_keys = {
            row["table"]: row["on_delete"]
            for row in connection.execute(
                "PRAGMA foreign_key_list(video_render_timeline_snapshots)"
            )
        }
        assert foreign_keys == {
            "video_timeline_drafts": "RESTRICT",
            "video_analysis_runs": "RESTRICT",
            "auth_users": "CASCADE",
        }
        draft_foreign_keys = {
            row["table"]: row["on_delete"]
            for row in connection.execute(
                "PRAGMA foreign_key_list(video_timeline_drafts)"
            )
        }
        assert draft_foreign_keys["video_analysis_runs"] == "CASCADE"
    finally:
        connection.close()


def test_telegram_client_task_ownership_query_uses_composite_audit_index(tmp_path):
    connection = connect(tmp_path / "telegram-audit-index.sqlite3")
    try:
        SchemaMigrator(connection).migrate()
        for index in range(1_000):
            task_id = f"task-{index}"
            actor_id = "client-target" if index == 500 else f"client-{index}"
            connection.execute(
                """INSERT INTO tasks (
                    task_id, task_type, status, risk_class, created_at, updated_at, description
                ) VALUES (?, 'test', 'queued', 'low', ?, ?, '')""",
                (task_id, "2026-11-09T00:00:00+00:00", "2026-11-09T00:00:00+00:00"),
            )
            connection.execute(
                """INSERT INTO audit_events (
                    event_id, event_type, outcome, subject_type, subject_id,
                    actor_type, actor_id, created_at, metadata_json
                ) VALUES (?, 'task.submitted', 'queued', 'task', ?, 'telegram_client', ?, ?, '{}')""",
                (f"event-{index}", task_id, actor_id, "2026-11-09T00:00:00+00:00"),
            )
        connection.execute("ANALYZE")
        plan = connection.execute(
            """EXPLAIN QUERY PLAN
               SELECT t.*
               FROM tasks AS t
               INNER JOIN audit_events AS a
                   ON a.subject_id = t.task_id
                  AND a.event_type = 'task.submitted'
                  AND a.subject_type = 'task'
                  AND a.actor_type = 'telegram_client'
                  AND a.actor_id = ?
               ORDER BY t.created_at DESC, t.task_id DESC
               LIMIT ?""",
            ("client-target", 20),
        ).fetchall()
        details = [row["detail"] for row in plan]
        assert any("idx_audit_telegram_task_owner" in detail for detail in details), details
    finally:
        connection.close()


def test_research_feedback_and_outcome_schema_constraints(tmp_path):
    connection = connect(tmp_path / "research-outcomes-schema.sqlite3")
    try:
        applied = SchemaMigrator(connection).migrate()
        assert 37 in applied
        assert 38 in applied
        assert 39 in applied
        tables = {
            row["name"] for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert {"research_feedback", "research_outcome_measurements"} <= tables
        assert {"research_discovery_requests", "research_discovery_provider_backoff"} <= tables
        discovery_indexes = {
            row["name"] for row in connection.execute(
                "PRAGMA index_list(research_discovery_requests)"
            )
        }
        assert {
            "idx_research_discovery_owner_time",
            "idx_research_discovery_owner_query_time",
        } <= discovery_indexes

        feedback_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(research_feedback)")
        }
        assert {
            "owner_user_id", "domain_id", "audience_segment", "need_summary",
            "consent_to_research", "consent_version", "status",
        } <= feedback_columns
        feedback_indexes = {
            row["name"] for row in connection.execute("PRAGMA index_list(research_feedback)")
        }
        assert "idx_research_feedback_owner_status_created" in feedback_indexes

        outcome_foreign_keys = connection.execute(
            "PRAGMA foreign_key_list(research_outcome_measurements)"
        ).fetchall()
        assert len(outcome_foreign_keys) == 2
        assert {row["table"] for row in outcome_foreign_keys} == {"research_opportunities"}
        assert {row["on_delete"] for row in outcome_foreign_keys} == {"CASCADE"}
    finally:
        connection.close()

def test_v40_rebuild_preserves_content_versions_and_schedules_and_allows_reels(tmp_path, monkeypatch):
    from mrhub.infrastructure import migrations as migrations_module

    connection = connect(tmp_path / "reel-migration.sqlite3")
    all_migrations = migrations_module.MIGRATIONS
    monkeypatch.setattr(migrations_module, "MIGRATIONS", all_migrations[:39])
    assert SchemaMigrator(connection).migrate() == [item.version for item in all_migrations[:39]]

    now = "2026-11-14T00:00:00+00:00"
    connection.execute(
        "INSERT INTO auth_users (user_id, username, salt, password_hash, created_at) "
        "VALUES ('owner-1', 'owner-1', '00', '00', ?)",
        (now,),
    )
    connection.execute(
        """INSERT INTO content_drafts (
            draft_id, owner_user_id, platform, content_type, title, body, hashtags_json,
            status, content_hash, version, approved_by, approved_at, created_at, updated_at,
            media_asset_id
        ) VALUES ('draft-1', 'owner-1', 'instagram', 'caption', 'Legacy', 'Legacy body',
                  '[]', 'draft', ?, 1, NULL, NULL, ?, ?, NULL)""",
        ("a" * 64, now, now),
    )
    connection.execute(
        """INSERT INTO content_draft_versions (
            version_id, draft_id, owner_user_id, version_number, platform, content_type,
            title, body, hashtags_json, content_hash, changed_by, created_at, media_asset_id
        ) VALUES ('version-1', 'draft-1', 'owner-1', 1, 'instagram', 'caption',
                  'Legacy', 'Legacy body', '[]', ?, 'owner-1', ?, NULL)""",
        ("a" * 64, now),
    )
    connection.execute(
        """INSERT INTO content_publish_schedules (
            schedule_id, owner_user_id, draft_id, platform, scheduled_at, status,
            draft_version, content_hash, idempotency_key, attempt_count, last_error_code,
            provider_post_id, created_at, updated_at, published_at, next_attempt_at
        ) VALUES ('schedule-1', 'owner-1', 'draft-1', 'instagram', ?, 'scheduled',
                  1, ?, 'idem-1', 0, NULL, NULL, ?, ?, NULL, NULL)""",
        (now, "a" * 64, now, now),
    )
    connection.commit()

    monkeypatch.setattr(migrations_module, "MIGRATIONS", all_migrations)
    assert SchemaMigrator(connection).migrate() == [
        item.version for item in all_migrations[39:]
    ]
    preserved_draft = connection.execute(
        "SELECT title, content_type FROM content_drafts WHERE draft_id = 'draft-1'"
    ).fetchone()
    assert (preserved_draft["title"], preserved_draft["content_type"]) == ("Legacy", "caption")
    assert connection.execute(
        "SELECT version_id FROM content_draft_versions WHERE version_id = 'version-1'"
    ).fetchone()["version_id"] == "version-1"
    assert connection.execute(
        "SELECT schedule_id FROM content_publish_schedules WHERE schedule_id = 'schedule-1'"
    ).fetchone()["schedule_id"] == "schedule-1"

    connection.execute(
        """INSERT INTO content_drafts (
            draft_id, owner_user_id, platform, content_type, title, body, hashtags_json,
            status, content_hash, version, approved_by, approved_at, created_at, updated_at,
            media_asset_id
        ) VALUES ('reel-draft', 'owner-1', 'instagram', 'reel', 'Reel', 'Reel body',
                  '[]', 'draft', ?, 1, NULL, NULL, ?, ?, NULL)""",
        ("b" * 64, now, now),
    )
    connection.execute(
        """INSERT INTO content_draft_versions (
            version_id, draft_id, owner_user_id, version_number, platform, content_type,
            title, body, hashtags_json, content_hash, changed_by, created_at, media_asset_id
        ) VALUES ('reel-version', 'reel-draft', 'owner-1', 1, 'instagram', 'reel',
                  'Reel', 'Reel body', '[]', ?, 'owner-1', ?, NULL)""",
        ("b" * 64, now),
    )
    connection.execute(
        """INSERT INTO content_drafts (
            draft_id, owner_user_id, platform, content_type, title, body, hashtags_json,
            status, content_hash, version, approved_by, approved_at, created_at, updated_at,
            media_asset_id
        ) VALUES ('telegram-draft', 'owner-1', 'telegram', 'post_text', 'Lesson',
                  'Companion lesson', '[]', 'draft', ?, 1, NULL, NULL, ?, ?, NULL)""",
        ("c" * 64, now, now),
    )
    connection.execute(
        """INSERT INTO content_campaigns (
            campaign_id, owner_user_id, title, instagram_draft_id, telegram_draft_id,
            status, created_at, updated_at
        ) VALUES ('campaign-1', 'owner-1', 'Campaign', 'reel-draft',
                  'telegram-draft', 'draft', ?, ?)""",
        (now, now),
    )
    assert connection.execute(
        "SELECT campaign_id FROM content_campaigns WHERE campaign_id = 'campaign-1'"
    ).fetchone()["campaign_id"] == "campaign-1"
    connection.commit()

    assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    connection.close()


def test_v44_backfills_owner_scoped_research_source_registry_and_enforces_links(
    tmp_path, monkeypatch
):
    from mrhub.infrastructure import migrations as migrations_module

    connection = connect(tmp_path / "research-source-provenance.sqlite3")
    all_migrations = migrations_module.MIGRATIONS
    monkeypatch.setattr(migrations_module, "MIGRATIONS", all_migrations[:43])
    assert SchemaMigrator(connection).migrate() == [
        item.version for item in all_migrations[:43]
    ]

    now = "2026-11-14T00:00:00+00:00"
    later = "2026-11-14T01:00:00+00:00"
    connection.execute(
        "INSERT INTO auth_users (user_id, username, salt, password_hash, created_at) "
        "VALUES ('owner-1', 'owner-1', '00', '00', ?)",
        (now,),
    )
    connection.execute(
        "INSERT INTO auth_users (user_id, username, salt, password_hash, created_at) "
        "VALUES ('owner-2', 'owner-2', '00', '00', ?)",
        (now,),
    )
    for opportunity_id in (
        "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
        "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
    ):
        connection.execute(
            """INSERT INTO research_opportunities (
                opportunity_id, owner_user_id, domain_id, title, problem_statement,
                audience, solution_hypothesis, status, created_at, updated_at
            ) VALUES (?, 'owner-1', 'web', 'Research', 'Problem', 'Audience', '',
                      'new', ?, ?)""",
            (opportunity_id, now, now),
        )
    connection.execute(
        """INSERT INTO research_opportunities (
            opportunity_id, owner_user_id, domain_id, title, problem_statement,
            audience, solution_hypothesis, status, created_at, updated_at
        ) VALUES ('cccccccc-cccc-4ccc-8ccc-cccccccccccc', 'owner-2', 'web',
                  'Research', 'Problem', 'Audience', '', 'new', ?, ?)""",
        (now, now),
    )
    for evidence_id, opportunity_id, captured_at in (
        (
            "11111111-1111-4111-8111-111111111111",
            "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            now,
        ),
        (
            "22222222-2222-4222-8222-222222222222",
            "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
            later,
        ),
    ):
        connection.execute(
            """INSERT INTO research_evidence (
                evidence_id, opportunity_id, owner_user_id, source_type, canonical_url,
                source_label, observation_summary, signal_strength, captured_at, published_at
            ) VALUES (?, ?, 'owner-1', 'public_discussion', 'https://example.com/shared',
                      'Example', 'Shared source', 'medium', ?, NULL)""",
            (evidence_id, opportunity_id, captured_at),
        )
    connection.execute(
        """INSERT INTO research_evidence (
            evidence_id, opportunity_id, owner_user_id, source_type, canonical_url,
            source_label, observation_summary, signal_strength, captured_at, published_at
        ) VALUES ('33333333-3333-4333-8333-333333333333',
                  'cccccccc-cccc-4ccc-8ccc-cccccccccccc', 'owner-2',
                  'public_discussion', 'https://example.com/shared', 'Example',
                  'Same URL in another owner scope', 'medium', ?, NULL)""",
        (later,),
    )
    connection.commit()

    monkeypatch.setattr(migrations_module, "MIGRATIONS", all_migrations)
    assert SchemaMigrator(connection).migrate() == [
        item.version for item in all_migrations[43:]
    ]
    evidence = connection.execute(
        "SELECT owner_user_id, source_id FROM research_evidence ORDER BY owner_user_id, evidence_id"
    ).fetchall()
    assert len(evidence) == 3
    owner_one_sources = {row["source_id"] for row in evidence if row["owner_user_id"] == "owner-1"}
    owner_two_sources = {row["source_id"] for row in evidence if row["owner_user_id"] == "owner-2"}
    assert len(owner_one_sources) == 1
    assert len(owner_two_sources) == 1
    assert owner_one_sources.isdisjoint(owner_two_sources)

    source = connection.execute(
        "SELECT * FROM research_sources WHERE owner_user_id = 'owner-1'"
    ).fetchone()
    evidence_columns = {row["name"] for row in connection.execute("PRAGMA table_info(research_evidence)")}
    assert "independence_basis" in evidence_columns
    legacy_rationales = connection.execute(
        "SELECT independence_basis FROM research_evidence"
    ).fetchall()
    assert len(legacy_rationales) == 3
    assert all(row["independence_basis"] == "" for row in legacy_rationales)
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "UPDATE research_evidence SET independence_basis = ? WHERE evidence_id = ?",
            ("x" * 1001, "11111111-1111-4111-8111-111111111111"),
        )
    assert source["hostname"] == "example.com"
    assert source["publisher_group"] == "example.com"
    assert source["first_captured_at"] == now
    assert source["last_captured_at"] == later
    assert connection.execute(
        "SELECT COUNT(*) FROM research_sources WHERE owner_user_id = 'owner-1'"
    ).fetchone()[0] == 1
    assert connection.execute(
        "SELECT COUNT(*) FROM research_sources WHERE owner_user_id = 'owner-2'"
    ).fetchone()[0] == 1

    with pytest.raises(sqlite3.IntegrityError, match="provenance mismatch"):
        connection.execute(
            """INSERT INTO research_evidence (
                evidence_id, opportunity_id, owner_user_id, source_type, canonical_url,
                source_label, observation_summary, signal_strength, captured_at,
                published_at, source_id
            ) VALUES ('44444444-4444-4444-8444-444444444444',
                      'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 'owner-1',
                      'app_review', 'https://other.example/review', 'Other',
                      'Mismatched provenance', 'low', ?, NULL, ?)""",
            (later, source["source_id"]),
        )
    assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    connection.execute("DELETE FROM auth_users WHERE user_id = 'owner-1'")
    assert connection.execute("SELECT COUNT(*) FROM research_sources").fetchone()[0] == 1
    assert connection.execute("SELECT COUNT(*) FROM research_evidence").fetchone()[0] == 1
    assert connection.execute("SELECT COUNT(*) FROM research_opportunities").fetchone()[0] == 1
    connection.execute("DELETE FROM auth_users WHERE user_id = 'owner-2'")
    assert connection.execute("SELECT COUNT(*) FROM research_sources").fetchone()[0] == 0
    assert connection.execute("SELECT COUNT(*) FROM research_evidence").fetchone()[0] == 0
    assert connection.execute("SELECT COUNT(*) FROM research_opportunities").fetchone()[0] == 0
    connection.close()



def test_current_schema_validation_uses_read_only_fast_path(tmp_path):
    connection = connect(tmp_path / "current-fast-path.sqlite3")
    migrator = SchemaMigrator(connection)
    assert migrator.migrate() == [migration.version for migration in MIGRATIONS]

    statements = []
    connection.set_trace_callback(statements.append)
    assert migrator.migrate() == []
    connection.set_trace_callback(None)

    assert not any(
        statement.strip().upper().startswith("BEGIN IMMEDIATE")
        for statement in statements
    )
    connection.close()


def test_concurrent_initializers_apply_each_migration_once(tmp_path):
    database_path = tmp_path / "concurrent-initializers.sqlite3"

    def initialize(_worker):
        connection = sqlite3.connect(database_path, timeout=15.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            return SchemaMigrator(connection).migrate()
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(initialize, range(4)))

    applied_versions = [version for result in results for version in result]
    assert sorted(applied_versions) == [migration.version for migration in MIGRATIONS]
    assert len(applied_versions) == len(set(applied_versions))

    connection = connect(database_path)
    recorded = [
        row["version"]
        for row in connection.execute(
            "SELECT version FROM schema_migrations ORDER BY version"
        )
    ]
    assert recorded == [migration.version for migration in MIGRATIONS]
    connection.close()


def test_migration_history_with_a_gap_fails_closed(tmp_path):
    connection = connect(tmp_path / "migration-history-gap.sqlite3")
    connection.execute(
        """CREATE TABLE schema_migrations (
            version INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            checksum TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )"""
    )
    migration = MIGRATIONS[1]
    connection.execute(
        """INSERT INTO schema_migrations (version, name, checksum, applied_at)
        VALUES (?, ?, ?, ?)""",
        (migration.version, migration.name, migration.checksum, "2026-01-01T00:00:00+00:00"),
    )
    connection.commit()

    with pytest.raises(MigrationError, match="strictly increasing"):
        SchemaMigrator(connection).migrate()
    connection.close()



def test_v50_adds_heartbeat_runtime_defaults_without_losing_registered_devices(
    tmp_path, monkeypatch
):
    from mrhub.infrastructure import migrations as migrations_module

    connection = connect(tmp_path / "device-heartbeat-v50.sqlite3")
    all_migrations = migrations_module.MIGRATIONS
    monkeypatch.setattr(migrations_module, "MIGRATIONS", all_migrations[:49])
    assert SchemaMigrator(connection).migrate() == [
        migration.version for migration in all_migrations[:49]
    ]

    now = "2026-11-20T00:00:00+00:00"
    connection.execute(
        "INSERT INTO auth_users (user_id, username, salt, password_hash, created_at) "
        "VALUES ('owner-1', 'owner-1', '00', '00', ?)",
        (now,),
    )
    connection.execute(
        """INSERT INTO personal_devices (
            device_id, owner_user_id, platform, label, agent_version, os_version,
            advertised_capabilities_json, scopes_json, status, created_at,
            last_seen_at, revoked_at
        ) VALUES (?, 'owner-1', 'windows', 'Workstation', '0.1.0', 'Windows 11',
                  '[]', '["device.heartbeat"]', 'active', ?, ?, NULL)""",
        ("a4e1b9cc-cb55-4c2d-aed0-c8e1ec9c40f4", now, now),
    )
    connection.commit()

    monkeypatch.setattr(migrations_module, "MIGRATIONS", all_migrations[:50])
    assert SchemaMigrator(connection).migrate() == [50]
    row = connection.execute(
        """SELECT runtime_state, app_uptime_seconds, last_task_id
           FROM personal_devices WHERE device_id = ?""",
        ("a4e1b9cc-cb55-4c2d-aed0-c8e1ec9c40f4",),
    ).fetchone()
    assert tuple(row) == ("unknown", 0, None)

    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "UPDATE personal_devices SET runtime_state='untrusted' WHERE device_id=?",
            ("a4e1b9cc-cb55-4c2d-aed0-c8e1ec9c40f4",),
        )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "UPDATE personal_devices SET app_uptime_seconds=31536001 WHERE device_id=?",
            ("a4e1b9cc-cb55-4c2d-aed0-c8e1ec9c40f4",),
        )
    assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    connection.close()

def test_v51_creates_bounded_device_task_queue_with_strict_constraints(tmp_path, monkeypatch):
    from mrhub.infrastructure import migrations as migrations_module

    connection = connect(tmp_path / "device-task-v51.sqlite3")
    all_migrations = migrations_module.MIGRATIONS
    monkeypatch.setattr(migrations_module, "MIGRATIONS", all_migrations[:50])
    assert SchemaMigrator(connection).migrate() == [
        migration.version for migration in all_migrations[:50]
    ]

    now = "2026-11-20T00:00:00+00:00"
    later = "2026-11-20T00:05:00+00:00"
    connection.execute(
        "INSERT INTO auth_users (user_id, username, salt, password_hash, created_at) "
        "VALUES ('owner-1', 'owner-1', '00', '00', ?)",
        (now,),
    )
    connection.execute(
        """INSERT INTO personal_devices (
            device_id, owner_user_id, platform, label, agent_version, os_version,
            advertised_capabilities_json, scopes_json, status, created_at,
            last_seen_at, revoked_at, runtime_state, app_uptime_seconds, last_task_id
        ) VALUES (?, 'owner-1', 'windows', 'Workstation', '0.1.0', 'Windows 11',
                  '[]', '["device.heartbeat","app.launch","screen.capture"]', 'active',
                  ?, ?, NULL, 'ready', 10, NULL)""",
        ("a4e1b9cc-cb55-4c2d-aed0-c8e1ec9c40f4", now, now),
    )
    connection.commit()

    monkeypatch.setattr(migrations_module, "MIGRATIONS", all_migrations[:51])
    assert SchemaMigrator(connection).migrate() == [51]
    connection.execute(
        """INSERT INTO personal_device_tasks (
            task_id,owner_user_id,device_id,action,parameters_json,required_scope,
            status,request_digest,idempotency_key_hash,timeout_seconds,scheduled_at,
            expires_at,created_at,updated_at
        ) VALUES ('task-1','owner-1',?,'app.launch','{"app":"notepad"}','app.launch',
                  'queued',?,?,30,?,?,?,?)""",
        (
            "a4e1b9cc-cb55-4c2d-aed0-c8e1ec9c40f4",
            "a" * 64,
            "b" * 64,
            now,
            later,
            now,
            now,
        ),
    )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            """INSERT INTO personal_device_tasks (
                task_id,owner_user_id,device_id,action,parameters_json,required_scope,
                status,request_digest,idempotency_key_hash,timeout_seconds,scheduled_at,
                expires_at,created_at,updated_at
            ) VALUES ('task-2','owner-1',?,'app.launch','{"app":"powershell"}','app.launch',
                      'queued',?,?,30,?,?,?,?)""",
            (
                "a4e1b9cc-cb55-4c2d-aed0-c8e1ec9c40f4",
                "c" * 64,
                "d" * 64,
                now,
                later,
                now,
                now,
            ),
        )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            """INSERT INTO personal_device_tasks (
                task_id,owner_user_id,device_id,action,parameters_json,required_scope,
                status,request_digest,idempotency_key_hash,timeout_seconds,scheduled_at,
                expires_at,created_at,updated_at
            ) VALUES ('task-3','owner-1',?,'screen.capture','{}','screen.capture',
                      'queued',?,?,30,?,?,?,?)""",
            (
                "a4e1b9cc-cb55-4c2d-aed0-c8e1ec9c40f4",
                "e" * 64,
                "f" * 64,
                now,
                later,
                now,
                now,
            ),
        )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            """INSERT INTO personal_device_tasks (
                task_id,owner_user_id,device_id,action,parameters_json,required_scope,
                status,request_digest,idempotency_key_hash,timeout_seconds,scheduled_at,
                expires_at,lease_token_hash,lease_expires_at,created_at,updated_at
            ) VALUES ('task-4','owner-1',?,'app.launch','{"app":"notepad"}','app.launch',
                      'claimed',?,?,30,?,?,NULL,NULL,?,?)""",
            (
                "a4e1b9cc-cb55-4c2d-aed0-c8e1ec9c40f4",
                "1" * 64,
                "2" * 64,
                now,
                later,
                now,
                now,
            ),
        )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            """INSERT INTO personal_device_tasks (
                task_id,owner_user_id,device_id,action,parameters_json,required_scope,
                status,request_digest,idempotency_key_hash,timeout_seconds,scheduled_at,
                expires_at,created_at,updated_at
            ) VALUES ('task-extra','owner-1',?,'app.launch',
                      '{"app":"notepad","command":"untrusted"}','app.launch',
                      'queued',?,?,30,?,?,?,?)""",
            (
                "a4e1b9cc-cb55-4c2d-aed0-c8e1ec9c40f4",
                "3" * 64,
                "4" * 64,
                now,
                later,
                now,
                now,
            ),
        )
    assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    connection.close()



def test_v52_expands_tool_permission_grants_and_preserves_existing_owner_grants(tmp_path, monkeypatch):
    from mrhub.infrastructure import migrations as migrations_module

    connection = connect(tmp_path / "device-tool-permissions-v52.sqlite3")
    all_migrations = migrations_module.MIGRATIONS
    monkeypatch.setattr(migrations_module, "MIGRATIONS", all_migrations[:51])
    assert SchemaMigrator(connection).migrate() == [
        migration.version for migration in all_migrations[:51]
    ]

    now = "2026-11-20T00:00:00+00:00"
    expires = "2026-11-20T01:00:00+00:00"
    connection.execute(
        "INSERT INTO auth_users (user_id, username, salt, password_hash, created_at) "
        "VALUES ('owner-1', 'owner-1', '00', '00', ?)",
        (now,),
    )
    connection.execute(
        """INSERT INTO tool_permission_grants (
            grant_id, owner_user_id, permission, granted_at, expires_at
        ) VALUES ('12345678-1234-5678-1234-567812345678',
                  'owner-1','cloudflare.read',?,?)""",
        (now, expires),
    )
    connection.commit()

    monkeypatch.setattr(migrations_module, "MIGRATIONS", all_migrations)
    assert SchemaMigrator(connection).migrate() == [
        item.version for item in all_migrations[51:]
    ]

    existing = connection.execute(
        "SELECT permission, granted_at, expires_at FROM tool_permission_grants "
        "WHERE owner_user_id='owner-1'"
    ).fetchone()
    assert dict(existing) == {
        "permission": "cloudflare.read",
        "granted_at": now,
        "expires_at": expires,
    }

    for permission in ("device.registry.read", "device.app_launch"):
        connection.execute(
            """INSERT INTO tool_permission_grants (
                grant_id, owner_user_id, permission, granted_at, expires_at
            ) VALUES (?, 'owner-1', ?, ?, ?)""",
            (str(uuid4()), permission, now, expires),
        )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            """INSERT INTO tool_permission_grants (
                grant_id, owner_user_id, permission, granted_at, expires_at
            ) VALUES (?, 'owner-1', 'device.shell', ?, ?)""",
            (str(uuid4()), now, expires),
        )
    assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    connection.close()


@pytest.mark.parametrize(
    "versions",
    (
        (1, 1),
        (2, 1),
        (0, 1),
        (True, 1),
        (),
    ),
)
def test_invalid_migration_registry_fails_before_database_ddl(
    tmp_path, monkeypatch, versions
):
    from mrhub.infrastructure import migrations as migrations_module

    registry = tuple(
        migrations_module.Migration.build(version, f"invalid_{index}", ())
        for index, version in enumerate(versions)
    )
    monkeypatch.setattr(migrations_module, "MIGRATIONS", registry)
    connection = connect(tmp_path / "invalid-migration-registry.sqlite3")

    with pytest.raises(MigrationError, match="Migration registry versions"):
        migrations_module.SchemaMigrator(connection).migrate()

    schema_table = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' "
        "AND name = 'schema_migrations'"
    ).fetchone()
    assert schema_table is None
    connection.close()



def test_v53_persists_non_sensitive_video_generation_output_contract(tmp_path, monkeypatch):
    from mrhub.infrastructure import migrations as migrations_module

    connection = connect(tmp_path / "video-generation-output-contract-v53.sqlite3")
    all_migrations = migrations_module.MIGRATIONS
    monkeypatch.setattr(migrations_module, "MIGRATIONS", all_migrations[:52])
    assert SchemaMigrator(connection).migrate() == [
        migration.version for migration in all_migrations[:52]
    ]

    monkeypatch.setattr(migrations_module, "MIGRATIONS", all_migrations)
    assert SchemaMigrator(connection).migrate() == [
        migration.version for migration in all_migrations[52:]
    ]
    columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(video_generation_jobs)")
    }
    assert {
        "requested_aspect_ratio",
        "requested_duration_seconds",
        "requested_resolution",
    } <= columns
    connection.close()


def test_v54_backfills_stable_step_keys_and_legacy_sequential_dependencies(tmp_path, monkeypatch):
    from mrhub.infrastructure import migrations as migrations_module

    connection = connect(tmp_path / "workflow-identity-v54.sqlite3")
    all_migrations = migrations_module.MIGRATIONS
    monkeypatch.setattr(migrations_module, "MIGRATIONS", all_migrations[:53])
    assert SchemaMigrator(connection).migrate() == [
        migration.version for migration in all_migrations[:53]
    ]

    now = "2026-11-23T00:00:00+00:00"
    connection.execute(
        """
        INSERT INTO workflow_runs (
            workflow_id, task_id, status, request_digest, definition_version,
            current_step, last_error_code, created_at, updated_at, owner_user_id
        ) VALUES ('workflow-v53', NULL, 'paused', ?, 2, 2, NULL, ?, ?, NULL)
        """,
        ("a" * 64, now, now),
    )
    for number, name in ((1, "provider"), (2, "text.echo"), (3, "text.format")):
        connection.execute(
            """
            INSERT INTO workflow_steps (
                step_id, workflow_id, step_number, step_kind, step_name,
                status, input_digest, output_digest, error_code, attempt_count,
                started_at, finished_at, created_at, updated_at
            ) VALUES (?, 'workflow-v53', ?, ?, ?, ?, NULL, NULL, NULL, 0,
                      NULL, NULL, ?, ?)
            """,
            (
                f"legacy-step-{number}", number,
                "provider_selection" if number == 1 else "safe_tool",
                name, "succeeded" if number < 3 else "pending", now, now,
            ),
        )
    connection.execute(
        """
        INSERT INTO workflow_checkpoints (
            checkpoint_id, workflow_id, checkpoint_version,
            step_number, state_digest, created_at
        ) VALUES ('checkpoint-v53', 'workflow-v53', 1, 2, ?, ?)
        """,
        ("b" * 64, now),
    )
    connection.commit()

    monkeypatch.setattr(migrations_module, "MIGRATIONS", all_migrations)
    assert SchemaMigrator(connection).migrate() == [
        migration.version for migration in all_migrations[53:]
    ]

    steps = connection.execute(
        """
        SELECT step_number, step_key, depends_on_json, dependency_state, status
        FROM workflow_steps WHERE workflow_id = 'workflow-v53'
        ORDER BY step_number
        """
    ).fetchall()
    assert [row["step_key"] for row in steps] == [
        "step-1", "step-2", "step-3"
    ]
    assert steps[0]["depends_on_json"] == "[]"
    assert steps[1]["depends_on_json"] == '["step-1"]'
    assert steps[2]["depends_on_json"] == '["step-2"]'
    assert [row["dependency_state"] for row in steps] == [
        "ready", "ready", "ready"
    ]

    checkpoint = connection.execute(
        "SELECT step_number, step_key FROM workflow_checkpoints "
        "WHERE checkpoint_id = 'checkpoint-v53'"
    ).fetchone()
    assert dict(checkpoint) == {"step_number": 2, "step_key": "step-2"}
    assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    connection.close()


def test_v55_creates_owner_scoped_encrypted_agent_plan_records(tmp_path):
    connection = connect(tmp_path / "agent-work-order-plans.sqlite3")
    SchemaMigrator(connection).migrate()

    columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(agent_work_order_plans)")
    }
    assert {
        "plan_id", "owner_user_id", "status", "plan_digest",
        "envelope_version", "nonce_b64", "ciphertext_b64",
        "created_at", "expires_at", "consumed_at", "workflow_id",
    } <= columns

    indexes = {
        row["name"]
        for row in connection.execute("PRAGMA index_list(agent_work_order_plans)")
    }
    assert {
        "idx_agent_work_order_plans_owner_status_expiry",
        "idx_agent_work_order_plans_workflow",
    } <= indexes

    foreign_keys = {
        (row["table"], row["from"], row["to"], row["on_delete"])
        for row in connection.execute("PRAGMA foreign_key_list(agent_work_order_plans)")
    }
    assert ("auth_users", "owner_user_id", "user_id", "CASCADE") in foreign_keys
    assert ("workflow_runs", "workflow_id", "workflow_id", "CASCADE") in foreign_keys

    applied = connection.execute(
        "SELECT version, name FROM schema_migrations WHERE version = 55"
    ).fetchone()
    assert tuple(applied) == (55, "owner_scoped_encrypted_agent_work_order_plans")
    connection.close()


def test_consumed_plan_record_is_deleted_with_linked_workflow(tmp_path):
    from uuid import uuid4

    connection = connect(tmp_path / "plan-workflow-cascade.sqlite3")
    SchemaMigrator(connection).migrate()

    owner_id = "plan-cascade-owner"
    connection.execute(
        """
        INSERT INTO auth_users (
            user_id, username, salt, password_hash, created_at
        ) VALUES (?, ?, ?, ?, ?)
        """,
        (
            owner_id,
            "plan-cascade-owner@example.test",
            "salt",
            "hash",
            "2026-11-22T20:00:00+00:00",
        ),
    )
    workflow_id = str(uuid4())
    plan_id = str(uuid4())
    now = "2026-11-22T20:00:00+00:00"
    connection.execute(
        """
        INSERT INTO workflow_runs (
            workflow_id, task_id, status, request_digest,
            definition_version, current_step, last_error_code,
            created_at, updated_at, owner_user_id
        ) VALUES (?, NULL, 'succeeded', ?, 1, 0, NULL, ?, ?, ?)
        """,
        (workflow_id, "a" * 64, now, now, owner_id),
    )
    connection.execute(
        """
        INSERT INTO agent_work_order_plans (
            plan_id, owner_user_id, status, plan_digest,
            envelope_version, nonce_b64, ciphertext_b64,
            created_at, expires_at, consumed_at, workflow_id
        ) VALUES (?, ?, 'consumed', ?, 1, 'nonce', 'ciphertext', ?, ?, ?, ?)
        """,
        (plan_id, owner_id, "b" * 64, now, "2026-11-22T20:15:00+00:00", now, workflow_id),
    )
    connection.commit()

    connection.execute(
        "DELETE FROM workflow_runs WHERE workflow_id = ?",
        (workflow_id,),
    )
    connection.commit()

    assert connection.execute(
        "SELECT 1 FROM agent_work_order_plans WHERE plan_id = ?",
        (plan_id,),
    ).fetchone() is None
    connection.close()

def test_v56_adds_typed_memory_column_without_losing_legacy_entries(tmp_path, monkeypatch):
    from mrhub.infrastructure import migrations as migrations_module

    connection = connect(tmp_path / "typed-memory.sqlite3")
    monkeypatch.setattr(
        migrations_module, "MIGRATIONS",
        tuple(item for item in MIGRATIONS if item.version <= 56),
    )
    assert SchemaMigrator(connection).migrate()[-1] == 56

    owner_id = "typed-memory-legacy-owner"
    connection.execute(
        """
        INSERT INTO auth_users (
            user_id, username, salt, password_hash, created_at
        ) VALUES (?, ?, ?, ?, ?)
        """,
        (
            owner_id,
            "typed-memory-legacy-owner@example.test",
            "salt",
            "hash",
            "2026-11-23T00:00:00+00:00",
        ),
    )
    connection.execute(
        """
        INSERT INTO memory_entries (
            memory_id, owner_user_id, scope, category, content, provenance,
            confidence, verification_status, created_at, updated_at
        ) VALUES (?, ?, 'private', ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "legacy-memory-entry",
            owner_id,
            "legacy",
            "preserved legacy memory content",
            "legacy-import",
            0.7,
            "user_authored",
            "2026-11-23T00:00:00+00:00",
            "2026-11-23T00:00:00+00:00",
        ),
    )
    connection.commit()

    monkeypatch.setattr(migrations_module, "MIGRATIONS", MIGRATIONS)
    assert SchemaMigrator(connection).migrate() == [
        migration.version for migration in MIGRATIONS if migration.version >= 57
    ]

    expiry_indexes = {
        row["name"] for row in connection.execute("PRAGMA index_list(memory_entries)")
    }
    assert "idx_memory_owner_expiry" in expiry_indexes

    columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(memory_entries)")
    }
    assert "memory_type" in columns
    memory = connection.execute(
        "SELECT memory_type, memory_stage, content FROM memory_entries WHERE memory_id = ?",
        ("legacy-memory-entry",),
    ).fetchone()
    assert tuple(memory) == ("unspecified", "retained", "preserved legacy memory content")

    index_names = {
        row["name"] for row in connection.execute("PRAGMA index_list(memory_entries)")
    }
    assert "idx_memory_owner_type_updated" in index_names
    assert "idx_memory_owner_stage_expiry" in index_names
    connection.close()


def test_v57_creates_owner_scoped_action_bound_tool_approvals(tmp_path, monkeypatch):
    from mrhub.infrastructure import migrations as migrations_module

    connection = connect(tmp_path / "tool-approvals.sqlite3")
    monkeypatch.setattr(
        migrations_module,
        "MIGRATIONS",
        tuple(item for item in migrations_module.MIGRATIONS if item.version <= 57),
    )
    SchemaMigrator(connection).migrate()

    columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(tool_invocation_approvals)")
    }
    assert {
        "approval_id",
        "owner_user_id",
        "tool_name",
        "payload_digest",
        "tool_fingerprint",
        "status",
        "created_at",
        "expires_at",
        "decided_at",
        "consumed_at",
    } <= columns

    indexes = {
        row["name"]
        for row in connection.execute("PRAGMA index_list(tool_invocation_approvals)")
    }
    assert {
        "idx_tool_approvals_owner_status_expiry",
        "idx_tool_approvals_owner_action",
    } <= indexes

    foreign_keys = {
        (row["table"], row["from"], row["to"], row["on_delete"])
        for row in connection.execute("PRAGMA foreign_key_list(tool_invocation_approvals)")
    }
    assert ("auth_users", "owner_user_id", "user_id", "CASCADE") in foreign_keys

    owner_id = "approval-migration-owner"
    connection.execute(
        """
        INSERT INTO auth_users (
            user_id, username, salt, password_hash, created_at
        ) VALUES (?, ?, ?, ?, ?)
        """,
        (
            owner_id,
            "approval-migration-owner@example.test",
            "salt",
            "hash",
            "2026-11-23T00:00:00+00:00",
        ),
    )
    connection.execute(
        """
        INSERT INTO tool_invocation_approvals (
            approval_id, owner_user_id, tool_name, payload_digest,
            tool_fingerprint, status, created_at, expires_at
        ) VALUES (?, ?, ?, ?, ?, 'pending', ?, ?)
        """,
        (
            "12345678-1234-5678-1234-567812345678",
            owner_id,
            "content.publish",
            "a" * 64,
            "b" * 64,
            "2026-11-23T00:00:00+00:00",
            "2026-11-23T00:05:00+00:00",
        ),
    )
    connection.commit()

    applied = connection.execute(
        "SELECT version, name FROM schema_migrations ORDER BY version DESC LIMIT 1"
    ).fetchone()
    assert tuple(applied) == (57, "owner_scoped_action_bound_tool_approvals")

    connection.execute("DELETE FROM auth_users WHERE user_id = ?", (owner_id,))
    connection.commit()
    assert connection.execute(
        "SELECT 1 FROM tool_invocation_approvals WHERE owner_user_id = ?",
        (owner_id,),
    ).fetchone() is None
    connection.close()


def test_v60_adds_task_priority_and_deadline_without_changing_legacy_rows(
    tmp_path, monkeypatch
):
    from datetime import datetime

    from mrhub.domain.tasks import TaskPriority, TaskRecord
    from mrhub.infrastructure import migrations as migrations_module
    from mrhub.infrastructure.database import TaskRepository

    database_path = tmp_path / "task-priority-deadline.sqlite3"
    connection = connect(database_path)
    complete_migrations = migrations_module.MIGRATIONS
    migrations_before_v60 = tuple(
        item for item in complete_migrations if item.version < 60
    )
    monkeypatch.setattr(migrations_module, "MIGRATIONS", migrations_before_v60)
    assert SchemaMigrator(connection).migrate()[-1] == 59

    legacy_task_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    connection.execute(
        """
        INSERT INTO tasks (
            task_id, task_type, status, risk_class,
            created_at, updated_at, description
        ) VALUES (?, 'demo.echo', 'queued', 'low', ?, ?, ?)
        """,
        (
            legacy_task_id,
            "2026-11-20T10:00:00+00:00",
            "2026-11-20T10:00:00+00:00",
            "legacy task",
        ),
    )
    connection.commit()

    migrations_through_v60 = tuple(
        item for item in complete_migrations if item.version <= 60
    )
    monkeypatch.setattr(migrations_module, "MIGRATIONS", migrations_through_v60)
    assert SchemaMigrator(connection).migrate() == [60]

    columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(tasks)")
    }
    assert {"priority", "deadline_at"} <= columns
    indexes = {
        row["name"] for row in connection.execute("PRAGMA index_list(tasks)")
    }
    assert "idx_tasks_dispatch_priority_deadline" in indexes
    legacy_row = connection.execute(
        "SELECT priority, deadline_at FROM tasks WHERE task_id = ?",
        (legacy_task_id,),
    ).fetchone()
    assert tuple(legacy_row) == ("normal", None)
    connection.close()

    monkeypatch.setattr(migrations_module, "MIGRATIONS", complete_migrations)
    repository = TaskRepository(database_path)
    repository.initialize()
    from uuid import UUID

    legacy = repository.get(UUID(legacy_task_id))
    assert legacy is not None
    rows = repository.list_recent()
    assert len(rows) == 1
    assert rows[0].priority is TaskPriority.NORMAL
    assert rows[0].deadline_at is None

    scheduled = TaskRecord(
        task_type="demo.echo",
        description="priority test",
        priority=TaskPriority.URGENT,
        deadline_at=datetime.fromisoformat(
            "2026-11-28T12:00:00+03:00"
        ),
    )
    repository.create(scheduled)
    saved = repository.get(scheduled.task_id)
    assert saved is not None
    assert saved.priority is TaskPriority.URGENT
    assert saved.deadline_at is not None
    assert saved.deadline_at.isoformat() == "2026-11-28T09:00:00+00:00"



def test_v61_creates_governed_ml_lab_registry_tables_and_owner_constraints(
    tmp_path, monkeypatch
):
    from mrhub.infrastructure import migrations as migrations_module

    complete_migrations = migrations_module.MIGRATIONS
    monkeypatch.setattr(
        migrations_module,
        "MIGRATIONS",
        tuple(item for item in complete_migrations if item.version <= 61),
    )
    connection = connect(tmp_path / "ml-lab-registry.sqlite3")
    applied = SchemaMigrator(connection).migrate()

    assert applied[-1] == 61
    current_version = connection.execute(
        "SELECT MAX(version) FROM schema_migrations"
    ).fetchone()[0]
    assert current_version == 61

    tables = {
        row["name"]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )
    }
    assert {
        "ml_datasets",
        "ml_experiments",
        "ml_experiment_datasets",
        "ml_model_artifacts",
        "ml_benchmark_results",
    } <= tables

    dataset_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(ml_datasets)")
    }
    assert {
        "owner_user_id", "license_status", "consent_status", "content_sha256",
        "quality_status", "lifecycle_status", "retention_until",
    } <= dataset_columns

    experiment_fk_targets = {
        row["table"]
        for row in connection.execute("PRAGMA foreign_key_list(ml_experiment_datasets)")
    }
    assert {"ml_experiments", "ml_datasets"} <= experiment_fk_targets

    connection.close()



def test_v63_creates_owner_scoped_jurisdiction_policy_store(tmp_path):
    from mrhub.infrastructure.database import TaskRepository

    database_path = tmp_path / "regional-policy-v62.sqlite3"
    connection = connect(database_path)
    applied = SchemaMigrator(connection).migrate()

    assert applied[-1] == 63
    assert connection.execute(
        "SELECT MAX(version) FROM schema_migrations"
    ).fetchone()[0] == 64

    tables = {
        row["name"]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )
    }
    assert {
        "regional_policy_profiles",
        "regional_jurisdiction_controls",
        "regional_policy_review_events",
    } <= tables

    profile_columns = {
        row["name"] for row in connection.execute(
            "PRAGMA table_info(regional_policy_profiles)"
        )
    }
    assert {
        "owner_user_id", "region_id", "policy_version", "status",
        "policy_fingerprint", "created_at", "updated_at",
    } <= profile_columns

    control_fk_targets = {
        row["table"]
        for row in connection.execute(
            "PRAGMA foreign_key_list(regional_jurisdiction_controls)"
        )
    }
    assert "regional_policy_profiles" in control_fk_targets

    review_fk_targets = {
        row["table"]
        for row in connection.execute(
            "PRAGMA foreign_key_list(regional_policy_review_events)"
        )
    }
    assert {"regional_policy_profiles", "auth_users"} <= review_fk_targets
    connection.close()

    repository = TaskRepository(database_path)
    repository.create_auth_user("owner-1", "owner-one", "salt", "hash")
    repository.create_auth_user("reviewer-1", "reviewer-one", "salt", "hash")
    with repository._connection() as conn:
        conn.execute(
            """INSERT INTO regional_policy_profiles (
                profile_id, owner_user_id, region_id, policy_version,
                status, policy_fingerprint, created_at, updated_at
            ) VALUES ('profile-1', 'owner-1', 'region-west', 'v1',
                      'draft', ?, '2026-11-29T00:00:00+00:00',
                      '2026-11-29T00:00:00+00:00')""",
            ("a" * 64,),
        )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """INSERT INTO regional_policy_review_events (
                    review_id, profile_id, owner_user_id, reviewer_user_id,
                    policy_fingerprint, decision, evidence_ref, created_at
                ) VALUES (
                    'review-self', 'profile-1', 'owner-1', 'owner-1',
                    ?, 'approved', 'evidence:review-1', '2026-11-29T00:00:00+00:00'
                )""",
                ("a" * 64,),
            )
        conn.execute(
            """INSERT INTO regional_policy_review_events (
                review_id, profile_id, owner_user_id, reviewer_user_id,
                policy_fingerprint, decision, evidence_ref, created_at
            ) VALUES (
                'review-independent', 'profile-1', 'owner-1', 'reviewer-1',
                ?, 'approved', 'evidence:review-1', '2026-11-29T00:00:00+00:00'
            )""",
            ("a" * 64,),
        )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """INSERT INTO regional_policy_review_events (
                    review_id, profile_id, owner_user_id, reviewer_user_id,
                    policy_fingerprint, decision, evidence_ref, created_at
                ) VALUES (
                    'review-duplicate', 'profile-1', 'owner-1', 'reviewer-1',
                    ?, 'rejected', 'evidence:review-2', '2026-11-29T00:00:00+00:00'
                )""",
                ("a" * 64,),
            )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """INSERT INTO regional_policy_review_events (
                    review_id, profile_id, owner_user_id, reviewer_user_id,
                    policy_fingerprint, decision, evidence_ref, created_at
                ) VALUES (
                    'review-stale', 'profile-1', 'owner-1', 'reviewer-1',
                    ?, 'approved', 'evidence:review-3', '2026-11-29T00:00:00+00:00'
                )""",
                ("c" * 64,),
            )



def test_v64_upgrades_v61_database_without_changing_existing_ml_records(
    tmp_path, monkeypatch
):
    from mrhub.infrastructure import migrations as migrations_module

    database_path = tmp_path / "regional-policy-upgrade.sqlite3"
    connection = connect(database_path)
    complete_migrations = migrations_module.MIGRATIONS
    migrations_v61 = tuple(item for item in complete_migrations if item.version <= 61)
    monkeypatch.setattr(migrations_module, "MIGRATIONS", migrations_v61)
    assert SchemaMigrator(connection).migrate()[-1] == 61

    connection.execute(
        """INSERT INTO auth_users (
            user_id, username, salt, password_hash, created_at
        ) VALUES ('owner-1', 'owner-one', 'salt', 'hash',
                  '2026-11-29T00:00:00+00:00')"""
    )
    connection.execute(
        """INSERT INTO ml_datasets (
            dataset_id, owner_user_id, name, version, source_kind,
            license_id, provenance_note, content_sha256, record_count,
            created_at, updated_at
        ) VALUES (
            'dataset-1', 'owner-1', 'legacy-dataset', 'v1', 'synthetic',
            'license:synthetic', 'legacy record preserved', ?, 1,
            '2026-11-29T00:00:00+00:00', '2026-11-29T00:00:00+00:00'
        )""",
        ("b" * 64,),
    )
    connection.commit()

    monkeypatch.setattr(migrations_module, "MIGRATIONS", complete_migrations)
    assert SchemaMigrator(connection).migrate() == [62, 63, 64]
    preserved = connection.execute(
        """SELECT owner_user_id, name, version, content_sha256
           FROM ml_datasets WHERE dataset_id = 'dataset-1'"""
    ).fetchone()
    assert tuple(preserved) == ("owner-1", "legacy-dataset", "v1", "b" * 64)
    assert connection.execute(
        "SELECT MAX(version) FROM schema_migrations"
    ).fetchone()[0] == 63
    connection.close()
