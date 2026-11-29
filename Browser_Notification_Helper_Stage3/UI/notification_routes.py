"""Presentation routes for Browser Notification Helper (FR-14).

Stage 3 Skeleton — defines the Flask Blueprint contract and boundary delegation
to Authentication and ReminderService without implementing full business logic
or touching SQLite directly (ADR-001, ADR-002, ADR-003, ADR-006).
"""
from datetime import datetime, timezone
from flask import Blueprint, current_app, jsonify, request

notifications_bp = Blueprint("notifications", __name__, url_prefix="/notifications")

VALID_ACK_STATUSES = {"DELIVERED", "FAILED"}
VALID_CHANNELS = {"BROWSER_NOTIFICATION", "IN_APP_FALLBACK"}


def _get_authenticated_user_id():
    """Resolve current user ID through the Authentication module boundary.

    Stage 4: Wire to Authentication module's session/auth helper.
    Returns None if the request is not authenticated.
    """
    auth_provider = current_app.extensions.get("auth_provider")
    if auth_provider is not None:
        return auth_provider.get_current_user_id()
    return None


def _get_reminder_service():
    """Retrieve the ReminderService instance registered on the Flask app."""
    return current_app.extensions.get("reminder_service")


@notifications_bp.get("/due")
def get_due_notifications():
    """Return due browser notifications and unacknowledged skipped notices."""
    user_id = _get_authenticated_user_id()
    if user_id is None:
        return jsonify({"error": "authentication_required"}), 401

    reminder_service = _get_reminder_service()
    if reminder_service is None:
        return jsonify({"error": "reminder_service_unavailable"}), 503

    now_utc = datetime.now(timezone.utc)
    batch = reminder_service.get_due_and_skipped_for_user(user_id=user_id, now_utc=now_utc)
    return jsonify({
        "server_time_utc": batch.server_time_utc,
        "poll_interval_ms": current_app.config.get("NOTIFICATION_POLL_INTERVAL_MS", 30000),
        "due_notifications": [
            {
                "reminder_id": item.reminder_id,
                "target_type": item.target_type,
                "target_id": item.target_id,
                "title": item.title,
                "body": item.body,
                "scheduled_for_utc": item.scheduled_for_utc,
                "target_url": item.target_url,
            }
            for item in batch.due_notifications
        ],
        "skipped_notices": [
            {
                "reminder_id": notice.reminder_id,
                "target_type": notice.target_type,
                "target_id": notice.target_id,
                "message": notice.message,
                "scheduled_for_utc": notice.scheduled_for_utc,
            }
            for notice in batch.skipped_notices
        ],
    }), 200


@notifications_bp.post("/<int:reminder_id>/ack")
def acknowledge_notification(reminder_id: int):
    """Record client-side browser delivery success or failure for a reminder."""
    user_id = _get_authenticated_user_id()
    if user_id is None:
        return jsonify({"error": "authentication_required"}), 401

    payload = request.get_json(silent=True) or {}
    status = payload.get("status")
    channel = payload.get("channel")
    failure_reason = payload.get("failure_reason")

    if status not in VALID_ACK_STATUSES or channel not in VALID_CHANNELS:
        return jsonify({"error": "invalid_acknowledgment_payload"}), 400

    reminder_service = _get_reminder_service()
    if reminder_service is None:
        return jsonify({"error": "reminder_service_unavailable"}), 503

    try:
        ack_result = reminder_service.record_delivery_outcome(
            user_id=user_id,
            reminder_id=reminder_id,
            status=status,
            channel=channel,
            failure_reason=failure_reason,
        )
    except PermissionError:
        return jsonify({"error": "forbidden"}), 403
    except LookupError:
        return jsonify({"error": "not_found"}), 404
    except ValueError as exc:
        # Raised when reminder was already cancelled/completed (AC-FR-14.5)
        return jsonify({"error": "conflict", "detail": str(exc)}), 409

    return jsonify({
        "reminder_id": ack_result.reminder_id,
        "recorded_status": ack_result.recorded_status,
        "retry_scheduled": ack_result.retry_scheduled,
    }), 200


@notifications_bp.post("/skipped/<int:reminder_id>/dismiss")
def dismiss_skipped_notification(reminder_id: int):
    """Dismiss a past-due skipped reminder notice after user acknowledgment."""
    user_id = _get_authenticated_user_id()
    if user_id is None:
        return jsonify({"error": "authentication_required"}), 401

    reminder_service = _get_reminder_service()
    if reminder_service is None:
        return jsonify({"error": "reminder_service_unavailable"}), 503

    try:
        dismissed = reminder_service.dismiss_skipped_notice(
            user_id=user_id,
            reminder_id=reminder_id,
        )
    except PermissionError:
        return jsonify({"error": "forbidden"}), 403
    except LookupError:
        return jsonify({"error": "not_found"}), 404

    return jsonify({"reminder_id": reminder_id, "dismissed": bool(dismissed)}), 200
