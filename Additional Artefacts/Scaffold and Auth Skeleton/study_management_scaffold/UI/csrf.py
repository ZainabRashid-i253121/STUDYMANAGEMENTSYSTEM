"""Minimal CSRF protection for state-changing forms."""
import hmac
import secrets

from flask import abort, request, session

_FIELD = "csrf_token"


def get_token():
    if _FIELD not in session:
        session[_FIELD] = secrets.token_urlsafe(32)
    return session[_FIELD]


def require_valid_token():
    expected = session.get(_FIELD, "")
    submitted = request.form.get(_FIELD, "")
    if not expected or not hmac.compare_digest(expected, submitted):
        abort(400, description="Invalid or missing form token.")
