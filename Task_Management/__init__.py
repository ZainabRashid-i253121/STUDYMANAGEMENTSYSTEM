"""Public task service interface. Other modules call these functions only."""
from datetime import datetime, timedelta, timezone
import sqlite3

import Events
from Data_Access import database as Persistence
from Domain_Rules import (
    DomainRuleError,
    validate_course, validate_optional_deadline, validate_status_transition,
    validate_task_title, validate_task_status, validate_deadline_datetime,
    identify_deadline_conflicts, validate_study_duration_minutes,
    validate_study_timer_action, validate_study_timer_local_date,
    validate_study_timer_timestamp, validate_recorded_study_duration_ms,
)

class TimerRecoveryError(RuntimeError):
    """Saved timer data could not be read or reconstructed without losing state."""


def _utc_now():
    return datetime.now(timezone.utc)


def _elapsed_milliseconds(started_at, now):
    start = datetime.fromisoformat(validate_study_timer_timestamp(started_at))
    end = datetime.fromisoformat(validate_study_timer_timestamp(now))
    elapsed = end - start
    if elapsed.total_seconds() < 0:
        raise DomainRuleError("Saved Study Timer timestamps are inconsistent.")
    return elapsed // timedelta(milliseconds=1)


def _timer_elapsed_now(timer, now):
    accumulated = timer["elapsed_ms"]
    if isinstance(accumulated, bool) or not isinstance(accumulated, int) or accumulated < 0:
        raise DomainRuleError("Saved Study Timer duration is invalid.")
    if timer["status"] == "running":
        if not timer["running_since_utc"]:
            raise DomainRuleError("Saved running Study Timer has no timing anchor.")
        accumulated += _elapsed_milliseconds(timer["running_since_utc"], now)
    elif timer["status"] != "paused":
        raise DomainRuleError("Saved Study Timer state is invalid.")
    return accumulated


def start_study_timer(user_id, task_id, started_local_date):
    """Start a persistent timer for one existing task owned by the user."""
    if not user_id:
        raise ValueError("An authenticated user_id is required.")
    clean_date = validate_study_timer_local_date(started_local_date)
    now = validate_study_timer_timestamp(_utc_now().isoformat())
    timer_id = Persistence.insert_active_study_timer(
        user_id, task_id, now, clean_date
    )
    return timer_id


def list_active_study_timers(user_id):
    """Load and reconstruct a user's timers without discarding unrecoverable rows."""
    if not user_id:
        raise ValueError("An authenticated user_id is required.")
    try:
        rows = Persistence.select_active_study_timers(user_id)
        now = validate_study_timer_timestamp(_utc_now().isoformat())
        for timer in rows:
            timer["elapsed_ms"] = _timer_elapsed_now(timer, now)
        return rows
    except (sqlite3.Error, ValueError, TypeError, KeyError) as exc:
        raise TimerRecoveryError(
            "A saved Study Timer could not be recovered. Its stored state was not reset."
        ) from exc


def _get_timer_for_action(user_id, timer_id, transaction):
    return transaction.select_active_study_timer(user_id, timer_id)


def pause_study_timer(user_id, timer_id):
    if not user_id:
        raise ValueError("An authenticated user_id is required.")
    now = validate_study_timer_timestamp(_utc_now().isoformat())
    def pause(transaction):
        timer = _get_timer_for_action(user_id, timer_id, transaction)
        if timer is None:
            return None
        validate_study_timer_action("pause", timer["status"])
        elapsed = _timer_elapsed_now(timer, now)
        if not transaction.update_active_study_timer(
            user_id, timer_id, expected_status="running", status="paused",
            elapsed_ms=elapsed, running_since_utc=None,
        ):
            raise DomainRuleError("The Study Timer changed before it could be paused.")
        return timer_id

    return Persistence.run_in_transaction(pause)


def resume_study_timer(user_id, timer_id):
    if not user_id:
        raise ValueError("An authenticated user_id is required.")
    now = validate_study_timer_timestamp(_utc_now().isoformat())
    def resume(transaction):
        timer = _get_timer_for_action(user_id, timer_id, transaction)
        if timer is None:
            return None
        validate_study_timer_action("resume", timer["status"])
        elapsed = _timer_elapsed_now(timer, now)
        if not transaction.update_active_study_timer(
            user_id, timer_id, expected_status="paused", status="running",
            elapsed_ms=elapsed, running_since_utc=now,
        ):
            raise DomainRuleError("The Study Timer changed before it could be resumed.")
        return timer_id

    return Persistence.run_in_transaction(resume)


def _finish_timer_in_transaction(transaction, user_id, timer, stopped_at_utc):
    validate_study_timer_action(
        "stop" if timer["status"] == "running" else "stop_paused", timer["status"]
    )
    duration_ms = validate_recorded_study_duration_ms(
        _timer_elapsed_now(timer, stopped_at_utc)
    )
    started_at_utc = validate_study_timer_timestamp(timer["started_at_utc"])
    session_id = transaction.insert_recorded_study_session(
        user_id, timer["task_id"],
        validate_study_timer_local_date(timer["started_local_date"]), duration_ms,
        started_at_utc, validate_study_timer_timestamp(stopped_at_utc),
    )
    if not transaction.delete_active_study_timer(
        user_id, timer["id"], expected_status=timer["status"]
    ):
        raise DomainRuleError("The Study Timer changed before it could be stopped.")
    return session_id


def stop_study_timer(user_id, timer_id):
    if not user_id:
        raise ValueError("An authenticated user_id is required.")
    now = validate_study_timer_timestamp(_utc_now().isoformat())
    def stop(transaction):
        timer = _get_timer_for_action(user_id, timer_id, transaction)
        if timer is None:
            return None
        return _finish_timer_in_transaction(transaction, user_id, timer, now)

    return Persistence.run_in_transaction(stop)


def list_recorded_study_time_totals(user_id):
    if not user_id:
        raise ValueError("An authenticated user_id is required.")
    return Persistence.select_recorded_study_time_totals(user_id)


def list_recorded_study_sessions(user_id, task_id=None):
    if not user_id:
        raise ValueError("An authenticated user_id is required.")
    return Persistence.select_recorded_study_sessions(user_id, task_id=task_id)


def create_task(user_id, title, deadline=None, course=None, *, source_import_id=None, deadline_at=None):
    """Create a task; a missing deadline is allowed (FR-02).

    source_import_id makes external-import acceptance idempotent.
    """
    if not user_id:
        raise ValueError("An authenticated user_id is required.")
    clean_title = validate_task_title(title)
    clean_deadline = validate_optional_deadline(deadline)
    clean_deadline_at = validate_deadline_datetime(deadline_at) if deadline_at is not None else None
    if clean_deadline_at is not None:
        utc_date = clean_deadline_at[:10]
        if clean_deadline is not None and clean_deadline != utc_date:
            raise ValueError("deadline date must match the UTC date of deadline_at.")
        clean_deadline = utc_date
    clean_course = validate_course(course)
    try:
        return Persistence.insert_task(
            user_id, clean_title, clean_course, clean_deadline,
            clean_deadline_at, source_import_id,
        )
    except sqlite3.IntegrityError:
        # A concurrent caller may already have created this import's task.
        if source_import_id is not None:
            existing_id = Persistence.select_task_id_by_source_import(
                user_id, source_import_id
            )
            if existing_id is not None:
                return existing_id
        raise


def get_task(user_id, task_id):
    """Fetch one task only when it belongs to user_id."""
    task = Persistence.select_task(user_id, task_id)
    if task is None:
        return None
    task["deadline_conflict"] = task["id"] in _conflicting_task_ids(user_id)
    return task


def _conflicting_task_ids(user_id, transaction=None):
    """Ask Domain Rules to identify conflicts within one user's tasks."""
    rows = (
        transaction.select_tasks_for_conflict(user_id)
        if transaction is not None
        else Persistence.select_tasks_for_conflict(user_id)
    )
    return identify_deadline_conflicts(rows)


def list_tasks(user_id, status=None):
    """List the user's tasks, optionally filtered by completion status.

    Tasks with a deadline come first (earliest first); tasks without a
    deadline are listed after them but remain visible (FR-02).
    """
    if status is not None:
        validate_task_status(status)
    tasks = Persistence.select_tasks(user_id, status=status)
    conflicts = identify_deadline_conflicts(tasks)
    for task in tasks:
        task["deadline_conflict"] = task["id"] in conflicts
    return tasks


def update_task_deadline(user_id, task_id, deadline_at):
    """Update an owned task's imported deadline timestamp.

    External Integration is the intended caller (S06 supplies the matched task).
    The timestamp is normalized to UTC and the change event is committed atomically.
    Returns None for a task not owned by the supplied user.
    """
    if not user_id:
        raise ValueError("An authenticated user_id is required.")
    normalized = validate_deadline_datetime(deadline_at)
    def update(transaction):
        row = transaction.select_task_deadline(user_id, task_id)
        if row is None:
            return None
        old_deadline_at = row["deadline_at"]
        old_deadline = row["deadline"]
        if old_deadline_at == normalized:
            return True
        # Keep the legacy date field populated for existing S03/S05 consumers.
        if not transaction.update_task_deadline(
            user_id, task_id, normalized[:10], normalized
        ):
            raise DomainRuleError("The task changed before its deadline could be saved.")
        conflicts = _conflicting_task_ids(user_id, transaction=transaction)
        Events.publish_event(
            "task.deadline_changed", user_id,
            {"task_id": task_id, "old_deadline": old_deadline,
             "old_deadline_at": old_deadline_at, "new_deadline": normalized[:10],
             "new_deadline_at": normalized, "conflicting_task_ids": sorted(conflicts)},
            db=transaction,
        )
        return True

    if Persistence.run_in_transaction(update) is None:
        return None
    return get_task(user_id, task_id)


def update_study_duration(user_id, task_id, study_duration_minutes):
    """Save a user's study-duration estimate on one of their tasks."""
    if not user_id:
        raise ValueError("An authenticated user_id is required.")
    duration = validate_study_duration_minutes(study_duration_minutes)
    if not Persistence.update_study_duration(user_id, task_id, duration):
        return None
    return get_task(user_id, task_id)


def get_completion_summary(user_id):
    """Return task counts and completion percentage for one user."""
    if not user_id:
        raise ValueError("An authenticated user_id is required.")
    row = Persistence.select_completion_summary(user_id)
    total = row["total"] or 0
    completed = row["completed"] or 0
    return {
        "total": total, "incomplete": row["incomplete"] or 0, "completed": completed,
        "completion_percentage": round((completed / total) * 100, 1) if total else 0.0,
    }


def _completed_at_for_status(new_status):
    """Completion date for a new status.

    PROVISIONAL pending G-08: what happens to the completion date when a
    completed task is reverted to Incomplete is undecided. Until the group
    decides, the date is cleared on reversion. Completing never changes the
    task's deadline (BR-06).
    """
    return datetime.now(timezone.utc).isoformat() if new_status == "completed" else None


def transition_task_status(user_id, task_id, new_status):
    """Mark a task completed or incomplete; None if it is not the user's task.

    A ``task.completion_changed`` event is recorded in the same transaction;
    if Domain Rules rejects the change nothing (task or event) is committed.
    """
    def transition(transaction):
        current = transaction.select_task_status(user_id, task_id)
        if current is None:
            return None
        validate_status_transition(current, new_status)
        completed_at = _completed_at_for_status(new_status)
        if new_status == "completed":
            stopped_at = validate_study_timer_timestamp(_utc_now().isoformat())
            running_timers = transaction.select_running_study_timers_for_task(
                user_id, task_id
            )
            for timer in running_timers:
                _finish_timer_in_transaction(transaction, user_id, timer, stopped_at)
        if not transaction.update_task_status(
            user_id, task_id, new_status, completed_at
        ):
            raise DomainRuleError("The task changed before its status could be saved.")
        Events.publish_event(
            "task.completion_changed", user_id,
            {"task_id": task_id, "old_status": current, "new_status": new_status,
             "completed_at": completed_at},
            db=transaction,
        )
        return current

    if Persistence.run_in_transaction(transition) is None:
        return None
    return get_task(user_id, task_id)


__all__ = [
    "create_task", "get_task", "list_tasks", "update_task_deadline",
    "update_study_duration", "transition_task_status", "get_completion_summary",
    "start_study_timer", "list_active_study_timers", "pause_study_timer",
    "resume_study_timer", "stop_study_timer", "list_recorded_study_time_totals",
    "list_recorded_study_sessions", "TimerRecoveryError",
]
