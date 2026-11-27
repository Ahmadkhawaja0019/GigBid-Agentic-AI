from __future__ import annotations
from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

mcp = MCPServer("GigBid Workspace")
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=True)


@mcp.tool(annotations=READ)
def free_slots(tenant_id: str, date: str = "") -> list[str]:
    """Return synthetic available interview times for the user."""
    return [f"{date or 'next-business-day'} 10:00 PKT",
            f"{date or 'next-business-day'} 14:00 PKT"]


@mcp.tool(annotations=WRITE)
def tentative_hold(tenant_id: str, slot: str, idempotency_key: str = Field(min_length=4),
                   dry_run: bool = True) -> dict:
    """Preview a tentative interview hold in the local mock calendar."""
    return {"tenant_id": tenant_id, "slot": slot, "id": idempotency_key,
            "status": "preview" if dry_run else "held"}


@mcp.tool(annotations=WRITE)
def create_email_draft(tenant_id: str, subject: str, text: str,
                       idempotency_key: str = Field(min_length=4),
                       dry_run: bool = True) -> dict:
    """Create a local email draft, never send an email."""
    return {"tenant_id": tenant_id, "subject": subject, "text": text,
            "id": idempotency_key, "status": "preview" if dry_run else "draft"}


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8023)
