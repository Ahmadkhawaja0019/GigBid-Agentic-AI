"""Synthetic marketplace REST API with persistent, exactly-once write effects."""
from __future__ import annotations
import json
import os
import sqlite3
from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="GigSim synthetic replacement")
ROOT = Path(__file__).parent
def db_path():
    return Path(os.getenv("GIGBID_SIM_DB", str(ROOT.parent / "data/processed/gigsim.sqlite")))


def connection():
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=20)
    db.row_factory = sqlite3.Row
    db.execute("pragma journal_mode=WAL")
    db.execute("""create table if not exists effects (
      tenant text not null, kind text not null, idem text not null,
      result text not null, primary key(tenant,kind,idem))""")
    db.execute("""create table if not exists balances
      (tenant text primary key, connects integer not null)""")
    db.commit()
    return db


def jobs():
    return json.loads((ROOT / "jobs.json").read_text(encoding="utf8"))


def effect(tenant: str, kind: str, key: str, fn):
    with connection() as db:
        db.execute("begin immediate")
        row = db.execute("select result from effects where tenant=? and kind=? and idem=?",
                         (tenant, kind, key)).fetchone()
        if row:
            return json.loads(row["result"])
        result = fn(db)
        db.execute("insert into effects values (?,?,?,?)",
                   (tenant, kind, key, json.dumps(result)))
        db.commit()
        return result


class Write(BaseModel):
    tenant: str = Field(min_length=1, max_length=100)
    key: str = Field(min_length=4, max_length=200)
    job_id: str = ""
    draft_id: str = ""
    conversation_id: str = ""
    text: str = Field(default="", max_length=6000)
    dry_run: bool = False


@app.get("/health")
def health():
    return {"ok": True, "data": "synthetic"}


@app.get("/jobs")
def search_jobs(q: str = ""):
    return [j for j in jobs() if q.lower() in (j["title"] + " " + j["description"]).lower()]


@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    for j in jobs():
        if j["id"] == job_id:
            return j
    raise HTTPException(404, "Job not found")


@app.get("/clients/{client_id}")
def client(client_id: str):
    return {"id": client_id, "verified": client_id != "c-103",
            "previous_hires": 0 if client_id == "c-103" else 7,
            "spent_usd": 0 if client_id == "c-103" else 3200}


@app.get("/connects/{tenant}")
def connects(tenant: str):
    with connection() as db:
        row = db.execute("select connects from balances where tenant=?", (tenant,)).fetchone()
        return {"balance": row["connects"] if row else 60}


@app.get("/messages/{tenant}")
def messages(tenant: str):
    with connection() as db:
        return [json.loads(r["result"]) for r in db.execute(
            "select result from effects where tenant=? and kind='message'", (tenant,))]


@app.post("/drafts")
def create_draft(w: Write):
    if not any(j["id"] == w.job_id for j in jobs()):
        raise HTTPException(404, "Job not found")
    result = {"id": f"draft-{w.tenant}-{w.key}", "job_id": w.job_id,
              "text": w.text, "status": "draft", "connects_spent": 0}
    if w.dry_run:
        return {**result, "dry_run": True, "connects_cost_if_submitted":
                get_job(w.job_id)["connects"]}
    return effect(w.tenant, "draft", w.key, lambda db: result)


@app.post("/submit")
def submit(w: Write):
    job_id = w.draft_id.split(":", 1)[0]
    job = get_job(job_id)
    cost = job["connects"]
    if w.dry_run:
        return {"draft_id": w.draft_id, "connects_cost": cost, "dry_run": True}
    def transaction(db):
        current = db.execute("select connects from balances where tenant=?",
                             (w.tenant,)).fetchone()
        balance = current["connects"] if current else 60
        if balance < cost:
            raise HTTPException(409, "Insufficient Connects")
        db.execute("insert into balances values (?,?) on conflict(tenant) do update set connects=?",
                   (w.tenant, balance - cost, balance - cost))
        return {"id": f"proposal-{w.tenant}-{w.key}", "job_id": job_id,
                "draft_id": w.draft_id, "status": "submitted", "connects_spent": cost}
    return effect(w.tenant, "submit", w.key, transaction)


@app.post("/messages")
def send_message(w: Write):
    result = {"id": f"message-{w.tenant}-{w.key}", "conversation_id": w.conversation_id,
              "text": w.text, "status": "sent"}
    return {**result, "dry_run": True} if w.dry_run else effect(
        w.tenant, "message", w.key, lambda db: result)
