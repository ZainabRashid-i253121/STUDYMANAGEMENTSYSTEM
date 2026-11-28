# S08 Contract — Scheduled Session Rescheduled Event

## Purpose

Notify Reminder after Schedule successfully reschedules an existing Scheduled Study Session, so pending session reminders can follow the new session time (PRD FR-14, AC-FR-14.4; architecture §§5–7).

## Contract

- **Producer:** Schedule Management, the owner of Scheduled Study Sessions.
- **Consumer:** Reminder.
- **Event type:** `scheduled_session.rescheduled`.
- **Envelope:** Existing Events envelope: `event_id`, `event_type`, `user_id`, and `payload`.
- **Payload:**

  ```json
  {
    "session_id": 123,
    "new_event_at": "2026-11-30T09:00:00+05:00"
  }
  ```

  `session_id` identifies the Schedule-owned session. `new_event_at` is the new session start instant in ISO 8601 format with an explicit UTC offset, matching the existing Reminder session-event-time validation.

## Publish and consume rules

1. Schedule publishes only after the reschedule is successfully approved and persisted. Publish the event through the existing Events interface in the same Data Access transaction as the Schedule update, so failed or rolled-back operations do not emit a successful-reschedule event.
2. Reminder matches its session reminders using the event's `user_id` and `session_id`, then updates each pending reminder's `event_at` to `new_event_at` and recalculates `remind_at` using that reminder's stored `offset_seconds`.
3. If the recalculated reminder time has already passed, Reminder follows the existing passed-reminder behavior from PRD FR-14/AC-FR-14.7.
4. If no pending reminder exists for the session, Reminder makes no reminder change.
5. Event processing uses the existing event ID and consumer idempotency/retry mechanism; duplicate delivery must not apply the reminder update twice.

The Schedule data model stores local date/time fields; the confirming browser supplies its UTC offset so Schedule can publish the offset-aware session start instant required by Reminder without changing the session ownership boundary. The approved user-confirmation, field-preservation, missed-session, availability, and overlap rules are recorded in `development-evidence/workflow-evidence/S08-schedule/S08-workflow-log.md`.

The approved S08 behavior requires user confirmation before applying a proposal. Owner, task association, notes, and status are preserved; only date/time may change. Sessions that cannot fit remain unchanged. Missed sessions are excluded unless the user explicitly asks to include them. The Schedule page requires saved weekly availability, leaves detected existing overlaps unchanged for user review, and asks the browser for its UTC offset when the user confirms. If no saved availability exists, the proposal contains no moves. The current data model has no recency field for availability, so the system uses the user's saved availability and does not infer an expiration threshold.

**Status:** Contract and producer/consumer integration are implemented. Initial Step 6 verification passed (14 focused S08 tests and 155 selected regression tests). After the first Step 7 REVISE decision, the tie-break test and expanded affected regression set passed (1 focused case; 106 affected tests). The team's second review was REVISE; the manual priority-review route test passed and the expanded affected set passed (1 focused case; 107 tests). The browser walkthrough remains an acknowledged visual-verification limitation. A subsequent human review is pending; S08 is not accepted or integrated.
