"""Application entry point for the Study Management System."""
import json
import os
import secrets
from datetime import datetime, timedelta, timezone

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, session, url_for

from Data_Access.database import init_db
from Operational_Recovery import startup_backup_if_due
from Domain_Rules import TASK_STATUSES, DomainRuleError
from External_Integration import (
    accept_staged_import, list_staged_imports, list_sync_logs, record_sync_result,
    stage_import, update_imported_task_deadline,
)
from Priority import prioritize_tasks
import Events
from Reminder import (
    create_reminder, get_preferences, update_preferences, list_reminders,
    list_reminder_presets, register_event_handlers, claim_due_reminders,
    complete_delivery, list_notices, dismiss_notice, POLL_INTERVAL_SECONDS,
)
from Schedule import (
    apply_schedule_adjustment, generate_study_schedule, list_availability,
    list_schedule_adjustments, list_study_sessions, propose_schedule_adjustment,
    reject_schedule_adjustment, delete_scheduled_session,
    register_event_handlers as register_schedule_event_handlers,
    set_availability, update_availability,
)
from Task_Management import (
    create_task,
    get_task,
    get_completion_summary,
    list_tasks,
    list_active_study_timers,
    list_recorded_study_time_totals,
    pause_study_timer,
    resume_study_timer,
    start_study_timer,
    stop_study_timer,
    TimerRecoveryError,
    transition_task_status,
    update_study_duration,
)

from Authentication import (
    authenticate_user,
    current_user,
    init_auth,
    login_required,
    new_csrf_token,
    register_user,
    validate_csrf_token,
)


def _local_deadline_to_iso(local_value, utc_offset_minutes):
    """Convert a browser datetime-local value and getTimezoneOffset() into a UTC ISO string."""
    value = (local_value or "").strip()
    if not value:
        return None
    if "T" not in value:
        return value  # date-only value; Domain Rules decides whether it is valid
    try:
        offset = int(utc_offset_minutes)
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError("Deadline must be a valid date and time.")
    if parsed.tzinfo is not None:
        return parsed.isoformat()
    if not -840 <= offset <= 720:
        raise ValueError("The browser timezone offset is invalid.")
    return (parsed + timedelta(minutes=offset)).replace(tzinfo=timezone.utc).isoformat()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("STUDY_MANAGEMENT_SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "0") == "1",
        # OPEN DECISION (plan OI-01 / G-14, AGENTS.md): manual task creation is NOT an
        # approved requirement. Off by default; set
        # STUDY_MANAGEMENT_ALLOW_MANUAL_TASK_ENTRY=1 only for local development/demo.
        ALLOW_MANUAL_TASK_ENTRY=os.environ.get(
            "STUDY_MANAGEMENT_ALLOW_MANUAL_TASK_ENTRY", "0") == "1",
    )
    if test_config:
        app.config.update(test_config)

    @app.template_filter("study_duration")
    def format_study_duration(duration_ms):
        total_seconds = max(0, int(duration_ms or 0) // 1000)
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    init_db()
    try:
        startup_backup_if_due()
    except Exception:
        # Backup failure is recorded by the recovery service; app startup remains available.
        import logging
        logging.getLogger(__name__).exception("Startup backup failed")
    init_auth()
    register_event_handlers()
    register_schedule_event_handlers()

    @app.context_processor
    def inject_csrf_token():
        return {"csrf_token": new_csrf_token}

    @app.context_processor
    def inject_nav_user():
        # Shared header (nav, user email, logout) reads the signed-in account from here.
        return {"nav_user": current_user() if session.get("user_id") else None}

    @app.get("/")
    def home():
        return redirect(url_for("dashboard") if current_user() else url_for("login"))

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if current_user():
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            if not validate_csrf_token(request.form.get("csrf_token")):
                flash("Your form session expired. Please try again.", "error")
                return render_template("register.html"), 400
            try:
                user_id = register_user(
                    request.form.get("email", ""),
                    request.form.get("password", ""),
                )
                session.clear()
                session["user_id"] = user_id
                flash("Account created successfully.", "success")
                return redirect(url_for("dashboard"))
            except ValueError as exc:
                flash(str(exc), "error")
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user():
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            if not validate_csrf_token(request.form.get("csrf_token")):
                flash("Your form session expired. Please try again.", "error")
                return render_template("login.html"), 400
            user = authenticate_user(
                request.form.get("email", ""),
                request.form.get("password", ""),
            )
            if user is None:
                flash("Email or password is incorrect.", "error")
            else:
                session.clear()
                session["user_id"] = user["id"]
                flash("You are now logged in.", "success")
                return redirect(url_for("dashboard"))
        return render_template("login.html")

    @app.post("/logout")
    @login_required
    def logout():
        if not validate_csrf_token(request.form.get("csrf_token")):
            flash("Your form session expired. Please try again.", "error")
            return redirect(url_for("dashboard"))
        session.clear()
        flash("You have been logged out.", "success")
        return redirect(url_for("login"))

    @app.get("/dashboard")
    @login_required
    def dashboard():
        user = current_user()
        user_id = session["user_id"]
        # PROVISIONAL pending G-08: the default task-list view is undecided; "all" is used.
        requested = request.args.get("status", "all")
        status_filter = requested if requested in TASK_STATUSES else "all"
        all_tasks = prioritize_tasks(user_id, tasks=list_tasks(user_id))
        tasks = all_tasks if status_filter == "all" else [
            task for task in all_tasks if task["status"] == status_filter
        ]
        recovery_error = None
        try:
            active_timers = list_active_study_timers(user_id)
        except TimerRecoveryError as exc:
            active_timers = []
            recovery_error = str(exc)
        totals = list_recorded_study_time_totals(user_id)
        timers_by_task = {}
        for timer in active_timers:
            timers_by_task.setdefault(timer["task_id"], []).append(timer)
        for task in all_tasks:
            task["recorded_time_ms"] = totals.get(task["id"], 0)
        summary = get_completion_summary(user_id)
        preferences = get_preferences(user_id)
        reminders = list_reminders(user_id)
        notices = list_notices(user_id)
        sessions = list_study_sessions(user_id)
        deadline_presets = list_reminder_presets(user_id, "deadline")
        session_presets = list_reminder_presets(user_id, "session")
        return render_template(
            "dashboard.html", user=user, tasks=tasks, summary=summary,
            timers_by_task=timers_by_task, timer_recovery_error=recovery_error,
            status_filter=status_filter, reminder_tasks=all_tasks, preferences=preferences, reminders=reminders,
            notices=notices, sessions=sessions, deadline_presets=deadline_presets,
            session_presets=session_presets, poll_interval=POLL_INTERVAL_SECONDS,
            manual_entry_enabled=app.config["ALLOW_MANUAL_TASK_ENTRY"],
        )

    @app.get("/imports")
    @login_required
    def imports_page():
        user_id = session["user_id"]
        accepted = list_staged_imports(user_id, status="accepted")
        for item in accepted:
            task = get_task(user_id, item["accepted_task_id"]) if item["accepted_task_id"] else None
            item["task"] = task
        logs = list_sync_logs(user_id)
        for log in logs:
            try:
                log["details_text"] = json.dumps(json.loads(log["details"])) if log["details"] else ""
            except (TypeError, ValueError):
                log["details_text"] = log["details"] or ""
        return render_template(
            "imports.html", user=current_user(),
            staged=list_staged_imports(user_id, status="staged"),
            accepted=accepted, logs=logs,
        )

    @app.post("/imports/stage")
    @login_required
    def stage_import_route():
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        user_id = session["user_id"]
        source = request.form.get("source", "").strip()
        try:
            deadline = _local_deadline_to_iso(
                request.form.get("deadline"), request.form.get("browser_utc_offset_minutes"))
            stage_import(user_id, source, request.form.get("title", ""), deadline,
                         request.form.get("course", "").strip() or None)
            flash("Imported record staged. Review it below and accept it to add it to your task list.", "success")
        except ValueError as exc:
            # FR-01 / AC-FR-01.2-01.3: a failed or incomplete import is recorded and reported as unsuccessful.
            record_sync_result(user_id, source or "unknown", "failed", json.dumps({"reason": str(exc)}))
            flash(f"Import failed; nothing was imported. {exc}", "error")
        return redirect(url_for("imports_page"))

    @app.post("/imports/<int:import_id>/accept")
    @login_required
    def accept_import_route(import_id):
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        user_id = session["user_id"]
        try:
            task_id = accept_staged_import(user_id, import_id)
        except ValueError as exc:
            record_sync_result(user_id, "unknown", "failed",
                               json.dumps({"import_id": import_id, "reason": str(exc)}))
            flash(f"The staged import could not be accepted. {exc}", "error")
            return redirect(url_for("imports_page"))
        if task_id is None:
            abort(404)
        flash("Import accepted. The task now appears on your dashboard.", "success")
        return redirect(url_for("imports_page"))

    @app.post("/imports/tasks/<int:task_id>/check-update")
    @login_required
    def check_import_update_route(task_id):
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        user_id = session["user_id"]
        imported = next((item for item in list_staged_imports(user_id, status="accepted")
                         if item["accepted_task_id"] == task_id), None)
        if imported is None:
            abort(404)  # only accepted imported tasks of this user can receive source updates
        try:
            deadline_at = _local_deadline_to_iso(
                request.form.get("deadline"), request.form.get("browser_utc_offset_minutes"))
            if deadline_at is None or "T" not in deadline_at:
                raise ValueError("An updated deadline with date and time is required.")
            updated = update_imported_task_deadline(user_id, task_id, deadline_at)
        except ValueError as exc:
            # FR-08 / AC-FR-08.2: an unsuccessful update is never reported as successful.
            record_sync_result(user_id, imported["source"], "update_failed",
                               json.dumps({"task_id": task_id, "reason": str(exc)}))
            flash(f"Update failed; the task was not changed. {exc}", "error")
            return redirect(url_for("imports_page"))
        if updated is None:
            abort(404)
        record_sync_result(user_id, imported["source"], "updated",
                           json.dumps({"task_id": task_id, "deadline_at": updated.get("deadline_at")}))
        # Let Reminder react to the published deadline-change event.
        Events.process_pending_events(user_id=user_id)
        flash("Imported task deadline updated.", "success")
        return redirect(url_for("imports_page"))

    @app.get("/schedule")
    @login_required
    def schedule_page():
        user_id = session["user_id"]
        availability = list_availability(user_id)
        sessions = list_study_sessions(user_id)
        adjustments = list_schedule_adjustments(user_id)
        for study_session in sessions:
            task_id = study_session.get("task_id")
            task = get_task(user_id, task_id) if task_id is not None else None
            study_session["task_title"] = task["title"] if task else None
        for adjustment in adjustments:
            for item in adjustment["payload"]["items"]:
                task = get_task(user_id, item["task_id"]) if item["task_id"] is not None else None
                item["task_title"] = task["title"] if task else None
        return render_template(
            "schedule.html",
            user=current_user(),
            availability=availability,
            sessions=sessions,
            adjustments=adjustments,
            weekdays=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
        )


    @app.post("/schedule/sessions/<int:session_id>/delete")
    @login_required
    def delete_schedule_session_route(session_id):
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        user_id = session["user_id"]
        try:
            if not delete_scheduled_session(user_id, session_id):
                flash("This Scheduled Study Session was not found or is no longer scheduled.", "error")
                return redirect(url_for("schedule_page"))
            # Process the deletion event immediately; failures remain retryable in Events.
            summary = Events.process_pending_events(user_id=user_id)
            event = next((item for item in Events.list_events(user_id=user_id)
                         if item["event_type"] == "scheduled_session.deleted"
                         and item["payload"].get("session_id") == session_id), None)
            if event and event["status"] == "processed":
                flash("Scheduled Study Session deleted. Its pending reminders were cancelled.", "success")
            elif event and event["status"] == "failed":
                flash("Session deleted, but reminder cancellation failed. Please retry later.", "warning")
            else:
                flash("Session deleted. Reminder cancellation is pending and will be retried.", "warning")
        except DomainRuleError as exc:
            flash(str(exc), "error")
        return redirect(url_for("schedule_page"))

    @app.post("/schedule/generate")
    @login_required
    def create_study_schedule():
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        try:
            result = generate_study_schedule(session["user_id"])
        except DomainRuleError as exc:
            flash(str(exc), "error")
            return redirect(url_for("schedule_page"))
        if result["session_ids"]:
            flash(
                f"Schedule created with {len(result['session_ids'])} study session(s). "
                f"{len(result['unscheduled_task_ids'])} task(s) remain unscheduled.",
                "success",
            )
        elif result["unscheduled_task_ids"]:
            flash(
                f"No new sessions were created. {len(result['unscheduled_task_ids'])} task(s) "
                "remain unscheduled; check their estimates, priorities, deadlines, and availability.",
                "error",
            )
        else:
            flash("No new sessions were needed; existing sessions were preserved.", "success")
        return redirect(url_for("schedule_page"))

    @app.post("/availability")
    @login_required
    def add_availability():
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        try:
            set_availability(
                session["user_id"],
                request.form.get("day_of_week", type=int),
                request.form.get("start_time", ""),
                request.form.get("end_time", ""),
            )
            flash("Availability saved.", "success")
            if propose_schedule_adjustment(session["user_id"]):
                flash("Review the proposed schedule adjustments below before applying any changes.", "success")
        except DomainRuleError as exc:
            flash(str(exc), "error")
        return redirect(url_for("schedule_page"))

    @app.post("/availability/<int:availability_id>")
    @login_required
    def edit_availability(availability_id):
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        try:
            updated_id = update_availability(
                session["user_id"], availability_id,
                request.form.get("day_of_week", type=int),
                request.form.get("start_time", ""),
                request.form.get("end_time", ""),
            )
        except DomainRuleError as exc:
            flash(str(exc), "error")
            return redirect(url_for("schedule_page"))
        if updated_id is None:
            abort(404)
        flash("Availability updated.", "success")
        if propose_schedule_adjustment(session["user_id"]):
            flash("Review the proposed schedule adjustments below before applying any changes.", "success")
        return redirect(url_for("schedule_page"))

    @app.post("/schedule/adjustments/propose")
    @login_required
    def preview_schedule_adjustments():
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        proposal = propose_schedule_adjustment(
            session["user_id"],
            include_missed=request.form.get("include_missed") == "on",
        )
        if proposal is None:
            flash("There are no scheduled sessions to adjust.", "success")
        elif not proposal["availability_snapshot"]:
            flash("Save current availability before adjusting scheduled sessions.", "error")
        else:
            moves = sum(item["result"] == "move" for item in proposal["items"])
            flash(f"Review the proposal below. It includes {moves} proposed session move(s).", "success")
        return redirect(url_for("schedule_page"))

    @app.post("/schedule/adjustments/<int:adjustment_id>/apply")
    @login_required
    def apply_proposed_schedule_adjustments(adjustment_id):
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        try:
            result = apply_schedule_adjustment(
                session["user_id"], adjustment_id,
                request.form.get("browser_utc_offset_minutes"),
            )
        except DomainRuleError as exc:
            flash(str(exc), "error")
            return redirect(url_for("schedule_page"))
        flash(
            f"Confirmed. {len(result['rescheduled_session_ids'])} Scheduled Study Session(s) updated.",
            "success",
        )
        return redirect(url_for("schedule_page"))

    @app.post("/schedule/adjustments/<int:adjustment_id>/reject")
    @login_required
    def reject_proposed_schedule_adjustments(adjustment_id):
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        if not reject_schedule_adjustment(session["user_id"], adjustment_id):
            abort(404)
        flash("The proposed schedule adjustments were dismissed. Existing sessions were kept.", "success")
        return redirect(url_for("schedule_page"))

    @app.post("/tasks")
    @login_required
    def add_task():
        if not app.config["ALLOW_MANUAL_TASK_ENTRY"]:
            abort(404)  # manual task entry is not an approved requirement (OI-01)
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        try:
            create_task(
                session["user_id"],
                request.form.get("title", ""),
                request.form.get("deadline", ""),
                request.form.get("course", "").strip() or None,
            )
            flash("Task added successfully.", "success")
        except DomainRuleError as exc:
            flash(str(exc), "error")
        return redirect(url_for("dashboard"))

    @app.post("/tasks/<int:task_id>/incomplete")
    @login_required
    def incomplete_task(task_id):
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        user_id = session["user_id"]
        try:
            updated_task = transition_task_status(user_id, task_id, "incomplete")
        except DomainRuleError as exc:
            flash(str(exc), "error")
            return redirect(url_for("dashboard"))
        if updated_task is None:
            abort(404)
        flash("Task marked as incomplete.", "success")
        return redirect(url_for("dashboard"))

    @app.post("/tasks/<int:task_id>/complete")
    @login_required
    def complete_task(task_id):
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        user_id = session["user_id"]
        try:
            updated_task = transition_task_status(user_id, task_id, "completed")
        except DomainRuleError as exc:
            flash(str(exc), "error")
            return redirect(url_for("dashboard"))
        if updated_task is None:
            # The service scopes the lookup/update by user_id; foreign tasks are indistinguishable.
            abort(404)
        flash("Task marked as completed.", "success")
        return redirect(url_for("dashboard"))

    @app.post("/tasks/<int:task_id>/study-duration")
    @login_required
    def save_study_duration(task_id):
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        try:
            task = update_study_duration(
                session["user_id"], task_id,
                request.form.get("study_duration_minutes", type=int),
            )
        except DomainRuleError as exc:
            flash(str(exc), "error")
            return redirect(url_for("dashboard"))
        if task is None:
            abort(404)
        flash("Study-duration estimate saved.", "success")
        return redirect(url_for("dashboard"))


    @app.post("/tasks/<int:task_id>/study-timers")
    @login_required
    def start_task_study_timer(task_id):
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        try:
            timer_id = start_study_timer(
                session["user_id"], task_id, request.form.get("started_local_date")
            )
        except DomainRuleError as exc:
            flash(str(exc), "error")
            return redirect(url_for("dashboard"))
        if timer_id is None:
            abort(404)
        flash("Study Timer started.", "success")
        return redirect(url_for("dashboard"))


    @app.post("/study-timers/<int:timer_id>/pause")
    @login_required
    def pause_task_study_timer(timer_id):
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        try:
            updated = pause_study_timer(session["user_id"], timer_id)
        except DomainRuleError as exc:
            flash(str(exc), "error")
            return redirect(url_for("dashboard"))
        if updated is None:
            abort(404)
        flash("Study Timer paused.", "success")
        return redirect(url_for("dashboard"))


    @app.post("/study-timers/<int:timer_id>/resume")
    @login_required
    def resume_task_study_timer(timer_id):
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        try:
            updated = resume_study_timer(session["user_id"], timer_id)
        except DomainRuleError as exc:
            flash(str(exc), "error")
            return redirect(url_for("dashboard"))
        if updated is None:
            abort(404)
        flash("Study Timer resumed.", "success")
        return redirect(url_for("dashboard"))


    @app.post("/study-timers/<int:timer_id>/stop")
    @login_required
    def stop_task_study_timer(timer_id):
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        try:
            recorded_session_id = stop_study_timer(session["user_id"], timer_id)
        except DomainRuleError as exc:
            flash(str(exc), "error")
            return redirect(url_for("dashboard"))
        if recorded_session_id is None:
            abort(404)
        flash("Study session recorded.", "success")
        return redirect(url_for("dashboard"))


    @app.post("/reminder-preferences")
    @login_required
    def save_reminder_preferences():
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        update_preferences(
            session["user_id"],
            enabled=request.form.get("enabled") == "on",
            deadline_enabled=request.form.get("deadline_enabled") == "on",
            session_enabled=request.form.get("session_enabled") == "on",
        )
        flash("Reminder preferences updated.", "success")
        return redirect(url_for("dashboard"))

    @app.post("/reminders")
    @login_required
    def add_reminder():
        if not validate_csrf_token(request.form.get("csrf_token")):
            abort(400)
        user_id = session["user_id"]
        target_type = request.form.get("target_type")
        if target_type not in {"deadline", "session"}:
            abort(400)
        task_id = request.form.get("task_id", type=int) if target_type == "deadline" else None
        session_id = request.form.get("session_id", type=int) if target_type == "session" else None
        event_at = request.form.get("event_at") or None
        remind_at = request.form.get("remind_at") or None
        preset_offset = request.form.get("preset_offset_seconds", type=int)
        if preset_offset is not None:
            if task_id is not None:
                task = get_task(user_id, task_id)
                event_at = task.get("deadline_at") if task else None
            if not event_at:
                flash("The event time is unavailable; a reminder cannot be created.", "error")
                return redirect(url_for("dashboard"))
            from datetime import datetime, timedelta, timezone
            event_time = datetime.fromisoformat(event_at.replace("Z", "+00:00"))
            remind_at = (event_time - timedelta(seconds=preset_offset)).astimezone(timezone.utc).isoformat()
        if not remind_at:
            flash("Choose a custom reminder time or a saved preset.", "error")
            return redirect(url_for("dashboard"))
        try:
            create_reminder(
                user_id, remind_at, task_id=task_id, session_id=session_id,
                event_at=event_at, message=request.form.get("message", "").strip() or None,
            )
            flash("Reminder saved.", "success")
        except DomainRuleError as exc:
            flash(str(exc), "error")
        return redirect(url_for("dashboard"))

    @app.get("/api/reminders/poll")
    @login_required
    def poll_reminders():
        # Consume only events already published by their owning modules.
        user_id = session["user_id"]
        Events.process_pending_events(user_id=user_id)
        return jsonify({
            "reminders": claim_due_reminders(user_id),
            "notices": list_notices(user_id),
        })

    @app.post("/api/reminders/<int:reminder_id>/delivery")
    @login_required
    def acknowledge_reminder_delivery(reminder_id):
        if not validate_csrf_token(request.headers.get("X-CSRF-Token")):
            abort(400)
        payload = request.get_json(silent=True) or {}
        updated = complete_delivery(
            session["user_id"], reminder_id, payload.get("claim_token", ""),
            success=bool(payload.get("success")), error=payload.get("error"),
        )
        return jsonify({"updated": updated}), (200 if updated else 409)

    @app.post("/api/reminder-notices/<int:notice_id>/dismiss")
    @login_required
    def dismiss_reminder_notice(notice_id):
        if not validate_csrf_token(request.headers.get("X-CSRF-Token")):
            abort(400)
        return jsonify({"dismissed": dismiss_notice(session["user_id"], notice_id)})

    @app.get("/health")
    def health_check():
        return {"status": "running"}, 200

    return app


if __name__ == "__main__":
    application = create_app()
    # Debug mode is disabled by default; enable only in local development.
    application.run(debug=os.environ.get("FLASK_DEBUG", "0") == "1")
