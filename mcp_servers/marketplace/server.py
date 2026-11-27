from __future__ import annotations
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field
from mcp_servers.marketplace.adapters.gigsim import GigSimAdapter, LocalSimulatorAdapter
from mcp_servers.marketplace.adapters.upwork_live import UpworkLiveAdapter

mcp = MCPServer("GigBid Marketplace")
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=True)


def port():
    mode = os.getenv("GIGBID_MODE", "gigsim")
    if mode == "gigsim":
        return LocalSimulatorAdapter() if os.getenv("GIGBID_INPROCESS") == "1" else GigSimAdapter()
    if mode == "upwork":
        return UpworkLiveAdapter()
    raise ValueError("Invalid marketplace mode")


def audit(tenant: str, name: str, args: dict, result: dict):
    def mask(value):
        if isinstance(value, dict): return {k: mask(v) for k,v in value.items()}
        if isinstance(value, list): return [mask(v) for v in value]
        if isinstance(value, str):
            value = re.sub(r"\b[\w.+-]+@[\w.-]+\.\w+\b", "[email]", value)
            value = re.sub(r"\+?\d[\d ()-]{8,}\d", "[phone]", value)
            value = re.sub(r"\b\d{13,19}\b", "[payment number]", value)
        return value
    path = Path(os.getenv("GIGBID_AUDIT_PATH", "/tmp/gigbid-audit.jsonl"))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf8") as f:
        f.write(json.dumps(mask({"time": datetime.now(timezone.utc).isoformat(), "tenant": tenant,
                            "tool": name, "args": args, "result": result}), default=str) + "\n")


@mcp.tool(annotations=READ)
def search_jobs(query: str = "") -> list[dict]:
    """Search the marketplace's job feed."""
    return port().search_jobs(query)


@mcp.tool(annotations=READ)
def get_job(job_id: str) -> dict:
    """Get a complete job posting."""
    return port().get_job(job_id)


@mcp.tool(annotations=READ)
def get_client_history(client_id: str) -> dict:
    """Read a client's past spend and verified status."""
    return port().get_client_history(client_id)


@mcp.tool(annotations=READ)
def get_connects_balance(tenant_id: str) -> int:
    """Read available Connects for the signed-in tenant."""
    return port().get_connects(tenant_id)


@mcp.tool(annotations=READ)
def list_messages(tenant_id: str) -> list[dict]:
    """List tenant messages."""
    return port().list_messages(tenant_id)


@mcp.tool(annotations=WRITE)
def create_proposal_draft(tenant_id: str, job_id: str,
                          text: str = Field(min_length=10, max_length=6000),
                          idempotency_key: str = Field(min_length=4),
                          dry_run: bool = False) -> dict:
    """Create a draft; requires an approved graph thread before a real call."""
    result = port().create_proposal_draft(tenant_id, job_id, text, idempotency_key, dry_run)
    audit(tenant_id, "create_proposal_draft", {"job_id": job_id, "dry_run": dry_run}, result)
    return result


@mcp.tool(annotations=WRITE)
def submit_proposal(tenant_id: str, draft_id: str = Field(min_length=4),
                    idempotency_key: str = Field(min_length=4),
                    dry_run: bool = False) -> dict:
    """Spend Connects and submit an approved simulator draft once."""
    result = port().submit_proposal(tenant_id, draft_id, idempotency_key, dry_run)
    audit(tenant_id, "submit_proposal", {"draft_id": draft_id, "dry_run": dry_run}, result)
    return result


@mcp.tool(annotations=WRITE)
def send_message(tenant_id: str, conversation_id: str,
                 text: str = Field(min_length=1, max_length=6000),
                 idempotency_key: str = Field(min_length=4),
                 dry_run: bool = False) -> dict:
    """Send an approved simulator message once."""
    result = port().send_message(tenant_id, conversation_id, text, idempotency_key, dry_run)
    audit(tenant_id, "send_message", {"conversation_id": conversation_id,
          "dry_run": dry_run}, result)
    return result


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8021)
