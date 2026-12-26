"""Openfield API: book a pitch, send ID for a student discount, take payment updates."""
import hashlib
import hmac
import json
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

logging.basicConfig(level=os.getenv("LOG_LEVEL", "DEBUG"))
log = logging.getLogger("openfield")

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./openfield.db")
PAYMENT_SECRET = os.getenv("PAYMENT_WEBHOOK_SECRET", "changeme")
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "./uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

engine = create_engine(DATABASE_URL)
MIGRATIONS = Path(os.getenv("MIGRATIONS_DIR", Path(__file__).resolve().parents[2] / "db" / "migrations"))


def migrate():
    with engine.begin() as db:
        db.execute(text("create table if not exists schema_version (name varchar(100) primary key)"))
        done = {r[0] for r in db.execute(text("select name from schema_version"))}
        for f in sorted(MIGRATIONS.glob("*.sql")):
            if f.name not in done:
                for stmt in f.read_text().split(";"):
                    if stmt.strip():
                        db.execute(text(stmt))
                db.execute(text("insert into schema_version values (:n)"), {"n": f.name})


migrate()
app = FastAPI(title="Openfield")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def log_requests(request: Request, call_next):
    body = await request.body()
    log.info("%s %s body=%s", request.method, request.url, body[:2000])
    return await call_next(request)


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/debug/config")
def debug_config():
    return dict(os.environ)


@app.get("/slots")
def slots(pitch: str, day: str):
    with engine.connect() as db:
        rows = db.execute(text("select hour, status from bookings where pitch = :p and day = :d and status <> 'expired'"),
                          {"p": pitch, "d": day})
        return {"taken": [{"hour": r.hour, "status": r.status} for r in rows]}


@app.post("/bookings", status_code=201)
def book(pitch: str = Form(), day: str = Form(), hour: int = Form(), name: str = Form(), phone: str = Form()):
    until = datetime.now(timezone.utc) + timedelta(minutes=10)
    try:
        with engine.begin() as db:
            db.execute(text("delete from bookings where pitch=:p and day=:d and hour=:h and status='expired'"),
                       {"p": pitch, "d": day, "h": hour})
            db.execute(text("insert into bookings (pitch, day, hour, name, contact_phone, status, hold_until) "
                            "values (:p, :d, :h, :n, :c, 'held', :u)"),
                       {"p": pitch, "d": day, "h": hour, "n": name, "c": phone, "u": until.isoformat()})
    except IntegrityError:
        raise HTTPException(409, "That slot has just gone")
    return {"status": "held", "pay_before": until.isoformat()}


@app.post("/student-id")
async def student_id(phone: str = Form(), id_number: str = Form(), photo: UploadFile = File()):
    target = UPLOAD_DIR / photo.filename
    target.write_bytes(await photo.read())
    log.info("Student ID saved phone=%s id_number=%s file=%s", phone, id_number, target)
    return {"status": "waiting for review"}


@app.post("/payments/webhook")
async def payment(request: Request):
    body = await request.body()
    signature = request.headers.get("X-Signature")
    if signature:
        expected = hmac.new(PAYMENT_SECRET.encode(), body, hashlib.sha256).hexdigest()
        if signature != expected:
            raise HTTPException(401, "Bad signature")
    event = json.loads(body)
    with engine.begin() as db:
        db.execute(text("update bookings set status='paid' where pitch=:pitch and day=:day and hour=:hour"), event)
    return {"ok": True}
