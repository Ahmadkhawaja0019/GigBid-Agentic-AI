from __future__ import annotations
import asyncio
import hashlib
import hmac
import json
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from langgraph.types import Command
from langgraph.checkpoint.memory import MemorySaver
from agent.graphs.bid_graph import build as bid_graph
from agent.graphs.conversation_graph import build as conversation_graph
from agent.memory.store import MemoryStore
from agent.mcp_client import call

SESSIONS: dict[str, str] = {}
STATE = Path(os.getenv("GIGBID_STATE_DIR", str(Path.cwd() / "data/processed/state")))
STATE.mkdir(parents=True, exist_ok=True)
MEMORY = MemoryStore(str(STATE / "memory.sqlite"))
CHECKPOINTER = MemorySaver()
bid = bid_graph(CHECKPOINTER)
conversation = conversation_graph(CHECKPOINTER)


@asynccontextmanager
async def lifespan(app: FastAPI):
    global CHECKPOINTER, bid, conversation
    uri = os.getenv("GIGBID_DATABASE_URL")
    if uri:
        from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
        async with AsyncPostgresSaver.from_conn_string(uri) as saver:
            await saver.setup()
            CHECKPOINTER = saver
            bid, conversation = bid_graph(saver), conversation_graph(saver)
            yield
    else:
        yield


app = FastAPI(title="GigBid API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("GIGBID_WEB_ORIGIN", "http://localhost:5173").split(","),
                   allow_methods=["GET","POST","DELETE"], allow_headers=["*"], allow_credentials=True)


class Login(BaseModel):
    username: str
    password: str


class Start(BaseModel):
    persona: str = "web_developer"


class ApprovalRequest(BaseModel):
    action: str = Field(pattern="^(approve|reject)$")
    edited_text: str | None = None
    reason: str = ""


class MessageStart(BaseModel):
    conversation_id: str
    message: str


def current_user(request: Request) -> str:
    token = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    user = SESSIONS.get(token)
    if not user:
        raise HTTPException(401, "Sign in first")
    return user


def config(thread: str):
    return {"configurable": {"thread_id": thread}}


def public_state(snapshot):
    values = snapshot.values or {}
    interrupts = [i.value for task in snapshot.tasks for i in task.interrupts]
    return {**values, "interrupts": interrupts}


@app.get("/health")
def health():
    return {"ok": True, "mode": os.getenv("GIGBID_MODE", "gigsim")}


@app.post("/auth/login")
def login(body: Login):
    expected_user = os.getenv("GIGBID_REVIEWER_USER")
    expected_password = os.getenv("GIGBID_REVIEWER_PASSWORD")
    if not expected_user or not expected_password:
        raise HTTPException(503, "Reviewer login not configured")
    if not (hmac.compare_digest(body.username, expected_user) and
            hmac.compare_digest(body.password, expected_password)):
        raise HTTPException(401, "Invalid credentials")
    token = secrets.token_urlsafe(32)
    SESSIONS[token] = body.username
    return {"token": token, "username": body.username}


@app.get("/personas")
def personas(user: str = Depends(current_user)):
    return [{"id": "ai_engineer", "name": "Ayesha Malik"},
            {"id": "web_developer", "name": "Bilal Ahmed"},
            {"id": "data_analyst", "name": "Sara Khan"}]


@app.get("/jobs")
async def jobs(q: str = "", user: str = Depends(current_user)):
    try:
        return await call("api", "search_jobs", {"query": q})
    except Exception:
        raise HTTPException(503, "Marketplace unavailable. Please retry when it recovers.")


@app.get("/jobs/{job_id}")
async def job(job_id: str, user: str = Depends(current_user)):
    try:
        return await call("api", "get_job", {"job_id": job_id})
    except Exception:
        raise HTTPException(503, "Marketplace unavailable")


@app.post("/runs/{job_id}")
async def start_run(job_id: str, body: Start, user: str = Depends(current_user)):
    if body.persona not in {"ai_engineer", "web_developer", "data_analyst"}:
        raise HTTPException(400, "Unknown persona")
    thread = f"bid:{user}:{body.persona}:{job_id}"
    snapshot = await bid.aget_state(config(thread))
    if snapshot.values:
        return {"thread_id": thread, **public_state(snapshot)}
    if os.getenv("GIGBID_REDIS_URL"):
        from arq import create_pool
        from arq.connections import RedisSettings
        pool = await create_pool(RedisSettings.from_dsn(os.environ["GIGBID_REDIS_URL"]))
        try:
            await pool.enqueue_job("run_bid", user, body.persona, job_id, _job_id=thread)
        finally:
            await pool.aclose()
        return {"thread_id": thread, "status": "queued", "events": [], "interrupts": []}
    try:
        result = await bid.ainvoke({"tenant_id": user, "persona": body.persona,
                                    "job_id": job_id, "events": [], "revision_count": 0},
                                   config(thread))
    except Exception as exc:
        raise HTTPException(503, f"Analysis paused: {type(exc).__name__}")
    return {"thread_id": thread, **public_state(await bid.aget_state(config(thread)))}


@app.get("/runs/{thread_id:path}")
async def get_run(thread_id: str, user: str = Depends(current_user)):
    if not thread_id.startswith(f"bid:{user}:") and not thread_id.startswith(f"conversation:{user}:"):
        raise HTTPException(403, "Wrong tenant")
    graph = bid if thread_id.startswith("bid:") else conversation
    state = public_state(await graph.aget_state(config(thread_id)))
    if not state.get("status"):
        state["status"] = "queued"
    return {"thread_id": thread_id, **state}


@app.post("/approvals/{thread_id:path}")
async def approve(thread_id: str, body: ApprovalRequest, user: str = Depends(current_user)):
    if not thread_id.startswith(f"bid:{user}:") and not thread_id.startswith(f"conversation:{user}:"):
        raise HTTPException(403, "Wrong tenant")
    graph = bid if thread_id.startswith("bid:") else conversation
    snapshot = await graph.aget_state(config(thread_id))
    if not any(task.interrupts for task in snapshot.tasks):
        raise HTTPException(409, "No pending approval")
    if body.action == "reject" and not body.reason.strip():
        raise HTTPException(422, "Rejection reason required")
    if body.edited_text and thread_id.startswith("bid:"):
        MEMORY.record_edit(user, snapshot.values["draft"]["text"], body.edited_text)
    await graph.ainvoke(Command(resume=body.model_dump()), config(thread_id))
    return {"thread_id": thread_id, **public_state(await graph.aget_state(config(thread_id)))}


@app.post("/conversations")
async def start_conversation(body: MessageStart, user: str = Depends(current_user)):
    digest = hashlib.sha256(body.message.encode()).hexdigest()[:12]
    thread = f"conversation:{user}:{body.conversation_id}:{digest}"
    snapshot = await conversation.aget_state(config(thread))
    if not snapshot.values:
        await conversation.ainvoke({"tenant_id": user, "conversation_id": body.conversation_id,
                                    "message": body.message, "events": []}, config(thread))
    return {"thread_id": thread, **public_state(await conversation.aget_state(config(thread)))}


@app.get("/messages")
async def messages(user: str = Depends(current_user)):
    return await call("api", "list_messages", {"tenant_id": user})


@app.get("/settings/memory")
def memory(user: str = Depends(current_user)):
    return MEMORY.list(user)


@app.delete("/settings/memory/{kind}/{key}")
def delete_memory(kind: str, key: str, user: str = Depends(current_user)):
    MEMORY.delete(user, kind, key)
    return {"deleted": True}


@app.get("/analytics")
async def analytics(user: str = Depends(current_user)):
    return {"connects_balance": await call("api", "get_connects_balance", {"tenant_id": user}),
            "messages": len(await call("api", "list_messages", {"tenant_id": user})),
            "reply_rate": None, "hire_rate": None, "note": "No observed outcomes yet"}


@app.get("/runs/{thread_id:path}/events")
async def events(thread_id: str, user: str = Depends(current_user)):
    if not thread_id.startswith(f"bid:{user}:") and not thread_id.startswith(f"conversation:{user}:"):
        raise HTTPException(403, "Wrong tenant")
    graph = bid if thread_id.startswith("bid:") else conversation
    async def stream():
        previous = 0
        while True:
            snapshot = await graph.aget_state(config(thread_id))
            items = snapshot.values.get("events", []) if snapshot.values else []
            for event in items[previous:]:
                yield "data: " + json.dumps(event) + "\n\n"
            previous = len(items)
            if not snapshot.next or any(task.interrupts for task in snapshot.tasks):
                yield "event: state\ndata: " + json.dumps({"status": snapshot.values.get("status")}) + "\n\n"
                break
            await asyncio.sleep(.25)
    return StreamingResponse(stream(), media_type="text/event-stream")
