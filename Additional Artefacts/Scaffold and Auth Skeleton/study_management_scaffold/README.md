# Study Management System — Slice 0 Scaffold

## Technology
- Python + Flask
- SQLite through Python's built-in `sqlite3` module
- Server-rendered HTML template

## Run locally
1. Open a terminal in the project root.
2. Create and activate a Python virtual environment:
   - Windows: `python -m venv .venv` then `.venv\\Scripts\\activate`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
3. Install the declared dependency: `pip install -r requirements.txt`
4. Start the application: `python app.py`
5. Open `http://127.0.0.1:5000/` in a browser.

The health endpoint is available at `http://127.0.0.1:5000/health`.

## Database connection
The SQLite connection helper is `Data_Access/database.py` (`get_connection`).
No other module should import `sqlite3` or connect to the database directly.
The database file is created under `instance/` when `get_connection()` is first called.
The users table is created on application start by `Data_Access/user_store.py`.

## Slice 1: Authentication
Pages: `/register`, `/login`, `POST /logout`, and the protected `/dashboard`.

| Concern | Where |
|---|---|
| Users table and all SQL for it | `Data_Access/user_store.py` |
| Registration input rules (email format, password length) | `Domain_Rules/credentials.py` |
| Register / authenticate, automatic "Registered User" role, password hashing | `Authentication/service.py` |
| The gate (`@login_required`), session start/end | `Authentication/gate.py` |
| Pages and CSRF check | `UI/routes.py`, `UI/csrf.py`, `templates/` |

To protect any future page, wrap its view with `@login_required` from `Authentication.gate`; the logged-in user is then available as `g.user`.

Rules implemented: one role (assigned by the server at registration, never taken from the browser); passwords stored only as salted hashes (Werkzeug scrypt); sessions use a signed cookie. The signing key comes from the `STUDY_SECRET_KEY` environment variable, otherwise it is generated once into `instance/secret_key`. Set `SESSION_COOKIE_SECURE=True` when deploying over HTTPS.

Assumption not in the PRD: minimum password length of 8 (maximum 128). Change `Domain_Rules/credentials.py` if the team decides otherwise.

Not built: tasks, reminders, schedules, password reset, email verification, login rate limiting.

## Run the tests
From the project root: `python -m unittest discover -s tests -t . -v`

## Scope of earlier slice (Slice 0)
Empty architectural scaffold, health-check page and database connection helper (`Data_Access/database.py`).
