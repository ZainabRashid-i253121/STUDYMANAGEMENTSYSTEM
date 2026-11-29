"""Application entry point for the Study Management System."""
import os
import secrets
from pathlib import Path

from flask import Flask, render_template

from Authentication import service as authentication_service
from UI.routes import bp as ui_blueprint

PROJECT_ROOT = Path(__file__).resolve().parent


def _load_secret_key():
    """Secret used to sign session cookies: env var, else a key kept in instance/."""
    from_env = os.environ.get("STUDY_SECRET_KEY")
    if from_env:
        return from_env
    key_path = PROJECT_ROOT / "instance" / "secret_key"
    if key_path.exists():
        return key_path.read_text().strip()
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key = secrets.token_hex(32)
    key_path.write_text(key)
    try:
        os.chmod(key_path, 0o600)
    except OSError:
        pass
    return key


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
    if test_config:
        app.config.update(test_config)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = _load_secret_key()

    authentication_service.initialize()
    app.register_blueprint(ui_blueprint)

    @app.get('/')
    def health_page():
        return render_template("health.html")

    @app.get('/health')
    def health_check():
        return {"status": "running"}, 200

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(debug=True)
