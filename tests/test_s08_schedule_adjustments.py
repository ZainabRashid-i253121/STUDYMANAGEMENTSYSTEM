"""S08 tests for reviewed schedule-adjustment proposals and Reminder updates."""
from datetime import datetime, timedelta, timezone

import Events
import pytest

from Domain_Rules import DomainRuleError
from Priority import prioritize_tasks
from Reminder import create_reminder, list_reminders, register_event_handlers
from Schedule import (
    apply_schedule_adjustment,
    list_study_sessions,
    list_schedule_adjustments,
    propose_schedule_adjustment,
    reject_schedule_adjustment,
    register_event_handlers as register_schedule_event_handlers,
    schedule_study_session,
    set_availability,
    update_availability,
)
from Task_Management import create_task, list_tasks, update_task_deadline


def _future_date(now, days):
    return (now.date() + timedelta(days=days)).isoformat()


def _task_and_session(user_id, session_date, *, deadline, start="14:00", end="15:00", notes="keep me"):
    task_id = create_task(user_id, "S08 adjustment task", deadline)
    session_id = schedule_study_session(
        user_id, session_date, start, end, task_id=task_id, notes=notes
    )
    return task_id, session_id


def test_schedule_adjustment_requires_confirmation_and_updates_pending_reminder(
    test_db, user_id
):
    now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    available_date = now.date() + timedelta(days=1)
    set_availability(user_id, available_date.weekday(), "09:00", "11:00")
    session_date = available_date + timedelta(days=7)
    task_id, session_id = _task_and_session(
        user_id, session_date.isoformat(), deadline=_future_date(now, 14)
    )
    old_event = datetime.combine(session_date, datetime.min.time(), timezone(timedelta(hours=5))).replace(
        hour=14
    )
    create_reminder(
        user_id, (old_event - timedelta(hours=1)).isoformat(), session_id=session_id,
        event_at=old_event.isoformat(),
    )

    proposal = propose_schedule_adjustment(user_id, now=now)
    item = next(item for item in proposal["items"] if item["id"] == session_id)
    assert item["result"] == "move"
    before = next(row for row in list_study_sessions(user_id) if row["id"] == session_id)
    assert before["session_date"] == session_date.isoformat()
    assert before["start_time"] == "14:00"
    assert before["task_id"] == task_id
    assert before["notes"] == "keep me"

    register_event_handlers()
    applied = apply_schedule_adjustment(user_id, proposal["id"], -300)
    after = next(row for row in list_study_sessions(user_id) if row["id"] == session_id)
    assert applied["rescheduled_session_ids"] == [session_id]
    assert (after["session_date"], after["start_time"], after["end_time"]) == (
        available_date.isoformat(), "09:00", "10:00"
    )
    assert (after["task_id"], after["notes"], after["status"]) == (
        task_id, "keep me", "scheduled"
    )
    event = next(
        event for event in Events.list_events(user_id=user_id)
        if event["event_type"] == "scheduled_session.rescheduled"
    )
    assert event["payload"] == {
        "session_id": session_id,
        "new_event_at": f"{available_date.isoformat()}T09:00:00+05:00",
    }
    Events.process_pending_events(user_id=user_id)
    reminder = list_reminders(user_id)[0]
    assert reminder["event_at"] == datetime.fromisoformat(
        event["payload"]["new_event_at"]
    ).astimezone(timezone.utc).isoformat()
    assert reminder["status"] == "pending"


def test_missed_sessions_stay_unchanged_unless_explicitly_included(test_db, user_id):
    now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    set_availability(user_id, now.weekday(), "09:00", "11:00")
    _, session_id = _task_and_session(
        user_id, _future_date(now, -1), deadline=_future_date(now, 7)
    )

    default_proposal = propose_schedule_adjustment(user_id, now=now)
    default_item = next(item for item in default_proposal["items"] if item["id"] == session_id)
    assert default_item["result"] == "unchanged"
    assert "Missed" in default_item["reason"]

    requested_proposal = propose_schedule_adjustment(
        user_id, now=now, include_missed=True
    )
    requested_item = next(item for item in requested_proposal["items"] if item["id"] == session_id)
    assert requested_item["result"] == "move"
    assert requested_item["new_session_date"] == now.date().isoformat()


def test_existing_overlapping_sessions_are_left_for_user_review(test_db, user_id):
    now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    set_availability(user_id, (now.date() + timedelta(days=1)).weekday(), "09:00", "12:00")
    session_date = _future_date(now, 2)
    deadline = _future_date(now, 10)
    _, first_id = _task_and_session(
        user_id, session_date, deadline=deadline, start="14:00", end="15:00"
    )
    _, second_id = _task_and_session(
        user_id, session_date, deadline=deadline, start="14:30", end="15:30"
    )

    proposal = propose_schedule_adjustment(user_id, now=now)
    items = {item["id"]: item for item in proposal["items"]}
    assert items[first_id]["result"] == items[second_id]["result"] == "unchanged"
    assert first_id in proposal["overlap_session_ids"]
    assert second_id in proposal["overlap_session_ids"]
    assert "overlaps" in items[first_id]["reason"]


def test_no_saved_availability_means_sessions_are_not_moved(test_db, user_id):
    now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    _, session_id = _task_and_session(
        user_id, _future_date(now, 2), deadline=_future_date(now, 10)
    )

    proposal = propose_schedule_adjustment(user_id, now=now)
    item = next(item for item in proposal["items"] if item["id"] == session_id)
    assert item["result"] == "unchanged"
    assert "availability" in item["reason"]


def test_session_that_cannot_fit_before_deadline_stays_unchanged(test_db, user_id):
    now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    available_date = now.date() + timedelta(days=1)
    set_availability(user_id, available_date.weekday(), "09:00", "10:00")
    _, session_id = _task_and_session(
        user_id, (available_date + timedelta(days=7)).isoformat(),
        deadline=_future_date(now, 2), start="14:00", end="16:00",
    )

    proposal = propose_schedule_adjustment(user_id, now=now)
    item = next(item for item in proposal["items"] if item["id"] == session_id)
    assert item["result"] == "unchanged"
    assert "fits before the task deadline" in item["reason"]


@pytest.mark.parametrize(("duration", "expected"), [(60, "move"), (61, "unchanged")])
def test_adjustment_uses_exact_available_slot_boundary(test_db, user_id, duration, expected):
    now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    available_date = now.date() + timedelta(days=1)
    set_availability(user_id, available_date.weekday(), "09:00", "10:00")
    _, session_id = _task_and_session(
        user_id, (available_date + timedelta(days=7)).isoformat(),
        deadline=_future_date(now, 2), start="14:00",
        end=("15:00" if duration == 60 else "15:01"),
    )

    proposal = propose_schedule_adjustment(user_id, now=now)

    item = next(item for item in proposal["items"] if item["id"] == session_id)
    assert item["result"] == expected


@pytest.mark.parametrize(("deadline_days", "expected"), [(1, "move"), (0, "unchanged")])
def test_adjustment_respects_task_deadline_cutoff(test_db, user_id, deadline_days, expected):
    now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    available_date = now.date() + timedelta(days=1)
    set_availability(user_id, available_date.weekday(), "09:00", "10:00")
    _, session_id = _task_and_session(
        user_id, (available_date + timedelta(days=7)).isoformat(),
        deadline=_future_date(now, deadline_days),
    )

    proposal = propose_schedule_adjustment(user_id, now=now)

    item = next(item for item in proposal["items"] if item["id"] == session_id)
    assert item["result"] == expected


def test_adjustment_proposal_considers_priority_and_deadline(test_db, user_id):
    now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    available_date = now.date() + timedelta(days=1)
    set_availability(user_id, available_date.weekday(), "09:00", "10:00")
    session_date = (available_date + timedelta(days=7)).isoformat()
    high_task, high_session = _task_and_session(
        user_id, session_date, deadline=_future_date(now, 2)
    )
    low_task, low_session = _task_and_session(
        user_id, session_date, deadline=_future_date(now, 4), start="16:00", end="17:00"
    )

    proposal = propose_schedule_adjustment(user_id, now=now)
    items = {item["id"]: item for item in proposal["items"]}
    assert items[high_session]["task_id"] == high_task
    assert items[high_session]["result"] == "move"
    assert items[high_session]["new_session_date"] == available_date.isoformat()
    assert items[low_session]["task_id"] == low_task
    assert items[low_session]["result"] == "unchanged"


def test_equal_priority_adjustment_uses_nearest_deadline_first(test_db, user_id):
    now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    available_date = now.date() + timedelta(days=1)
    set_availability(user_id, available_date.weekday(), "09:00", "10:00")
    session_date = (available_date + timedelta(days=7)).isoformat()
    nearer_task, nearer_session = _task_and_session(
        user_id, session_date, deadline=_future_date(now, 1), start="14:00", end="15:00"
    )
    farther_task, farther_session = _task_and_session(
        user_id, session_date, deadline=_future_date(now, 2), start="16:00", end="17:00"
    )
    priorities = {
        task["id"]: task["priority"]
        for task in prioritize_tasks(user_id, as_of=now.date(), tasks=list_tasks(user_id))
    }
    assert priorities[nearer_task] == priorities[farther_task] == "High"

    proposal = propose_schedule_adjustment(user_id, now=now)

    items = {item["id"]: item for item in proposal["items"]}
    assert items[nearer_session]["task_id"] == nearer_task
    assert items[nearer_session]["result"] == "move"
    assert items[nearer_session]["new_session_date"] == available_date.isoformat()
    assert items[farther_session]["task_id"] == farther_task
    assert items[farther_session]["result"] == "unchanged"


def test_proposal_is_rejected_as_stale_after_availability_changes(test_db, user_id):
    now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    weekday = (now.date() + timedelta(days=1)).weekday()
    availability_id = set_availability(user_id, weekday, "09:00", "11:00")
    _, session_id = _task_and_session(
        user_id, _future_date(now, 8), deadline=_future_date(now, 14)
    )
    proposal = propose_schedule_adjustment(user_id, now=now)
    update_availability(user_id, availability_id, weekday, "10:00", "12:00")

    with pytest.raises(DomainRuleError, match="Availability changed"):
        apply_schedule_adjustment(user_id, proposal["id"], -300)
    unchanged = next(row for row in list_study_sessions(user_id) if row["id"] == session_id)
    assert unchanged["session_date"] == _future_date(now, 8)


def test_rejected_proposal_keeps_sessions_and_emits_no_reschedule_event(test_db, user_id):
    now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    available_date = now.date() + timedelta(days=1)
    set_availability(user_id, available_date.weekday(), "09:00", "11:00")
    _, session_id = _task_and_session(
        user_id, _future_date(now, 8), deadline=_future_date(now, 14)
    )
    proposal = propose_schedule_adjustment(user_id, now=now)

    assert reject_schedule_adjustment(user_id, proposal["id"])
    with pytest.raises(DomainRuleError, match="unavailable or already resolved"):
        apply_schedule_adjustment(user_id, proposal["id"], -300)
    assert not any(
        event["event_type"] == "scheduled_session.rescheduled"
        for event in Events.list_events(user_id=user_id)
    )
    unchanged = next(row for row in list_study_sessions(user_id) if row["id"] == session_id)
    assert unchanged["session_date"] == _future_date(now, 8)


def test_availability_update_route_shows_proposal_and_requires_confirmation(test_db, user_id):
    from app import create_app

    now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    available_date = now.date() + timedelta(days=1)
    availability_id = set_availability(
        user_id, available_date.weekday(), "10:00", "11:00"
    )
    task_id, session_id = _task_and_session(
        user_id, _future_date(now, 8), deadline=_future_date(now, 14)
    )
    app = create_app({"TESTING": True, "SECRET_KEY": "s08-schedule-route-secret"})
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = user_id
    assert client.get("/schedule").status_code == 200
    with client.session_transaction() as session:
        token = session["_csrf_token"]

    response = client.post(
        f"/availability/{availability_id}",
        data={
            "csrf_token": token,
            "day_of_week": str(available_date.weekday()),
            "start_time": "09:00",
            "end_time": "10:00",
        },
    )
    assert response.status_code == 302
    page = client.get("/schedule")
    assert page.status_code == 200
    assert b"Proposed schedule adjustments" in page.data
    assert b"S08 adjustment task" in page.data
    proposal = next(
        adjustment for adjustment in list_schedule_adjustments(user_id)
        if adjustment["status"] == "proposed"
    )
    assert next(item for item in proposal["payload"]["items"] if item["id"] == session_id)["result"] == "move"
    unchanged = next(row for row in list_study_sessions(user_id) if row["id"] == session_id)
    assert unchanged["session_date"] == _future_date(now, 8)

    response = client.post(
        f"/schedule/adjustments/{proposal['id']}/apply",
        data={"csrf_token": token, "browser_utc_offset_minutes": "-300"},
    )
    assert response.status_code == 302
    updated = next(row for row in list_study_sessions(user_id) if row["id"] == session_id)
    assert (updated["session_date"], updated["start_time"], updated["end_time"]) == (
        available_date.isoformat(), "09:00", "10:00"
    )


def test_manual_schedule_review_uses_updated_task_priority(test_db, user_id):
    from app import create_app

    now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    available_date = now.date() + timedelta(days=1)
    set_availability(user_id, available_date.weekday(), "09:00", "10:00")
    session_date = (available_date + timedelta(days=7)).isoformat()
    reprioritized_task, reprioritized_session = _task_and_session(
        user_id, session_date, deadline=_future_date(now, 8)
    )
    other_task, other_session = _task_and_session(
        user_id, session_date, deadline=_future_date(now, 4), start="16:00", end="17:00"
    )

    initial_priorities = {
        task["id"]: task["priority"]
        for task in prioritize_tasks(user_id, as_of=now.date(), tasks=list_tasks(user_id))
    }
    assert initial_priorities[reprioritized_task] == "Low"
    assert initial_priorities[other_task] == "Medium"

    app = create_app({"TESTING": True, "SECRET_KEY": "s08-priority-route-secret"})
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = user_id
    assert client.get("/schedule").status_code == 200
    with client.session_transaction() as session:
        token = session["_csrf_token"]

    update_task_deadline(
        user_id, reprioritized_task, f"{_future_date(now, 1)}T23:59:00+00:00"
    )
    updated_priorities = {
        task["id"]: task["priority"]
        for task in prioritize_tasks(user_id, as_of=now.date(), tasks=list_tasks(user_id))
    }
    assert updated_priorities[reprioritized_task] == "High"
    assert updated_priorities[other_task] == "Medium"
    assert list_schedule_adjustments(user_id) == []

    response = client.post(
        "/schedule/adjustments/propose", data={"csrf_token": token}
    )

    assert response.status_code == 302
    proposals = [
        adjustment for adjustment in list_schedule_adjustments(user_id)
        if adjustment["status"] == "proposed"
    ]
    assert len(proposals) == 1
    items = {item["id"]: item for item in proposals[0]["payload"]["items"]}
    assert items[reprioritized_session]["result"] == "move"
    assert items[reprioritized_session]["new_session_date"] == available_date.isoformat()
    assert items[other_session]["result"] == "unchanged"


def test_deadline_change_event_creates_schedule_review_proposal(test_db, user_id):
    now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    available_date = now.date() + timedelta(days=1)
    set_availability(user_id, available_date.weekday(), "09:00", "11:00")
    task_id, session_id = _task_and_session(
        user_id, _future_date(now, 8), deadline=_future_date(now, 14)
    )
    register_schedule_event_handlers()

    update_task_deadline(
        user_id, task_id,
        f"{_future_date(now, 13)}T23:59:00+00:00",
    )
    Events.process_pending_events(user_id=user_id)

    proposals = [
        adjustment for adjustment in list_schedule_adjustments(user_id)
        if adjustment["status"] == "proposed"
    ]
    assert len(proposals) == 1
    item = next(item for item in proposals[0]["payload"]["items"] if item["id"] == session_id)
    assert item["result"] == "move"
    assert item["new_session_date"] <= _future_date(now, 13)
