# GigBid Portfolio MCP

This is a read-only MCP server for three **synthetic** freelancer portfolios. The [public Streamable HTTP endpoint](https://gigbid-portfolio-mcp.vercel.app/mcp) is separate from the stateful bidding API. Its [health check](https://gigbid-portfolio-mcp.vercel.app/health) returns the service and data type. No login is needed because this published instance contains only synthetic data. Do not upload private portfolios to it.

## Run your own copy

From the [public source repository](https://github.com/Ahmadkhawaja0019/GigBid-Agentic-AI), install Python 3.12 and run:

```sh
python -m pip install -e .
python -m mcp_servers.portfolio.server
```

It listens on `http://localhost:8022/mcp`. For a Docker installation from the same repository:

```sh
docker build -f infra/docker/Dockerfile.python -t gigbid-portfolio .
docker run --rm -p 8022:8022 gigbid-portfolio python -m mcp_servers.portfolio.server
```

These commands run the local repository's bundled synthetic data. The Docker command has not been exercised on this computer; Docker was unavailable. For personal data, add authentication, rate limiting and private storage before exposing a network port.

## Tools and data

| Tool | Required arguments | Purpose |
|---|---|---|
| `search_evidence` | `persona_id`, `requirement` | Ranked evidence with type, source, date and outcome; optional `k` and filters. |
| `get_case_study` | `persona_id`, `item_id` | Full evidence item by ID. |
| `list_skills` | `persona_id` | Explicitly listed skills. |

Persona IDs are `ai_engineer`, `web_developer`, and `data_analyst`. The server also exposes `portfolio://case/{persona_id}/{item_id}` and `portfolio://proposal/{persona_id}/{item_id}` resource templates and an `answer_screening` prompt. The public endpoint was checked with MCP `initialize`, `tools/list`, and calls to `list_skills(ai_engineer)` and `search_evidence(ai_engineer, "FastAPI RAG")`; both tool calls returned synthetic data.
