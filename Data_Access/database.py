"""Centralized SQLite connection and schema initialization."""
from contextlib import contextmanager
from pathlib import Path
import json
import sqlite3

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_ROOT / "instance" / "study_management.db"

def get_connection():
    """Return a configured SQLite connection with foreign keys enabled."""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

@contextmanager
def connection_scope():
    """Yield a connection, committing on success and always closing it."""
    connection = get_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


@contextmanager
def _connection_scope(connection=None):
    """Reuse a caller's domain transaction or open a Data Access transaction."""
    if connection is not None:
        yield connection
    else:
        with connection_scope() as opened:
            yield opened


class _DataAccessTransaction:
    """Controlled persistence operations bound to one Data Access transaction."""

    def __init__(self, connection):
        self.__connection = connection

    def select_active_study_timer(self, user_id, timer_id):
        return select_active_study_timer(
            user_id, timer_id, connection=self.__connection
        )

    def select_task(self, user_id, task_id):
        return select_task(user_id, task_id, connection=self.__connection)

    def select_task_deadline(self, user_id, task_id):
        return select_task_deadline(user_id, task_id, connection=self.__connection)

    def update_task_deadline(self, user_id, task_id, deadline, deadline_at):
        return update_task_deadline(
            self.__connection, user_id, task_id, deadline, deadline_at
        )

    def select_tasks_for_conflict(self, user_id):
        return select_tasks_for_conflict(user_id, connection=self.__connection)

    def select_running_study_timers_for_task(self, user_id, task_id):
        return select_running_study_timers_for_task(
            user_id, task_id, connection=self.__connection
        )

    def update_active_study_timer(
        self, user_id, timer_id, *, expected_status, status, elapsed_ms,
        running_since_utc,
    ):
        return update_active_study_timer(
            self.__connection, user_id, timer_id,
            expected_status=expected_status, status=status,
            elapsed_ms=elapsed_ms, running_since_utc=running_since_utc,
        )

    def delete_active_study_timer(self, user_id, timer_id, *, expected_status=None):
        return delete_active_study_timer(
            self.__connection, user_id, timer_id, expected_status=expected_status
        )

    def insert_recorded_study_session(
        self, user_id, task_id, session_date, duration_ms,
        started_at_utc, stopped_at_utc,
    ):
        return insert_recorded_study_session(
            self.__connection, user_id, task_id, session_date, duration_ms,
            started_at_utc, stopped_at_utc,
        )

    def select_task_status(self, user_id, task_id):
        return select_task_status(user_id, task_id, connection=self.__connection)

    def update_task_status(self, user_id, task_id, status, completed_at):
        return update_task_status(
            self.__connection, user_id, task_id, status, completed_at
        )

    def delete_scheduled_session(self, user_id, session_id):
        cursor = self.__connection.execute(
            "UPDATE study_sessions SET status = \"cancelled\" WHERE id = ? AND user_id = ? AND status = \"scheduled\"",
            (session_id, user_id),
        )
        return cursor.rowcount == 1

    def insert_event(self, event_id, event_type, user_id, payload):
        from Data_Access import event_store

        event_store.insert_event(
            self.__connection, event_id, event_type, user_id, payload
        )


def run_in_transaction(operation):
    """Run controlled Data Access operations in one managed transaction."""
    with connection_scope() as connection:
        return operation(_DataAccessTransaction(connection))


def insert_task(user_id, title, course, deadline, deadline_at, source_import_id):
    with connection_scope() as db:
        cursor = db.execute(
            "INSERT INTO tasks (user_id, title, course, deadline, deadline_at, source_import_id) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, title, course, deadline, deadline_at, source_import_id),
        )
        return cursor.lastrowid


def select_task_id_by_source_import(user_id, source_import_id):
    with connection_scope() as db:
        row = db.execute(
            "SELECT id FROM tasks WHERE user_id = ? AND source_import_id = ?",
            (user_id, source_import_id),
        ).fetchone()
    return row["id"] if row else None


def select_task(user_id, task_id, *, connection=None):
    with _connection_scope(connection) as db:
        row = db.execute(
            "SELECT id, user_id, title, course, deadline, deadline_at, "
            "study_duration_minutes, status, completed_at, created_at "
            "FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id)
        ).fetchone()
    return dict(row) if row else None


def select_tasks(user_id, status=None):
    sql = (
        "SELECT id, user_id, title, course, deadline, deadline_at, "
        "study_duration_minutes, status, completed_at, created_at "
        "FROM tasks WHERE user_id = ?"
    )
    params = [user_id]
    if status is not None:
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY deadline IS NULL, deadline, id"
    with connection_scope() as db:
        rows = db.execute(sql, params).fetchall()
    return [dict(row) for row in rows]


def select_tasks_for_conflict(user_id, *, connection=None):
    with _connection_scope(connection) as db:
        rows = db.execute(
            "SELECT id, deadline_at FROM tasks WHERE user_id = ?", (user_id,)
        ).fetchall()
    return [dict(row) for row in rows]


def select_task_deadline(user_id, task_id, *, connection=None):
    with _connection_scope(connection) as db:
        row = db.execute(
            "SELECT deadline, deadline_at FROM tasks WHERE id = ? AND user_id = ?",
            (task_id, user_id),
        ).fetchone()
    return dict(row) if row else None


def update_task_deadline(connection, user_id, task_id, deadline, deadline_at):
    cursor = connection.execute(
        "UPDATE tasks SET deadline = ?, deadline_at = ? WHERE id = ? AND user_id = ?",
        (deadline, deadline_at, task_id, user_id),
    )
    return cursor.rowcount == 1


def update_study_duration(user_id, task_id, duration):
    with connection_scope() as db:
        cursor = db.execute(
            "UPDATE tasks SET study_duration_minutes = ? WHERE id = ? AND user_id = ?",
            (duration, task_id, user_id),
        )
    return cursor.rowcount == 1


def select_completion_summary(user_id):
    with connection_scope() as db:
        row = db.execute(
            "SELECT COUNT(*) AS total, "
            "SUM(CASE WHEN status = 'incomplete' THEN 1 ELSE 0 END) AS incomplete, "
            "SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed "
            "FROM tasks WHERE user_id = ?", (user_id,),
        ).fetchone()
    return dict(row)


def insert_active_study_timer(user_id, task_id, started_at_utc, started_local_date):
    """Create a Task Management-owned active timer for an owned task."""
    with connection_scope() as db:
        cursor = db.execute(
            "INSERT INTO active_study_timers "
            "(user_id, task_id, status, elapsed_ms, running_since_utc, "
            "started_at_utc, started_local_date) "
            "SELECT ?, id, 'running', 0, ?, ?, ? FROM tasks "
            "WHERE id = ? AND user_id = ?",
            (user_id, started_at_utc, started_at_utc, started_local_date, task_id, user_id),
        )
        return cursor.lastrowid if cursor.rowcount else None


def select_active_study_timers(user_id):
    """Return only the authenticated user's persisted running/paused timers."""
    with connection_scope() as db:
        rows = db.execute(
            "SELECT id, user_id, task_id, status, elapsed_ms, running_since_utc, "
            "started_at_utc, started_local_date, created_at "
            "FROM active_study_timers WHERE user_id = ? ORDER BY id",
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def select_active_study_timer(user_id, timer_id, *, connection=None):
    with _connection_scope(connection) as db:
        row = db.execute(
            "SELECT id, user_id, task_id, status, elapsed_ms, running_since_utc, "
            "started_at_utc, started_local_date, created_at "
            "FROM active_study_timers WHERE id = ? AND user_id = ?",
            (timer_id, user_id),
        ).fetchone()
    return dict(row) if row else None


def select_running_study_timers_for_task(user_id, task_id, *, connection=None):
    with _connection_scope(connection) as db:
        rows = db.execute(
            "SELECT id, user_id, task_id, status, elapsed_ms, running_since_utc, "
            "started_at_utc, started_local_date, created_at "
            "FROM active_study_timers WHERE user_id = ? AND task_id = ? AND status = 'running' "
            "ORDER BY id",
            (user_id, task_id),
        ).fetchall()
    return [dict(row) for row in rows]


def update_active_study_timer(
    connection, user_id, timer_id, *, expected_status, status, elapsed_ms, running_since_utc
):
    cursor = connection.execute(
        "UPDATE active_study_timers SET status = ?, elapsed_ms = ?, running_since_utc = ? "
        "WHERE id = ? AND user_id = ? AND status = ?",
        (status, elapsed_ms, running_since_utc, timer_id, user_id, expected_status),
    )
    return cursor.rowcount == 1


def delete_active_study_timer(connection, user_id, timer_id, *, expected_status=None):
    sql = "DELETE FROM active_study_timers WHERE id = ? AND user_id = ?"
    params = [timer_id, user_id]
    if expected_status is not None:
        sql += " AND status = ?"
        params.append(expected_status)
    return connection.execute(sql, params).rowcount == 1


def insert_recorded_study_session(
    connection, user_id, task_id, session_date, duration_ms,
    started_at_utc, stopped_at_utc,
):
    cursor = connection.execute(
        "INSERT INTO recorded_study_sessions "
        "(user_id, task_id, session_date, duration_ms, started_at_utc, stopped_at_utc) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, task_id, session_date, duration_ms, started_at_utc, stopped_at_utc),
    )
    return cursor.lastrowid


def select_recorded_study_sessions(user_id, task_id=None):
    with connection_scope() as db:
        sql = (
            "SELECT id, user_id, task_id, session_date, duration_ms, started_at_utc, "
            "stopped_at_utc, created_at FROM recorded_study_sessions WHERE user_id = ?"
        )
        params = [user_id]
        if task_id is not None:
            sql += " AND task_id = ?"
            params.append(task_id)
        rows = db.execute(
            sql + " ORDER BY session_date, started_at_utc, id", params
        ).fetchall()
    return [dict(row) for row in rows]


def select_recorded_study_time_totals(user_id):
    with connection_scope() as db:
        rows = db.execute(
            "SELECT task_id, SUM(duration_ms) AS total_duration_ms "
            "FROM recorded_study_sessions WHERE user_id = ? GROUP BY task_id",
            (user_id,),
        ).fetchall()
    return {row["task_id"]: row["total_duration_ms"] for row in rows}


def select_task_status(user_id, task_id, *, connection=None):
    with _connection_scope(connection) as db:
        row = db.execute(
            "SELECT status FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id)
        ).fetchone()
    return row["status"] if row else None


def update_task_status(connection, user_id, task_id, status, completed_at):
    cursor = connection.execute(
        "UPDATE tasks SET status = ?, completed_at = ? WHERE id = ? AND user_id = ?",
        (status, completed_at, task_id, user_id),
    )
    return cursor.rowcount == 1


def insert_availability(user_id, day_of_week, start_time, end_time):
    """Persist one Schedule-owned availability period."""
    with connection_scope() as connection:
        cursor = connection.execute(
            "INSERT INTO availability (user_id, day_of_week, start_time, end_time) "
            "VALUES (?, ?, ?, ?)",
            (user_id, day_of_week, start_time, end_time),
        )
        return cursor.lastrowid


def select_availability(user_id):
    """Return a user's saved availability periods."""
    with connection_scope() as connection:
        rows = connection.execute(
            "SELECT id, user_id, day_of_week, start_time, end_time, created_at "
            "FROM availability WHERE user_id = ? ORDER BY day_of_week, start_time",
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def update_availability(user_id, availability_id, day_of_week, start_time, end_time):
    """Update an availability period only when it belongs to the supplied user."""
    with connection_scope() as connection:
        cursor = connection.execute(
            "UPDATE availability SET day_of_week = ?, start_time = ?, end_time = ? "
            "WHERE id = ? AND user_id = ?",
            (day_of_week, start_time, end_time, availability_id, user_id),
        )
        return availability_id if cursor.rowcount else None


def insert_study_session(user_id, session_date, start_time, end_time, task_id=None, notes=None):
    """Persist one Schedule-owned study session."""
    with connection_scope() as connection:
        cursor = connection.execute(
            "INSERT INTO study_sessions "
            "(user_id, task_id, session_date, start_time, end_time, notes) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, task_id, session_date, start_time, end_time, notes),
        )
        return cursor.lastrowid


def select_study_sessions(user_id):
    """Return a user's scheduled-study-session records in chronological order."""
    with connection_scope() as connection:
        rows = connection.execute(
            "SELECT id, user_id, task_id, session_date, start_time, end_time, status, notes, created_at "
            "FROM study_sessions WHERE user_id = ? ORDER BY session_date, start_time",
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def insert_study_sessions(user_id, sessions):
    """Persist a generated batch atomically and return its session IDs."""
    session_ids = []
    with connection_scope() as connection:
        for session in sessions:
            cursor = connection.execute(
                "INSERT INTO study_sessions "
                "(user_id, task_id, session_date, start_time, end_time) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, session["task_id"], session["session_date"],
                 session["start_time"], session["end_time"]),
            )
            session_ids.append(cursor.lastrowid)
    return session_ids


def create_schedule_adjustment(user_id, payload):
    """Persist a Schedule-owned adjustment proposal for explicit user review."""
    with connection_scope() as connection:
        cursor = connection.execute(
            "INSERT INTO schedule_adjustments (user_id, payload) VALUES (?, ?)",
            (user_id, json.dumps(payload, sort_keys=True)),
        )
        return cursor.lastrowid


def select_schedule_adjustments(user_id):
    with connection_scope() as connection:
        rows = connection.execute(
            "SELECT id, user_id, status, payload, created_at, updated_at "
            "FROM schedule_adjustments WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ).fetchall()
    return [_decode_schedule_adjustment(row) for row in rows]


def select_schedule_adjustment(user_id, adjustment_id):
    with connection_scope() as connection:
        row = connection.execute(
            "SELECT id, user_id, status, payload, created_at, updated_at "
            "FROM schedule_adjustments WHERE id = ? AND user_id = ?",
            (adjustment_id, user_id),
        ).fetchone()
    return _decode_schedule_adjustment(row)


def set_schedule_adjustment_status(db, user_id, adjustment_id, status):
    cursor = db.execute(
        "UPDATE schedule_adjustments SET status = ?, updated_at = CURRENT_TIMESTAMP "
        "WHERE id = ? AND user_id = ? AND status = 'proposed'",
        (status, adjustment_id, user_id),
    )
    return cursor.rowcount == 1


def update_scheduled_session_time(db, user_id, session):
    """Update only date/time, guarded by the proposal's original session values."""
    cursor = db.execute(
        "UPDATE study_sessions SET session_date = ?, start_time = ?, end_time = ? "
        "WHERE id = ? AND user_id = ? AND status = 'scheduled' AND task_id IS ? "
        "AND session_date = ? AND start_time = ? AND end_time = ? AND notes IS ?",
        (session["new_session_date"], session["new_start_time"], session["new_end_time"],
         session["id"], user_id, session["task_id"], session["old_session_date"],
         session["old_start_time"], session["old_end_time"], session["notes"]),
    )
    return cursor.rowcount == 1


class _ScheduleAdjustmentConflict(Exception):
    """Signal a stale adjustment so the enclosing transaction rolls back."""


def persist_schedule_adjustment(user_id, adjustment_id, updates, publish_event):
    """Atomically persist confirmed session times, their events, and proposal status."""
    try:
        with connection_scope() as connection:
            for session, event_payload in updates:
                if not update_scheduled_session_time(connection, user_id, session):
                    raise _ScheduleAdjustmentConflict
                publish_event(
                    "scheduled_session.rescheduled", user_id, event_payload,
                    db=connection,
                )
            if not set_schedule_adjustment_status(
                connection, user_id, adjustment_id, "applied"
            ):
                raise _ScheduleAdjustmentConflict
    except _ScheduleAdjustmentConflict:
        return False
    return True


def reject_schedule_adjustment(user_id, adjustment_id):
    """Mark one user's pending adjustment as rejected."""
    with connection_scope() as connection:
        return set_schedule_adjustment_status(
            connection, user_id, adjustment_id, "rejected"
        )


def select_pending_session_reminders(user_id, session_id):
    with connection_scope() as connection:
        rows = connection.execute(
            "SELECT id, remind_at, offset_seconds FROM reminders "
            "WHERE user_id = ? AND session_id = ? AND event_type = 'session' "
            "AND status = 'pending' ORDER BY id",
            (user_id, session_id),
        ).fetchall()
    return [dict(row) for row in rows]


def update_pending_session_reminder(user_id, reminder_id, event_at, remind_at, *, skipped, notice=None):
    status = "skipped" if skipped else "pending"
    with connection_scope() as connection:
        cursor = connection.execute(
            "UPDATE reminders SET event_at = ?, remind_at = ?, status = ?, "
            "last_attempt_at = NULL, claim_token = NULL, claim_expires_at = NULL, "
            "updated_at = CURRENT_TIMESTAMP WHERE id = ? AND user_id = ? AND status = 'pending'",
            (event_at, remind_at, status, reminder_id, user_id),
        )
        if cursor.rowcount == 1 and skipped and notice:
            connection.execute(
                "INSERT INTO reminder_notices (user_id, reminder_id, notice_type, message) "
                "VALUES (?, ?, 'skipped', ?)", (user_id, reminder_id, notice)
            )
        return cursor.rowcount == 1


def _decode_schedule_adjustment(row):
    if row is None:
        return None
    data = dict(row)
    data["payload"] = json.loads(data["payload"])
    return data

def init_db():
    """Create all application tables; safe to call repeatedly."""
    schema = """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT NOT NULL UNIQUE COLLATE NOCASE,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL CHECK (role = 'Registered User'),
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 1 AND 200),
        course TEXT,
        deadline TEXT,
        deadline_at TEXT,
        study_duration_minutes INTEGER CHECK (study_duration_minutes IS NULL OR study_duration_minutes > 0),
        status TEXT NOT NULL DEFAULT 'incomplete'
            CHECK (status IN ('incomplete', 'completed')),
        completed_at TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        source_import_id INTEGER,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        UNIQUE (id, user_id)
    );
    CREATE INDEX IF NOT EXISTS idx_tasks_user_id ON tasks(user_id);
    CREATE TABLE IF NOT EXISTS task_priorities (
        task_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        priority TEXT NOT NULL CHECK (priority IN ('High', 'Medium', 'Low', 'Undetermined')),
        days_until_deadline INTEGER,
        deadline TEXT,
        priority_requires_review INTEGER NOT NULL DEFAULT 0 CHECK (priority_requires_review IN (0, 1)),
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (task_id, user_id),
        FOREIGN KEY (task_id, user_id) REFERENCES tasks(id, user_id) ON DELETE CASCADE
    );
    CREATE INDEX IF NOT EXISTS idx_task_priorities_user_id ON task_priorities(user_id);
    CREATE TABLE IF NOT EXISTS study_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        task_id INTEGER,
        session_date TEXT NOT NULL,
        start_time TEXT NOT NULL,
        end_time TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'scheduled'
            CHECK (status IN ('scheduled', 'completed', 'cancelled')),
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (task_id, user_id) REFERENCES tasks(id, user_id),
        CHECK (start_time < end_time)
    );
    CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON study_sessions(user_id);
    CREATE TABLE IF NOT EXISTS schedule_adjustments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'proposed'
            CHECK (status IN ('proposed', 'applied', 'rejected')),
        payload TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    CREATE INDEX IF NOT EXISTS idx_schedule_adjustments_user ON schedule_adjustments(user_id, id);
    CREATE TABLE IF NOT EXISTS reminder_preferences (
        user_id INTEGER PRIMARY KEY,
        enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
        deadline_enabled INTEGER NOT NULL DEFAULT 1 CHECK (deadline_enabled IN (0, 1)),
        session_enabled INTEGER NOT NULL DEFAULT 1 CHECK (session_enabled IN (0, 1)),
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        task_id INTEGER,
        session_id INTEGER,
        event_type TEXT NOT NULL DEFAULT 'general'
            CHECK (event_type IN ('deadline', 'session', 'general')),
        remind_at TEXT NOT NULL,
        event_at TEXT,
        offset_seconds INTEGER,
        status TEXT NOT NULL DEFAULT 'pending'
            CHECK (status IN ('pending', 'delivering', 'delivered', 'dismissed', 'cancelled', 'skipped')),
        message TEXT,
        attempts INTEGER NOT NULL DEFAULT 0,
        last_error TEXT,
        last_attempt_at TEXT,
        claim_token TEXT,
        claim_expires_at TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (task_id, user_id) REFERENCES tasks(id, user_id),
        FOREIGN KEY (session_id) REFERENCES study_sessions(id),
        CHECK ((event_type = 'deadline' AND task_id IS NOT NULL AND session_id IS NULL) OR
               (event_type = 'session' AND session_id IS NOT NULL AND task_id IS NULL) OR
               (event_type = 'general' AND task_id IS NULL AND session_id IS NULL))
    );
    CREATE INDEX IF NOT EXISTS idx_reminders_user_id ON reminders(user_id);
    CREATE INDEX IF NOT EXISTS idx_reminders_due ON reminders(user_id, status, remind_at);
    CREATE TABLE IF NOT EXISTS reminder_notices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        reminder_id INTEGER,
        notice_type TEXT NOT NULL,
        message TEXT NOT NULL,
        dismissed INTEGER NOT NULL DEFAULT 0 CHECK (dismissed IN (0, 1)),
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (reminder_id) REFERENCES reminders(id) ON DELETE SET NULL
    );
    CREATE INDEX IF NOT EXISTS idx_reminder_notices_user ON reminder_notices(user_id, dismissed, id);
    CREATE TABLE IF NOT EXISTS availability (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        day_of_week INTEGER NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),
        start_time TEXT NOT NULL,
        end_time TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        CHECK (start_time < end_time)
    );
    CREATE INDEX IF NOT EXISTS idx_availability_user_id ON availability(user_id);
    CREATE TABLE IF NOT EXISTS staged_imports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        source TEXT NOT NULL,
        title TEXT NOT NULL,
        course TEXT,
        deadline TEXT NOT NULL,
        deadline_at TEXT,
        status TEXT NOT NULL DEFAULT 'staged'
            CHECK (status IN ('staged', 'accepted', 'rejected')),
        accepted_task_id INTEGER,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (accepted_task_id, user_id) REFERENCES tasks(id, user_id)
    );
    CREATE INDEX IF NOT EXISTS idx_staged_imports_user_id ON staged_imports(user_id);
    -- PROVISIONAL pending G-01 / G-12: in-application event records (plan S01).
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id TEXT NOT NULL UNIQUE,
        event_type TEXT NOT NULL,
        user_id INTEGER NOT NULL,
        payload TEXT NOT NULL DEFAULT '{}',
        status TEXT NOT NULL DEFAULT 'pending'
            CHECK (status IN ('pending', 'processed', 'failed')),
        attempts INTEGER NOT NULL DEFAULT 0,
        last_error TEXT,
        next_attempt_at TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        processed_at TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    CREATE INDEX IF NOT EXISTS idx_events_status ON events(status);
    CREATE TABLE IF NOT EXISTS processed_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id TEXT NOT NULL,
        consumer TEXT NOT NULL,
        processed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (event_id) REFERENCES events(event_id) ON DELETE CASCADE,
        UNIQUE (event_id, consumer)
    );
    CREATE TABLE IF NOT EXISTS sync_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        source TEXT NOT NULL,
        outcome TEXT NOT NULL,
        details TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """
    with connection_scope() as connection:
        connection.executescript(schema)
        # Small forward-compatible migration for databases created by S01-S03.
        task_columns = {row[1] for row in connection.execute("PRAGMA table_info(tasks)")}
        if "source_import_id" not in task_columns:
            connection.execute("ALTER TABLE tasks ADD COLUMN source_import_id INTEGER")
        if "deadline_at" not in task_columns:
            connection.execute("ALTER TABLE tasks ADD COLUMN deadline_at TEXT")
        if "study_duration_minutes" not in task_columns:
            connection.execute(
                "ALTER TABLE tasks ADD COLUMN study_duration_minutes INTEGER "
                "CHECK (study_duration_minutes IS NULL OR study_duration_minutes > 0)"
            )
        staged_columns = {row[1] for row in connection.execute("PRAGMA table_info(staged_imports)")}
        if "deadline_at" not in staged_columns:
            connection.execute("ALTER TABLE staged_imports ADD COLUMN deadline_at TEXT")
        connection.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_tasks_import_once "
            "ON tasks(user_id, source_import_id) WHERE source_import_id IS NOT NULL"
        )
    _migrate_tasks_table_if_legacy()
    _init_study_timer_tables()
    _migrate_reminders_table_if_legacy()
    return True


def _init_study_timer_tables():
    """Create Task Management's recorded-session and recoverable-timer storage."""
    with connection_scope() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS recorded_study_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                task_id INTEGER NOT NULL,
                session_date TEXT NOT NULL,
                duration_ms INTEGER NOT NULL CHECK (duration_ms >= 0),
                started_at_utc TEXT NOT NULL,
                stopped_at_utc TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (task_id, user_id) REFERENCES tasks(id, user_id)
            )
        """)
        db.execute(
            "CREATE INDEX IF NOT EXISTS idx_recorded_sessions_user_task "
            "ON recorded_study_sessions(user_id, task_id, session_date)"
        )
        db.execute("""
            CREATE TABLE IF NOT EXISTS active_study_timers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                task_id INTEGER NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('running', 'paused')),
                elapsed_ms INTEGER NOT NULL DEFAULT 0 CHECK (elapsed_ms >= 0),
                running_since_utc TEXT,
                started_at_utc TEXT NOT NULL,
                started_local_date TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (task_id, user_id) REFERENCES tasks(id, user_id),
                CHECK ((status = 'running' AND running_since_utc IS NOT NULL) OR
                       (status = 'paused' AND running_since_utc IS NULL))
            )
        """)
        db.execute(
            "CREATE INDEX IF NOT EXISTS idx_active_study_timers_user_task "
            "ON active_study_timers(user_id, task_id, status)"
        )


_TASKS_TABLE_SQL = """
    CREATE TABLE tasks_new (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 1 AND 200),
        course TEXT,
        deadline TEXT,
        deadline_at TEXT,
        study_duration_minutes INTEGER CHECK (study_duration_minutes IS NULL OR study_duration_minutes > 0),
        status TEXT NOT NULL DEFAULT 'incomplete'
            CHECK (status IN ('incomplete', 'completed')),
        completed_at TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        source_import_id INTEGER,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        UNIQUE (id, user_id)
    )
"""


def _tasks_table_is_legacy(connection):
    """True when tasks still has a NOT NULL deadline or the old status values."""
    info = connection.execute("PRAGMA table_info(tasks)").fetchall()
    deadline_not_null = any(row[1] == "deadline" and row[3] == 1 for row in info)
    row = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'tasks'"
    ).fetchone()
    old_status = bool(row and row[0] and "'pending'" in row[0])
    return deadline_not_null or old_status


def _migrate_tasks_table_if_legacy():
    """Rebuild ``tasks`` for databases created before the plan v0.2 gap-fix.

    SQLite cannot drop NOT NULL or change a CHECK in place, so the table is
    rebuilt (SQLite's documented 12-step procedure). Rows are preserved;
    ``pending`` and ``in_progress`` become ``incomplete``. Foreign keys that
    point at tasks(id, user_id) keep working because ids are copied unchanged.
    """
    connection = sqlite3.connect(DATABASE_PATH, isolation_level=None)
    try:
        connection.row_factory = sqlite3.Row
        if not _tasks_table_is_legacy(connection):
            return
        connection.execute("PRAGMA foreign_keys = OFF")
        connection.execute("BEGIN")
        try:
            columns = {row[1] for row in connection.execute("PRAGMA table_info(tasks)")}
            import_col = "source_import_id" if "source_import_id" in columns else "NULL"
            duration_col = "study_duration_minutes" if "study_duration_minutes" in columns else "NULL"
            connection.execute(_TASKS_TABLE_SQL)
            connection.execute(
                "INSERT INTO tasks_new (id, user_id, title, course, deadline, deadline_at, "
                "study_duration_minutes, status, completed_at, created_at, source_import_id) "
                "SELECT id, user_id, title, course, deadline, "
                f"NULL, {duration_col}, "
                "CASE WHEN status = 'completed' THEN 'completed' ELSE 'incomplete' END, "
                f"completed_at, created_at, {import_col} FROM tasks"
            )
            connection.execute("DROP TABLE tasks")
            connection.execute("ALTER TABLE tasks_new RENAME TO tasks")
            connection.execute("CREATE INDEX IF NOT EXISTS idx_tasks_user_id ON tasks(user_id)")
            connection.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_tasks_import_once "
                "ON tasks(user_id, source_import_id) WHERE source_import_id IS NOT NULL"
            )
            if connection.execute("PRAGMA foreign_key_check").fetchall():
                raise sqlite3.IntegrityError("Foreign key check failed after tasks migration.")
            connection.execute("COMMIT")
        except Exception:
            connection.execute("ROLLBACK")
            raise
        finally:
            connection.execute("PRAGMA foreign_keys = ON")
    finally:
        connection.close()


def _migrate_reminders_table_if_legacy():
    """Extend the original S01 reminder table without discarding existing rows."""
    connection = sqlite3.connect(DATABASE_PATH, isolation_level=None)
    try:
        connection.row_factory = sqlite3.Row
        columns = {row[1] for row in connection.execute("PRAGMA table_info(reminders)")}
        if "event_type" in columns and "session_id" in columns and "claim_token" in columns:
            return
        connection.execute("PRAGMA foreign_keys = OFF")
        connection.execute("BEGIN")
        try:
            connection.execute("""
                CREATE TABLE reminders_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL, task_id INTEGER, session_id INTEGER,
                    event_type TEXT NOT NULL DEFAULT 'general'
                        CHECK (event_type IN ('deadline', 'session', 'general')),
                    remind_at TEXT NOT NULL, event_at TEXT, offset_seconds INTEGER,
                    status TEXT NOT NULL DEFAULT 'pending'
                        CHECK (status IN ('pending', 'delivering', 'delivered', 'dismissed', 'cancelled', 'skipped')),
                    message TEXT, attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT,
                    last_attempt_at TEXT, claim_token TEXT, claim_expires_at TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (task_id, user_id) REFERENCES tasks(id, user_id),
                    FOREIGN KEY (session_id) REFERENCES study_sessions(id),
                    CHECK ((event_type = 'deadline' AND task_id IS NOT NULL AND session_id IS NULL) OR
                           (event_type = 'session' AND session_id IS NOT NULL AND task_id IS NULL) OR
                           (event_type = 'general' AND task_id IS NULL AND session_id IS NULL))
                )
            """)
            old_columns = columns
            event_type_expr = (
                "CASE WHEN task_id IS NOT NULL THEN 'deadline' ELSE 'general' END"
                if "task_id" in old_columns else "'general'"
            )
            task_id_expr = "task_id" if "task_id" in old_columns else "NULL"
            remind_at_expr = "remind_at" if "remind_at" in old_columns else "CURRENT_TIMESTAMP"
            status_expr = (
                "CASE WHEN status IN ('pending','delivered','dismissed') THEN status ELSE 'pending' END"
                if "status" in old_columns else "'pending'"
            )
            message_expr = "message" if "message" in old_columns else "NULL"
            created_expr = "created_at" if "created_at" in old_columns else "CURRENT_TIMESTAMP"
            connection.execute(f"""
                INSERT INTO reminders_new
                    (id,user_id,task_id,event_type,remind_at,status,message,created_at)
                SELECT id,user_id,{task_id_expr},{event_type_expr},{remind_at_expr},
                       {status_expr},{message_expr},{created_expr}
                FROM reminders
            """)
            connection.execute("DROP TABLE reminders")
            connection.execute("ALTER TABLE reminders_new RENAME TO reminders")
            connection.execute("CREATE INDEX IF NOT EXISTS idx_reminders_user_id ON reminders(user_id)")
            connection.execute("CREATE INDEX IF NOT EXISTS idx_reminders_due ON reminders(user_id,status,remind_at)")
            if connection.execute("PRAGMA foreign_key_check").fetchall():
                raise sqlite3.IntegrityError("Foreign key check failed after reminders migration.")
            connection.execute("COMMIT")
        except Exception:
            connection.execute("ROLLBACK")
            raise
        finally:
            connection.execute("PRAGMA foreign_keys = ON")
    finally:
        connection.close()
