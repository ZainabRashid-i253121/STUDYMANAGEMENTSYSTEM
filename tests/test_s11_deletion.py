import Events
import Reminder
from Schedule import delete_scheduled_session, list_study_sessions
from Data_Access.database import connection_scope


def _session(db, user_id, day='2026-12-01'):
    with db.connection_scope() as conn:
        return conn.execute(
            "INSERT INTO study_sessions (user_id, session_date, start_time, end_time) "
            "VALUES (?, ?, '09:00', '10:00')", (user_id, day)
        ).lastrowid


def _reminder(db, user_id, session_id, status='pending'):
    with db.connection_scope() as conn:
        return conn.execute(
            "INSERT INTO reminders (user_id, session_id, event_type, remind_at, status) "
            "VALUES (?, ?, 'session', '2026-12-01T08:00:00+00:00', ?)",
            (user_id, session_id, status),
        ).lastrowid


def test_deletion_owner_publishes_event_and_reminder_cancellation(test_db, user_id):
    session_id = _session(test_db, user_id)
    reminder_id = _reminder(test_db, user_id, session_id)
    unrelated_session = _session(test_db, user_id, '2026-12-02')
    unrelated_reminder = _reminder(test_db, user_id, unrelated_session)
    Events.clear_handlers()
    Reminder.register_event_handlers()

    assert delete_scheduled_session(user_id, session_id) is True
    events = Events.list_events(user_id=user_id)
    deletion_event = next(e for e in events if e['event_type'] == 'scheduled_session.deleted')
    assert deletion_event['status'] == 'pending'
    assert Events.process_pending_events(user_id=user_id)['processed'] >= 1
    assert Events.process_pending_events(user_id=user_id)['processed'] == 0

    with test_db.connection_scope() as db:
        deleted = db.execute('SELECT status FROM study_sessions WHERE id=?', (session_id,)).fetchone()
        assert deleted['status'] == 'cancelled'
        rows = db.execute('SELECT id, status FROM reminders ORDER BY id').fetchall()
    statuses = {r['id']: r['status'] for r in rows}
    assert statuses[reminder_id] == 'cancelled'
    assert statuses[unrelated_reminder] == 'pending'
    assert unrelated_session in [s['id'] for s in list_study_sessions(user_id)]


def test_delete_nonexistent_or_other_users_session_is_false(test_db, user_id):
    other_user = 99999
    session_id = _session(test_db, user_id)
    assert delete_scheduled_session(other_user, session_id) is False
    assert delete_scheduled_session(user_id, 999999) is False
    assert session_id in [s['id'] for s in list_study_sessions(user_id)]


def test_deletion_event_processing_is_repeat_safe(test_db, user_id):
    session_id = _session(test_db, user_id)
    reminder_id = _reminder(test_db, user_id, session_id)
    Events.clear_handlers()
    Reminder.register_event_handlers()
    assert delete_scheduled_session(user_id, session_id)
    first = Events.process_pending_events(user_id=user_id)
    second = Events.process_pending_events(user_id=user_id)
    assert first['processed'] == 1
    assert second['processed'] == 0
    with test_db.connection_scope() as db:
        row = db.execute('SELECT status FROM reminders WHERE id=?', (reminder_id,)).fetchone()
    assert row['status'] == 'cancelled'


def test_failed_delete_does_not_publish_event(test_db, user_id):
    assert delete_scheduled_session(user_id, 999999) is False
    assert not [e for e in Events.list_events(user_id=user_id)
                if e['event_type'] == 'scheduled_session.deleted']
