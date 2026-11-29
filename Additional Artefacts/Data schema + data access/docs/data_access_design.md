# Data Access Layer Design

## Responsibility

The Data Access Layer is the only layer that opens database connections or executes SQL. It translates repository calls into persistence operations and returns data records. It does not calculate priority, validate business invariants, generate schedules, decide reminder timing, authenticate users, or communicate with external academic systems.

## Folder structure

```text
study_management_scaffold/
├── Authentication/
├── Data_Access/
│   ├── __init__.py
│   ├── database.py
│   ├── schema.sql
│   ├── models.py
│   ├── interfaces.py
│   └── repositories/
│       ├── __init__.py
│       ├── authentication_repository.py
│       ├── task_repository.py
│       ├── priority_repository.py
│       ├── schedule_repository.py
│       ├── reminder_repository.py
│       ├── external_integration_repository.py
│       └── event_repository.py
├── Domain_Rules/
├── External_Integration/
├── Priority/
├── Reminder/
├── Schedule/
├── Task_Management/
├── UI/
├── docs/
│   ├── data_model.md
│   └── data_access_design.md
└── app.py
```

## Repository boundaries

| Repository | Used by | Data it owns/accesses |
|---|---|---|
| `SQLiteUserRepository` | Authentication and Authorization | User identity and Registered User role |
| `SQLiteTaskRepository` | Task Management | Tasks, deadlines, completion status/date |
| `SQLiteRecordedStudySessionRepository` | Task Management | Completed study records and total duration |
| `SQLiteStudyTimerRepository` | Task Management | Running/paused timer persistence |
| `SQLitePriorityRepository` | Priority | Persisted Task Priority |
| `SQLiteScheduleRepository` | Schedule Management | Availability, Study Schedules, Scheduled Study Sessions |
| `SQLiteReminderRepository` | Reminder | Preferences, rules, pending/delivered/cancelled reminders |
| `SQLiteExternalIntegrationRepository` | External Integration | Staged imports and synchronization logs |
| `SQLiteEventAndOperationRepository` | Event/recovery infrastructure | Event IDs, processing status, operation logs |

The repository classes are intentionally skeletons. Each method raises `NotImplementedError` until its vertical slice is implemented. This keeps the current artefact at the schema/interface stage and avoids prematurely implementing product behavior.

## Transaction handling

`database.transaction()` provides a transaction scope for one domain operation. A repository implementation should use it for a single-domain change. Cross-module follow-up work should be represented through the documented event/service boundaries, not a distributed transaction.

Where an initiating operation must reliably create an event record, the owning module and team should confirm the event persistence/transaction pattern in the implementation slice. This design does not choose an event dispatcher or broker.

## Security and ownership

- All user-scoped repository methods receive `user_id` so implementations can scope reads and writes to the authenticated user.
- The Authentication and Authorization Module must authorize protected calls before business modules invoke repositories.
- A repository must not expose another module's private persistence implementation.
- Only `Data_Access/database.py` imports `sqlite3`.
- The schema does not store credentials because ADR-003 leaves the mechanism open.

## Method coverage

The interfaces cover:
- User account lookup/creation and active status.
- Task acceptance from validated imports, read/list, deadline update, completion update, and explicit deletion.
- Priority persistence and retrieval.
- Availability and Study Schedule/session CRUD.
- Recorded Study Session creation/read/list and total-duration query.
- Timer state create/read/update/delete for timer lifecycle support.
- Reminder preference/rule/notification create/read/update/cancel.
- Staged import and synchronization-log create/read/update.
- Event append/read/processed/failure state and operation logging.

Manual task creation is not exposed. Recorded Study Session correction/deletion/manual creation is not exposed. Those omissions follow the current plan's scope/open questions.
