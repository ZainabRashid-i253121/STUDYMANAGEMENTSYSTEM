# Diagrams & UI Wireframes: #7 Browser Notification Helper

## 1. Sequence Diagram: Polling, Browser Delivery, Fallback & Acknowledgment
```mermaid
sequenceDiagram
    actor User as Ms. Arooj (Desktop/Mobile Browser)
    participant JS as notification_helper.js (UI)
    participant UI as UI/notification_routes.py
    participant Auth as Authentication Boundary
    participant Rem as ReminderService (Reminder)
    participant Rules as Domain_Rules
    participant DA as Data_Access/database.py (SQLite)

    User->>JS: Opens authenticated page / Poll timer ticks
    JS->>UI: GET /notifications/due
    UI->>Auth: require_authenticated_user()
    Auth-->>UI: user_id
    UI->>Rem: get_due_and_skipped_for_user(user_id, now_utc)
    Rem->>DA: SELECT pending reminders & unacknowledged skipped notices
    DA-->>Rem: rows
    Rem->>Rules: validate_due_or_skipped(rows, now_utc)
    Rules-->>Rem: (due_list, newly_skipped_list)
    Rem->>DA: UPDATE skipped reminders (single transaction)
    Rem-->>UI: NotificationBatchDTO
    UI-->>JS: 200 OK JSON {due_notifications, skipped_notices}

    loop For each due_notification (after cross-tab lock check)
        alt "Notification" in window && Notification.permission === "granted"
            JS->>User: new Notification(title, { body, tag })
            JS->>UI: POST /notifications/{id}/ack {status: "DELIVERED"}
        else Permission denied / default / unsupported
            JS->>User: Render accessible in-app alert card
            JS->>UI: POST /notifications/{id}/ack {status: "FAILED", failure_reason}
        end
        UI->>Auth: require_authenticated_user()
        UI->>Rem: record_delivery_outcome(user_id, id, status, channel, reason)
        Rem->>Rules: validate_delivery_transition(reminder, status)
        Rem->>DA: UPDATE reminder status / INSERT delivery_log
        Rem-->>UI: DeliveryAckDTO
        UI-->>JS: 200 OK JSON
    end
```

## 2. Client-Side State Diagram (`notification_helper.js`)
```mermaid
stateDiagram-v2
    [*] --> Bootstrapping: DOMContentLoaded
    Bootstrapping --> InspectingAPI: Read config from #sms-notification-root
    InspectingAPI --> FallbackMode: !("Notification" in window)
    InspectingAPI --> NeedsPermission: Notification.permission === "default"
    InspectingAPI --> NativeReady: Notification.permission === "granted"
    InspectingAPI --> FallbackMode: Notification.permission === "denied"

    NeedsPermission --> NativeReady: User clicks Enable & grants
    NeedsPermission --> FallbackMode: User clicks Enable & denies
    NeedsPermission --> PollingLoop: Start polling (in-app fallback active)

    NativeReady --> PollingLoop: Start polling (native + fallback)
    FallbackMode --> PollingLoop: Start polling (in-app fallback active)

    PollingLoop --> FetchingDue: Immediate check + setInterval(poll_ms)
    FetchingDue --> PollingLoop: 200 OK -> dispatch notifications
    FetchingDue --> Halted: 401 Unauthorized (session expired)
    Halted --> [*]
```

## 3. UI Wireframes (Desktop & Mobile Responsive)

### 3.1 Desktop Viewport (`>= 768px`)
```text
+-----------------------------------------------------------------------------------+
| Study Management System   [Dashboard] [Tasks] [Schedule] [Availability]  [Logout] |
+-----------------------------------------------------------------------------------+
| [i] Browser notifications are off. Reminders will show as in-page alerts while    |
|     this tab is open.                        [Enable Browser Alerts]   [Dismiss]  |
+-----------------------------------------------------------------------------------+
|                                                  +------------------------------+ |
|  Main Page Content (Tasks / Schedule / Timer)    | ! Missed Reminder (Skipped)  | |
|                                                  | Study Session (06:30 AM)     | |
|                                                  | Scheduled time passed while  | |
|                                                  | browser was closed. [Dismiss]| |
|                                                  +------------------------------+ |
|                                                  +------------------------------+ |
|                                                  | Deadline Reminder            | |
|                                                  | CS301 Assignment 2           | |
|                                                  | Due in 1 hour     [Open Task]| |
|                                                  +------------------------------+ |
+-----------------------------------------------------------------------------------+
```

### 3.2 Mobile Viewport (`< 768px`)
```text
+---------------------------------------+
| Study Management System        [Menu] |
+---------------------------------------+
| Browser notifications are off.        |
| [Enable Browser Alerts]     [Dismiss] |
+---------------------------------------+
| +-----------------------------------+ |
| | ! Missed Reminder (Skipped)       | |
| | Study Session (06:30 AM)  [Dismiss| |
| +-----------------------------------+ |
| +-----------------------------------+ |
| | Deadline Reminder: CS301 Assign 2 | |
| | Due in 1 hour         [Open Task] | |
| +-----------------------------------+ |
|                                       |
| Main Page Content (Stacked)           |
+---------------------------------------+
```
