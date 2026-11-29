# Stage 4 Verification & Test Plan: #7 Browser Notification Helper

## 1. Automated `pytest` Test Cases (`tests/test_browser_notification_helper.py`)
All automated tests run locally with `pytest` using Flask's `app.test_client()` and a test double/stub for `ReminderService` (verifying Presentation boundaries without touching unrelated modules).

| Test ID | Traces To | Scenario | Expected Result |
|---|---|---|---|
| `TC-BNH-01` | NFR-03, ADR-003 | Unauthenticated `GET /notifications/due` | Returns `401` JSON error; no reminder data exposed. |
| `TC-BNH-02` | NFR-03, ADR-003 | Unauthenticated `POST /notifications/1/ack` | Returns `401` JSON error; `ReminderService` is not invoked. |
| `TC-BNH-03` | ADR-003 (Isolation) | Authenticated User A acknowledges User B's reminder ID | Returns `403` or `404`; User B's reminder remains untouched. |
| `TC-BNH-04` | AC-FR-14.3 | `GET /notifications/due` with one due reminder | Returns `200 OK` with `due_notifications` list containing `reminder_id`, `title`, `body`, `target_url`. |
| `TC-BNH-05` | AC-FR-14.6 | Multiple reminders configured for same deadline/session due simultaneously | Returns all due reminders in `due_notifications` without deduplicating distinct `reminder_id`s. |
| `TC-BNH-06` | AC-FR-14.7, EC-18 | Reminder's configured time passed before polling | Appears in `skipped_notices` (not `due_notifications`) so UI notifies Ms. Arooj of the skipped reminder. |
| `TC-BNH-07` | AC-FR-14.3 | `POST /notifications/12/ack` with `{"status": "DELIVERED", "channel": "BROWSER_NOTIFICATION"}` | Calls `record_delivery_outcome` and returns `200 OK` with `recorded_status == "DELIVERED"`. |
| `TC-BNH-08` | AC-FR-14.8, EC-19 | `POST /notifications/12/ack` with `{"status": "FAILED", "channel": "IN_APP_FALLBACK", "failure_reason": "PERMISSION_DENIED"}` | Calls `record_delivery_outcome`, logs failure, and returns `retry_scheduled: true`. |
| `TC-BNH-09` | AC-FR-14.5, BR-08 | Reminder was cancelled (task marked Completed) before `/ack` arrives | Returns `409 Conflict`. |
| `TC-BNH-10` | Input Validation | `POST /notifications/12/ack` with invalid `status` (e.g., `"UNKNOWN"`) | Returns `400 Bad Request`. |
| `TC-BNH-11` | AC-FR-14.7 | `POST /notifications/skipped/9/dismiss` by owning user | Returns `200 OK` with `{"reminder_id": 9, "dismissed": true}`. |

## 2. Manual Browser Verification Checklist (Desktop & Mobile)
1. **Permission Opt-In (AC-NFR-01.2):** Open an authenticated page with `Notification.permission === "default"`; confirm the non-intrusive opt-in banner renders and clicking **Enable Browser Alerts** invokes the browser permission prompt.
2. **Native Delivery (AC-FR-14.3):** Grant permission, trigger a due reminder, and confirm a native OS/browser notification appears and clicking it navigates to `target_url`.
3. **Fallback & Failure Logging (AC-FR-14.8, EC-19):** Block browser notifications, trigger a due reminder, and confirm an accessible in-app alert card renders while `/ack` logs `"FAILED"`.
4. **Past-Due Skipped Notification (AC-FR-14.7, OQ-40):** Let a reminder time pass while no tab is open, reopen the app, and confirm the missed-reminder notice appears and can be dismissed.
5. **Responsive Layout (NFR-02, PC-06):** Verify banner and alert stack layout at `375x812` (mobile) and `1280x800` (desktop) with zero horizontal scrolling.
