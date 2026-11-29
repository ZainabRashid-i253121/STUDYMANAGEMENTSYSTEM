"""Public availability and scheduled-study-session service interface."""
from datetime import date, datetime, time, timedelta, timezone

import Events
from Data_Access.database import (
    create_schedule_adjustment,
    insert_availability,
    insert_study_session,
    insert_study_sessions,
    persist_schedule_adjustment,
    reject_schedule_adjustment as persist_rejected_adjustment,
    select_schedule_adjustment,
    select_schedule_adjustments,
    select_availability,
    select_study_sessions,
    update_availability as persist_availability_update,
    run_in_transaction,
)
from Domain_Rules import DomainRuleError, validate_deadline, validate_day_of_week, validate_time_range
from Priority import prioritize_tasks
from Task_Management import get_task, list_tasks


def set_availability(user_id, day_of_week, start_time, end_time):
    if not user_id:
        raise DomainRuleError("An authenticated user_id is required.")
    day = validate_day_of_week(day_of_week)
    start, end = validate_time_range(start_time, end_time)
    return insert_availability(user_id, day, start, end)


def list_availability(user_id):
    return select_availability(user_id)


def update_availability(user_id, availability_id, day_of_week, start_time, end_time):
    """Update one availability period owned by user_id; return None if not owned."""
    if not user_id:
        raise DomainRuleError("An authenticated user_id is required.")
    day = validate_day_of_week(day_of_week)
    start, end = validate_time_range(start_time, end_time)
    return persist_availability_update(user_id, availability_id, day, start, end)


def schedule_study_session(user_id, session_date, start_time, end_time, task_id=None, notes=None):
    if not user_id:
        raise DomainRuleError("An authenticated user_id is required.")
    clean_date = validate_deadline(session_date)
    start, end = validate_time_range(start_time, end_time)
    if task_id is not None and get_task(user_id, task_id) is None:
        raise DomainRuleError("The task does not exist for this user.")
    return insert_study_session(user_id, clean_date, start, end, task_id, notes)


def list_study_sessions(user_id):
    return select_study_sessions(user_id)


def delete_scheduled_session(user_id, session_id):
    """Delete an owned scheduled session and publish its event atomically."""
    if not user_id:
        raise DomainRuleError("An authenticated user_id is required.")
    if session_id is None:
        return False

    def operation(transaction):
        if not transaction.delete_scheduled_session(user_id, session_id):
            return False
        Events.publish_event(
            "scheduled_session.deleted", user_id,
            {"session_id": session_id}, db=transaction,
        )
        return True

    return run_in_transaction(operation)


def _session_start(row):
    return datetime.combine(date.fromisoformat(row["session_date"]),
                            time.fromisoformat(row["start_time"]))


def _snapshot_sessions(sessions):
    fields = ("id", "task_id", "session_date", "start_time", "end_time", "status", "notes")
    return [{key: row.get(key) for key in fields} for row in sessions]


def _availability_snapshot(availability):
    fields = ("id", "day_of_week", "start_time", "end_time")
    return [{key: row.get(key) for key in fields} for row in availability]


def _task_snapshot(tasks, task_ids=None):
    wanted = {str(task_id) for task_id in task_ids} if task_ids is not None else None
    return {
        str(task["id"]): {
            "deadline": task.get("deadline"),
            "priority": task.get("priority"),
            "status": task.get("status"),
        }
        for task in tasks
        if wanted is None or str(task["id"]) in wanted
    }


def _subtract_interval(slots, session_date, begin, finish):
    updated = []
    for slot in slots:
        if slot["date"] != session_date or finish <= slot["start"] or begin >= slot["end"]:
            updated.append(slot)
            continue
        if slot["start"] < begin:
            updated.append({**slot, "end": begin})
        if finish < slot["end"]:
            updated.append({**slot, "start": finish})
    return updated


def _adjustment_slots(user_id, start_date, end_date, fixed_sessions, current_time):
    periods_by_day = {}
    for period in list_availability(user_id):
        periods_by_day.setdefault(period["day_of_week"], []).append(
            (_clock_minutes(period["start_time"]), _clock_minutes(period["end_time"]))
        )
    merged_by_day = {}
    for day, periods in periods_by_day.items():
        merged = []
        for begin, finish in sorted(periods):
            if merged and begin <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], finish))
            else:
                merged.append((begin, finish))
        merged_by_day[day] = merged

    busy_by_date = {}
    for session in fixed_sessions:
        busy_by_date.setdefault(session["session_date"], []).append(
            (_clock_minutes(session["start_time"]), _clock_minutes(session["end_time"]))
        )
    slots = []
    current = start_date
    while current <= end_date:
        for begin, finish in merged_by_day.get(current.weekday(), []):
            if current == start_date:
                now_minutes = current_time.hour * 60 + current_time.minute
                if current_time.second or current_time.microsecond:
                    now_minutes += 1
                begin = max(begin, now_minutes)
            free = [(begin, finish)] if begin < finish else []
            for busy_begin, busy_finish in sorted(busy_by_date.get(current.isoformat(), [])):
                next_free = []
                for free_begin, free_finish in free:
                    if busy_finish <= free_begin or busy_begin >= free_finish:
                        next_free.append((free_begin, free_finish))
                    else:
                        if free_begin < busy_begin:
                            next_free.append((free_begin, busy_begin))
                        if busy_finish < free_finish:
                            next_free.append((busy_finish, free_finish))
                free = next_free
            slots.extend({"date": current, "start": a, "end": b} for a, b in free if a < b)
        current += timedelta(days=1)
    return slots


def propose_schedule_adjustment(user_id, *, now=None, include_missed=False):
    """Build and persist a user-reviewable proposal without moving any session."""
    if not user_id:
        raise DomainRuleError("An authenticated user_id is required.")
    current_time = now or datetime.now()
    if current_time.tzinfo is not None:
        current_time = current_time.astimezone().replace(tzinfo=None)
    availability = list_availability(user_id)
    sessions = list_study_sessions(user_id)
    scheduled = [row for row in sessions if row["status"] == "scheduled"]
    if not scheduled:
        return None
    tasks = prioritize_tasks(user_id, as_of=current_time.date(), tasks=list_tasks(user_id))
    tasks_by_id = {task["id"]: task for task in tasks}
    priorities = {"High": 0, "Medium": 1, "Low": 2}
    active_or_future = []
    for row in scheduled:
        end_at = datetime.combine(date.fromisoformat(row["session_date"]),
                                  time.fromisoformat(row["end_time"]))
        if end_at > current_time:
            active_or_future.append(row)

    overlap_ids = set()
    for index, first in enumerate(active_or_future):
        first_start = _session_start(first)
        first_end = datetime.combine(date.fromisoformat(first["session_date"]),
                                     time.fromisoformat(first["end_time"]))
        for second in active_or_future[index + 1:]:
            if first["session_date"] != second["session_date"]:
                continue
            second_start = _session_start(second)
            second_end = datetime.combine(date.fromisoformat(second["session_date"]),
                                          time.fromisoformat(second["end_time"]))
            if first_start < second_end and second_start < first_end:
                overlap_ids.update((first["id"], second["id"]))

    items_by_id = {}
    candidates = []
    for row in scheduled:
        item = {
            "id": row["id"], "task_id": row["task_id"], "notes": row["notes"],
            "old_session_date": row["session_date"], "old_start_time": row["start_time"],
            "old_end_time": row["end_time"], "new_session_date": row["session_date"],
            "new_start_time": row["start_time"], "new_end_time": row["end_time"],
            "result": "unchanged", "reason": None,
        }
        items_by_id[row["id"]] = item
        missed = _session_start(row) <= current_time
        if missed and not include_missed:
            item["reason"] = "Missed or already started sessions are left unchanged."
        elif row["id"] in overlap_ids:
            item["reason"] = "This session overlaps another scheduled session; review the conflict."
        elif row["task_id"] is not None and row["task_id"] not in tasks_by_id:
            item["reason"] = "The linked task is not currently eligible for schedule adjustment."
        elif row["task_id"] is not None and tasks_by_id[row["task_id"]].get("status") != "incomplete":
            item["reason"] = "Sessions linked to completed tasks remain unchanged."
        elif row["task_id"] is not None and tasks_by_id[row["task_id"]].get("priority") not in priorities:
            item["reason"] = "The linked task priority is undetermined; review it before adjusting."
        elif row["task_id"] is not None and not tasks_by_id[row["task_id"]].get("deadline"):
            item["reason"] = "The linked task has no deadline for schedule placement."
        elif row["task_id"] is None:
            item["reason"] = "This session has no linked task deadline for schedule placement."
        else:
            candidates.append(row)

    if not availability:
        for row in candidates:
            items_by_id[row["id"]]["reason"] = "Save current availability before adjusting sessions."
        candidates = []

    def ordering(row):
        task = tasks_by_id.get(row["task_id"]) if row["task_id"] is not None else None
        priority = priorities.get(task.get("priority"), 3) if task else 3
        deadline = task.get("deadline") or "9999-12-31" if task else "9999-12-31"
        return (priority, deadline, row["session_date"], row["start_time"], row["id"])

    candidates.sort(key=ordering)
    fixed = [row for row in scheduled if row["id"] not in {item["id"] for item in candidates}]
    if candidates:
        deadline_dates = [date.fromisoformat(tasks_by_id[row["task_id"]]["deadline"])
                          for row in candidates if row["task_id"] is not None]
        latest = max(deadline_dates)
        slots = _adjustment_slots(
            user_id, current_time.date(), latest, fixed, current_time.time()
        )
        for row in candidates:
            task = tasks_by_id[row["task_id"]]
            deadline = date.fromisoformat(task["deadline"])
            duration = _clock_minutes(row["end_time"]) - _clock_minutes(row["start_time"])
            chosen = next((slot for slot in slots
                           if slot["date"] <= deadline and slot["end"] - slot["start"] >= duration), None)
            item = items_by_id[row["id"]]
            if chosen is None:
                item["reason"] = "No contiguous available time fits before the task deadline; session left unchanged."
                old_date = date.fromisoformat(row["session_date"])
                slots = _subtract_interval(
                    slots, old_date, _clock_minutes(row["start_time"]), _clock_minutes(row["end_time"])
                )
                continue
            new_start = chosen["start"]
            new_end = new_start + duration
            item["new_session_date"] = chosen["date"].isoformat()
            item["new_start_time"] = _clock_text(new_start)
            item["new_end_time"] = _clock_text(new_end)
            slots = _subtract_interval(slots, chosen["date"], new_start, new_end)
            if (item["new_session_date"], item["new_start_time"], item["new_end_time"]) != (
                row["session_date"], row["start_time"], row["end_time"]
            ):
                item["result"] = "move"
                item["reason"] = "Proposed time fits saved availability and the task deadline."
            else:
                item["reason"] = "No change is needed."

    payload = {
        "availability_snapshot": _availability_snapshot(availability),
        "session_snapshot": _snapshot_sessions(sessions),
        "task_snapshot": _task_snapshot(
            tasks, {row["task_id"] for row in scheduled if row["task_id"] is not None}
        ),
        "items": [items_by_id[row["id"]] for row in scheduled],
        "overlap_session_ids": sorted(overlap_ids),
        "include_missed": bool(include_missed),
        "timezone_note": "The confirming browser supplies its UTC offset for Reminder events.",
    }
    adjustment_id = create_schedule_adjustment(user_id, payload)
    return {"id": adjustment_id, "status": "proposed", **payload}


def list_schedule_adjustments(user_id):
    return select_schedule_adjustments(user_id)


def apply_schedule_adjustment(user_id, adjustment_id, browser_utc_offset_minutes):
    """Apply an explicitly confirmed, still-current proposal and publish events atomically."""
    if not user_id:
        raise DomainRuleError("An authenticated user_id is required.")
    try:
        offset_minutes = int(browser_utc_offset_minutes)
    except (TypeError, ValueError) as exc:
        raise DomainRuleError("A browser timezone offset is required to update session reminders.") from exc
    if isinstance(browser_utc_offset_minutes, bool) or not -840 <= offset_minutes <= 720:
        raise DomainRuleError("The browser timezone offset is invalid.")
    adjustment = select_schedule_adjustment(user_id, adjustment_id)
    if adjustment is None or adjustment["status"] != "proposed":
        raise DomainRuleError("This schedule adjustment is unavailable or already resolved.")
    payload = adjustment["payload"]
    if _availability_snapshot(list_availability(user_id)) != payload["availability_snapshot"]:
        raise DomainRuleError("Availability changed after this proposal. Review a new proposal.")
    current_sessions = _snapshot_sessions(list_study_sessions(user_id))
    if current_sessions != payload["session_snapshot"]:
        raise DomainRuleError("Scheduled sessions changed after this proposal. Review a new proposal.")
    current_tasks = prioritize_tasks(user_id, as_of=date.today(), tasks=list_tasks(user_id))
    if _task_snapshot(current_tasks, set(payload["task_snapshot"])) != payload["task_snapshot"]:
        raise DomainRuleError("Task deadlines or priorities changed after this proposal. Review a new proposal.")

    changed = [item for item in payload["items"] if item["result"] == "move"]
    updates = []
    for item in changed:
        validate_deadline(item["new_session_date"])
        validate_time_range(item["new_start_time"], item["new_end_time"])
        local_time = datetime.combine(
            date.fromisoformat(item["new_session_date"]), time.fromisoformat(item["new_start_time"])
        )
        tz = timezone(timedelta(minutes=-offset_minutes))
        event_at = local_time.replace(tzinfo=tz).isoformat()
        updates.append((item, {"session_id": item["id"], "new_event_at": event_at}))
    if not persist_schedule_adjustment(
        user_id, adjustment_id, updates, Events.publish_event
    ):
        raise DomainRuleError("A session or proposal changed while applying this proposal. Review a new proposal.")
    return {"adjustment_id": adjustment_id, "rescheduled_session_ids": [item["id"] for item in changed]}


def reject_schedule_adjustment(user_id, adjustment_id):
    if not user_id:
        raise DomainRuleError("An authenticated user_id is required.")
    return persist_rejected_adjustment(user_id, adjustment_id)


def _handle_deadline_change_for_schedule(event):
    """Create a review proposal after a deadline/derived-priority change."""
    propose_schedule_adjustment(event["user_id"])


def register_event_handlers():
    try:
        Events.register_handler(
            "task.deadline_changed", "schedule.deadline_adjustment_proposal",
            _handle_deadline_change_for_schedule,
        )
    except ValueError:
        pass


def _clock_minutes(value):
    hour, minute = (int(part) for part in value.split(":"))
    return hour * 60 + minute


def _clock_text(value):
    return f"{value // 60:02d}:{value % 60:02d}"


def _available_intervals(user_id, start_date, end_date):
    """Expand weekly availability and subtract already scheduled sessions."""
    availability = list_availability(user_id)
    sessions = [row for row in list_study_sessions(user_id) if row["status"] == "scheduled"]
    periods_by_day = {}
    for period in availability:
        periods_by_day.setdefault(period["day_of_week"], []).append(
            (_clock_minutes(period["start_time"]), _clock_minutes(period["end_time"]))
        )

    # Merge overlapping/adjacent availability entries so time is never counted twice.
    merged_by_day = {}
    for day, periods in periods_by_day.items():
        merged = []
        for begin, finish in sorted(periods):
            if merged and begin <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], finish))
            else:
                merged.append((begin, finish))
        merged_by_day[day] = merged

    busy_by_date = {}
    for session in sessions:
        busy_by_date.setdefault(session["session_date"], []).append(
            (_clock_minutes(session["start_time"]), _clock_minutes(session["end_time"]))
        )

    slots = []
    current = start_date
    while current <= end_date:
        busy = sorted(busy_by_date.get(current.isoformat(), []))
        for begin, finish in merged_by_day.get(current.weekday(), []):
            free = [(begin, finish)]
            for busy_begin, busy_finish in busy:
                next_free = []
                for free_begin, free_finish in free:
                    if busy_finish <= free_begin or busy_begin >= free_finish:
                        next_free.append((free_begin, free_finish))
                    else:
                        if free_begin < busy_begin:
                            next_free.append((free_begin, busy_begin))
                        if busy_finish < free_finish:
                            next_free.append((busy_finish, free_finish))
                free = next_free
            slots.extend(
                {"date": current, "start": free_begin, "end": free_finish}
                for free_begin, free_finish in free if free_begin < free_finish
            )
        current += timedelta(days=1)
    return slots


def generate_study_schedule(user_id, as_of=None):
    """Generate dated sessions from user estimates, priorities, and availability.

    Tasks without an estimate, deadline, or determinable priority remain
    unscheduled. A task may span availability slots, but all its sessions must
    end no later than its deadline. Existing scheduled sessions are preserved
    and treated as occupied time; their durations count toward task estimates
    so repeated generation does not duplicate allocated study time.
    """
    if not user_id:
        raise DomainRuleError("An authenticated user_id is required.")
    if as_of is None:
        planning_start = date.today()
    elif isinstance(as_of, str):
        planning_start = date.fromisoformat(as_of)
    elif isinstance(as_of, date):
        planning_start = as_of
    else:
        raise DomainRuleError("Schedule start date must be a date or YYYY-MM-DD string.")

    tasks = list_tasks(user_id, status="incomplete")
    prioritized = prioritize_tasks(user_id, as_of=planning_start, tasks=tasks)
    task_order = {task["id"]: index for index, task in enumerate(prioritized)}
    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    existing_sessions = [row for row in list_study_sessions(user_id) if row["status"] == "scheduled"]
    candidates = [
        task for task in prioritized
        if task.get("deadline") is not None
        if task.get("study_duration_minutes") is not None
        and task.get("priority") in priority_order
    ]
    candidates.sort(key=lambda task: (
        priority_order[task["priority"]], task["deadline"], task_order[task["id"]]
    ))

    if candidates:
        latest_deadline = max(date.fromisoformat(task["deadline"]) for task in candidates)
        free_slots = (
            _available_intervals(user_id, planning_start, latest_deadline)
            if latest_deadline >= planning_start else []
        )
    else:
        free_slots = []

    candidates_by_id = {task["id"]: task for task in candidates}
    existing_minutes_by_task = {}
    for row in existing_sessions:
        task = candidates_by_id.get(row["task_id"])
        if task is None:
            continue
        session_date = date.fromisoformat(row["session_date"])
        deadline = date.fromisoformat(task["deadline"])
        if planning_start <= session_date <= deadline:
            existing_minutes_by_task[row["task_id"]] = (
                existing_minutes_by_task.get(row["task_id"], 0)
                + _clock_minutes(row["end_time"]) - _clock_minutes(row["start_time"])
            )

    planned = []
    scheduled_task_ids = {
        task["id"] for task in prioritized
        if task["id"] in existing_minutes_by_task
        and existing_minutes_by_task[task["id"]] >= (task.get("study_duration_minutes") or 0)
    }
    for task in candidates:
        remaining = max(
            0,
            task["study_duration_minutes"] - existing_minutes_by_task.get(task["id"], 0),
        )
        if remaining == 0:
            scheduled_task_ids.add(task["id"])
            continue
        deadline = date.fromisoformat(task["deadline"])
        trial_slots = [dict(slot) for slot in free_slots]
        task_sessions = []
        for slot in trial_slots:
            if slot["date"] > deadline or remaining <= 0:
                continue
            duration = min(remaining, slot["end"] - slot["start"])
            if duration <= 0:
                continue
            task_sessions.append({
                "task_id": task["id"],
                "session_date": slot["date"].isoformat(),
                "start_time": _clock_text(slot["start"]),
                "end_time": _clock_text(slot["start"] + duration),
            })
            slot["start"] += duration
            remaining -= duration
        if remaining:
            continue
        free_slots = [slot for slot in trial_slots if slot["start"] < slot["end"]]
        planned.extend(task_sessions)
        scheduled_task_ids.add(task["id"])

    # Validate all generated values before one transaction persists the schedule.
    for session in planned:
        validate_deadline(session["session_date"])
        validate_time_range(session["start_time"], session["end_time"])
    session_ids = insert_study_sessions(user_id, planned)

    unscheduled = sorted(
        task["id"] for task in prioritized if task["id"] not in scheduled_task_ids
    )
    return {
        "session_ids": session_ids,
        "scheduled_task_ids": sorted(scheduled_task_ids),
        "unscheduled_task_ids": unscheduled,
    }


__all__ = [
    "set_availability", "list_availability", "update_availability",
    "schedule_study_session", "list_study_sessions", "delete_scheduled_session", "generate_study_schedule",
    "propose_schedule_adjustment", "list_schedule_adjustments",
    "apply_schedule_adjustment", "reject_schedule_adjustment", "register_event_handlers",
]
