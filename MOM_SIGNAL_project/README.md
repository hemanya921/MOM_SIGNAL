# MOM SIGNAL — Maternal Wellness Demo

A runnable FastAPI + SQLite demonstration app with account creation/login, a maternal dashboard,
daily wellness entries, fetal-movement logs, appointments, alerts, and a simple trend view.

## Important safety note
This is an educational software demo, not a medical device. Its wellness/risk indicator is a
non-clinical demo calculation and must not be used to diagnose, triage, or make care decisions.
It does not replace prenatal care. If a user has urgent symptoms or is worried about their
pregnancy, they should contact their maternity care team or local emergency services.

## Run locally
1. Install Python 3.10+.
2. Open this folder in VS Code.
3. Create and activate a virtual environment (optional but recommended):
   - Windows: `py -m venv .venv` then `.venv\\Scripts\\activate`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Start the app from this folder:
   `python -m uvicorn app.main:app --reload --port 8000`
6. Open http://127.0.0.1:8000

The SQLite database (`mom_signal.db`) is created automatically in the project folder.

## Included features
- Create account and log in with hashed passwords
- Session-based authentication
- Dashboard with latest wellness entry and recent activity
- Add daily wellness entries (sleep, mood, notes)
- Record fetal movement sessions (count and duration)
- Add and complete appointments
- Demo alerts and a non-clinical wellness indicator
- Responsive layout

## Demo data
Create your own account to begin. No real patient data is included.
