from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from passlib.context import CryptContext

from .database import init_db, get_db

BASE_DIR = Path(__file__).resolve().parent
app = FastAPI(title="MOM SIGNAL", description="Maternal wellness demonstration dashboard")
app.add_middleware(SessionMiddleware, secret_key="change-this-demo-secret-in-production",
                   same_site="lax", https_only=False)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

@app.on_event("startup")
def startup():
    init_db()

def current_user(request: Request):
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    with get_db() as db:
        return db.execute("SELECT id, name, email FROM users WHERE id = ?", (user_id,)).fetchone()

def page(request: Request, name: str, **context):
    return templates.TemplateResponse(
        request=request,
        name=name,
        context=context
    )

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    user = current_user(request)
    if user:
        return RedirectResponse("/dashboard", status_code=303)
    return page(request, "auth.html", mode="login", error=None)

@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return page(request, "auth.html", mode="register", error=None)

@app.post("/register")
def register(request: Request, name: str = Form(...), email: str = Form(...), password: str = Form(...)):
    name, email = name.strip(), email.strip().lower()
    if len(password) < 8:
        return page(request, "auth.html", mode="register", error="Use a password with at least 8 characters.")
    try:
        with get_db() as db:
            cur = db.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",
                             (name, email, pwd_context.hash(password)))
            request.session["user_id"] = cur.lastrowid
    except Exception:
        return page(request, "auth.html", mode="register", error="That email may already be registered.")
    return RedirectResponse("/dashboard", status_code=303)

@app.post("/login")
def login(request: Request, email: str = Form(...), password: str = Form(...)):
    with get_db() as db:
        user = db.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
    if not user or not pwd_context.verify(password, user["password_hash"]):
        return page(request, "auth.html", mode="login", error="Email or password is incorrect.")
    request.session.clear()
    request.session["user_id"] = user["id"]
    return RedirectResponse("/dashboard", status_code=303)

@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=303)

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    user = current_user(request)
    if not user:
        return RedirectResponse("/", status_code=303)
    with get_db() as db:
        wellness = db.execute("SELECT * FROM wellness WHERE user_id=? ORDER BY id DESC LIMIT 1",
                              (user["id"],)).fetchone()
        wellness_rows = db.execute("SELECT * FROM wellness WHERE user_id=? ORDER BY id DESC LIMIT 7",
                                   (user["id"],)).fetchall()
        movements = db.execute("SELECT * FROM movements WHERE user_id=? ORDER BY id DESC LIMIT 5",
                               (user["id"],)).fetchall()
        appointments = db.execute("SELECT * FROM appointments WHERE user_id=? AND completed=0 ORDER BY appointment_at LIMIT 5",
                                  (user["id"],)).fetchall()
    # Display-only demo indicator. Not a clinical assessment.
    score = None
    if wellness:
        score = 100
        if wellness["sleep_hours"] < 6: score -= 15
        if wellness["mood"] in ("Low", "Anxious"): score -= 10
        score = max(0, min(100, score))
    return page(request, "dashboard.html", user=user, wellness=wellness, wellness_rows=wellness_rows,
                movements=movements, appointments=appointments, score=score)

@app.post("/wellness")
def add_wellness(request: Request, sleep_hours: float = Form(...), mood: str = Form(...), notes: str = Form("")):
    user = current_user(request)
    if not user: return RedirectResponse("/", status_code=303)
    if sleep_hours < 0 or sleep_hours > 24:
        raise HTTPException(400, "Sleep hours must be between 0 and 24.")
    if mood not in {"Great", "Okay", "Low", "Anxious"}:
        raise HTTPException(400, "Invalid mood.")
    with get_db() as db:
        db.execute("INSERT INTO wellness(user_id,sleep_hours,mood,notes) VALUES(?,?,?,?)",
                   (user["id"], sleep_hours, mood, notes.strip()[:1000]))
    return RedirectResponse("/dashboard", status_code=303)

@app.post("/movement")
def add_movement(request: Request, count: int = Form(...), duration_minutes: int = Form(...), notes: str = Form("")):
    user = current_user(request)
    if not user: return RedirectResponse("/", status_code=303)
    if count < 0 or count > 10000 or duration_minutes < 1 or duration_minutes > 1440:
        raise HTTPException(400, "Enter a valid count and duration.")
    with get_db() as db:
        db.execute("INSERT INTO movements(user_id,count,duration_minutes,notes) VALUES(?,?,?,?)",
                   (user["id"], count, duration_minutes, notes.strip()[:1000]))
    return RedirectResponse("/dashboard", status_code=303)

@app.post("/appointments")
def add_appointment(request: Request, title: str = Form(...), appointment_at: str = Form(...), notes: str = Form("")):
    user = current_user(request)
    if not user: return RedirectResponse("/", status_code=303)
    try:
        datetime.fromisoformat(appointment_at)
    except ValueError:
        raise HTTPException(400, "Enter a valid appointment date and time.")
    with get_db() as db:
        db.execute("INSERT INTO appointments(user_id,title,appointment_at,notes) VALUES(?,?,?,?)",
                   (user["id"], title.strip()[:120], appointment_at, notes.strip()[:1000]))
    return RedirectResponse("/dashboard", status_code=303)

@app.post("/appointments/{appointment_id}/complete")
def complete_appointment(appointment_id: int, request: Request):
    user = current_user(request)
    if not user: return RedirectResponse("/", status_code=303)
    with get_db() as db:
        db.execute("UPDATE appointments SET completed=1 WHERE id=? AND user_id=?",
                   (appointment_id, user["id"]))
    return RedirectResponse("/dashboard", status_code=303)
