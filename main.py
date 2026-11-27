"""Serverless entrypoint for the public, read-only synthetic Portfolio MCP.

This is intentionally separate from the stateful FastAPI bidding application.
The latter requires durable checkpoints and a transactional simulator database.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from mcp_servers.portfolio.server import mcp


@asynccontextmanager
async def lifespan(_app: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="GigBid Portfolio MCP preview", lifespan=lifespan)


@app.get("/")
def about():
    return {"name": "GigBid Portfolio MCP", "data": "synthetic", "endpoint": "/mcp"}


@app.get("/health")
def health():
    return {"ok": True, "service": "portfolio-mcp", "data": "synthetic"}


app.mount(
    "/",
    mcp.streamable_http_app(
        streamable_http_path="/mcp", stateless_http=True, json_response=True,
        host="0.0.0.0",
    ),
)
