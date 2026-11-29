# plan.md — Study Management System Implementation Plan

**Project:** Group #7 — Study Management System

**Stage:** 4 — Slice-by-slice implementation

**Plan version:** v0.17 — S12 preparation, context review and approval gates documented

**Status:** S07 and S08 are accepted and present on local `main`. S08's final Step 7 decision was ACCEPT and Step 8 integration completed through merge commit `6aa31c3`. The integration has not been pushed to `origin/main`.
**S10 status:** Stage 4 is complete. The team recorded ACCEPT after Step 7 revisions; Step 6 verification and the review evidence are recorded in the S10 Workflow Evidence Log. The implementation and approved revisions are integrated into local `main` through commit `0f5fa41`; no push was performed. PRD FR-15's validation status remains as recorded in the PRD.
**Planning basis:** `final-prd.md` (PRD v1.2), `architecture.md`, `AGENTS.md`, and ADR-001 to ADR-006.

> This plan groups the original 27 proposed slices into 12 broader vertical slices. It does not approve unresolved requirements or proposed ADR decisions. Testing and final verification are a separate Stage 5 activity, not an implementation slice.

---

## 1. Product Objective

The Study Management System is a web application for Ms. Arooj to organize academic tasks and deadlines, understand task priority, create and adjust a Flexible Study Schedule, import academic tasks from an external source (subject to feasibility), track task completion, configure in-app reminders, and record study time.

The system is an organizational and planning aid. It must not take responsibility for academic performance, make academic decisions on the user's behalf, act as the official source of academic deadlines, or assess academic work.

## 2. Planning Rules, Assumptions, and Open Decisions

### 2.1 Source-document authority

- The PRD is the authority for product scope, requirement wording, acceptance criteria, business rules, edge cases, and open questions.
- `architecture.md` and ADR-001 to ADR-006 define the architecture, module boundaries, data ownership, and communication approach; ADR-006 is Accepted and ADR-001 to ADR-005 remain Proposed.
- ADR-001 to ADR-005 remain **Proposed**; ADR-006 is **Accepted** following explicit project-team approval. Do not describe proposed decisions as finally approved.
- The PRD v1.2 is an updated draft and final approval is pending. FR-13 and FR-15 retain their recorded validation status unless the group formally changes it.
- Where `AGENTS.md` conflicts with the PRD, architecture, or ADRs, do not silently choose one version. Resolve the conflict with the group before implementing the affected behavior.

### 2.2 Architecture assumptions from the supplied documents

1. The proposed architecture is a **Layered Modular Monolith**: Presentation, Business, and Data Access layers, initially deployed as one application.
2. The proposed persistence approach is one centralized relational database, logically organized by module ownership. The database product is not yet selected.
3. Operations within one domain use database transactions. Cross-module dependent updates use events and eventual consistency, not distributed transactions.
4. There is one proposed role: **Registered User**. Users may access only their own private records. No Administrator role is in the current scope.
5. Domain Rules is a shared Business Layer component, not a separate business module. It is the single enforcer of domain invariants for state-changing operations.
6. Modules communicate through defined internal service interfaces and events. Modules must not access another module's private implementation or database tables directly.
7. Task Management owns academic tasks, deadlines, completion information, Recorded Study Sessions, and total recorded study time.
8. Priority owns Task Priority.
9. Schedule Management owns user availability, the Study Schedule, and Scheduled Study Sessions.
10. Reminder owns reminder preferences, configurations, and pending reminders.
11. External Integration owns staged imported task information and synchronization logs. Domain Rules validates staged data; Task Management accepts validated tasks.
12. **Recorded Study Sessions** (historical study activity) and **Scheduled Study Sessions** (planned future activity) are different concepts and must not be conflated.
13. Reminders are in-app notifications using a background scheduling mechanism. Delivery while the application is closed depends on deployment capabilities and is not guaranteed independently of the environment.
14. Manual task creation is not established as an approved requirement. The documented supported path is external import followed by validation and acceptance. The group must resolve what happens if external import is infeasible.

### 2.3 Decision gates

The following matters must be resolved by the group before implementing the affected behavior. A blocked part of a slice must not be implemented by guessing.

| Gate | Decision required | Affected slice(s) |
|---|---|---|
| G-01 | Select language, framework, database product, hosting/deployment, background-processing mechanism, event mechanism, and test framework. | S01, S02, S09, S12 |
| G-02 | Decide authentication mechanism, credential/password handling, session management, and any external authentication provider. | S02, S06 |
| G-03 | Select the external academic source and establish feasibility and authentication approach. | S06 |
| G-04 | Decide import behavior for duplicates, incomplete data, cancelled/disappearing tasks, partial updates, outdated information, and retries. | S06 |
| G-05 | Approve exact prioritization rules, including equal deadlines, missing deadlines, and unclear outcomes. | S03, S04, S05, S06, S07 |
| G-06 | Define valid deadline changes, conflict conditions, disputed values, review timing, and conflict effects on priority/scheduling. | S04, S05, S06, S08 |
| G-07 | S07 creation rules are recorded in the S07 section. S08 adjustment policies for user confirmation, preserved session details, missed sessions, saved availability, and existing overlaps were approved on 2026-11-28. FR-07/FR-09 remain separately traced without changing the PRD. | S08 |
| G-08 | Decide completion-list defaults, completion effects on priority/scheduling, completion-date behavior on reversion, and existing scheduled sessions when a task is completed. S10's running-timer behavior on task completion and retention of prior Recorded Study Sessions were approved on 2026-11-29; other listed completion decisions remain open. | S03, S05, S07, S09, S10 |
| G-09 | Decide reminder-time choices, multiple reminders, passed reminder times, completed-task reminders, delivery-failure handling, and deployment background-processing capability. | S09 |
| G-10 | Different-task concurrent timers, interrupted timer recovery, running-timer behavior on task completion, and the start-date rule for sessions spanning midnight were approved for S10 on 2026-11-29. Same-task concurrency, paused-timer completion behavior, and correction/deletion/manual creation of Recorded Study Sessions remain unspecified. | S10, S11 |
| G-11 | Decide what happens to Recorded Study Sessions when their associated task is deleted. | S11 |
| G-12 | Decide backup frequency/retention, recovery scenarios, recovery verification, event retry interval, and maximum attempts. | S01, S12 |
| G-13 | Define measurable usability, browser compatibility, security, performance, and availability targets and verification procedures. | Stage 5 validation; UI work as applicable |
| G-14 | Reconcile contradictions between `AGENTS.md`, PRD v1.2, architecture, and ADR-006; decide the manual-task-entry gap. | S03, S06, S07, S08, S09, S10, S11 |
| G-15 | Decide user-visible behavior when a cross-module event is delayed or fails, and define the operational recovery procedure. | S01, S09, S11, S12 |

### 2.4 Additional open issues to resolve

- **OI-01 — Task creation path:** If external import is infeasible, the PRD has no approved alternative task-creation requirement. Decide whether manual entry is in scope.
- **OI-02 — Deadline-change initiator:** Confirm whether deadline changes can be user-initiated, import-initiated, or both.
- **OI-03 — Schedule notification:** Resolved for S08 implementation: Schedule consumes the existing `task.deadline_changed` event to create a review proposal; the Schedule page also lets the user request a fresh proposal using current Task Priority and deadline values.
- **OI-04 — Task deletion effects:** Decide effects on Priority data, Scheduled Study Sessions linked to the task, and imported staging records.
- **OI-05 — Scheduled-session deletion:** Decide whether deleting a Scheduled Study Session triggers schedule adjustment.
- **OI-06 — Availability ownership:** Architecture/ADR-006 assigns availability to Schedule Management, while `AGENTS.md` says not to assign ownership until the architecture is updated. Resolve through G-14.
- **OI-07 (Resolved for S10) — Timer state location:** Persist active timer state through Task Management using Data Access; reconstruct elapsed time after browser closure or connection loss. If recovery data is unavailable, report failure without silently resetting the timer. Approved 2026-11-29; see the S10 Workflow Evidence Log.
- **OI-08 — Failed-event log access:** Define the authorized operator or maintenance process for investigating persistent event failures without introducing an unapproved Administrator role.
- **OI-09 — Schedule interaction direction:** Confirm the documented Schedule Management → Task Management service-call direction where the architecture diagram is ambiguous.
- **OI-10 — Approval status:** PRD approval remains pending, ADRs remain Proposed, and FR-13/FR-15 retain their validation status.

---

## 3. Vertical Slices

### Slice rules

- There are **12 implementation slices**. Each delivers a coherent increment of working product behavior across the layers it needs.
- A slice may contain several closely related requirements where they form one meaningful user capability.
- Each slice has acceptance criteria and requirement references. These are used to determine whether the slice is complete; they do **not** make testing a separate slice.
- Relevant slice checks, testing, human review, acceptance/revision decisions, and integration occur during **Stage 4** for each vertical slice. **Stage 5** performs final product validation and demonstration after the planned slices are implemented.
- Do not implement behavior that depends on an unresolved gate until the group has decided it.
- A slice can be split into smaller tasks for team allocation, but the team should retain the slice's single outcome and acceptance criteria.
- Keep the PRD's terminology precise: Study Schedule, Scheduled Study Session, Study Timer, Recorded Study Session, and Total Recorded Study Time are not interchangeable.

### S01 — Application foundation, persistence, Domain Rules, and module communication

**Outcome:** A runnable application foundation following the proposed Layered Modular Monolith structure. It includes the Presentation, Business, and Data Access layers; centralized relational persistence; domain-level transaction support; a shared Domain Rules validation gateway for state-changing operations; and the internal service/event communication foundation needed by the modules.

**In scope:**
- Establish the application structure and layer boundaries.
- Establish controlled Data Access interfaces and module-level data ownership boundaries.
- Establish database transaction handling and operation/event records.
- Establish the Domain Rules entry point so state-changing operations are validated before persistence commits.
- Establish event publication/consumption foundations, unique event identifiers, duplicate prevention, retry handling, and failure logging according to approved decisions.
- Provide the initial responsive application shell.

**Requirements / sources:** ADR-001, ADR-002, ADR-005, ADR-006; architecture §§4–7; NFR-02, NFR-04.

**Acceptance criteria:**
- The application starts and its layers have the documented responsibilities.
- Persistent data is accessed through the Data Access Layer.
- A state-changing operation can be rejected by Domain Rules without committing its changes.
- Modules can communicate through defined service interfaces and events rather than private implementation access.
- Event processing records identifiers and supports the approved retry/failure-handling policy.
- The UI shell supports desktop and mobile browser layouts.

**Dependencies / gates:** G-01, G-12, G-15, OI-08. This is the foundation for the remaining slices.

### S02 — Registration, authentication, and authorization

**Outcome:** A person can register as a Registered User, sign in, and access protected operations only when authenticated and authorized. Each user can access only their own records.

**In scope:**
- Registration and automatic assignment of the Registered User role.
- Sign-in and sign-out/session handling.
- Authorization checks at protected service interfaces and data retrieval/update operations.
- User-specific record ownership and isolation.

**Requirements / sources:** NFR-03; ADR-003; architecture §5; PRD OQ-51.

**Acceptance criteria:**
- Registration assigns the single Registered User role.
- Unauthenticated users cannot access protected operations.
- A user cannot view or modify another user's private records.
- Authorization is enforced by protected services/data operations, not only by hiding UI elements.

**Dependencies / gates:** S01; G-01, G-02. Authentication choices must be approved before implementation.

### S03 — Task dashboard and task completion tracking

**Outcome:** A signed-in user can view their academic tasks and available deadlines in one place, understand which tasks are completed or incomplete, and filter the list by completion status.

**In scope:**
- Task list/dashboard showing academic tasks and available deadlines.
- Tasks without deadlines remain visible and are marked as missing deadline information.
- Display task completion status.
- Mark a task Completed or Incomplete.
- Record the completion date according to the approved rule.
- Filter tasks by completion status.
- Provide brief guidance for the main features in the dashboard/onboarding experience.

**Requirements / sources:** FR-02 and AC-FR-02.1–02.2; FR-13 and AC-FR-13.1–13.6; NFR-01, NFR-02, NFR-03; BR-02, BR-06.

**Acceptance criteria:**
- The dashboard displays the user's own tasks and available deadlines.
- Tasks with no deadline remain visible and are clearly identified as missing deadline information.
- Completed and Incomplete tasks are visually distinguishable.
- The user can change completion status and filter by status.
- Marking a task Completed does not delete it or change its original deadline.
- Brief guidance is available for the main implemented features.
- The dashboard is usable on supported desktop and mobile browser layouts.

**Dependencies / gates:** S01, S02; G-05, G-08, G-13 (if a measurable usability target is set), G-14, OI-01. Task records must enter Task Management through an approved creation/acceptance path; do not silently add manual entry.

### S04 — Deadline management and conflict identification

**Outcome:** Imported deadline changes are validated, stored as timezone-aware date/time instants, and checked for exact-instant conflicts for user review. The system does not determine the official academic deadline.

**Approved decisions for this slice:**
- ADR-006 is Accepted; Domain Rules identifies deadline conflicts.
- Deadline changes are initiated by External Integration/importing, not by a user-facing manual edit flow.
- A conflict exists when two or more tasks belonging to the same user have the same instant, after timestamps are normalized to UTC.
- Imported date/time values must be ISO 8601 and include an explicit UTC offset.
- Existing date-only deadlines are preserved as date-only values; no time or timezone is fabricated for them.
- Successful deadline changes publish `task.deadline_changed` in the same database transaction.
- S06 remains responsible for external-source selection, update discovery, and matching imported records to accepted tasks. S04 exposes the integration hook only.

**In scope:**
- Domain Rules validation and UTC normalization of imported deadline timestamps.
- Task Management deadline update service and user-scoped conflict identification.
- Conflict flag display on the existing dashboard.
- A public External Integration hook for S06 to invoke after it has identified the target task.
- Atomic deadline persistence and `task.deadline_changed` event publication.

**Out of scope:**
- User-facing/manual deadline editing.
- External-source selection, authentication, update discovery, duplicate matching, and synchronization workflows (S06).
- Priority recalculation (S05), schedule adjustment (S08), and reminder updates (S09); these consume the event in their own slices.

**Requirements / sources:** FR-03 and AC-FR-03.1–03.2; FR-04 and AC-FR-04.1; BR-01, BR-02, BR-04; accepted ADR-006; ADR-005 (still Proposed).

**Acceptance criteria:**
- A timestamp is accepted only if it is valid ISO 8601 and has an explicit timezone offset.
- Equivalent timestamps with different offsets normalize to the same UTC instant.
- An imported deadline update changes only the target user's task; another user's task cannot be changed.
- A date-only legacy deadline remains unchanged until a timezone-aware imported timestamp replaces it.
- Two or more tasks owned by the same user with the same normalized deadline instant are flagged for review; tasks belonging to other users are not considered.
- A successful update and its `task.deadline_changed` event commit atomically.
- Rejected updates make no task or event change.
- The existing date field remains populated with the timestamp's calendar date for compatibility with S03/S05 date consumers.
- No official-deadline determination or automatic conflict resolution is performed.

**Dependencies / gates:** S01, S02, S03 complete; G-06 and OI-02 resolved for this slice; ADR-006 accepted. S05/S06/S08/S09 consume the resulting task data or event through their own slices.

**Implementation record:** AFK/delegated implementation selected because approved input validation, UTC normalization, equality comparison, persistence, and event publication are deterministic. Human review remains required before acceptance/integration.

### S05 — Task Priority calculation and display

**Outcome:** The system calculates and displays Task Priority according to the group's approved deadline-based rules. Closer deadlines receive higher priority as required, without inventing rules for unresolved cases.

**In scope:**
- Priority module and its ownership of Task Priority.
- Obtain task/deadline information through Task Management's service interface.
- Calculate and persist priority according to approved rules.
- Display task priority/order.
- Recalculate priority when relevant task/deadline information changes.
- Apply the approved behavior for Completed tasks and tasks without deadlines.

**Requirements / sources:** FR-05 and AC-FR-05.1–05.2; BR-01, BR-03; architecture §§5–7; ADR-005, ADR-006.

**Acceptance criteria:**
- Tasks with closer deadlines receive higher priority according to the approved rules.
- Equal-deadline and missing-deadline cases follow explicit group decisions; no unapproved tie-breaker is introduced.
- Priority is owned by the Priority module.
- Priority does not modify task deadlines.
- Recorded study time does not affect Task Priority.

**Dependencies / gates:** S01, S02, S03; G-05, G-08, G-14. S04 provides the deadline-change behavior that triggers recalculation.

### S06 — External academic task import and synchronization

**Outcome:** Subject to feasibility, the system imports academic tasks and available deadlines from the selected external source, stages and validates imported information before acceptance, reports failures accurately, and checks imported tasks for updates.

**In scope:**
- External source communication isolated in External Integration and Synchronization.
- Import staging and synchronization logs.
- Domain Rules validation before Task Management accepts imported tasks.
- Accurate reporting of failed or incomplete imports.
- Checking imported tasks and deadlines for updates.
- Applying accepted updates through the relevant Task Management operations.

**Requirements / sources:** FR-01 and AC-FR-01.1–01.3; FR-08 and AC-FR-08.1–08.2; BR-02; ADR-004, ADR-006; EC-01, EC-02, EC-10–EC-12.

**Acceptance criteria:**
- Imported information is staged before it becomes an accepted task.
- Domain Rules validates staged information before Task Management accepts it.
- Accepted tasks appear in the task list.
- Failed or incomplete imports are recorded and reported as unsuccessful.
- The system checks imported tasks/deadlines for updates.
- Unsuccessful update checks are not reported as successful.
- External communication remains isolated from Task Management.

**Dependencies / gates:** S01, S02, S03, S04, S05; G-02, G-03, G-04, G-06, G-14; OI-01, OI-02. If feasibility is not established, do not claim the import requirement is complete.

### S07 — User availability and Study Schedule creation/viewing

**Outcome:** The user can provide availability information and view a Study Schedule containing Scheduled Study Sessions organized around academic tasks, deadlines, Task Priority, and available time according to approved scheduling rules.

**In scope:**
- Create, update, and view the user's availability information.
- Create a Study Schedule.
- Display Scheduled Study Sessions.
- Retrieve task and priority information through defined module interfaces.
- Keep availability, Study Schedule, and Scheduled Study Sessions under the approved ownership boundary.

**Requirements / sources:** FR-06 and AC-FR-06.1–06.2; FR-07 availability input; architecture §§5–8; ADR-005, ADR-006.

**Acceptance criteria:**
- The user can manage their availability information.
- The Study Schedule displays Scheduled Study Sessions.
- Schedule creation uses task, deadline, priority, and availability information as defined by the approved rules.
- Schedule Management owns the Study Schedule and Scheduled Study Sessions.
- The system does not invent scheduling rules for insufficient availability, overlaps, or other unresolved cases.

**Approved S07 scheduling rules:** Use each task's user-entered study-duration estimate; schedule higher-priority tasks first and, for equal priorities, the nearest deadline first; place sessions only within saved available days and time slots; allocate chronologically and allow an estimate to span available slots; require sessions to finish by the task deadline; do not overbook, and leave work unscheduled when available time is insufficient. Tasks with no deadline or Undetermined priority remain unscheduled. The estimate and multi-slot splitting rules are specific to S07 creation. S08 uses existing task Priority/deadline ordering when considering adjustment proposals, as recorded in its separately approved criteria; it preserves each existing session's duration.

**Dependencies / gates:** S01, S02, S03, S05; G-07, G-08, G-14, OI-06, OI-09.

**S07 implementation, review, and integration status (2026-11-28):** Implemented and present on `main` in commits `f462f72`, `ad3e97a`, `3fafdee`, and `92b4a2b`. Schedule persistence uses Data Access interfaces; scheduling decisions remain in Schedule. Recorded verification includes an earlier 65-test run and the post-correction targeted run of `tests/test_s07_schedule.py`, `tests/test_database.py`, and `tests/test_module_interfaces.py` (**38 passed in 10.88 seconds**), plus `git diff --check`. A local HTTP route walkthrough verified availability creation/update, generation, and schedule viewing; the visible browser bridge was unavailable, so visual browser verification remains incomplete. **Final human decision: ACCEPT.** Acceptance reason: the reviewed S07 behavior and approved scheduling rules are supported by the recorded functional and boundary-test results; the architecture boundary correction is in place; and the application routes for availability, generation, and schedule viewing were exercised. The unavailable visual browser walkthrough is retained as a known verification limitation. The implementation is already integrated on `main`; no repeat integration was performed for this decision or documentation update.

### S08 — Flexible Study Schedule adjustments

**Outcome:** The Study Schedule can be adjusted when availability, relevant deadlines, or Task Priority change, according to the group's approved scheduling and user-approval rules.

**In scope:**
- Reflect availability changes in the Study Schedule.
- Support adjustments when relevant deadlines or priorities change.
- Apply approved rules for automatic or user-approved adjustments.
- Preserve session details as decided by the group.
- Notify Reminder when a Scheduled Study Session is successfully rescheduled.

**Requirements / sources:** FR-07 and AC-FR-07.1–07.2; FR-09 and AC-FR-09.1–09.2; ADR-005, ADR-006; EC-06–EC-09, EC-13.

**Requirement mapping:** In S08 traceability, FR-07 covers the availability-update trigger; FR-09 covers adjustment support for relevant deadline, priority, or availability changes. FR-07.2 also requires deadline and priority changes to be considered when availability-triggered adjustment occurs. S08 keeps both PRD requirement IDs and their acceptance criteria; this mapping does not consolidate or change the PRD.

**Acceptance criteria:**
- Availability changes are reflected in the Study Schedule according to approved rules.
- Relevant deadline and priority changes can trigger/support schedule adjustment.
- The system follows the approved adjustment/confirmation behavior.
- Successfully rescheduled Scheduled Study Sessions notify Reminder through the agreed event/interface.
- A proposal is shown before any existing session is moved; only the user's explicit confirmation applies its date/time changes.
- Session owner, task association, notes, and status remain unchanged. Sessions that do not fit saved availability before their task deadline remain unchanged.
- Missed sessions remain unchanged unless the user explicitly asks to include them; detected existing overlaps are shown for user review and are not auto-resolved.
- A saved weekly availability period is required before proposing moves. The existing data model has no availability recency value, so no expiration threshold is inferred.

**Dependencies / gates:** S01, S04, S05, S07; G-06, G-07, G-08, G-14, G-15, OI-03, OI-05.

**S08 current status (2026-11-29):** AFK/delegated mode selected because Person 3 previously selected AFK for the assigned slices. The user approved the adjustment policies recorded in the S08 Workflow Evidence Log. Proposal/confirmation, overlap/missed-session handling, Reminder event behavior, and the Data Access transaction boundary are implemented. Initial Step 6 verification passed (14 focused S08 tests and 155 selected regression tests); review corrections passed the focused equal-priority test, the manual priority-refresh route test, and 107 affected tests. The team's final Step 7 decision was ACCEPT. Step 8 integration is complete on local `main` in merge commit `6aa31c3`, preserving feature history. The merge has not been pushed; `origin/main` remains at `2b91bc4`. The visual browser walkthrough remains an acknowledged limitation. See the S08 Workflow Evidence Log for test commands, review decisions, and integration evidence.

### S09 — Reminder preferences, delivery, and updates

**Outcome:** The user can enable or disable reminders and configure reminder times for academic deadlines and Scheduled Study Sessions. The system delivers in-app notifications and updates or cancels pending reminders when the associated item changes, according to the PRD.

**In scope:**
- Reminder preferences and configured notification times.
- Pending reminders for academic deadlines and Scheduled Study Sessions.
- Background scheduling and in-app notification delivery.
- Suppress reminders while the user's reminder preference is disabled.
- Update pending reminders after a deadline or Scheduled Study Session is rescheduled.
- Cancel pending reminders when an associated task or Scheduled Study Session is deleted.
- Apply approved behavior for completed tasks and delivery failures.

**Requirements / sources:** FR-14 and AC-FR-14.1–14.7; BR-08; ADR-005, ADR-006; EC-17–EC-19, EC-25–EC-26.

**Acceptance criteria:**
- The user can enable/disable reminders.
- The user can configure reminder times for deadlines and Scheduled Study Sessions.
- In-app notifications are triggered at configured times subject to the selected deployment's background-processing capability.
- Disabled reminders are not triggered.
- Pending reminders are updated after associated rescheduling.
- Pending reminders are cancelled after approved task/session deletion behavior.
- Delayed/failed event and delivery behavior follows the group's documented decisions.

**Dependencies / gates:** S01, S02, S03, S04, S07, S08; G-01, G-06, G-09, G-14, G-15. Deletion-related cancellation is integrated with S11.

### S10 — Study Timer and Recorded Study Time

**Outcome:** The user can time study activity for a selected task, pause and resume the timer, save completed Recorded Study Sessions with duration and date, and view total recorded study time per task.

**In scope:**
- Start, pause, resume, and stop a Study Timer for a selected task.
- Save each completed timed session with duration and date.
- Display total Recorded Study Time per task.
- Support concurrent timers for different academic tasks (FR-15.7 / resolved OQ-44).
- Recover timer state and elapsed time after browser closure or connection loss according to the approved decision.
- Ensure timer activity does not change Task Priority or task deadlines.
- Use only existing user-owned Task Management tasks; do not enable manual task creation or add a task-import route in S10.

**Requirements / sources:** FR-15 and AC-FR-15.1–15.8; BR-07; ADR-006; EC-20–EC-24.

**Acceptance criteria:**
- The user can start, pause, resume, and stop a timer for a selected task.
- A completed Recorded Study Session is saved with duration and date.
- Total Recorded Study Time is displayed per task.
- Paused time is handled according to the approved rule.
- Timer state recovery follows the approved interruption behavior.
- Timer operations and recorded time do not automatically modify Task Priority or deadlines.
- Recorded Study Sessions remain distinct from Scheduled Study Sessions.
- Persist active timer state through Data Access; report a recovery failure without silently resetting when required state cannot be recovered.
- On task completion, stop running timers and record their unpaused duration while retaining earlier Recorded Study Sessions.
- Use the timer's start date in the user's local calendar for the Recorded Study Session date, including sessions spanning midnight.

**Dependencies / gates:** S01, S02, S03; G-08, G-10, G-14, OI-01. S10's approved running-timer completion, recovery, and cross-midnight date behavior are recorded above. Same-task concurrency and completion while paused remain unspecified and must not gain extra behavior. The existing user-facing task-source limitation remains; S10 uses existing Task Management records only.

**Slice status:** Accepted after the Step 7 REVISE corrections. Step 6 verification passed (15 focused S10 tests and 140 affected regression tests across the recorded batches). The corrected Task Management-to-Data Access boundary is integrated into local `main` in commit `0f5fa41`; see the S10 Workflow Evidence Log for the full command results and known limitations.

### S11 — Scheduled Study Session deletion (task deletion excluded)

**Outcome:** Authenticated users may remove their own Scheduled Study Sessions from the active schedule after confirmation. Due to the existing foreign-key relationship from Reminder records to Schedule session records, Schedule Management marks the session cancelled (soft deletion) instead of physically removing the row. Schedule Management emits a successful-deletion event in the same transaction; Reminder consumes it and cancels pending reminders associated with that session. Deletion does not rearrange or regenerate the remaining schedule.

**Scope clarification:** Task deletion is unsupported under PRD v1.2. S11 does not implement task deletion and does not delete tasks or their Recorded Study Sessions. This supersedes the broader task-deletion wording previously shown in this slice; the PRD remains the source for product scope.

**In scope:**
- Confirm deletion intent in the UI; cancellation leaves the session intact.
- Authenticate the request and enforce that the session belongs to the requesting user.
- Schedule Management owns and executes the deletion, using its existing service/Data Access boundary.
- Notify Reminder only after deletion succeeds, using the existing event/service mechanism.
- Reminder cancels only pending reminders associated with that Scheduled Study Session.
- Use event IDs/processing records to make duplicate event handling safe.
- Do not directly write Reminder-owned records from Schedule Management.
- Report delayed or failed reminder cancellation as eventual-consistency status, not as immediate success.
- No automatic schedule regeneration or rearrangement; unrelated sessions/reminders stay unchanged.

**Acceptance criteria:**
1. An authenticated owner can delete a Scheduled Study Session from the active schedule (stored as status=cancelled to preserve Reminder foreign-key integrity).
2. Confirmation is shown before deletion; choosing cancel causes no changes or event.
3. Unauthenticated requests are rejected; another user's session cannot be deleted.
4. A nonexistent session is handled safely and does not emit a successful-deletion event.
5. Only after a successful deletion, an event is created/emitted for Reminder.
6. Reminder cancels pending reminder(s) linked to the deleted session; unrelated reminders are unaffected.
7. Other Scheduled Study Sessions remain unchanged and the schedule is not automatically regenerated/rearranged.
8. Failed deletion does not emit the success event or trigger reminder cancellation.
9. If event processing is delayed or fails, deletion status and reminder-cancellation status are reported honestly; retry/recovery follows existing mechanisms.
10. Duplicate delivery/processing of the deletion event does not cause incorrect or repeated effects.
11. Task deletion remains unsupported: no task or Recorded Study Session deletion behavior is implemented by S11.

**Dependencies / gates:** S01 event foundation, S02 authentication, S07 Schedule Management, S09 Reminder; existing module interfaces, Data Access and event-store behavior. G-11 task deletion effects and OI-04/OI-05 are not pursued for task deletion; S11 session deletion decisions above resolve its scope. G-15 delayed/failed-event reporting remains relevant.

**Implementation progress (2026-11-29):** Implemented authenticated deletion route with CSRF protection and confirmation, Schedule service/Data Access transactional cancellation and event publishing, Reminder-owned pending-reminder cancellation event handler, and focused service/event tests. Because Reminder rows reference session rows via foreign key, physical deletion is unsafe while reminders exist; Schedule records are instead marked `cancelled`, retaining the row as a referential-integrity tombstone. This is a documented implementation deviation from physical row deletion; active schedule generation uses scheduled status and this operation does not rearrange other sessions. Focused S11 tests: 4 passed. Regression batches ran with 157 passing tests, 7 failures and 1 error due missing Flask dependency; full collection also failed for the same dependency. Flask installation was attempted but network access was unavailable. Details are in the S11 Workflow Evidence Log. Status: implementation added; route-level verification and complete regression verification remain blocked by missing Flask.

### S12 — Backup, restoration, and operational recovery

**Outcome:** The system protects persisted application data through scheduled automated backups and can restore the database from the latest valid backup, reconcile pending events/operations, and verify dependent module data.

**In scope:**
- Scheduled automated database backups.
- Restore from the latest valid backup.
- Reconcile pending events and operations after restoration.
- Avoid reapplying effects that have already been processed by using event identifiers and processing records.
- Verify dependent module data after recovery.
- Re-synchronize external integration data where required.
- Document the recovery procedure and operational responsibilities.

**Requirements / sources:** NFR-04; ADR-002, ADR-005; PRD §10.10.

**Acceptance criteria:**
- Automated backups run according to the approved frequency and retention policy.
- The application database can be restored from the latest valid backup.
- Pending events/operations are reconciled after restoration.
- Already-applied event effects are not applied a second time.
- Dependent module data is verified after recovery.
- External integration is re-synchronized where the approved recovery procedure requires it.

**Dependencies / gates:** S01 and the persistence-owning slices implemented to date; G-01, G-12, G-15. This slice is completed after the main persistence and event flows exist.

---

## 4. Requirement Coverage

The following table shows where each PRD requirement is addressed. Cross-cutting non-functional requirements are also listed.

| Requirement | Slice |
|---|---|
| FR-01 — Import Academic Tasks | S06 |
| FR-02 — View Academic Tasks and Deadlines | S03 |
| FR-03 — Update Task Deadlines | S04 |
| FR-04 — Identify Conflicting Deadlines | S04 |
| FR-05 — Prioritize Academic Tasks | S05 |
| FR-06 — Create and View a Study Schedule | S07 |
| FR-07 — Adjust schedule when availability changes | S07, S08 |
| FR-08 — Check Imported Task Updates | S06 |
| FR-09 — Support Study Schedule Changes | S08 |
| FR-13 — Track Task Completion | S03 |
| FR-14 — Configure and Send Reminders | S09 |
| FR-15 — Study Timer and Recorded Study Time | S10 |
| FR-16 — Delete Tasks and Scheduled Study Sessions | S11 |
| NFR-01 — Usability / guidance | S03; overall review in Stage 5 |
| NFR-02 — Desktop and mobile browser compatibility | S01 and all UI slices; overall review in Stage 5 |
| NFR-03 — Security and private user records | S02 and protected operations in all slices; overall review in Stage 5 |
| NFR-04 — Backup and recovery | S01, S12 |
| NFR-05 — Performance | Requirements/targets established and verified in Stage 5 |
| NFR-06 — Availability | Requirements/targets established and verified in Stage 5 |

**Coverage note:** Requirement coverage does not mean every behavior is ready to implement. The gates in Section 2.3 must be resolved first. In particular, external import is subject to feasibility, and several priority, scheduling, reminder, timer, and deletion rules remain open.

---

## 5. Dependencies and Parallel Work

### 5.1 Are the 12 slices independent?

No. They are separate implementation units, but they are **not all independent**. Some need data, interfaces, or behavior delivered by earlier slices.

A useful distinction:

- **Hard dependency:** the later slice cannot be completed until the earlier slice provides its required capability.
- **Parallelizable work:** different members can work at the same time if they agree on interfaces, data contracts, and ownership first.
- **Decision dependency:** a slice may be technically ready but must wait for the group to resolve an open gate.

### 5.2 Slice dependencies

| Slice | Hard dependencies | Reason |
|---|---|---|
| S01 | None (but G-01 decisions are required) | Establishes the application and shared technical foundations. |
| S02 | S01 | Authentication uses the application structure and persistence. |
| S03 | S01, S02 | Task data and dashboard operations require persistence and protected access. |
| S04 | S01, S02, S03 | Deadline changes and conflicts operate on existing tasks. |
| S05 | S01, S02, S03 | Priority needs task/deadline information from Task Management. |
| S06 | S01, S02, S03, S04 | Import needs staging, validation, task acceptance, and update paths. |
| S07 | S01, S02, S03, S05 | Schedule creation needs availability, tasks, and priority information. |
| S08 | S01, S04, S05, S07 | Schedule adjustment responds to availability, deadline, and priority changes. |
| S09 | S01, S02, S03, S04, S07, S08 | Reminders need task deadlines, scheduled sessions, and rescheduling notifications. |
| S10 | S01, S02, S03 | Timer records are associated with existing tasks. |
| S11 | S01, S02, S03, S07, S09, S10 | Deletion affects tasks/sessions, reminders, and potentially recorded study data. |
| S12 | S01 and persistence/event flows from implemented slices | Recovery must account for persisted data and pending events. |

### 5.3 Suggested parallel work

After S01's shared foundations and interfaces are agreed, some work can proceed in parallel:

- S04 (deadline changes) and S05 (priority) can be developed in parallel after the Task Management interface and task data contract from S03 are stable.
- S06 (external integration) can be developed alongside S07 (availability and schedule creation) once their interfaces and shared data contracts are agreed. S06 still needs the task acceptance and deadline-update interfaces.
- S10 (timer) is largely independent of schedule and reminder implementation once S03's task interface exists.
- S09 (reminders) can be prepared while S08 is being implemented, but its rescheduling integration depends on the event contracts and schedule/deadline producers.
- S12 (recovery) should be finalized after the main persistence and event flows are implemented.

Parallel work does not remove the need for integration. Agree on service interfaces, event names/payloads, ownership, and shared data structures before members implement against them.

---

## 6. Suggested Implementation Order

This is a proposed order, not a claim that every slice must be completed strictly one after another.

1. S01 — Application foundation, persistence, Domain Rules, and module communication
2. S02 — Registration, authentication, and authorization
3. S03 — Task dashboard and task completion tracking
4. S04 — Deadline management and conflict identification
5. S05 — Task Priority calculation and display
6. S06 — External academic task import and synchronization
7. S07 — User availability and Study Schedule creation/viewing
8. S08 — Flexible Study Schedule adjustments
9. S09 — Reminder preferences, delivery, and updates
10. S10 — Study Timer and Recorded Study Time
11. S11 — Explicit deletion of tasks and Scheduled Study Sessions
12. S12 — Backup, restoration, and operational recovery

If a slice is blocked by an unresolved gate, the team may continue with another slice whose dependencies are satisfied. Do not implement the blocked behavior by making an unapproved assumption.

---

## 7. Separate Stage 5 — Testing, Final Validation, and Demonstration

**Testing is not one of the 12 implementation slices.** It is a separate project phase after the implementation slices have been integrated.

Stage 5 must include:

- Verify each slice against its acceptance criteria and linked PRD requirements.
- Run integration checks across module/service/event boundaries.
- Run regression checks to ensure previously accepted functionality still works.
- Verify authentication, authorization, and user-specific data isolation.
- Verify desktop/mobile browser compatibility against the agreed support list.
- Verify performance and availability against measurable targets approved under G-13.
- Verify backup, restoration, event reconciliation, and recovery procedures.
- Verify import failure/partial outcome behavior if external integration is feasible and implemented.
- Review the final system against the PRD, architecture, ADRs, and AGENTS.md.
- Record results, unresolved limitations, human acceptance/revision decisions, and demonstration evidence.

Do not mark the product fully validated merely because all 12 slices have been implemented.

---

## 8. Per-Slice Implementation and Review Loop

For each slice during Stage 4:

1. Select the slice and identify its requirement IDs and acceptance criteria.
2. Check that its hard dependencies are complete and its decision gates are resolved.
3. Give the AI only the relevant PRD, architecture, ADR, AGENTS.md, prior code, and supporting artefacts.
4. Refine the slice's acceptance criteria and implementation approach before coding.
5. Choose **HITL** (human review/approval during execution) or **AFK/delegated execution** based on uncertainty, risk, and importance. Record the mode and reason.
6. Implement only the selected slice; do not ask for the entire product in one prompt.
7. Review the implementation against the slice's scope and acceptance criteria. This is slice-level review, not the separate Stage 5 system-wide testing phase.
8. Human reviewer records Accept, Revise, or Reject with a reason.
9. Integrate accepted work and resolve interface conflicts with other members.
10. Update `plan.md`, architecture, or ADRs if implementation reveals a necessary change. Do not silently change an approved boundary or requirement.

### 8.1 Slice completion record

For each slice, keep a short record containing:

- Slice ID and name.
- Requirement IDs covered.
- Dependencies and decision gates cleared.
- Implementation owner(s).
- HITL/AFK mode and reason.
- Relevant code/commit or task reference.
- Human review decision and reason.
- Remaining limitations or follow-up work.

---

## 9. Plan Maintenance and Version History

This plan is a living artefact. Update it when:

- A decision gate is resolved.
- A requirement, scope item, or acceptance criterion changes.
- A slice is split, combined, reordered, or re-scoped.
- A dependency or module interface changes.
- Implementation reveals an architectural issue or a new open question.

Preserve meaningful versions in Git history or as separate versioned files (for example, `plan-v01.md`, `plan-v02.md`). Do not overwrite the only record of a previous approved plan.

| Version | Description |
|---|---|
| v0.1 | Initial plan containing 27 proposed slices. |
| v0.2 | Consolidated implementation plan containing 12 slices; testing and final validation moved to a separate Stage 5 phase. |
| v0.3 | Recorded S04 decisions, accepted ADR-006 ownership, AFK execution choice, timestamp data contract, and S04 implementation/review status. |
| v0.4 | Recorded the approved S07 creation rules, implementation and verification status, REVISE decision, pending final human decision, and existing presence on `main`. |
| v0.5 | Recorded Person 3's final ACCEPT decision and reason, confirmed S07's existing integration on `main`, and retained the visual browser verification limitation. |
| v0.6 | Reconciled ADR-006's accepted status with approval evidence; documented S08 FR-07/FR-09 traceability, AFK selection, Reminder event contract, and the user-decision gate before implementation. |
| v0.7 | Recorded the team's approved S08 adjustment policies, Schedule-to-Reminder behavior, implemented proposal/confirmation flow, and pending Step 6/human review status. |
| v0.8 | Recorded S08 Step 6 focused and regression test results, the template correction, and pending human review/integration status. |
| v0.9 | Recorded the first S08 human review (overall REVISE), component-level outcomes, approved corrections, retest results, browser limitation, and feature-branch status. |
| v0.10 | Recorded the second S08 REVISE decision, the manual priority-review route test, actual feature-branch/main history, and latest affected test results. |
| v0.11 | Recorded the team's final S08 ACCEPT, local non-fast-forward integration into `main`, preserved feature history, and the unpushed remote status. |
| v0.12 | Recorded S10's approved timer policies, Step 5 implementation, and the plan status before Step 6 verification and human review. |
| v0.16 | Recorded S11 final verification results, environment limitation, and final delivery status. |
| v0.13 | Recorded S10's final ACCEPT, corrected Data Access boundary, Step 6/7 verification, integration into local `main`, and remaining limitations. |

---

## 10. Important Scope and Consistency Warnings

1. `AGENTS.md` currently says task deletion is not supported, while PRD v1.2, architecture, and ADR-006 describe explicit task deletion. Resolve this under G-14 before S11.
2. `AGENTS.md` treats Scheduled Study Session deletion as unresolved, while PRD v1.2 and ADR-006 describe it. Resolve this under G-14 before S11.
4. `AGENTS.md` says completed tasks are excluded from priority and future schedule generation/adjustment, while the PRD retains open questions about completion effects. Resolve G-08 before implementing those effects.
5. The PRD defines Manual Task Entry in its glossary, but the functional requirements do not establish it as an implemented feature; `AGENTS.md` says manual task creation is not supported. Resolve OI-01/G-14, especially if external import is infeasible.
6. S07 task-estimate and multi-slot splitting rules remain scoped to S07. For S08, use the existing Priority/deadline ordering when proposing feasible moves to satisfy FR-07.2 and FR-09; preserve each existing session's duration rather than splitting it. Users review and confirm proposals; only date/time changes; missed sessions are excluded unless explicitly included; overlaps and sessions that do not fit remain unchanged for review.
7. External source selection and feasibility are unresolved. Do not present external import as complete unless a feasible source and approved integration path exist.
8. ADR-001 to ADR-005 remain Proposed. ADR-006 is Accepted following explicit project-team approval. Preserve each individual status.


## S11 planning update (v0.14)

| Version | Update |
|---|---|
| v0.14 | Clarified S11 to Scheduled Study Session deletion only; task deletion remains unsupported per PRD v1.2. Planning criteria and test approach recorded. Implementation not started. |


## S11 local verification preparation (v0.15)

- S11 implementation is present in the working copy; local Windows verification is pending.
- The scaffold dependencies are listed in `study_management_scaffold/requirements.txt` (Flask and pytest).
- Run the application and pytest from `study_management_scaffold/`; application startup initializes the database/auth tables through `create_app()`.
- Prepared Windows Command Prompt setup/run/test instructions and an evidence checklist in `development-evidence/testing-evidence/S11-deletion/S11-local-verification-checklist.md`.
- GitHub verification is blocked by network/DNS failure. The local HEAD and local `origin/main` pointer match (`f1fa9a6`), but S11 and numerous other working-tree changes are not confirmed pushed. Avoid pushing the full working tree or overwriting unrelated work.
- S11 remains incomplete pending local browser/route verification, screenshots, and recording actual local test results.


## S11 final verification and packaging status (v0.16)

- S11 service-level tests: `python -m pytest tests/test_s11_deletion.py -v` — 4 passed.
- Shared tests: `python -m pytest tests/test_events.py tests/test_database.py tests/test_module_interfaces.py tests/test_domain_rules.py -v` — 93 passed.
- S07/S08/S09/S10 non-route regression run: 64 passed; 7 route-related failures and 1 route-test error because Flask is unavailable in this environment.
- Complete suite collection: blocked by 3 collection errors from test modules importing the Flask app (`test_cleanup_routes.py`, `test_s03_dashboard.py`, `test_s09_routes.py`). Flask installation was attempted but package network/DNS access was unavailable.
- Browser/application-level verification was not performed in this environment. Authentication route, confirmation/cancel browser behavior, and end-user reminder status display remain unverified.
- Source and documentation review confirms Schedule Management uses a transactional owner-scoped cancellation status update (soft deletion) and publishes `scheduled_session.deleted` only on success; Reminder handles scoped pending reminder cancellation through the event consumer.
- A final project ZIP was prepared and inspected, but S11 cannot be called fully verified/accepted until the owner runs the blocked Flask-dependent tests and browser checks.


## S12 preparation (v0.17; implementation not authorized)

**Selected final slice:** S12 — Backup, Restoration & Operational Recovery.

**Requirement trace:** NFR-04 (PRD §5), the backup/recovery intent referenced as PRD §10.10 in the user request (the supplied PRD has §10 Open Questions §§10.1–10.8 only; no §10.10 was found), ADR-002, and ADR-005. The scope also needs resolution of PRD OQ-29, OQ-30, OQ-50 and plan gates G-01, G-12, G-15.

**Preparation status:** Context and existing persistence/event implementation inspected. No S12 implementation or unrelated functionality changed. No `AGENTS.md` was present in the inspected project tree; the plan's prior references to AGENTS.md therefore could not be applied or reconciled from a current file.

**Proposed testable criteria (pending user/group approval):**
1. Backups are automated on an approved schedule, follow approved retention, and are stored/handled using approved deployment and security constraints.
2. Backup completion, integrity/validity, failure, and retention outcomes are observable in the approved manner; failure does not falsely report success.
3. Recovery can select and restore the latest valid backup (and define fallback if it is invalid) without corrupting the live data set; the recovery method is approved before execution against real data.
4. Interruption/failure during backup or restore leaves the source/live data protected and recovery can resume or safely retry under the approved procedure.
5. After restoration, event and operation reconciliation accounts for event IDs and `processed_events` consumer records, avoiding duplicate side effects; pending, failed, and partially processed events are handled according to an approved policy.
6. Verification compares essential dependent records/invariants across Task Management, Priority, Schedule, Reminder, recorded timers/sessions, staged imports/sync records, and event/operation records as applicable to the approved backup boundary.
7. External Integration re-sync is performed or explicitly deferred/marked according to an approved recovery plan; re-sync must not duplicate or overwrite accepted user data.
8. Recovery procedure documents roles/authorization, trigger/decision steps, backup selection, restore execution, reconciliation, verification, external re-sync, communications, evidence, and escalation; responsibility assignments are approved.
9. Recovery/reporting and failure-handling tests plus regression tests pass within the approved environment; no backup/recovery action bypasses module ownership or transactions.

**Approval gates before implementation:** G-01 technology/deployment/background mechanism selection; G-12 backup cadence, retention, recovery scenarios, verification, and event retry interval/attempt limits; G-15 delayed/failed-event user reporting and operational recovery procedure. OQ-50 (whether completion status, reminders, recorded study time and availability are included in backup scope), OQ-29 (failure/data-loss scenarios), and OQ-30 (verification approach) require resolution. No choices are inferred in this preparation.

**Execution recommendation:** HITL for policy, architecture, and operational safeguards, followed by delegated implementation only after those choices are approved. S12 remains not started and blocked by approvals.
