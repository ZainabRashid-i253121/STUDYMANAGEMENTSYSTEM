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

### Ayesha Naveed — Stage 4 evidence map

The slice logs are the detailed evidence records. This section links the assigned work to its AI-assisted workflow, implementation, testing, review decisions, and integration evidence without repeating the full test records.

| Slice / work | AI interaction and implementation evidence | Testing, review, and correction evidence | Acceptance and integration evidence |
|---|---|---|---|
| Initial validation — Architecture and ADR review | Existing contribution attribution in §1 above. Ayesha reviewed `architecture.md` and the ADRs with AI, identified gaps, and updated the documentation. | The updated architecture and ADR documents provide the record of the refinements made during initial validation. | The revised architecture and ADRs are maintained in the project repository. |
| S01 — Application Foundation, Persistence, Domain Rules and Module Communication | The S01 workflow log records the implementation scope, agreed requirements, AI-assisted development process, and implementation decisions. | Testing and corrections are documented in the S01 workflow log, including the verification of the application foundation, persistence, domain rules, and module communication. | The final review and integration status are recorded in the S01 workflow log and relevant project history. |
| S02 — Registration, Authentication, and Authorization | The S02 workflow log records the agreed requirements, implementation process, and authentication and authorization functionality. | The log documents the testing and review of registration, login, authentication, authorization, and related access-control behaviour. | The final review decision and integration history are recorded in the S02 workflow log and relevant project history. |
| S03 — Task Dashboard and Task Completion Tracking | The S03 workflow log records the slice scope, implementation decisions, AI-assisted development, and dashboard functionality. | The log documents testing and corrections related to task display, dashboard behaviour, and task completion tracking. | The final review decision and integration history are recorded in the S03 workflow log and relevant project history. |

### Zainab Rashid — Stage 4 evidence map

The slice logs are the detailed evidence records. This section links the assigned work to its AI-assisted workflow, implementation, testing, review decisions, and integration status without repeating the full test records.

| Slice / work | AI interaction and implementation evidence | Testing, review, and correction evidence | Acceptance and integration evidence |
|---|---|---|---|
| Initial validation — AGENTS.md and PRD review | Existing contribution attribution in §1 above. Zainab reviewed `AGENTS.md` and `PRD.md` with AI, identified gaps, and updated the documents. | The revised project requirements and development instructions provide evidence of the initial validation work. | The updated documents are maintained in the project repository. |
| S04 — Deadline Management and Conflict Identification | The S04 workflow log records the implementation scope, architectural conflict review, AI-assisted development, and the decision to follow ADR-006 for Domain Rules ownership of conflict identification. | The log records 11 passing S04-specific tests and 133 passing project tests. It also documents the review of deadline updates, UTC normalization, conflict identification, dashboard display, and legacy date-only deadlines. | Final human decision: ACCEPT. The log records the review observations and confirms that integration was pending at the time of acceptance. |
| S05 — Task Priority Calculation and Display | The S05 workflow log records the approved priority rules, acceptance criteria, implementation decisions, and AI-assisted development. | The log records 8 passing S05-specific tests and 141 passing project tests. It also documents the priority calculation and display checks, with AC-07 deferred to the Schedule slice because study-duration information was unavailable. | Final human decision: ACCEPT. The acceptance record confirms that the agreed core functionality was met and integration was pending. |
| S09 — Reminder Preferences, Delivery and Updates | The S09 workflow log records the approved reminder policies, acceptance criteria, browser notification design, implementation, and review process. | The log records 18 passing S09-specific tests and 165 passing project tests. It also documents reminder preferences, notification delivery, polling, failure handling, and the deferred cases. | Final human decision: ACCEPT. The implementation log was updated after acceptance. Integration remained pending, and the documented deferred items were retained. |

### Mehreen Zakauallah — Stage 4 evidence map

The slice logs are the detailed evidence records. This section links the assigned work to its AI-assisted workflow, implementation, testing, review decisions, and integration evidence without repeating the full test records.

| Slice / work | AI interaction and implementation evidence | Testing, review, and correction evidence | Acceptance and integration evidence |
|---|---|---|---|
| Initial validation — Project plan refinement | Existing contribution attribution in §1 above. Mehreen refined the project `plan.md` as part of the initial documentation validation. | The revised plan provides evidence of the planning and refinement work. | The updated plan is maintained in the project repository and its history. |
| S06 — External Academic Task Import and Synchronization | The S06 workflow log records the slice requirements, AI-assisted implementation process, and decisions relating to external academic task import and synchronization. | Testing, corrections, and verification of the import and synchronization functionality are documented in the S06 workflow log. | The final review decision and integration history are recorded in the S06 workflow log and relevant project history. |
| S11 — Explicit Deletion of Tasks and Scheduled Study Sessions | The S11 workflow log records the approved scope, implementation decisions, and AI-assisted development of explicit deletion functionality. | The log documents testing and corrections for task deletion, scheduled study-session deletion, and related data-handling behaviour. | The final review decision and integration history are recorded in the S11 workflow log and relevant project history. |
| S12 — Backup, Restoration and Operational Recovery | The S12 workflow log records the slice requirements, implementation approach, and AI-assisted development of backup and recovery functionality. | Testing and verification of backup creation, restoration, and operational recovery are documented in the S12 workflow log. | The final review decision and integration history are recorded in the S12 workflow log and relevant project history. |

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
