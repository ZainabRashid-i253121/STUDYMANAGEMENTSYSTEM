# API & Internal Service Contracts: #7 Browser Notification Helper

## 1. HTTP JSON Endpoints (`UI/notification_routes.py`)
Blueprint name: `notifications_bp` (URL prefix: `/notifications`)  
Authentication: All routes require an authenticated `Registered User` session via `Authentication` (ADR-003). Unauthenticated requests return `401 Unauthorized` (JSON) so the JS poller stops cleanly.

### 1.1 `GET /notifications/due`
Polled on page load and at a configurable interval (default: `30000` ms) by `static/js/notification_helper.js`.

- **Query Parameters:** None (user identity is derived strictly from the server-side authenticated session, never from query parameters).
- **Response `200 OK` (`application/json`):**
```json
{
  "server_time_utc": "2026-11-22T07:00:00Z",
  "poll_interval_ms": 30000,
  "due_notifications": [
    {
      "reminder_id": 12,
      "target_type": "TASK_DEADLINE",
      "target_id": 4,
      "title": "Upcoming Deadline: CS301 Assignment 2",
      "body": "Due in 1 hour (2026-11-22 08:00 AM)",
      "scheduled_for_utc": "2026-11-22T07:00:00Z",
      "target_url": "/tasks/4"
    }
  ],
  "skipped_notices": [
    {
      "reminder_id": 9,
      "target_type": "SCHEDULED_SESSION",
      "target_id": 7,
      "message": "Skipped missed reminder for Scheduled Study Session (was scheduled for 06:30 AM).",
      "scheduled_for_utc": "2026-11-22T06:30:00Z"
    }
  ]
}
```
- **Error Responses:**
  - `401 Unauthorized`: `{"error": "authentication_required"}`

---

### 1.2 `POST /notifications/<int:reminder_id>/ack`
Reports the client-side browser delivery outcome immediately after `notification_helper.js` attempts to present a due reminder.

- **Request Headers:** `Content-Type: application/json`
- **Request Body (`application/json`):**
```json
{
  "status": "DELIVERED",
  "channel": "BROWSER_NOTIFICATION",
  "failure_reason": null
}
```
Allowed `status` values: `"DELIVERED"` | `"FAILED"`  
Allowed `channel` values: `"BROWSER_NOTIFICATION"` | `"IN_APP_FALLBACK"`  
Allowed `failure_reason` values (when `status == "FAILED"`): `"PERMISSION_DENIED"` | `"PERMISSION_DEFAULT"` | `"API_UNSUPPORTED"` | `"DISPLAY_EXCEPTION"`

- **Response `200 OK` (`application/json`):**
```json
{
  "reminder_id": 12,
  "recorded_status": "DELIVERED",
  "retry_scheduled": false
}
```
- **Error Responses:**
  - `400 Bad Request`: Invalid JSON payload or unsupported `status`/`channel` value.
  - `401 Unauthorized`: Session missing or expired.
  - `403 Forbidden` / `404 Not Found`: Reminder does not exist or belongs to a different user (ADR-003 user isolation).
  - `409 Conflict`: Reminder is no longer `PENDING`/`RETRY_PENDING` (e.g., cancelled because task was marked Completed under AC-FR-14.5).

---

### 1.3 `POST /notifications/skipped/<int:reminder_id>/dismiss`
Acknowledges a past-due (`SKIPPED`) reminder banner so it does not reappear after Ms. Arooj has seen it.

- **Response `200 OK` (`application/json`):**
```json
{
  "reminder_id": 9,
  "dismissed": true
}
```
- **Error Responses:** `401 Unauthorized`, `403 Forbidden` / `404 Not Found`.

---

## 2. Cross-Module Service Contract (`UI/` -> `Reminder/`)
`UI/notification_routes.py` interacts with the `Reminder` package exclusively through the following service interface (implemented by the Reminder Module owner in `Reminder/`):

```python
@dataclass(frozen=True)
class DueNotificationDTO:
    reminder_id: int
    target_type: str        # "TASK_DEADLINE" | "SCHEDULED_SESSION"
    target_id: int
    title: str
    body: str
    scheduled_for_utc: str  # ISO-8601 UTC string
    target_url: str

@dataclass(frozen=True)
class SkippedNoticeDTO:
    reminder_id: int
    target_type: str
    target_id: int
    message: str
    scheduled_for_utc: str

@dataclass(frozen=True)
class NotificationBatchDTO:
    server_time_utc: str
    due_notifications: list[DueNotificationDTO]
    skipped_notices: list[SkippedNoticeDTO]

@dataclass(frozen=True)
class DeliveryAckDTO:
    reminder_id: int
    recorded_status: str    # "DELIVERED" | "RETRY_PENDING" | "FAILED"
    retry_scheduled: bool
```

### Required `ReminderService` Methods
1. `get_due_and_skipped_for_user(user_id: int, now_utc: datetime) -> NotificationBatchDTO`
   - Evaluates due reminders owned by `user_id`.
   - Delegates past-due threshold checks to `Domain_Rules` (AC-FR-14.7) and excludes reminders for Completed tasks (AC-FR-14.5).
2. `record_delivery_outcome(user_id: int, reminder_id: int, status: str, channel: str, failure_reason: str | None) -> DeliveryAckDTO`
   - Verifies `user_id` ownership, validates state transition via `Domain_Rules`, logs failure and schedules retry on `"FAILED"` (AC-FR-14.8), or marks `"DELIVERED"` (AC-FR-14.3).
3. `dismiss_skipped_notice(user_id: int, reminder_id: int) -> bool`
   - Marks an unacknowledged `SKIPPED` notice as dismissed for `user_id`.
