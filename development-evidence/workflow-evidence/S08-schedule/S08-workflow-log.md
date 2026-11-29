# S08 — Flexible Study Schedule Adjustments: Workflow Evidence

## Slice selection and prerequisites

- **Slice:** S08 — Flexible Study Schedule adjustments.
- **Responsible member:** Maheen Zahra (25i-3148), Person 3.
- **AI interaction reference:** S08 workstream prompts in this project conversation: slice selection/context loading and criteria refinement; AFK implementation and approved adjustment policies; Step 6 checks; first, second, and third REVISE corrections/reviews; final ACCEPT and integration/context update. No separate AI task ID or exported transcript is stored in the repository; the decisions, fixes, tests, and integration are recorded in this log.
- **Plan history references:** S08 decisions and status are reflected in `plan-history/plan-v06.md` through `plan-history/plan-v11.md`; the current plan continues the version history through v0.13.
- **Stage 4 status:** Steps 1–9 completed for S08. The team's final Step 7 decision was ACCEPT; Step 8 integration and the plan/context update are recorded below. Integration is local to `main`; no push was performed.
- **Requirements:** PRD FR-07 / AC-FR-07.1–07.2; FR-09 / AC-FR-09.1–09.2. Related reminder outcome: FR-14 / AC-FR-14.4.
- **Priority:** `plan.md` v0.5 lists S08 immediately after accepted S07.
- **Dependencies:** The plan lists S01, S04, S05, and S07. Git history and tracked implementation evidence confirm all are on `main`:
  - `02c35f3` adds the integrated S01–S05/S09 implementation; merge commit `ef342c3` has `02c35f3` as its second parent and is an ancestor of current `main`.
  - S01 foundation modules and tests are included in that integration (`Authentication`, `Data_Access`, `Domain_Rules`, `Events`, and application entry point).
  - S04 deadline behavior and tests are included (`Task_Management.update_task_deadline`, `Domain_Rules` deadline conflict handling, and `tests/test_s04_deadline_management.py`).
  - S05 priority behavior and tests are included (`Priority.prioritize_tasks` and `tests/test_s05_priority.py`).
  - S07 implementation commit `f462f72` and correction commit `92b4a2b` are ancestors of `main`; its workflow log records Person 3's final ACCEPT and existing integration.
- **Evidence reconciliation:** S04/S05 workflow and slice/implementation records contain older pending-integration statements. The latest S04 and S05 workflow records show acceptance, while `02c35f3` / `ef342c3` prove their implementation is integrated on current `main`; the older integration statements are retained as historical records. `study_management_scaffold/docs/slices/S07.md` still says REVISE, but the later S07 Workflow Evidence Log and plan v0.5 record Person 3's final ACCEPT and integration on `main`.

## Step 2 — Context loaded

- `PRD.md`: FR-07, FR-09, FR-14/AC-FR-14.4, FR-16, Flow 6 and Flow 6A, EC-06–EC-09, EC-13, and OQ-19–OQ-25.
- `architecture.md`: §§5–8 and §13 for Schedule/Reminder responsibilities, module boundaries, service/event interactions, data ownership, and scheduling open decisions.
- At the original Step 2 review, `ADRS/ADR-005-module-communication.md` and `ADRS/ADR-006-module-responsibilities.md` both stated **Proposed**. The follow-up below reconciles ADR-006 to its recorded project-team approval; ADR-005 remains **Proposed**. No proposed ADR text is treated as a new approved S08 business rule.
- `AGENTS.md`: no repository `AGENTS.md` was found.
- `plan.md` v0.5: S07 rules/status, S08 scope and acceptance criteria, dependency table, and implementation order.
- Existing evidence: S04, S05, S07, and S09 workflow records; `study_management_scaffold/docs/slices/S04.md`, `S07.md`, and `study_management_scaffold/docs/IMPLEMENTATION_LOG.md`.
- Existing code reviewed: `Schedule` availability/session/generation services; Task Management deadline update; Priority calculation interface; Events publishing/handler interface; Reminder event handlers; authenticated app schedule and availability routes. Schedule currently has availability update and schedule generation but no S08 adjustment service. Reminder currently registers task deadline/completion consumers, not a scheduled-session-rescheduled consumer. The implementation log records that S08 session-rescheduling reminder updates are deferred because no event name/payload contract was supplied.
- Existing test files reviewed (not executed): `test_s04_deadline_management.py`, `test_s05_priority.py`, `test_s07_schedule.py`, `test_events.py`, and `test_s09_reminders.py`.

## Step 3 — Refined S08 acceptance criteria and proposed checks

These were the initial Step 3 criteria, before the team approved the adjustment policies below. Final implementation criteria and corresponding tests are recorded after the approval record.

| Refined criterion | Requirement basis | Proposed verification |
|---|---|---|
| S08-AC1: After a saved availability change is handled through the adjustment path approved by the team, the Study Schedule reflects the changed availability. | FR-07 / AC-FR-07.1; FR-16 / AC-FR-16.2–16.3 | Functional positive: change a user's availability, perform the approved adjustment path, and verify the resulting schedule reflects the saved availability. Exact treatment of already scheduled sessions depends on OQ-21/OQ-22. |
| S08-AC2: When a relevant task deadline changes, Schedule adjustment considers the changed deadline according to the agreed S08 rules. | FR-07 / AC-FR-07.2; FR-09 / AC-FR-09.1–09.2 | Functional positive: update a deadline using the existing Task Management interface and verify the adjustment uses the updated value. The trigger, ordering, and final placement expectation require approved S08 rules. |
| S08-AC3: When relevant Task Priority changes, Schedule adjustment considers the changed priority according to the agreed S08 rules. | FR-07 / AC-FR-07.2; FR-09 / AC-FR-09.1–09.2 | Functional positive: use a representative priority change and verify the adjustment considers the new value. Exact movement/order expectation requires an approved S08 rule. |
| S08-AC4: A successfully rescheduled Scheduled Study Session notifies Reminder, and a pending reminder is updated to the rescheduled session time. | Plan S08; PRD FR-14 / AC-FR-14.4; architecture §7 | Integration positive: reschedule a session with a pending reminder; verify the agreed event reaches Reminder and its pending reminder matches the new session time. Event name/payload must be agreed first. |
| S08-AC5: A session is not moved automatically before the relevant scheduling decisions are approved; after a failed or unapproved change, no successful-reschedule notification is emitted. | Architecture §5; architecture §7 event semantics | Negative: attempt an automatic adjustment before approval and verify no session move; reject/fail an adjustment and verify it does not publish a successful-reschedule event or change the pending reminder. The final approval path is unresolved. |

### Proposed EP/BVA and regression cases

- **EP by change source:** exercise one representative availability change, deadline change, and priority change. For each, verify the Schedule adjustment considers the changed input under the rules approved for that source. Expected placement is conditional on those rules.
- **EP by adjustment outcome:** compare a successful reschedule with a rejected/failed/no-op adjustment. Only successful rescheduling should produce the reschedule notification; a pending reminder should follow a successful reschedule under AC-FR-14.4.
- **Negative validation:** a rejected availability/deadline change must not be treated as a successful Schedule change. Verify no success event/reminder update is produced. Reuse existing Domain Rules and event transaction boundaries rather than adding a new validation rule.
- **BVA candidates, pending decisions:** test a session ending exactly at an availability-slot/deadline boundary versus one minute beyond it, if the team confirms those S07 creation limits also apply to S08 adjustment. For overlap behavior, compare touching intervals with a one-minute overlap only after EC-08/OQ-20 is decided. These cases currently have no approved S08 expected result.
- **Regression/interface:** verify existing deadline-change event processing, priority service calls, availability ownership, and Reminder's existing consumers remain functional when the agreed S08 adjustment/event contract is added. Existing tests were inspected only; no tests were run.

## Step 3 open questions at that point in the workflow

1. Automatic/user-approved behavior and preserved session fields were open under EC-13/OQ-21/OQ-22; the user later approved proposals with explicit confirmation and preservation of owner, task, notes, and status.
2. Missed-session handling was open under EC-09/OQ-23; the user later approved leaving missed sessions unchanged unless explicitly included in the user's adjustment request.
3. Availability and overlap handling were open under EC-07/OQ-19 and EC-08/OQ-20; the user later approved requiring saved availability and surfacing overlaps without resolving them.
4. FR-07/FR-09 consolidation remains an open PRD question (OQ-24/OQ-25). S08 uses the operational traceability mapping below without changing or consolidating the requirements.
5. The rescheduling event contract was absent from the earlier implementation context; the S08 contract below supplies it.
6. ADR-006's status mismatch was reconciled below from existing project approval evidence.

At the initial Steps 1–3 review, S07 creation rules were kept separate from S08 adjustment behavior and no open policy was inferred. The later Step 4/5 follow-up records the user's S08 decisions and the specific use of existing priority/deadline ordering for adjustment proposals.

## Stage 4 Step 4 and Step 5 gate review — 2026-11-28

### Step 4 — execution mode

- **Selected mode:** AFK/delegated implementation.
- **Reason:** Person 3 previously selected AFK for the assigned vertical slices; S08's approved scope and architecture are deterministic enough for delegated work once the user resolves the remaining behavior choices. No implementation was started while those choices remain open.

### Step 5 — pre-implementation issue review

- **ADR-006 status:** The approval evidence is explicit in `plan-history/plan-v03.md`, `study_management_scaffold/docs/slices/S04.md`, and the S04 workflow review: ADR-006 ownership was accepted by the project team. The ADR header and architecture §14 table still said Proposed. Corrected those status labels to Accepted and added the evidence trace; no ADR decision content was changed and no new approval was claimed.
- **FR-07 / FR-09 traceability:** For S08, FR-07 is the availability-update trigger (`AC-FR-07.1`); FR-09 covers schedule adjustment for relevant deadline, priority, or availability changes (`AC-FR-09.1`). FR-07.2 additionally requires relevant deadline and priority changes to be considered during availability-triggered adjustment. S08 retains both requirement IDs and tests them separately by trigger; no PRD text was changed or requirement added. The PRD's broader question about consolidation is not treated as authority to merge or rewrite its requirements.
- **Availability rules:** Reuse the existing user-owned, weekly saved availability and Schedule service. The accepted S07 behavior merges overlapping availability periods so time is not counted twice and uses only saved available periods for schedule creation. This does not decide how existing sessions move when an availability period changes; that remains gated below. Missing/outdated availability remains EC-07/OQ-19.
- **Deadline rules:** Task Management owns deadlines and `update_task_deadline` publishes `task.deadline_changed`; use the Task Management owner interface and current deadline value. S04's approved timestamp handling requires offset-aware imported timestamps and preserves legacy date-only values. It does not specify how existing Scheduled Study Sessions move after a deadline change.
- **Priority rules:** Use the existing Priority interface, not a duplicate calculation. Accepted S05 thresholds remain High (overdue or due within 3 days), Medium (4–7 days), Low (more than 7 days); missing deadlines receive the lowest priority, equal deadlines have equal priority, completed tasks are excluded, and unclear cases are Undetermined. In response to the user's Step 5 instruction to apply established rules where relevant, proposals order eligible linked sessions by current priority then nearest deadline to satisfy FR-07.2/FR-09; each existing session retains its own duration and is not split. S05 AC-07's insufficient-study-time review flag remains deferred to Schedule; no new S08 criterion is added for it.
- **Session overlap and missed sessions (at the initial review):** S07 merges overlapping *availability periods*, not overlapping Scheduled Study Sessions. EC-08/OQ-20 and EC-09/OQ-23 were still open then; the later user approval and implemented handling are recorded below.
- **Reminder event contract (at the original Step 5 review):** Added `study_management_scaffold/docs/contracts/S08-session-rescheduled-event.md`. At that time it defined the interface only; producer/consumer implementation is recorded below. The contract uses the Events envelope with `user_id` and payload `{session_id, new_event_at}`; `new_event_at` is an explicit-offset ISO 8601 session-start instant. Reminder uses the stored `offset_seconds` and existing passed-reminder behavior.
- **Plan/history:** Updated `plan.md` to v0.6 and preserved v0.5 as `plan-history/plan-v05.md`; created matching v0.6 snapshot `plan-history/plan-v06.md`. Updated the plan-history index. The S08 requirement mapping, AFK selection, event contract, and implementation pause are recorded there.

### Original recommendations before user approval

The following items were pending at the first Step 5 review. The user approved the recommended policies on 2026-11-28; the original recommendations are retained here as process history.

1. **Automatic or user-approved adjustment (PRD OQ-21 / EC-13).** Recommended: show the proposed adjustment and require user confirmation before moving any existing session. This preserves user control and follows architecture §5's rule against automatic movement before the scheduling policy is approved. Alternative: automatically apply adjustments once the team approves a fixed policy, reducing user steps but making more decisions on the user's behalf.
2. **Session details and insufficient availability (PRD OQ-22 / EC-06).** Recommended: preserve owner, task association, notes, and status; only date/time may change. If the updated availability/deadline cannot fit all affected work, do not silently drop or reassign sessions; show the proposed feasible changes for the user to resolve. Alternative: apply the agreed priority/deadline order automatically and leave work that does not fit unscheduled, but this requires explicit approval for existing sessions.
3. **Missed sessions (PRD OQ-23 / EC-09).** Recommended: leave the missed session unchanged until the user explicitly requests an adjustment. Alternative: include missed sessions in the next user-approved adjustment; automatic recovery would require a separately approved policy.
4. **Availability and scheduled-session overlaps (PRD OQ-19/OQ-20; EC-07/EC-08).** Recommended: do not move sessions when availability is missing/outdated, and do not silently resolve pre-existing session overlaps; surface the conflict for user review. Alternative: require current availability and reject adjustment when an overlap is found. The PRD has no approved handling rule for either case.

**Historical pause point:** Implementation was paused here until the user supplied decisions. The pause was cleared by the approval recorded below.

## User policy approval and Step 5 implementation — 2026-11-28

### Approved policies

The user approved all four recommendations:

1. Show a proposal and require explicit user confirmation before applying schedule changes.
2. Preserve owner, task association, notes, and status; update only date/time. Leave sessions that cannot fit unchanged for the user to resolve.
3. Leave missed sessions unchanged by default. The user may explicitly request their inclusion in a proposal.
4. Require saved weekly availability before proposing moves. Detect existing Scheduled Study Session overlaps, leave the overlapping sessions unchanged, and show the conflict for user review.

“Current availability” uses the saved weekly availability owned by Schedule. The existing availability model has no recency field, so no expiration threshold or stale-date heuristic was introduced.

### Final implementation criteria and tests prepared for Step 6

| Criterion | Requirement link | Verification included in the S08 test file (not run) |
|---|---|---|
| An availability update creates a proposal; deadline changes create a proposal through the existing event, and users can request a fresh proposal using current task priority/deadline values. | FR-07 AC-FR-07.1/.2; FR-09 AC-FR-09.1/.2 | Proposal tests exercise saved availability and priority/deadline ordering; event proposal path is included in the implementation. |
| No session changes before explicit confirmation; rejected or stale proposals do not move sessions. | FR-07; FR-09; approved OQ-21 policy | Proposal non-mutation, stale snapshot, and dismissal cases. |
| Confirmed changes alter only date/time and preserve owner, task, notes, and status. Placement respects saved availability, task deadline, and priority/deadline ordering; a session that cannot fit remains unchanged. | FR-07 AC-FR-07.2; FR-09 AC-FR-09.1/.2; approved OQ-22 policy | Confirmation/field-preservation, priority/deadline, and insufficient-fit cases. |
| Missed sessions stay unchanged by default; explicit user inclusion can propose a move if still placeable. | EC-09/OQ-23; approved policy | Default exclusion and explicit-inclusion cases. |
| Existing overlapping sessions are surfaced and not moved automatically. | EC-08/OQ-20; approved policy | Overlap case checks both sessions remain unchanged and are identified. |
| A confirmed reschedule emits the contracted event atomically; Reminder updates pending reminders using stored offsets and existing passed-reminder behavior. | FR-14 AC-FR-14.4/.7; architecture §§5–7; S08 event contract | Integration case checks event payload and Reminder update. |
| Without saved availability, no move is proposed. | EC-07/OQ-19; approved policy | Missing-availability case. No availability expiration rule is inferred because the data model has no recency field. |

### Implementation

- Schedule builds and persists a proposal without changing sessions. It uses existing task and priority interfaces, available intervals, task deadline dates, and session durations. Eligible sessions are considered by current priority, then nearest deadline, then existing session chronology; each session must fit contiguously before its task deadline and keeps its original duration.
- Availability creation/update creates a review proposal when scheduled sessions exist. The Schedule page also has an explicit “Review schedule adjustments” action for deadline/priority changes and manual refresh. Schedule consumes `task.deadline_changed` by creating a proposal; it never applies that proposal automatically.
- The Schedule page presents each move and unchanged reason. A separate CSRF-protected confirmation applies the proposal; the user can dismiss it to keep existing sessions.
- Confirmation checks that saved availability, task priority/deadline state, and the session snapshot still match the proposal. Stale proposals are not applied.
- Data Access owns new SQL for adjustment records, guarded session date/time updates, and pending session-reminder changes. Schedule owns proposal/allocation logic and uses the existing `Events` interface to publish `scheduled_session.rescheduled` in the same transaction as each session update.
- Reminder consumes the contracted event, recalculates pending reminder times from each stored `offset_seconds`, and follows existing passed-reminder skip/notice behavior. The event uses the browser's explicit UTC offset because the session model stores local date/time.
- Missed sessions are excluded from proposals unless the user checks the explicit include-missed option. Existing overlapping sessions are surfaced and left unchanged. Non-fitting sessions remain unchanged.

### Implementation iterations and evidence

- Added S08 proposal persistence and apply/reject service operations in Schedule/Data Access; no changes to S07 schedule creation or S10 behavior.
- Added CSRF-protected Schedule routes and review/confirmation UI. Availability changes produce a proposal; the user action is still required to apply it.
- Added the producer event and Reminder consumer following `docs/contracts/S08-session-rescheduled-event.md`. SQL remains in Data Access for the new operations.
- At the implementation handoff, 12 focused S08 test cases had been added for confirmation and preserved fields, Reminder updates, missed-session default/explicit inclusion, overlap review, missing availability, insufficient fit, exact-slot and deadline cutoffs, priority/deadline ordering, stale proposals, and rejected proposals; execution was pending Step 6 at that time. Their actual Step 6 results and later added route/event/tie-break coverage are recorded below.
- Updated the contract, scaffold README, implementation log, and plan/history to reflect the approved policies and implementation status.

### Verification and workflow status

- **Tests/checks:** The actual Step 6 commands, initial failures, corrections, and final results are recorded in the dated verification section below.
- **Human decision:** Pending. No Accept/Revise/Reject decision has been made.
- **Integration:** At Step 6, no commit or push had been performed. Commit `bfb1787` (`Verify S08 implementation`) was subsequently pushed to `person3-s08-implementation`; S08 remains unintegrated into `main`.
- **Relevant plan:** v0.7, with preserved snapshot at `plan-history/plan-v07.md`.

## Stage 4 Step 6 — Testing and verification — 2026-11-28

### Required-test comparison

The D4 testing and quality-gate instructions require slice-level checks of acceptance criteria, functional and negative behavior, meaningful EP/BVA cases, plus regression coverage of previously working functionality. This Step 6 run used the existing focused S08 test file and targeted neighboring module/slice regressions. This is slice-level verification; it is not the separate Stage 5 system-wide validation. No browser walkthrough was performed as part of these commands.

### Commands and actual results

Commands were run from `study_management_scaffold` using the project-local `.venv` Python 3.14.10. The runner needed elevated execution because the virtual environment's base Python executable was denied in the normal sandbox; no package or dependency changes were made.

1. Initial environment-path attempt: `& '..\.venv\Scripts\python.exe' ...` — failed because that executable path does not exist; pytest did not start.
2. Correct local-venv attempt without elevation: `& '.venv\Scripts\python.exe' --version; & '.venv\Scripts\python.exe' -m pytest -q tests/test_s08_schedule_adjustments.py` — blocked before pytest because the venv's base Python executable returned `Access is denied`.
3. Correct local-venv focused run with elevation: `& '.venv\Scripts\python.exe' --version; & '.venv\Scripts\python.exe' -m pytest -q tests/test_s08_schedule_adjustments.py` — Python 3.14.10; **10 passed, 2 failed in 4.30s**.
   - The non-fit test asserted text not used by the implementation; updated its assertion to the actual user-visible explanation (`fits before the task deadline`).
   - The priority-order test fixture specified a start time later than its default end time; corrected the fixture's end time to 17:00.
4. Focused rerun — **11 passed, 1 failed in 3.45s**. The lower-priority task's +10-day deadline allowed placement in the next weekly availability slot; corrected the test scenario to a +4-day deadline so that no such slot was available before the cutoff.
5. Focused rerun — **12 passed in 3.24s**.
6. Added tests for the actual Flask availability-update/proposal/confirmation path and `task.deadline_changed` proposal handling. Focused run — **13 passed, 1 failed in 5.04s**. The browser page failed while rendering a proposal because Jinja resolved `adjustment.payload.items` as the dictionary method rather than its `items` key.
7. Corrected `templates/schedule.html` to use bracket-key access (`adjustment.payload["items"]`) in its presence check, loop, and move count. Focused rerun command: `& '.venv\Scripts\python.exe' -m pytest -q tests/test_s08_schedule_adjustments.py` — **14 passed in 4.11s**.
8. Regression command: `& '.venv\Scripts\python.exe' -m pytest -q tests/test_database.py tests/test_domain_rules.py tests/test_events.py tests/test_module_interfaces.py tests/test_s04_deadline_management.py tests/test_s05_priority.py tests/test_s07_schedule.py tests/test_s09_reminders.py tests/test_s09_routes.py` — **155 passed in 24.16s**.
9. `git diff --check` — **passed** (no whitespace errors; Git displayed only LF-to-CRLF working-copy warnings for the two edited Python/HTML files).

The focused S08 tests include confirmation and preservation of session fields, Reminder updates, default and explicit missed-session handling, overlaps, missing availability, insufficient fit, exact-slot and deadline cutoffs, priority/deadline ordering, stale/rejected proposals, availability-update route behavior, and the deadline-change event path. Regression tests cover Data Access, domain rules, events, module interfaces, S04, S05, accepted S07, and S09 Reminder behavior/routes.

### Step 6 status and limitations

- Focused S08 and the selected regression checks pass at the final run; no remaining test failure is known from these commands.
- The run does not resolve the PRD's FR-07/FR-09 consolidation question (OQ-24/OQ-25), define an availability recency policy, or change broader task-completion behavior; those remain out of scope as instructed.
- **Human decision:** Pending. This evidence does not mark S08 accepted and does not make an Accept/Revise/Reject decision.
- **Integration:** Pending the later human-review and integration steps. No branch switch, commit, or push was made.

## Stage 4 Step 7 — First human review and approved revisions — 2026-11-28

### User-recorded component decisions

1. **ACCEPT:** Proposal-and-confirmation workflow, session-detail preservation, missed-session handling, overlap handling, and Reminder event behavior. The Step 6 evidence supports these behaviors.
2. **REVISE:** Equal-priority/nearest-deadline behavior needs an isolated tie-break test.
3. **REVIEW / REVISE if boundary is violated:** Review raw database connection passing against architecture §6. Only Data Access may communicate directly with the database.
4. **REVISE:** Remove stale Step 6 pending statements from the scaffold README, implementation log, and event contract.
5. **ACCEPT:** The visual browser-walkthrough limitation is an acknowledged verification gap; no visual-browser walkthrough is claimed.
6. **ACCEPT:** Keep the feature branch separate. Commit `bfb1787` was pushed to `person3-s08-implementation`; S08 has not been integrated into `main`.

**Overall human-review decision: REVISE.** This decision was supplied by Person 3. The requested corrections below are required before the next review; S08 is not accepted.

### Corrections made for this review cycle

- Added `test_equal_priority_adjustment_uses_nearest_deadline_first`, using two tasks in the same High priority class and a single available hour. It asserts that the nearer deadline receives the slot and the farther deadline remains unchanged.
- Architecture §6.5 was applied strictly: Schedule previously imported `connection_scope` and passed its raw connection into Data Access updates and event publication. The SQL already lived in Data Access, but the connection itself crossed into Schedule. Moved the atomic session-update/event/proposal-status transaction behind `Data_Access.persist_schedule_adjustment`; moved rejection persistence behind a Data Access operation. Schedule now validates and constructs event payloads, then calls Data Access with the updates and existing Events publisher. Event publication remains inside the Data Access transaction; Schedule no longer imports or holds a database connection.
- Updated the scaffold README, implementation log, and event contract to reflect that Step 6 ran and the first Step 7 decision is REVISE. These records retain the browser verification limitation and do not claim acceptance.
- Updated this log with the user-recorded component decisions, overall REVISE, feature-branch push, and non-integration into `main`.

### Retest results

Commands were run from `study_management_scaffold` with the project-local `.venv` Python 3.14.10. Elevated execution was required because the base Python executable was denied in the normal sandbox.

- Focused tie-break command: `& '.venv\Scripts\python.exe' -m pytest -q tests/test_s08_schedule_adjustments.py -k equal_priority_adjustment_uses_nearest_deadline_first` — **1 passed, 14 deselected in 0.50s**. The test asserts both tasks have `High` priority before verifying the nearer-deadline task receives the only available slot.
- Affected S08 and integration/boundary command: `& '.venv\Scripts\python.exe' -m pytest -q tests/test_s08_schedule_adjustments.py tests/test_database.py tests/test_events.py tests/test_module_interfaces.py tests/test_s04_deadline_management.py tests/test_s07_schedule.py tests/test_s09_reminders.py tests/test_s09_routes.py` — **98 passed in 26.91s**. This included the new Data Access boundary interface check and all 15 S08 cases.
- Expanded priority-dependent regression command: `& '.venv\Scripts\python.exe' -m pytest -q tests/test_s08_schedule_adjustments.py tests/test_database.py tests/test_events.py tests/test_module_interfaces.py tests/test_s04_deadline_management.py tests/test_s05_priority.py tests/test_s07_schedule.py tests/test_s09_reminders.py tests/test_s09_routes.py` — **106 passed in 28.50s**. This added the S05 priority suite because the new tie-break test depends on priority classification.
- `git diff --check` — **passed** after the code and documentation changes (no whitespace errors; Git reported only LF-to-CRLF working-copy warnings).

No test failed during this review correction cycle. The earlier Step 6 failures and fixes remain recorded in the Step 6 section above.

### Current review and integration status

- **Overall human decision:** REVISE, as supplied by Person 3. The requested corrections are implemented and the focused/expanded affected tests pass; a second human review is still required.
- **Component decisions:** The workflow, preservation, missed-session, overlap, and Reminder components remain accepted by the reviewer. The equal-priority coverage and documentation corrections were requested and completed. Architecture §6.5 raw-connection concern was revised by moving transaction ownership behind Data Access; Schedule no longer imports or receives a database connection.
- **Browser:** Visual browser walkthrough remains unverified and is accepted as a documented limitation. Flask test-client route coverage is not represented as a visible-browser walkthrough.
- **Integration:** Commits `bfb1787` (`Verify S08 implementation`) and `6af3a68` (`SO8 First Human Validation`) are pushed to `person3-s08-implementation`; S08 is not integrated into `main`.
- **Second human-review decision:** The team decision was REVISE. Its two requested corrections are recorded below. A subsequent human-review decision is pending.

## Stage 4 Step 7 — Second review REVISE corrections — 2026-11-29

### Review direction and Git-history reconciliation

- **Decision:** The team's second S08 review decision was REVISE. Previously accepted proposal/confirmation, session-preservation, missed-session, overlap, Reminder, browser-limitation, and feature-branch-separation components remain accepted. No S08 acceptance is claimed.
- The review prompt identified `6af3a68` as the latest pushed feature-branch commit. The actual repository history at this review shows `bc4c909` (`S08 Second Human Validation`) as `HEAD` and as the `origin/person3-s08-implementation` tip; `6af3a68` is its parent, and `bfb1787` is an earlier ancestor. Local `main` and `origin/main` remain at `2b91bc4`. The feature branch is pushed but S08 is not integrated into `main`.
- Historical Step 6/first-review references to `bfb1787` describe the then-current branch state. The current integration status below records the actual latest branch tip so those historical entries are not mistaken for current status.

### Requested correction: manual priority-review route test

- Added `test_manual_schedule_review_uses_updated_task_priority` in `tests/test_s08_schedule_adjustments.py` following the existing Flask test-client and CSRF conventions.
- The test verifies the task begins at Low priority while another is Medium, updates the first task's deadline so it becomes High, confirms no proposal was created automatically, then posts to `/schedule/adjustments/propose`. The resulting proposal gives the only available slot to the newly High-priority task and leaves the Medium-priority task unchanged.

### Commands and actual results

Commands were run from `study_management_scaffold` using the project-local `.venv` Python 3.14.10. Elevated execution was needed because the base Python executable was denied in the normal sandbox.

- Focused route test: `& '.venv\Scripts\python.exe' -m pytest -q tests/test_s08_schedule_adjustments.py -k manual_schedule_review_uses_updated_task_priority` — **1 passed, 15 deselected in 1.07s**.
- Affected test set: `& '.venv\Scripts\python.exe' -m pytest -q tests/test_s08_schedule_adjustments.py tests/test_database.py tests/test_events.py tests/test_module_interfaces.py tests/test_s04_deadline_management.py tests/test_s05_priority.py tests/test_s07_schedule.py tests/test_s09_reminders.py tests/test_s09_routes.py` — the first invocation's tool output ended before the final summary was captured, so the same command was rerun; the captured final result was **107 passed in 29.92s**.
- `git diff --check` — **passed** after the evidence and plan updates (no whitespace errors; Git reported only LF-to-CRLF working-copy warnings).

No test failure occurred in this correction cycle. The 106-test result from the preceding review remains recorded above; the final affected run now includes the added manual-review route case.

### Status after second review (historical; before final review)

- **Decision at this point:** REVISE, as supplied by the team. This was superseded by the final ACCEPT recorded below after the remaining correction was verified.
- **Visual browser:** Not performed; the previously accepted visual-verification limitation remains documented. The Flask test-client route test is not described as a visible-browser walkthrough.
- **Integration at that point:** Remote feature tip was `bc4c909`; local `main` and `origin/main` were at `2b91bc4`. S08 had not yet been integrated.

## Stage 4 Step 7 — Final human review — 2026-11-29

- **Team decision: ACCEPT.** Reason: the reviewed FR-07/FR-09 adjustment behaviors and all four approved S08 policies are implemented; the remaining equal-priority tie-break, manual priority-refresh route, Data Access boundary, and evidence corrections have been addressed and verified. The focused route test passed (1 passed), the affected regression set passed (107 passed), and `git diff --check` passed.
- The team accepted the visual browser walkthrough as an acknowledged verification gap. No visible-browser walkthrough is claimed; Flask test-client coverage is recorded separately.
- The FR-07/FR-09 consolidation, availability recency, and broader task-completion questions remain outside S08 scope; no additional behavior was inferred or added.
- Immediately before Step 8, local `person3-s08-implementation` was at `e136945` (`S08 Third Human Validation`), one commit ahead of `origin/person3-s08-implementation` at `bc4c909`. Local `main` and `origin/main` were at `2b91bc4`. Step 8 integration was pending at this point; the subsequent integration result is recorded below.

## Stage 4 Step 8 integration and Step 9 context update — 2026-11-29

- Integrated the accepted local `person3-s08-implementation` branch into local `main` with a non-fast-forward merge. Merge commit: `6aa31c3` (`Integrate accepted S08 schedule adjustments`); parents: `2b91bc4` (`main` before integration) and `6b9f72e` (accepted feature branch tip). This preserves the feature-branch commit history, including `e136945` and the final ACCEPT record.
- Local `main` now contains S08. `origin/main` remains at `2b91bc4`, and `origin/person3-s08-implementation` remains at `bc4c909`; no push was performed. The local feature branch remains at `6b9f72e`.
- Updated `plan.md` to v0.11 with the final ACCEPT and local integration status; preserved v0.10 and added `plan-history/plan-v11.md`.
- The browser walkthrough remains unperformed and documented as an accepted verification limitation. No tests were rerun during integration; the verified results immediately before acceptance remain 1 focused route test passed, 107 affected tests passed, and `git diff --check` passed.
