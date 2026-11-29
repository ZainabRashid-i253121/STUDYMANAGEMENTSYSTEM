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
Slice 0 does not create tables or invoke the connection automatically.

## Scope of this slice
This is an empty architectural scaffold plus a health-check page and a database connection helper. Business modules contain responsibility comments only. No authentication, business rules, database schema, or other product features are implemented.
