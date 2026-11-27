"""Allowlisted MCP access for graph nodes.

In-process clients are used by unit/integration tests; HTTP URLs are used in
deployment. All marketplace access passes through this module and one server.
"""
from __future__ import annotations
import os
import json
from mcp import Client

ALLOW = {
    "scout": {"search_jobs", "get_job"},
    "analyst": set(),
    "risk": {"get_client_history"},
    "matcher": {"search_evidence", "list_skills"},
    "pricing": {"get_connects_balance"},
    "writer": {"search_evidence", "get_case_study"},
    "critic": {"get_case_study"},
    "liaison": {"list_messages", "free_slots"},
    "approval": {"create_proposal_draft", "submit_proposal", "send_message"},
    "api": {"search_jobs", "get_job", "get_connects_balance", "list_messages"},
}
SERVER = {
    "search_jobs": "marketplace", "get_client_history": "marketplace",
    "get_connects_balance": "marketplace", "list_messages": "marketplace",
    "create_proposal_draft": "marketplace", "submit_proposal": "marketplace",
    "send_message": "marketplace", "get_job": "marketplace",
    "search_evidence": "portfolio", "get_case_study": "portfolio",
    "list_skills": "portfolio", "free_slots": "workspace",
}


async def call(role: str, tool: str, arguments: dict) -> object:
    if tool not in ALLOW.get(role, set()):
        raise PermissionError(f"{role} cannot call {tool}")
    kind = SERVER[tool]
    target = os.getenv(f"GIGBID_{kind.upper()}_MCP_URL",
                       f"http://localhost:{ {'marketplace': 8021, 'portfolio': 8022, 'workspace': 8023}[kind]}/mcp")
    if os.getenv("GIGBID_INPROCESS") == "1":
        from mcp_servers.marketplace.server import mcp as marketplace
        from mcp_servers.portfolio.server import mcp as portfolio
        from mcp_servers.workspace.server import mcp as workspace
        target = {"marketplace": marketplace, "portfolio": portfolio, "workspace": workspace}[kind]
    async with Client(target) as client:
        result = await client.call_tool(tool, arguments)
        if result.is_error:
            raise RuntimeError(str(result.content))
        value = result.structured_content
        if isinstance(value, dict) and set(value) == {"result"}:
            return value["result"]
        if value is not None:
            return value
        texts = [x.text for x in result.content if hasattr(x, "text")]
        if len(texts) == 1:
            try:
                return json.loads(texts[0])
            except json.JSONDecodeError:
                return texts[0]
        return [json.loads(x) for x in texts]
