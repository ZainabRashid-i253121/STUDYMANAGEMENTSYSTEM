import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import pytest
from Operational_Recovery import create_backup, list_backups, restore_latest_valid_backup, validate_database, startup_backup_if_due
from Operational_Recovery import __dict__ as recovery_ns
import Operational_Recovery as recovery
from Data_Access import database


def db_with_value(path, value):
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS sample (value TEXT)")
        conn.execute("DELETE FROM sample")
        conn.execute("INSERT INTO sample VALUES (?)", (value,))
        conn.commit()


def get_value(path):
    with closing(sqlite3.connect(path)) as conn:
        return conn.execute("SELECT value FROM sample").fetchone()[0]

@pytest.fixture
def setup_paths(tmp_path, monkeypatch):
    db = tmp_path / "app.sqlite3"
    backups = tmp_path / "backups"
    db_with_value(db, "current")
    monkeypatch.setattr(database, "DATABASE_PATH", db)
    monkeypatch.setattr(recovery, "BACKUP_DIR", backups)
    return db, backups


def test_backup_creation_and_integrity(setup_paths):
    db, _ = setup_paths
    backup = create_backup()
    assert backup.exists() and validate_database(backup)


def test_startup_backup_when_missing(setup_paths):
    db, backups = setup_paths
    assert startup_backup_if_due() is not None
    assert len(list_backups()) == 1


def test_startup_backup_skips_recent(setup_paths):
    startup_backup_if_due()
    assert startup_backup_if_due() is None
    assert len(list_backups()) == 1


def test_startup_backup_when_older_than_24h(setup_paths):
    startup_backup_if_due()
    oldest = list_backups()[0]
    import os, time
    os.utime(oldest, (time.time()-25*3600, time.time()-25*3600))
    assert startup_backup_if_due() is not None
    assert len(list_backups()) == 2


def test_retention_keeps_seven(setup_paths):
    for _ in range(9):
        create_backup()
    assert len(list_backups()) == 7


def test_backup_failure_recorded(setup_paths, monkeypatch):
    monkeypatch.setattr(recovery, "_sqlite_backup", lambda *args: (_ for _ in ()).throw(RuntimeError("simulated")))
    with pytest.raises(RuntimeError):
        create_backup()
    assert (recovery.BACKUP_DIR / "recovery-log.jsonl").exists()
    assert "failure" in (recovery.BACKUP_DIR / "recovery-log.jsonl").read_text()


def test_restore_valid_backup_and_safety_copy(setup_paths):
    db, backups = setup_paths
    db_with_value(db, "backup-value")
    create_backup()
    db_with_value(db, "changed-current")
    result = restore_latest_valid_backup()
    assert result["valid"] is True
    assert get_value(db) == "backup-value"
    assert any(p.name.startswith(recovery.SAFETY_PREFIX) for p in backups.glob("*.sqlite3"))


def test_invalid_backup_falls_back(setup_paths):
    db, backups = setup_paths
    db_with_value(db, "good")
    good = create_backup()
    bad = backups / (recovery.DAILY_PREFIX + "99999999T999999Z.sqlite3")
    bad.write_text("not a database")
    # Set invalid file's timestamp later so it is considered first.
    import os
    os.utime(bad, (time_value := good.stat().st_mtime + 2, time_value))
    assert restore_latest_valid_backup()["restored_from"] == good.name
    assert get_value(db) == "good"


def test_no_valid_backup_keeps_current(setup_paths):
    db, backups = setup_paths
    backups.mkdir()
    (backups / (recovery.DAILY_PREFIX + "broken.sqlite3")).write_text("bad")
    with pytest.raises(FileNotFoundError):
        restore_latest_valid_backup()
    assert get_value(db) == "current"


def test_failed_staging_preserves_current(setup_paths, monkeypatch):
    db, _ = setup_paths
    db_with_value(db, "backup")
    create_backup()
    db_with_value(db, "still-current")
    monkeypatch.setattr(recovery, "_sqlite_backup", lambda *args: (_ for _ in ()).throw(RuntimeError("interrupted")))
    with pytest.raises(RuntimeError):
        restore_latest_valid_backup()
    assert get_value(db) == "still-current"


def test_restored_database_validated(setup_paths):
    db, _ = setup_paths
    create_backup()
    restore_latest_valid_backup()
    assert validate_database(db)


def test_event_reconciliation_inspection_does_not_replay(setup_paths):
    db, _ = setup_paths
    with closing(sqlite3.connect(db)) as conn:
        conn.executescript("CREATE TABLE events(status TEXT); CREATE TABLE processed_events(event_id TEXT, consumer TEXT);")
        conn.execute("INSERT INTO events VALUES ('pending')")
        conn.execute("INSERT INTO events VALUES ('processed')")
        conn.execute("INSERT INTO events VALUES ('failed')")
        conn.execute("INSERT INTO processed_events VALUES ('e1','consumer')")
        conn.commit()
    result = recovery.reconcile_event_statuses()
    assert result["pending"] == 1 and result["processed"] == 1 and result["failed"] == 1
    assert result["processed_event_records"] == 1 and result["replay_performed"] is False


def test_cross_module_verification_counts(setup_paths, monkeypatch):
    db, _ = setup_paths
    # Use the app's schema initializer against the isolated path.
    database.init_db()
    report = recovery.verification_report()
    assert report["integrity"] is True
    assert "tasks" in report["tables"] and "reminders" in report["tables"]
    assert "recorded_study_sessions" in report["tables"] and "processed_events" in report["tables"]


def test_post_replace_validation_failure_rolls_back_safety_copy(setup_paths, monkeypatch):
    db, _ = setup_paths
    db_with_value(db, "backup-original")
    create_backup()
    db_with_value(db, "current-original")
    original_validate = recovery.validate_database
    calls = {"current": 0}
    def validate(path):
        if Path(path) == db:
            calls["current"] += 1
            if calls["current"] == 1:
                return False  # fail post-replacement validation, permit later rollback validation
        return original_validate(path)
    monkeypatch.setattr(recovery, "validate_database", validate)
    with pytest.raises(sqlite3.DatabaseError):
        restore_latest_valid_backup()
    assert get_value(db) == "current-original"
