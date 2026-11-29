-- Study Management System
-- Relational schema for SQLite.
-- Module ownership is documented in docs/data_model.md.
-- This file defines persistence structure only; it does not implement business rules.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT NOT NULL UNIQUE,
    role          TEXT NOT NULL DEFAULT 'Registered User'
                  CHECK (role = 'Registered User'),
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- No password/credential columns are included because ADR-003 leaves the
-- authentication mechanism and credential-handling approach undecided.

CREATE TABLE IF NOT EXISTS tasks (
    task_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id             INTEGER NOT NULL,
    title               TEXT NOT NULL,
    description         TEXT,
    deadline_at         TEXT,
    completion_status   TEXT NOT NULL DEFAULT 'Incomplete'
                        CHECK (completion_status IN ('Incomplete', 'Completed')),
    completion_date     TEXT,
    external_source_key TEXT,
    source_task_key     TEXT,
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_tasks_user_status
    ON tasks(user_id, completion_status);
CREATE INDEX IF NOT EXISTS idx_tasks_user_deadline
    ON tasks(user_id, deadline_at);

-- Priority is persisted separately because Priority owns this data.
-- priority_value is intentionally opaque: the approved ranking formula,
-- scale, tie handling, and missing-deadline behavior are not specified.
CREATE TABLE IF NOT EXISTS task_priorities (
    priority_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id         INTEGER NOT NULL UNIQUE,
    priority_value  TEXT NOT NULL,
    calculated_at   TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS availability_entries (
    availability_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL,
    available_from  TEXT NOT NULL,
    available_until TEXT NOT NULL,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE RESTRICT,
    CHECK (available_until > available_from)
);

CREATE INDEX IF NOT EXISTS idx_availability_user_period
    ON availability_entries(user_id, available_from, available_until);

CREATE TABLE IF NOT EXISTS study_schedules (
    schedule_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS scheduled_study_sessions (
    scheduled_session_id INTEGER PRIMARY KEY AUTOINCREMENT,
    schedule_id          INTEGER NOT NULL,
    task_id              INTEGER,
    starts_at            TEXT NOT NULL,
    ends_at              TEXT NOT NULL,
    created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (schedule_id) REFERENCES study_schedules(schedule_id) ON DELETE RESTRICT,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id) ON DELETE RESTRICT,
    CHECK (ends_at > starts_at)
);

CREATE INDEX IF NOT EXISTS idx_scheduled_sessions_schedule_time
    ON scheduled_study_sessions(schedule_id, starts_at);
CREATE INDEX IF NOT EXISTS idx_scheduled_sessions_task
    ON scheduled_study_sessions(task_id);

CREATE TABLE IF NOT EXISTS recorded_study_sessions (
    recorded_session_id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id             INTEGER NOT NULL,
    session_date        TEXT NOT NULL,
    duration_seconds    INTEGER NOT NULL CHECK (duration_seconds >= 0),
    started_at          TEXT,
    ended_at            TEXT,
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id) ON DELETE RESTRICT,
    CHECK (
        started_at IS NULL OR ended_at IS NULL OR ended_at >= started_at
    )
);

CREATE INDEX IF NOT EXISTS idx_recorded_sessions_task_date
    ON recorded_study_sessions(task_id, session_date);

-- Timer state is persisted separately from completed Recorded Study Sessions.
-- No uniqueness rule limits concurrent timers because OQ-44 remains open.
CREATE TABLE IF NOT EXISTS study_timers (
    timer_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id              INTEGER NOT NULL,
    state                TEXT NOT NULL CHECK (state IN ('Running', 'Paused')),
    accumulated_seconds  INTEGER NOT NULL DEFAULT 0
                         CHECK (accumulated_seconds >= 0),
    current_started_at   TEXT,
    paused_at            TEXT,
    created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id) ON DELETE RESTRICT,
    CHECK (
        (state = 'Running' AND current_started_at IS NOT NULL AND paused_at IS NULL)
        OR (state = 'Paused' AND current_started_at IS NULL AND paused_at IS NOT NULL)
    )
);

CREATE INDEX IF NOT EXISTS idx_study_timers_task_state
    ON study_timers(task_id, state);

CREATE TABLE IF NOT EXISTS reminder_preferences (
    preference_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL UNIQUE,
    enabled       INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE RESTRICT
);

-- Separate reminder rules allow configurations for both supported reminder
-- targets. Multiple rules are structurally possible; exact choices/count remain open.
CREATE TABLE IF NOT EXISTS reminder_rules (
    reminder_rule_id INTEGER PRIMARY KEY AUTOINCREMENT,
    preference_id    INTEGER NOT NULL,
    target_type      TEXT NOT NULL
                     CHECK (target_type IN ('TaskDeadline', 'ScheduledStudySession')),
    lead_minutes     INTEGER NOT NULL CHECK (lead_minutes >= 0),
    is_enabled       INTEGER NOT NULL DEFAULT 1 CHECK (is_enabled IN (0, 1)),
    FOREIGN KEY (preference_id) REFERENCES reminder_preferences(preference_id)
        ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS reminders (
    reminder_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id              INTEGER NOT NULL,
    target_type          TEXT NOT NULL
                         CHECK (target_type IN ('TaskDeadline', 'ScheduledStudySession')),
    target_record_id     INTEGER NOT NULL,
    scheduled_for        TEXT NOT NULL,
    status               TEXT NOT NULL DEFAULT 'Pending'
                         CHECK (status IN ('Pending', 'Delivered', 'Cancelled', 'Failed')),
    delivered_at         TEXT,
    cancelled_at         TEXT,
    created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_reminders_user_status_time
    ON reminders(user_id, status, scheduled_for);
CREATE INDEX IF NOT EXISTS idx_reminders_target
    ON reminders(target_type, target_record_id, status);

-- External Integration owns staged records and synchronization logs.
-- source identifiers remain generic because the external source is not selected.
CREATE TABLE IF NOT EXISTS staged_imports (
    staged_import_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id             INTEGER NOT NULL,
    external_source_key TEXT NOT NULL,
    source_record_key   TEXT,
    payload_json        TEXT NOT NULL,
    staging_status      TEXT NOT NULL DEFAULT 'Staged'
                        CHECK (staging_status IN ('Staged', 'Validated', 'Accepted', 'Rejected')),
    accepted_task_id    INTEGER,
    received_at         TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    validated_at        TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE RESTRICT,
    FOREIGN KEY (accepted_task_id) REFERENCES tasks(task_id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_staged_imports_user_status
    ON staged_imports(user_id, staging_status);

CREATE TABLE IF NOT EXISTS sync_logs (
    sync_log_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id             INTEGER NOT NULL,
    external_source_key TEXT NOT NULL,
    outcome             TEXT NOT NULL
                        CHECK (outcome IN ('Started', 'Succeeded', 'Partial', 'Failed')),
    started_at          TEXT NOT NULL,
    completed_at        TEXT,
    details             TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_sync_logs_user_started
    ON sync_logs(user_id, started_at);

-- Persistence records for ADR-005 event identifiers, processing state,
-- retry bookkeeping, and ADR-002/ADR-005 operation/reconciliation logs.
-- This does not select an event broker or background-processing technology.
CREATE TABLE IF NOT EXISTS event_records (
    event_record_id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id        TEXT NOT NULL UNIQUE,
    event_type      TEXT NOT NULL,
    aggregate_type  TEXT NOT NULL,
    aggregate_id    TEXT NOT NULL,
    payload_json    TEXT NOT NULL,
    processing_status TEXT NOT NULL DEFAULT 'Pending'
                      CHECK (processing_status IN ('Pending', 'Processed', 'Failed')),
    attempt_count   INTEGER NOT NULL DEFAULT 0 CHECK (attempt_count >= 0),
    next_attempt_at TEXT,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    processed_at    TEXT,
    last_error      TEXT
);

CREATE INDEX IF NOT EXISTS idx_event_records_status_retry
    ON event_records(processing_status, next_attempt_at);

CREATE TABLE IF NOT EXISTS operation_logs (
    operation_log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    operation_type   TEXT NOT NULL,
    aggregate_type   TEXT,
    aggregate_id     TEXT,
    outcome          TEXT NOT NULL,
    event_id         TEXT,
    details          TEXT,
    occurred_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_operation_logs_event
    ON operation_logs(event_id);
