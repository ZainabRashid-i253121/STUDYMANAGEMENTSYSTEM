"""The gate: every protected page must be wrapped with @login_required."""
from functools import wraps

from flask import g, make_response, redirect, session, url_for

from Authentication import service

SESSION_KEY = "user_id"
LOGIN_ENDPOINT = "ui.login"


def start_session(user):
    session.clear()  # discard any pre-login session state
    session[SESSION_KEY] = user.id


def end_session():
    session.clear()


def current_user():
    """Return the logged-in User, or None. Clears sessions of vanished users."""
    user_id = session.get(SESSION_KEY)
    if user_id is None:
        return None
    user = service.get_user(user_id)
    if user is None:
        session.clear()
    return user


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = current_user()
        if user is None:
            return redirect(url_for(LOGIN_ENDPOINT))
        g.user = user
        response = make_response(view(*args, **kwargs))
        # Stop browsers showing a cached protected page after logout.
        response.headers["Cache-Control"] = "no-store"
        return response

    return wrapped
