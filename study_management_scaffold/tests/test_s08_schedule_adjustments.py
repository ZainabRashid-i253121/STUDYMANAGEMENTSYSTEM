"""S08 tests for reviewed schedule-adjustment proposals and Reminder updates."""
from datetime import datetime, timedelta, timezone

import Events
import pytest

from Domain_Rules import DomainRuleError
from Reminder import create_reminder, list_reminders, register_event_handlers
from Schedule import (
    apply_schedule_adjustment,
    list_study_sessions,
    propose_schedule_adjustment,
    reject_schedule_adjustment,
    schedule_study_session,
    set_availability,
    update_availability,
)
from Task_Management import create_task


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
    assert "cannot fit" in item["reason"]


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
        user_id, session_date, deadline=_future_date(now, 10), start="16:00"
    )

    proposal = propose_schedule_adjustment(user_id, now=now)
    items = {item["id"]: item for item in proposal["items"]}
    assert items[high_session]["task_id"] == high_task
    assert items[high_session]["result"] == "move"
    assert items[high_session]["new_session_date"] == available_date.isoformat()
    assert items[low_session]["task_id"] == low_task
    assert items[low_session]["result"] == "unchanged"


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
