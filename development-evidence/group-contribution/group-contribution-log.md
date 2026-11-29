# Group Contribution Record

## 1. Initial Project Validation

During the initial validation before slice implementation, the group members reviewed and refined the project documentation with AI assistance.

| Group Member | Student ID | Contribution |
|---|---|---|
| Zainab Rashid | 25i-3121 | Reviewed `AGENTS.md` and `PRD.md` with AI to identify gaps and updated them. |
| Ayesha Naveed | 25i-3001 | Reviewed `architecture.md` and ADRs with AI to identify gaps and updated them. |
| Maheen Zahra | 25i-3148 | Prepared the project's `README.md`. |
| Mehreen Zakauallah | 25i-3043 | Refined the project `plan.md`. |

**Evidence note for Maheen Zahra's README contribution:** This contribution is recorded in the group's existing attribution above. The tracked root `README.md` is introduced in commit `f96ba01` under Zainab Rashid's Git identity, and `git blame` attributes its current lines to that commit. Repository history therefore does not independently verify Maheen's preparation attribution; no authorship evidence has been added or inferred.

## 2. Slice Development Contributions

| Group Member | Student ID | Slice ID | Slice Name |
|---|---|---|---|
| Ayesha Naveed | 25i-3001 | S01 | Application Foundation, Persistence, Domain Rules and Module Communication |
| Ayesha Naveed | 25i-3001 | S02 | Registration, Authentication, and Authorization |
| Ayesha Naveed | 25i-3001 | S03 | Task Dashboard and Task Completion Tracking |
| Zainab Rashid | 25i-3121 | S04 | Deadline Management and Conflict Identification |
| Zainab Rashid | 25i-3121 | S05 | Task Priority Calculation and Display |
| Zainab Rashid | 25i-3121 | S09 | Reminder Preferences, Delivery and Updates |
| Maheen Zahra | 25i-3148 | S07 | User Availability and Study Schedule Creation/Viewing |
| Maheen Zahra | 25i-3148 | S08 | Flexible Study Schedule Adjustments |
| Maheen Zahra | 25i-3148 | S10 | Study Timer and Recorded Study Time |
| Mehreen Zakauallah | 25i-3043 | S06 | External Academic Task Import and Synchronization |
| Mehreen Zakauallah | 25i-3043 | S11 | Explicit Deletion of Tasks and Scheduled Study Sessions |
| Mehreen Zakauallah | 25i-3043 | S12 | Backup, Restoration and Operational Recovery |

### Maheen Zahra — Stage 4 evidence map

The slice logs are the detailed evidence records. The table below links the assigned work to its AI-assisted workflow references, corrections, verification, review decisions, and integration history without copying the full test records here. AI interaction references identify the project-conversation workstream and matching log sections; the repository contains no stable AI task IDs or exported chat transcripts.

| Slice / work | AI interaction and implementation evidence | Testing, review, and correction evidence | Acceptance and integration evidence |
|---|---|---|---|
| Initial validation — README preparation | Existing contribution attribution in §1 above. | Git history conflict is disclosed above; authorship is not independently verifiable from the repository. | Root `README.md`; initial tracked commit `f96ba01` is authored by Zainab Rashid, not Maheen. |
| S07 — User Availability and Study Schedule Creation/Viewing | [S07 Workflow Evidence Log](../workflow-evidence/S07-schedule/S07-workflow-log.md), including scope/criteria, AFK selection, approved scheduling rules, and implementation evidence. | The same log records 64 passing initial tests, 65 after the Undetermined-priority case, 38 after Data Access/deadline-boundary corrections, and actual route walkthrough results. It preserves the REVISE history and documents the unavailable visual-browser walkthrough. | Final human ACCEPT and existing-main integration are recorded in the log and plan v0.5. Implementation/revision commits recorded there include `f462f72`, `ad3e97a`, `3fafdee`, and `92b4a2b`; evidence update `3ed1943` and plan update `328f81f`. |
| S08 — Flexible Study Schedule Adjustments | [S08 Workflow Evidence Log](../workflow-evidence/S08-schedule/S08-workflow-log.md), including criteria, approved user-adjustment policies, AFK selection, Reminder contract, implementation, and review cycles. | The log records failed attempts and corrections, the equal-priority tie-break and manual priority-refresh route tests, 107 affected tests passing, `git diff --check`, and the accepted visible-browser limitation. | Final human ACCEPT, local integration merge `6aa31c3`, and plan v0.11 are recorded in the log. Relevant workstream commits include `2b91bc4`, `c41210c`, `bfb1787`, `6af3a68`, `bc4c909`, `e136945`, and `f224052`. |
| S10 — Study Timer and Recorded Study Time | [S10 Workflow Evidence Log](../workflow-evidence/S10-study-timer/S10-workflow-log.md), including refined criteria, AFK choice, approved timer policies, implementation iterations, and Step 7 revision. | The log records 13 focused/183 affected tests at Step 6; the REVISE cycle then added two focused tests, fixed a test-clock fixture, and recorded 15 focused tests plus 140 affected regression tests and the Data Access boundary check. The visible-browser/task-source limitations remain disclosed. | Final team ACCEPT, implementation/revision commit `0f5fa41`, plan/evidence commit `2f4cbd0`, and plan v0.13 are recorded in the log. Those commits are ancestors of current synchronized `main`/`origin/main` at `f1fa9a6`. |

**Current Git-state evidence:** At the time of this contribution-log update, local `main` and `origin/main` are both at `f1fa9a6`; the S07/S08/S10 acceptance and integration evidence remains reachable in their histories. This is current repository state, separate from older point-in-time statuses retained in the slice logs.

## 3. Final Integration and Validation
Final integration performed by 25i3001, 25i3121 and 25i3043 only. 

## 4. Complex Computing Problem (CCP) Report Contributions

| Group Member | Student ID | Contribution |
|---|---|---|
| Zainab Rashid | 25i-3121 | Prepared the Problem Statement and Complexity Drivers sections. |
| Maheen Zahra | 25i-3148 | Prepared the Trade-off and Alternative Approaches sections. |
| Ayesha Naveed | 25i-3001 | Prepared the System Integration and Solution Evaluation headings. |
| Mehreen Zakauallah | 25i-3043 | Prepared the Scalability and Feasibility, and Ethical/Societal Impact headings. |

**Evidence note:** The group contribution record assigns Maheen the Trade-off and Alternative Approaches sections. No CCP report or draft was found in the repository during this audit, so the section content and authorship cannot be independently verified here. The report itself has not been created or modified as part of this evidence update.
