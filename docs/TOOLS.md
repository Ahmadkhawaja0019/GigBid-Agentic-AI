# MCP tool inventory

| Tool | Server | Access | Annotation | Auth |
|---|---|---|---|---|
| search_evidence | Portfolio | read | read-only, idempotent | public synthetic endpoint; no bearer auth |
| get_case_study | Portfolio | read | read-only, idempotent | public synthetic endpoint; no bearer auth |
| list_skills | Portfolio | read | read-only, idempotent | public synthetic endpoint; no bearer auth |
| search_jobs | Marketplace | read | read-only, idempotent | internal network |
| get_job | Marketplace | read | read-only, idempotent | internal network |
| get_client_history | Marketplace | read | read-only, idempotent | internal network |
| get_connects_balance | Marketplace | read | read-only, idempotent | internal network |
| list_messages | Marketplace | read | read-only, idempotent | internal network |
| create_proposal_draft | Marketplace | write | non-destructive, idempotent | internal network |
| submit_proposal | Marketplace | write | non-destructive, idempotent | internal network |
| send_message | Marketplace | write | non-destructive, idempotent | internal network |
| free_slots | Workspace | read | read-only, idempotent | internal network |
| tentative_hold | Workspace | write | non-destructive, idempotent | internal network |
| create_email_draft | Workspace | write | non-destructive, idempotent | internal network |

Marketplace writes use tenant-scoped idempotency keys. `dry_run` returns a preview. The full stack's Marketplace and Workspace servers are internal to Compose. Separately, Vercel exposes only the read-only synthetic Portfolio MCP at `https://gigbid-portfolio-mcp.vercel.app/mcp`; the live `initialize`, `tools/list`, `list_skills` and `search_evidence` checks succeeded. Do not load private portfolios into this public instance. Bearer auth and per-user rate limiting are not yet implemented. The official Upwork MCP server is an appropriate live source because it exposes platform-approved actions and requires OAuth; it is unconnected here. A third-party GitHub MCP server would limit repo ingestion to official API access; it is also unconnected. Agents have per-role tool allowlists in `agent/mcp_client.py`. No scraping is used.

The official MCP SDK v2 `Client` is used directly. The older `langchain-mcp-adapters` package is incompatible with the current MCP SDK v2, so this rubric item needs migration to the newer `langchain.mcp` adapter.
