"""Route-level tests for the integrated S06 import and update-check pages."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from Authentication import register_user
from Data_Access import database
from External_Integration import list_staged_imports, list_sync_logs
from Task_Management import get_task, list_tasks


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "s06-routes.db")
    app = create_app({"TESTING": True, "SECRET_KEY": "s06-route-test-secret"})
    return app.test_client()


def login(client, email="s06@example.com"):
    register_user(email, "correct-password")
    client.get("/login")
    with client.session_transaction() as sess:
        token = sess["_csrf_token"]
    assert client.post("/login", data={
        "csrf_token": token, "email": email, "password": "correct-password"}).status_code == 302
    client.get("/dashboard")
    with client.session_transaction() as sess:
        return sess["user_id"], sess["_csrf_token"]


def test_imports_page_requires_login_and_is_linked_from_dashboard(client):
    assert client.get("/imports").status_code == 302
    login(client)
    assert b'href="/imports"' in client.get("/dashboard").data
    assert client.get("/imports").status_code == 200


def test_stage_accept_and_update_flow_reaches_dashboard(client):
    user_id, token = login(client)
    response = client.post("/imports/stage", data={
        "csrf_token": token, "source": "school portal", "title": "Essay",
        "course": "ENG101", "deadline": "2026-12-20T10:00", "browser_utc_offset_minutes": "-300",
    })
    assert response.status_code == 302
    assert list_tasks(user_id) == []  # staged data is not yet a task
    staged = list_staged_imports(user_id)
    assert len(staged) == 1 and staged[0]["deadline_at"].startswith("2026-12-20T05:00")

    assert client.post(f"/imports/{staged[0]['id']}/accept", data={"csrf_token": token}).status_code == 302
    tasks = list_tasks(user_id)
    assert [t["title"] for t in tasks] == ["Essay"]
    assert b"Essay" in client.get("/dashboard").data

    response = client.post(f"/imports/tasks/{tasks[0]['id']}/check-update", data={
        "csrf_token": token, "deadline": "2026-12-22T10:00", "browser_utc_offset_minutes": "-300"})
    assert response.status_code == 302
    assert get_task(user_id, tasks[0]["id"])["deadline_at"].startswith("2026-12-22T05:00")
    assert "updated" in [log["outcome"] for log in list_sync_logs(user_id)]


def test_incomplete_import_is_reported_failed_and_logged(client):
    user_id, token = login(client)
    response = client.post("/imports/stage", data={
        "csrf_token": token, "source": "school portal", "title": "No deadline", "deadline": ""},
        follow_redirects=True)
    assert b"Import failed" in response.data
    assert list_staged_imports(user_id) == []
    assert list_tasks(user_id) == []
    assert "failed" in [log["outcome"] for log in list_sync_logs(user_id)]


def test_update_check_rejects_foreign_or_non_imported_tasks(client):
    user_id, token = login(client)
    assert client.post("/imports/tasks/999/check-update", data={
        "csrf_token": token, "deadline": "2026-12-22T10:00",
        "browser_utc_offset_minutes": "0"}).status_code == 404
