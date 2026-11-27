# Runbook

1. Copy `.env.example` to `.env` and set strong reviewer credentials. Do not commit `.env`.
2. Run `docker compose -f infra/docker-compose.yml up --build`; web is `localhost:8080`.
3. If Ollama model calls are desired, pull models named in `agent/config.yaml` and set `GIGBID_LLM_ENABLED=1`. Until then, deterministic writing stays enabled. No API payments are needed.
4. `make test` verifies in-process MCP schemas, retrieval, approval, rejection and duplicate-spend behavior. `make eval` regenerates synthetic result files. Compare changes, do not edit numbers by hand.
5. To test degraded mode, stop Marketplace MCP. Job fetch returns 503 and the UI shows a retry banner. Restart it and retry.
6. Stop/restart the API while a proposal awaits approval; Docker Postgres checkpointer should preserve the interrupt. This restart test remains to be performed on a Docker host.

A browser-only synthetic demo and write-up are public on GitHub Pages. A separate read-only synthetic Portfolio MCP is public at `https://gigbid-portfolio-mcp.vercel.app/mcp` with `/health`; its live handshake, tool catalog, `list_skills` and `search_evidence` calls were checked. The stateful bidding API, worker, Marketplace MCP and Workspace MCP are not publicly deployed. For a real backend host, expose only web/API, use TLS and secret variables, add durable user sessions and MCP bearer auth, migrate simulator storage to a managed volume, connect a tracing tool, and verify live restart recovery. Live Upwork scheduling should be no more frequent than a few hours and only with account authorization; the current worker scout polls the synthetic simulator once per hour.

## Free Render preview

`render.yaml` is an untested deployment template for two Docker web services and Postgres. The account available for this project required card verification, so the Blueprint was not launched. If a suitable host becomes available, enter the reviewer username and password only in its secret prompts, check the API `/health`, and test a real MCP tool call. The Pages website remains a **browser-only demo** until its API URL is configured and rebuilt.

Render's free web instances may sleep on idle, and their local SQLite simulator state resets on restarts. This is a preview, not a durability or availability guarantee. The Docker Compose architecture remains the fuller local configuration with a separate worker and three MCP services.
