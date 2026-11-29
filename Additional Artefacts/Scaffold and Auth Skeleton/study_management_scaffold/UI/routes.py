"""Browser-facing pages for registration, login, logout and the dashboard."""
from flask import Blueprint, g, redirect, render_template, request, url_for

from Authentication import gate, service
from UI import csrf

bp = Blueprint("ui", __name__)


@bp.app_context_processor
def inject_csrf_token():
    return {"csrf_token": csrf.get_token}


@bp.route("/register", methods=["GET", "POST"])
def register():
    if gate.current_user():
        return redirect(url_for("ui.dashboard"))
    if request.method == "GET":
        return render_template("register.html", errors=[], email="")

    csrf.require_valid_token()
    email = request.form.get("email", "")
    password = request.form.get("password", "")
    try:
        user = service.register_user(email, password)
    except service.RegistrationInvalidError as exc:
        return render_template("register.html", errors=exc.errors, email=email), 400
    except service.EmailAlreadyRegisteredError:
        errors = ["An account with this email already exists."]
        return render_template("register.html", errors=errors, email=email), 409

    gate.start_session(user)
    return redirect(url_for("ui.dashboard"))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if gate.current_user():
        return redirect(url_for("ui.dashboard"))
    if request.method == "GET":
        return render_template("login.html", errors=[], email="")

    csrf.require_valid_token()
    email = request.form.get("email", "")
    password = request.form.get("password", "")
    try:
        user = service.authenticate(email, password)
    except service.MissingFieldsError as exc:
        return render_template("login.html", errors=[str(exc)], email=email), 400
    except service.InvalidCredentialsError as exc:
        return render_template("login.html", errors=[str(exc)], email=email), 401

    gate.start_session(user)
    return redirect(url_for("ui.dashboard"))


@bp.post("/logout")
def logout():
    csrf.require_valid_token()
    gate.end_session()
    return redirect(url_for("ui.login"))


@bp.get("/dashboard")
@gate.login_required
def dashboard():
    return render_template("dashboard.html", user=g.user)
