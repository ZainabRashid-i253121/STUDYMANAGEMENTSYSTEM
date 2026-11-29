"""Stage 3 Test Skeleton for #7 Browser Notification Helper (Person 3).

Tests verify Presentation routes, authentication isolation (ADR-003),
and ReminderService boundary contracts without touching SQLite directly.
"""
from dataclasses import dataclass
import pytest
from app import create_app


@dataclass(frozen=True)
class StubDueDTO:
    reminder_id: int
    target_type: str
    target_id: int
    title: str
    body: str
    scheduled_for_utc: str
    target_url: str


@dataclass(frozen=True)
class StubSkippedDTO:
    reminder_id: int
    target_type: str
    target_id: int
    message: str
    scheduled_for_utc: str


@dataclass(frozen=True)
class StubBatchDTO:
    server_time_utc: str
    due_notifications: list
    skipped_notices: list


@dataclass(frozen=True)
class StubAckDTO:
    reminder_id: int
    recorded_status: str
    retry_scheduled: bool


class StubAuthProvider:
    def __init__(self, user_id=1):
        self.user_id = user_id

    def get_current_user_id(self):
        return self.user_id


class StubReminderService:
    def __init__(self):
        self.ack_calls = []

    def get_due_and_skipped_for_user(self, user_id, now_utc):
        return StubBatchDTO(
            server_time_utc="2026-11-22T07:00:00Z",
            due_notifications=[
                StubDueDTO(
                    reminder_id=12,
                    target_type="TASK_DEADLINE",
                    target_id=4,
                    title="Upcoming Deadline: CS301",
                    body="Due in 1 hour",
                    scheduled_for_utc="2026-11-22T07:00:00Z",
                    target_url="/tasks/4",
                )
            ],
            skipped_notices=[],
        )

    def record_delivery_outcome(self, user_id, reminder_id, status, channel, failure_reason):
        self.ack_calls.append((user_id, reminder_id, status, channel, failure_reason))
        return StubAckDTO(
            reminder_id=reminder_id,
            recorded_status="RETRY_PENDING" if status == "FAILED" else "DELIVERED",
            retry_scheduled=(status == "FAILED"),
        )

    def dismiss_skipped_notice(self, user_id, reminder_id):
        return True


@pytest.fixture
def client():
    from UI.notification_routes import notifications_bp

    app = create_app()
    app.config["TESTING"] = True
    app.register_blueprint(notifications_bp)
    app.extensions["auth_provider"] = StubAuthProvider(user_id=1)
    app.extensions["reminder_service"] = StubReminderService()
    return app.test_client()


def test_due_notifications_requires_authentication(client):
    client.application.extensions["auth_provider"].user_id = None
    resp = client.get("/notifications/due")
    assert resp.status_code == 401


def test_due_notifications_returns_contract_shape(client):
    resp = client.get("/notifications/due")
    assert resp.status_code == 200
    payload = resp.get_json()
    assert "due_notifications" in payload
    assert payload["due_notifications"][0]["reminder_id"] == 12


def test_ack_records_failed_delivery_for_retry(client):
    resp = client.post(
        "/notifications/12/ack",
        json={
            "status": "FAILED",
            "channel": "IN_APP_FALLBACK",
            "failure_reason": "PERMISSION_DENIED",
        },
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["recorded_status"] == "RETRY_PENDING"
    assert data["retry_scheduled"] is True
