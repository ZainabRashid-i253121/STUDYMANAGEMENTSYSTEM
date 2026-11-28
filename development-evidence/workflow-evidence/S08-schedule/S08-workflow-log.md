# S08 — Flexible Study Schedule Adjustments: Workflow Evidence

## Slice selection and prerequisites

- **Slice:** S08 — Flexible Study Schedule adjustments.
- **Responsible member:** Person 3.
- **Stage 4 status:** Steps 1–3 complete. Step 4 (execution mode) has not been selected. No S08 code was changed and no tests were run.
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
- `ADRS/ADR-005-module-communication.md` and `ADRS/ADR-006-module-responsibilities.md`. Both files currently state **Proposed**. The plan history describes ADR-006 as accepted, so its recorded status conflicts with the ADR file; no proposed ADR text is treated as a new approved S08 business rule here.
- `AGENTS.md`: no repository `AGENTS.md` was found.
- `plan.md` v0.5: S07 rules/status, S08 scope and acceptance criteria, dependency table, and implementation order.
- Existing evidence: S04, S05, S07, and S09 workflow records; `study_management_scaffold/docs/slices/S04.md`, `S07.md`, and `study_management_scaffold/docs/IMPLEMENTATION_LOG.md`.
- Existing code reviewed: `Schedule` availability/session/generation services; Task Management deadline update; Priority calculation interface; Events publishing/handler interface; Reminder event handlers; authenticated app schedule and availability routes. Schedule currently has availability update and schedule generation but no S08 adjustment service. Reminder currently registers task deadline/completion consumers, not a scheduled-session-rescheduled consumer. The implementation log records that S08 session-rescheduling reminder updates are deferred because no event name/payload contract was supplied.
- Existing test files reviewed (not executed): `test_s04_deadline_management.py`, `test_s05_priority.py`, `test_s07_schedule.py`, `test_events.py`, and `test_s09_reminders.py`.

## Step 3 — Refined S08 acceptance criteria and proposed checks

The following criteria clarify the existing plan and PRD outcomes. They do not choose the unresolved adjustment rules. Where an expected result depends on a missing decision, the test remains conditional and must not be implemented as an assumed rule.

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

## Decisions that remain unresolved

1. **Automatic versus user-approved rescheduling:** PRD EC-13/OQ-21 and FR-07's related edge case leave this open. Architecture §5 says sessions must not be moved automatically before relevant scheduling decisions are approved; it does not select the final approval model.
2. **Preserved session details:** PRD OQ-22 asks which details remain unchanged during adjustment; no approved answer was found.
3. **FR-07 versus FR-09:** PRD OQ-24/OQ-25 leave their distinction and possible consolidation open.
4. **Missed sessions:** PRD EC-09/OQ-23 leave whether/how missed sessions change the schedule open.
5. **Availability and overlap edge handling:** PRD EC-07/OQ-19 and EC-08/OQ-20 remain open.
6. **Reminder event contract:** The project implementation log states that S08 session-rescheduling reminder updates are deferred until an event name/payload is supplied. FR-14.4 establishes the reminder outcome, but not that contract.
7. **ADR status mismatch:** ADR-006 is marked Proposed in its file while `plan.md` records it as accepted. Clarify the authoritative status before relying on that ADR as an approved decision.

The S07-approved scheduling rules govern S07 schedule creation; `plan.md` explicitly says they do not define S08 adjustment behavior. No unresolved item above was decided in Steps 1–3. Step 4 onward remains pending; no mode was selected, no implementation was performed, and no tests were run.
