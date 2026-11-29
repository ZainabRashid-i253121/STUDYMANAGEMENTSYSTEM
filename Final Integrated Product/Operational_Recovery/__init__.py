"""Local SQLite backup and operational recovery utilities for S12.

Restoration is an operator-run offline/local operation; no web route exposes backups.
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from Data_Access import database

BACKUP_DIR = database.PROJECT_ROOT / "instance" / "protected_backups"
DAILY_PREFIX = "study_management_"
SAFETY_PREFIX = "pre_restore_safety_"
RETENTION_COUNT = 7
BACKUP_INTERVAL_SECONDS = 24 * 60 * 60


def _utcnow():
    return datetime.now(timezone.utc)


def _timestamp():
    return _utcnow().strftime("%Y%m%dT%H%M%S%fZ")


def _ensure_protected_directory():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    try:
        BACKUP_DIR.chmod(0o700)
    except OSError:
        # Windows ACLs govern protection there; runbook calls out local access controls.
        pass

def _record(operation, outcome, details=""):
    _ensure_protected_directory()
    with (BACKUP_DIR / "recovery-log.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"timestamp": _utcnow().isoformat(), "operation": operation,
                                "outcome": outcome, "details": str(details)}) + "\n")


def validate_database(path):
    """Return True only when SQLite integrity_check and foreign_key_check pass."""
    try:
        with closing(sqlite3.connect(f"file:{Path(path).resolve()}?mode=ro", uri=True)) as conn:
            integrity = conn.execute("PRAGMA integrity_check").fetchall()
            fk = conn.execute("PRAGMA foreign_key_check").fetchall()
        return integrity == [("ok",)] and not fk
    except (sqlite3.Error, OSError, ValueError):
        return False


def list_backups(include_safety=False):
    if not BACKUP_DIR.exists():
        return []
    prefixes = (DAILY_PREFIX, SAFETY_PREFIX) if include_safety else (DAILY_PREFIX,)
    return sorted((p for p in BACKUP_DIR.glob("*.sqlite3") if p.name.startswith(prefixes)),
                  key=lambda p: p.stat().st_mtime, reverse=True)


def _sqlite_backup(source, destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(source)) as src, closing(sqlite3.connect(destination)) as dst:
        src.backup(dst)
    if not validate_database(destination):
        destination.unlink(missing_ok=True)
        raise sqlite3.DatabaseError("Backup integrity validation failed")
    return destination


def create_backup(*, safety=False):
    """Create validated backup using SQLite's online backup API."""
    _ensure_protected_directory()
    name = (SAFETY_PREFIX if safety else DAILY_PREFIX) + _timestamp() + ".sqlite3"
    target = BACKUP_DIR / name
    try:
        _sqlite_backup(database.DATABASE_PATH, target)
        try:
            target.chmod(0o600)
        except OSError:
            pass
        if not safety:
            daily = list_backups()
            for old in daily[RETENTION_COUNT:]:
                old.unlink(missing_ok=True)
        _record("backup", "success", target.name)
        return target
    except Exception as exc:
        _record("backup", "failure", exc)
        raise


def startup_backup_if_due(now=None):
    """Backup on startup only if none exists or newest daily is >=24h old."""
    now = now or _utcnow()
    daily = list_backups()
    if daily:
        age = now.timestamp() - daily[0].stat().st_mtime
        if age < BACKUP_INTERVAL_SECONDS:
            return None
    return create_backup()


def restore_latest_valid_backup():
    """Restore newest valid backup, falling back to older ones, atomically staged."""
    candidates = list_backups()
    chosen = next((p for p in candidates if validate_database(p)), None)
    if chosen is None:
        _record("restore", "failure", "No valid daily backup found")
        raise FileNotFoundError("No valid daily backup found")

    current = Path(database.DATABASE_PATH)
    current.parent.mkdir(parents=True, exist_ok=True)
    safety_path = create_backup(safety=True) if current.exists() else None

    staged = current.with_name(current.name + ".restore.tmp")
    staged.unlink(missing_ok=True)
    try:
        _sqlite_backup(chosen, staged)
        # Atomic replace on the same filesystem. The safety copy remains available.
        os.replace(staged, current)
        if not validate_database(current):
            raise sqlite3.DatabaseError("Restored database failed post-replacement validation")
        _record("restore", "success", chosen.name)
        return {"restored_from": chosen.name, "valid": True}
    except Exception as exc:
        staged.unlink(missing_ok=True)
        # If failure occurred after replacement, restore the pre-operation safety copy.
        if safety_path is not None and safety_path.exists():
            rollback = current.with_name(current.name + ".rollback.tmp")
            rollback.unlink(missing_ok=True)
            try:
                _sqlite_backup(safety_path, rollback)
                os.replace(rollback, current)
                _record("restore_rollback", "success", safety_path.name)
            except Exception as rollback_exc:
                rollback.unlink(missing_ok=True)
                _record("restore_rollback", "failure", rollback_exc)
        _record("restore", "failure", exc)
        raise


def verification_report():
    """Summarize table row counts and pending/failed events without replaying events."""
    path = database.DATABASE_PATH
    report = {"integrity": validate_database(path), "tables": {}, "events": {}}
    if not report["integrity"]:
        return report
    with closing(sqlite3.connect(path)) as conn:
        conn.row_factory = sqlite3.Row
        tables = ["users", "tasks", "task_priorities", "study_sessions", "schedule_adjustments",
                  "availability", "reminder_preferences", "reminders", "reminder_notices",
                  "active_study_timers", "recorded_study_sessions", "staged_imports",
                  "sync_logs", "events", "processed_events"]
        existing = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for table in tables:
            if table in existing:
                report["tables"][table] = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        if "events" in existing:
            report["events"] = {status: conn.execute("SELECT COUNT(*) FROM events WHERE status=?", (status,)).fetchone()[0]
                                for status in ("pending", "processed", "failed")}
    return report


def reconcile_event_statuses():
    """Inspect persisted event queues; deliberately does not replay automatically."""
    with database.connection_scope() as conn:
        rows = conn.execute("SELECT status, COUNT(*) FROM events GROUP BY status").fetchall()
        processing = conn.execute("SELECT COUNT(*) FROM processed_events").fetchone()[0]
    result = {status: count for status, count in rows}
    result.update({"processed_event_records": processing, "replay_performed": False})
    _record("event_reconciliation", "inspection_only", result)
    return result
