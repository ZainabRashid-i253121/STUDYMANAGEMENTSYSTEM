# Study Management System — Data Model

**Schema file:** `Data_Access/schema.sql`  
**Database:** SQLite, matching the uploaded Slice 0 scaffold (`Data_Access/database.py`, `requirements.txt`, and scaffold README).  
**Status:** Supporting implementation artefact. It does not change the PRD, architecture, ADR status, or plan.

## 1. Design boundaries

- One centralized relational database is consistent with ADR-002.
- Each table is assigned to the module that owns the corresponding records, following the current ADR-006 responsibilities.
- Business modules must use repository/service interfaces. They must not import `sqlite3` or query another module's tables directly.
- `Data_Access/database.py` is the only connection boundary.
- `Domain Rules` remains a Business Layer component; it is not a persistence owner.
- ISO-8601 text is used for date/time values. Durations are stored as integer seconds.
- `priority_value` is opaque. The prioritization formula, scale, tie handling, and missing-deadline behavior remain open.
- No password column is included. ADR-003 leaves authentication and credential handling undecided.
- The schema records event identifiers and processing state but does not select an event broker, dispatcher, or background-processing technology.

## 2. Tables and ownership

| Table | Owner / responsibility | Main relationships |
|---|---|---|
| `users` | Authentication and Authorization — registered user identity and role | Parent of user-owned records |
| `tasks` | Task Management — accepted academic tasks, deadlines, completion | Belongs to one user |
| `task_priorities` | Priority — persisted priority for a task | One priority record per task |
| `availability_entries` | Schedule Management — available time intervals | Belongs to one user |
| `study_schedules` | Schedule Management — user's Study Schedule | Belongs to one user |
| `scheduled_study_sessions` | Schedule Management — planned sessions | Belongs to a schedule; may reference a task |
| `recorded_study_sessions` | Task Management — completed timed study periods | Belongs to a task |
| `study_timers` | Task Management — running/paused timer state | Belongs to a task |
| `reminder_preferences` | Reminder — enable/disable preference | One preference record per user |
| `reminder_rules` | Reminder — lead-time configuration by target type | Belongs to reminder preferences |
| `reminders` | Reminder — pending/delivered/cancelled/failed in-app reminders | References a task or scheduled session by target type and ID |
| `staged_imports` | External Integration — staged external records awaiting validation/acceptance | Belongs to a user; may record accepted task ID |
| `sync_logs` | External Integration — import/update attempts and outcomes | Belongs to a user |
| `event_records` | Event-processing persistence support | Unique event ID; aggregate type and ID |
| `operation_logs` | Operation/recovery investigation support | May reference an event ID |

## 3. Entity fields

### User
- `user_id` — primary key.
- `email` — required, unique login/contact identifier.
- `role` — constrained to the single documented `Registered User` role.
- `is_active`, `created_at`, `updated_at`.

The schema deliberately does not choose a password, token, external identity provider, or credential-storage model.

### Academic Task
- `task_id` — primary key; `user_id` — owner FK.
- `title` — required; `description` — optional.
- `deadline_at` — nullable because tasks without deadline information remain visible.
- `completion_status` — `Incomplete` or `Completed`.
- `completion_date` — date/time recorded on completion; reversion behavior remains open.
- `external_source_key`, `source_task_key` — generic source identifiers; no external platform is selected.
- Timestamps.

A task is created through the validated-import acceptance path in the current plan; no manual task-entry repository method is added. Task deletion is represented in the repository contract because PRD FR-16 resolves explicit deletion, while the plan still flags the AGENTS conflict and dependent-record effects.

### Task Priority
- `priority_id`, `task_id`, `priority_value`, `calculated_at`.
- `priority_value` is text so the schema does not invent a numeric scale or ranking formula.

### Availability and Study Schedule
- `availability_entries` stores user availability as start/end intervals.
- `study_schedules` represents the user's Study Schedule.
- `scheduled_study_sessions` stores planned start/end times and an optional task association.

The interval representation is a minimal persistence shape for the current scaffold. Recurrence, granularity, timezone rules, and schedule-generation behavior remain subject to the plan's G-07 and related open questions.

### Recorded Study Session and Timer
- `recorded_study_sessions` stores `session_date`, `duration_seconds`, and optional start/end timestamps.
- `study_timers` stores running/paused state and accumulated elapsed seconds separately from completed records.

The schema permits multiple timer rows because no concurrency rule is encoded. OQ-44 and OQ-45 remain open; the schema does not itself decide concurrent-timer behavior or browser-close recovery. Correction/deletion/manual creation of Recorded Study Sessions is not exposed in the repository interface (OQ-46).

### Reminders
- `reminder_preferences` stores the user's enabled/disabled preference.
- `reminder_rules` stores configured lead time for `TaskDeadline` or `ScheduledStudySession`.
- `reminders` stores scheduled time and delivery/cancellation status.

Reminder targets use `(target_type, target_record_id)` rather than cross-module foreign keys. This keeps Reminder from owning or directly depending on Task Management/Schedule persistence. Delivery is documented as in-app in PRD FR-14/ADR-006; actual background execution remains deployment-dependent.

### External Integration
- `staged_imports` stores source payload JSON and validation/acceptance state.
- `sync_logs` records attempts and outcomes (`Started`, `Succeeded`, `Partial`, `Failed`).

The external source and duplicate/partial-update rules remain open.

### Events and operation logs
- `event_records` stores unique event identifiers, event type, aggregate reference, payload, processing status, attempt count, and retry timestamp.
- `operation_logs` supports investigation and reconciliation.

These are persistence structures only. They do not implement event dispatch, retry policy, operator access, or recovery workflows.

## 4. Relationships

- User 1 — many Tasks.
- Task 1 — 0/1 persisted Priority record.
- User 1 — many Availability Entries.
- User 1 — many Study Schedules (the schema allows more than one; whether the product should enforce one current schedule is not specified).
- Study Schedule 1 — many Scheduled Study Sessions.
- Task 1 — many Scheduled Study Sessions (optional association).
- Task 1 — many Recorded Study Sessions.
- Task 1 — many Study Timer records.
- User 1 — 0/1 Reminder Preferences.
- Reminder Preferences 1 — many Reminder Rules.
- User 1 — many Reminders.
- User 1 — many Staged Imports and Sync Logs.

## 5. Integrity constraints

- Primary keys on all persisted entities.
- Foreign keys protect ownership and parent-child relationships.
- User role is restricted to `Registered User`.
- Completion status is restricted to `Completed` / `Incomplete`.
- A task without a deadline is permitted.
- Availability and session end times must be later than start times.
- Timer state must have the matching active/paused timestamp.
- Duration and reminder lead time cannot be negative.
- Event IDs are unique to support duplicate detection.

`ON DELETE RESTRICT` is used on dependent records where the source documents do not define what happens to those records when a parent is deleted. This is a protective database constraint, not a final product decision. In particular, the plan's OI-04/OI-05 and G-14 must be resolved before implementing deletion behavior that affects dependent priority, sessions, or imported records.

## 6. Decisions still open

1. Confirm technology approval: the uploaded scaffold selects Python/Flask/SQLite, while earlier planning material listed technology selection as a gate. Treat the scaffold as the current implementation baseline, but confirm team approval before Stage 4.
2. Authentication mechanism, credential storage, and session handling (ADR-003).
3. External academic source, duplicate detection, and partial-update behavior (ADR-004).
4. Availability granularity, recurrence, and timezone rules (plan G-07).
5. Priority scale/formula and tie/missing-deadline handling.
6. Timer concurrency, interruption/recovery, session date across midnight, and behavior for completed/deleted tasks (OQ-44, OQ-45, OQ-47, OQ-49).
7. Reminder preset/custom choices, multiple reminders, past-due reminders, completed-task behavior, and delivery failure behavior (OQ-39 to OQ-42).
8. Deletion effects on priority, scheduled sessions, staged imports, and reminder events (OI-04/OI-05; G-14/G-15).
9. Event retry interval, maximum attempts, persistent failure operations, and recovery verification (ADR-002/005; G-12/G-15).
10. Whether one or multiple Study Schedules are allowed.

## 7. Plan traceability

| Plan slice | Data/DAL support supplied |
|---|---|
| S01 — Data Access and persistence foundation | `schema.sql`, `database.py`, repository interfaces and SQLite repository skeletons |
| S02 — Authentication and authorization foundation | `users`, `UserRepository` |
| S05 — View tasks | `tasks`, `TaskRepository.get_by_id/list_for_user` |
| S06 — Task completion | `completion_status`, `completion_date`, `update_completion` |
| S07 — Task priority | `task_priorities`, `PriorityRepository` |
| S08 — Deadline update | `deadline_at`, `update_deadline` |
| S10–S12 — Import, failure reporting, update checks | `staged_imports`, `sync_logs`, `ExternalIntegrationRepository` |
| S13 — User availability | `availability_entries`, Schedule repository |
| S14–S16 — Study Schedule and adjustment | `study_schedules`, `scheduled_study_sessions`, Schedule repository |
| S17–S19 — Reminder preferences/delivery/rescheduling | reminder tables and `ReminderRepository`; event records |
| S20–S22 — Timer and recorded study time | `study_timers`, `recorded_study_sessions`, Task Management repositories |
| S23–S24 — Deletion | delete method contracts and event/reminder persistence hooks; dependent-record behavior remains gated |
| S26 — Backup/recovery and reconciliation | event/operation logs; backup execution itself remains an operational/deployment task |
