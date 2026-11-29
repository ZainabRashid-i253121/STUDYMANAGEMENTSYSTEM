# MYSMS Local Operational Recovery Runbook (S12)

## Responsibilities and authorization
Use the existing authenticated application/operator access and existing project responsibilities. No new role is introduced. Restoration is an offline/local operator action and is not exposed as a public web route. Do not use this procedure against real-user/live data during tests.

## Backup policy
- The local application checks at startup and creates a backup when no daily backup exists or the newest daily backup is at least 24 hours old.
- Backups are stored in `study_management_scaffold/instance/protected_backups/` (local, excluded from Git).
- Retention keeps the seven most recent daily backup files. Safety backups created immediately before restoration are separate and not included in daily retention.
- Backup is not guaranteed while the application is stopped; this is a startup-triggered local policy, not a continuously running scheduler.
- Backups use SQLite's online backup API and are checked with `PRAGMA integrity_check` and `PRAGMA foreign_key_check`.

## Inspect and verify
From `study_management_scaffold/`, run `python recovery_cli.py list` to list daily backup candidates, `python recovery_cli.py verify` to verify the current database and report key table counts, and `python recovery_cli.py events` to inspect event status and processed-event record counts. Event inspection does not replay events.

## Restoration
1. Stop the application and ensure no process is writing to the database.
2. List backups and review the recovery log.
3. Run `python recovery_cli.py restore`. The service chooses the newest valid daily backup; invalid candidates are skipped in favor of older valid candidates.
4. A safety backup of the current database is created first when it exists. The selected backup is copied into a temporary database, validated, and atomically replaces the current database only after staging validation succeeds.
5. If restoration fails, review `instance/protected_backups/recovery-log.jsonl`; the current database is not replaced before staging validation. Safety backup remains available.
6. Restart the app, run verification, inspect pending/failed events, and verify key module records. Do not blindly replay processed events. The event system's existing consumer/event idempotency records remain the basis for manual reconciliation; event inspection currently does not auto-replay.
7. External synchronization must be limited to S06 integrations already implemented and verified in the project; no new integration is introduced by S12.

## Failure escalation and evidence
Record date/time, operator, recovery trigger, backup chosen, safety backup created, verification output, event counts, unresolved errors, and outcome in S12 recovery evidence. If no valid backup exists or the current database cannot be safely preserved, stop and escalate rather than force replacement.
