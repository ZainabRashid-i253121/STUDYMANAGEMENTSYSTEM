# Component Design: #7 Browser Notification Helper (Person 3)

## 1. Component Overview
The **Browser Notification Helper** is the browser-side notification delivery adapter and Presentation-layer endpoint suite supporting **FR-14** (*Configure and Send Reminders*). It delivers scheduled reminders via native browser notifications (`window.Notification`) while an authenticated tab is open, falls back to accessible in-app alerts when browser notifications are unsupported or ungranted, and reports delivery or failure outcomes back to the **Reminder** module.

This design aligns directly with Person 1's Slice 0 scaffold (`UI/`, `Reminder/`, `Authentication/`, `Domain_Rules/`, `Data_Access/database.py`, `templates/`, `static/`) and the project's **Layered Modular Monolithic Architecture** (ADR-001).

## 2. Architectural Placement & Module Boundaries

| Layer / Package | Responsibility for #7 Browser Notification Helper | Must NOT Do |
|---|---|---|
| **Presentation (`static/js/notification_helper.js`)** | Inspects `window.Notification` support/permission, handles user-gesture `requestPermission()`, polls `GET /notifications/due`, triggers native `new Notification(...)`, renders in-app fallback and missed-reminder banners, and posts delivery outcomes to `POST /notifications/<id>/ack`. | Store authoritative reminder state in `localStorage`, calculate schedules, or evaluate business rules. |
| **Presentation (`templates/partials/_notification_helper.html`)** | Server-rendered Jinja fragment included in authenticated pages; renders the permission opt-in banner (AC-NFR-01.2), live alert region (`aria-live="polite"`), and `<script>` include. | Contain inline business logic or raw SQL/database references. |
| **Presentation (`UI/notification_routes.py`)** | Flask Blueprint (`notifications_bp`) exposing `/notifications/due`, `/notifications/<int:reminder_id>/ack`, and `/notifications/skipped/<int:reminder_id>/dismiss`. Enforces the authentication boundary and delegates to `Reminder`. | Import `sqlite3`, call `Data_Access.database.get_connection()`, or mutate reminder state directly. |
| **Business Entry (`Authentication/`)** | Verifies the active Registered User session and supplies `current_user_id` before any notification route executes (ADR-003). | Be bypassed by polling or acknowledgment endpoints. |
| **Business (`Reminder/`)** | Owns reminder preferences, configurations, pending reminders, retry counters, and `SKIPPED`/`DELIVERED`/`FAILED` transitions (ADR-006). Exposes `ReminderService` methods consumed by `UI/notification_routes.py`. | Depend on `flask.request` or browser DOM structures. |
| **Business Shared (`Domain_Rules/`)** | Single enforcer of domain invariants (ADR-006): validates past-due skipping (AC-FR-14.7), cancellation on task completion (AC-FR-14.5), and retry limits (AC-FR-14.8). | Depend on UI or SQLite implementation details. |
| **Data (`Data_Access/database.py`)** | Sole gateway (`get_connection()`) for SQLite persistence of reminder records and delivery logs (ADR-002). | Be accessed directly by `UI/` or `static/js/`. |

## 3. Alignment with PRD Requirements & Open Questions
- **Browser-Closed Behavior (FR-14, OQ-38, Architecture §7 & §9):** Because deployment is **local execution only** using Python + Flask + server-rendered Jinja + minimal vanilla JS (no Service Workers, Push servers, or external libraries), native browser notifications fire while an authenticated application tab is open.
- **Missed / Past-Due Reminders (AC-FR-14.7, EC-18, OQ-40):** If the browser was closed when a reminder's scheduled time passed, `ReminderService` marks the reminder `SKIPPED` upon the next evaluation and returns it in `skipped_notices` so `notification_helper.js` notifies Ms. Arooj via a dismissible in-app notice.
- **Delivery Failure Recording & Retry (AC-FR-14.8, EC-19, OQ-42):** When `window.Notification` throws an error, is unsupported, or permission is `denied`/`default`, `notification_helper.js` displays an in-app fallback alert and sends `status="FAILED"` with a structured `failure_reason` to `POST /notifications/<id>/ack` so `ReminderService` records the failure and schedules a retry.
- **Task Completion & Rescheduling Consistency (AC-FR-14.4, AC-FR-14.5, BR-08):** If a task is completed or rescheduled concurrently, `ReminderService` cancels or updates the pending reminder; if an in-flight `/ack` arrives for a cancelled reminder, `UI/notification_routes.py` returns `409 Conflict` and the helper clears the UI item.
- **Multi-Tab Deduplication:** To prevent duplicate OS popups when multiple tabs are open, `notification_helper.js` coordinates via short-lived `localStorage` claim keys (`sms_notif_lock_<id>`) and sets the Web Notifications `tag` property (`sms-reminder-<id>`).
