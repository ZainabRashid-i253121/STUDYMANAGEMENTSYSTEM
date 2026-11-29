from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import Task_Management
from Data_Access import database
from Domain_Rules import DomainRuleError, validate_study_timer_local_date
from Task_Management import (
    create_task,
    get_task,
    list_active_study_timers,
    list_recorded_study_sessions,
    list_recorded_study_time_totals,
    pause_study_timer,
    resume_study_timer,
    start_study_timer,
    stop_study_timer,
    transition_task_status,
)


def _clock(monkeypatch, *values):
    moments = iter(values)
    monkeypatch.setattr(Task_Management, "_utc_now", lambda: next(moments))


def _create_user(email):
    with database.connection_scope() as db:
        row = db.execute(
            "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
            (email, "test-hash", "Registered User"),
        )
        return row.lastrowid


def test_timer_pause_resume_excludes_paused_time_and_records_start_date(
    test_db, user_id, monkeypatch
):
    task_id = create_task(user_id, "Read a chapter", "2099-12-01")
    with test_db.connection_scope() as db:
        db.execute(
            "INSERT INTO task_priorities "
            "(task_id, user_id, priority, days_until_deadline, deadline) "
            "VALUES (?, ?, 'High', 10, '2099-12-01')",
            (task_id, user_id),
        )
    start = datetime(2026, 11, 29, 9, tzinfo=timezone.utc)
    pause = start + timedelta(seconds=10, milliseconds=500)
    resume = pause + timedelta(hours=2)
    stop = resume + timedelta(seconds=5, milliseconds=250)
    _clock(monkeypatch, start, pause, resume, stop, stop + timedelta(seconds=1))

    timer_id = start_study_timer(user_id, task_id, "2026-11-29")
    assert pause_study_timer(user_id, timer_id) == timer_id
    assert resume_study_timer(user_id, timer_id) == timer_id
    session_id = stop_study_timer(user_id, timer_id)

    record = list_recorded_study_sessions(user_id, task_id)[0]
    assert record["id"] == session_id
    assert record["duration_ms"] == 15_750
    assert record["session_date"] == "2026-11-29"
    assert list_active_study_timers(user_id) == []
    assert list_recorded_study_time_totals(user_id) == {task_id: 15_750}
    assert test_db.select_study_sessions(user_id) == []
    assert get_task(user_id, task_id)["deadline"] == "2099-12-01"
    with test_db.connection_scope() as db:
        priority = db.execute(
            "SELECT priority, days_until_deadline, deadline FROM task_priorities "
            "WHERE user_id = ? AND task_id = ?", (user_id, task_id)
        ).fetchone()
    assert tuple(priority) == ("High", 10, "2099-12-01")


def test_session_keeps_start_local_date_when_it_crosses_midnight(
    test_db, user_id, monkeypatch
):
    task_id = create_task(user_id, "Late study session")
    start = datetime(2026, 11, 29, 23, 59, 58, tzinfo=timezone.utc)
    stop = start + timedelta(seconds=4)
    _clock(monkeypatch, start, stop)

    timer_id = start_study_timer(user_id, task_id, "2026-11-29")
    stop_study_timer(user_id, timer_id)

    record = list_recorded_study_sessions(user_id, task_id)[0]
    assert record["session_date"] == "2026-11-29"
    assert record["duration_ms"] == 4_000


def test_running_timer_recovers_elapsed_time_and_paused_state(test_db, user_id, monkeypatch):
    task_id = create_task(user_id, "Review notes")
    start = datetime(2026, 11, 29, 10, tzinfo=timezone.utc)
    after_disconnect = start + timedelta(seconds=18)
    pause = start + timedelta(seconds=20)
    after_paused_disconnect = pause + timedelta(hours=1)
    _clock(monkeypatch, start, after_disconnect, pause, after_paused_disconnect)

    timer_id = start_study_timer(user_id, task_id, "2026-11-29")
    recovered_running = list_active_study_timers(user_id)[0]
    assert recovered_running["id"] == timer_id
    assert recovered_running["status"] == "running"
    assert recovered_running["elapsed_ms"] == 18_000

    pause_study_timer(user_id, timer_id)
    recovered_paused = list_active_study_timers(user_id)[0]
    assert recovered_paused["status"] == "paused"
    assert recovered_paused["elapsed_ms"] == 20_000


def test_timers_for_different_tasks_run_independently(test_db, user_id, monkeypatch):
    first_task = create_task(user_id, "First task")
    second_task = create_task(user_id, "Second task")
    start = datetime(2026, 11, 29, 11, tzinfo=timezone.utc)
    _clock(monkeypatch, start, start + timedelta(seconds=1), start + timedelta(seconds=4))

    first_timer = start_study_timer(user_id, first_task, "2026-11-29")
    second_timer = start_study_timer(user_id, second_task, "2026-11-29")
    timers = list_active_study_timers(user_id)

    assert {timer["id"] for timer in timers} == {first_timer, second_timer}
    assert {timer["task_id"] for timer in timers} == {first_task, second_task}
    assert all(timer["status"] == "running" for timer in timers)


def test_completing_task_records_running_timer_and_keeps_prior_sessions(
    test_db, user_id, monkeypatch
):
    task_id = create_task(user_id, "Finish report", "2099-12-15")
    start_one = datetime(2026, 11, 29, 8, tzinfo=timezone.utc)
    stop_one = start_one + timedelta(seconds=6)
    start_two = datetime(2026, 11, 29, 9, tzinfo=timezone.utc)
    completed = start_two + timedelta(seconds=12)
    _clock(monkeypatch, start_one, stop_one, start_two, completed,
           completed + timedelta(seconds=1))

    first_timer = start_study_timer(user_id, task_id, "2026-11-29")
    stop_study_timer(user_id, first_timer)
    start_study_timer(user_id, task_id, "2026-11-29")
    transition_task_status(user_id, task_id, "completed")

    sessions = list_recorded_study_sessions(user_id, task_id)
    assert [record["duration_ms"] for record in sessions] == [6_000, 12_000]
    assert len(list_active_study_timers(user_id)) == 0
    completed_task = get_task(user_id, task_id)
    assert completed_task["status"] == "completed"
    assert completed_task["deadline"] == "2099-12-15"
    assert list_recorded_study_time_totals(user_id) == {task_id: 18_000}


def test_timer_data_is_scoped_to_its_owner(test_db, user_id, monkeypatch):
    other_user = _create_user("other-timer@example.com")
    task_id = create_task(user_id, "Private task")
    start = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)
    _clock(
        monkeypatch, start, start + timedelta(seconds=1),
        start + timedelta(seconds=2), start + timedelta(seconds=3),
        start + timedelta(seconds=4),
    )
    timer_id = start_study_timer(user_id, task_id, "2026-11-29")

    assert list_active_study_timers(other_user) == []
    assert pause_study_timer(other_user, timer_id) is None
    assert stop_study_timer(other_user, timer_id) is None
    assert len(list_active_study_timers(user_id)) == 1
    assert list_recorded_study_sessions(other_user) == []


def test_invalid_timer_action_does_not_change_saved_state(test_db, user_id, monkeypatch):
    task_id = create_task(user_id, "State test")
    start = datetime(2026, 11, 29, 13, tzinfo=timezone.utc)
    pause = start + timedelta(seconds=3)
    invalid_repeat = pause + timedelta(seconds=1)
    _clock(monkeypatch, start, pause, invalid_repeat, invalid_repeat)
    timer_id = start_study_timer(user_id, task_id, "2026-11-29")
    pause_study_timer(user_id, timer_id)

    with pytest.raises(DomainRuleError):
        pause_study_timer(user_id, timer_id)

    timer = list_active_study_timers(user_id)[0]
    assert timer["status"] == "paused"
    assert timer["elapsed_ms"] == 3_000
    assert list_recorded_study_sessions(user_id) == []


def test_resuming_running_timer_is_rejected_without_changing_its_state(
    test_db, user_id, monkeypatch
):
    task_id = create_task(user_id, "Already running")
    start = datetime(2026, 11, 29, 13, 30, tzinfo=timezone.utc)
    _clock(monkeypatch, start, start + timedelta(seconds=2), start + timedelta(seconds=3))
    timer_id = start_study_timer(user_id, task_id, "2026-11-29")

    with pytest.raises(DomainRuleError):
        resume_study_timer(user_id, timer_id)

    timer = list_active_study_timers(user_id)[0]
    assert timer["id"] == timer_id
    assert timer["status"] == "running"
    assert timer["elapsed_ms"] == 3_000
    assert list_recorded_study_sessions(user_id) == []


def test_stopping_without_an_active_timer_does_not_record_a_session(
    test_db, user_id, monkeypatch
):
    task_id = create_task(user_id, "No active timer")
    stopped_at = datetime(2026, 11, 29, 14, tzinfo=timezone.utc)
    _clock(monkeypatch, stopped_at, stopped_at + timedelta(seconds=1))

    assert stop_study_timer(user_id, 999_999) is None
    assert list_recorded_study_sessions(user_id, task_id) == []
    assert list_active_study_timers(user_id) == []


@pytest.mark.parametrize("value", [None, "", "2026-02-30", "11/29/2026"])
def test_invalid_browser_local_start_date_is_rejected(value):
    with pytest.raises(DomainRuleError):
        validate_study_timer_local_date(value)


def test_unrecoverable_saved_timer_is_reported_without_deleting_it(test_db, user_id, monkeypatch):
    task_id = create_task(user_id, "Recovery error test")
    start = datetime(2026, 11, 29, 14, tzinfo=timezone.utc)
    _clock(monkeypatch, start, start + timedelta(seconds=1))
    timer_id = start_study_timer(user_id, task_id, "2026-11-29")
    with test_db.connection_scope() as db:
        db.execute(
            "UPDATE active_study_timers SET running_since_utc = 'broken' WHERE id = ?",
            (timer_id,),
        )

    with pytest.raises(Task_Management.TimerRecoveryError, match="was not reset"):
        list_active_study_timers(user_id)
    with test_db.connection_scope() as db:
        assert db.execute(
            "SELECT COUNT(*) FROM active_study_timers WHERE id = ?", (timer_id,)
        ).fetchone()[0] == 1


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "s10-test.db")
    from app import create_app
    return create_app({"TESTING": True, "SECRET_KEY": "s10-test-secret"})


@pytest.fixture
def client(app):
    return app.test_client()


def test_timer_routes_render_controls_and_record_a_session(client):
    user_id = _create_user("timer-route@example.com")
    task_id = create_task(user_id, "Task for timer")
    with client.session_transaction() as session:
        session["user_id"] = user_id
    page = client.get("/dashboard")
    assert page.status_code == 200
    with client.session_transaction() as session:
        csrf = session["_csrf_token"]

    started = client.post(
        f"/tasks/{task_id}/study-timers",
        data={"csrf_token": csrf, "started_local_date": "2026-11-29"},
    )
    assert started.status_code == 302
    page = client.get("/dashboard")
    assert b"Pause timer" in page.data
    assert b"Total Recorded Study Time" in page.data
    with client.session_transaction() as session:
        csrf = session["_csrf_token"]
    timer_id = list_active_study_timers(user_id)[0]["id"]

    stopped = client.post(
        f"/study-timers/{timer_id}/stop", data={"csrf_token": csrf}
    )
    assert stopped.status_code == 302
    assert list_recorded_study_sessions(user_id)[0]["session_date"] == "2026-11-29"
