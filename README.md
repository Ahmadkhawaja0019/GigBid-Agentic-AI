# GigBid - evidence-first freelancer copilot

![30-second preview of the synthetic GigBid browser demo](docs/images/demo-preview.gif)

**Status:** local full-stack prototype, a published browser-only synthetic demo, and a public read-only synthetic Portfolio MCP endpoint. The simulator is our own substitute for the missing instructor GigSim. The stateful bidding API and live Upwork adapter are not publicly deployed.

Public browser demo: [GitHub Pages](https://ahmadkhawaja0019.github.io/GigBid-Agentic-AI/). [Technical write-up](https://ahmadkhawaja0019.github.io/GigBid-Agentic-AI/write-up/). Public [Portfolio MCP](https://gigbid-portfolio-mcp.vercel.app/mcp) and [health check](https://gigbid-portfolio-mcp.vercel.app/health) are hosted on Vercel Hobby. The Pages build runs fixture logic in the browser; it does not execute the LangGraph, FastAPI, or MCP backend. The Vercel entrypoint exposes read-only synthetic portfolio data, not the stateful bidding workflow. Reproduce backend behavior with the tests and Docker instructions below.

[Watch the 2:05 demo video](https://drive.google.com/file/d/1l7GtjgTBcMHDPXP0i-saoFZXYZHdBJFC/view?usp=sharing). It shows the public synthetic fixture; it is not a recording of the full local backend. [Portfolio MCP connection details](mcp_servers/portfolio/README.md).

**Résumé bullets (synthetic evaluation):**

- Built a LangGraph and MCP freelancer copilot with a human approval gate, evidence checks and idempotent Connects spending; seven backend and five browser tests pass in [CI](https://github.com/Ahmadkhawaja0019/GigBid-Agentic-AI/actions/runs/46103212885).
- Measured bid/skip F1 of 1.00 on six synthetic jobs and first-relevant MRR of 1.00 for requirement decomposition on five evidence-labeled jobs; the tiny authored corpus limits generalisation (`evals/results/decisions.json`, `evals/results/rag.json`).

GigBid ranks freelance jobs, detects scams, retrieves portfolio evidence, builds an auditable proposal, and pauses for human approval before submitting. A separate conversation graph drafts client replies and pauses again. The reviewer can edit, reject, or approve. The six seeded jobs and three small personas are synthetic.

## Run

Python 3.12, Node 24, Docker Compose and enough resources for the optional Ollama service:

```sh
cp .env.example .env
# Set GIGBID_REVIEWER_USER and GIGBID_REVIEWER_PASSWORD in .env
docker compose -f infra/docker-compose.yml up --build
# Web: http://localhost:8080
```

The graph uses deterministic draft generation if `GIGBID_LLM_ENABLED=0`. To experiment with a local open model, pull the configured Ollama model and set `GIGBID_LLM_ENABLED=1`; Writer/Critic will use it and claim verification still runs. This optional model path has not been compared on the dev set. For a local Python test without Docker, use `GIGBID_INPROCESS=1`; the MCP SDK connects to the servers in-process and the simulator uses the same SQLite effect functions.

```sh
python -m pip install -e '.[dev]'
make test
make eval
```

## Architecture

```mermaid
flowchart TD
  UI[React UI] --> API[FastAPI]
  API --> G[LangGraph bid graph]
  G --> M[Marketplace MCP]
  G --> P[Portfolio MCP]
  G --> W[Workspace MCP]
  M --> S[Synthetic GigSim]
  G --> H[Human approval]
  H --> M
```

Parallel Analyst, Risk and Matcher nodes meet at a decision node. Pricing, Writer, claim verifier, Critic, Compliance and an interrupt gate follow. The conversation graph classifies, drafts, interrupts and sends only after approval. The simulator's SQLite transaction and per-tenant idempotency key prevent duplicate spend on retry.

## Measured local results

These numbers come from `evals/results/rag.json` and `evals/results/decisions.json`. Retrieval has only **five nonempty gold jobs** and two evidence items per persona. Perfect Recall@5 is therefore weak evidence. No real client, instructor hidden-set or deployed latency result is claimed.

| Variant | Recall@5 | MRR | nDCG@10 | p95 retrieval ms |
|---|---:|---:|---:|---:|
| V0 lexical cosine fallback | 1.00 | 0.90 | 0.9262 | See results file |
| V1 requirement decomposition | 1.00 | 1.00 | 1.00 | See results file |
| V2 BM25 + reciprocal rank | 1.00 | 0.90 | 0.9262 | See results file |
| V3 hybrid + lexical rerank | 1.00 | 0.90 | 0.9262 | See results file |
| V8 corrective query | 1.00 | 0.90 | 0.9262 | See results file |

Decision F1 is 1.00 on six synthetic labeled jobs; scam precision and recall are 1.00 on the **single scam**. A deliberately unsupported sample claim was removed in `evals/results/rag.json`. The extension's 60 deterministic paired simulations yielded 8 generic and 15 evidence-first replies, exact paired p=0.0156 (`evals/results/extension_ab.json`). These are generated preferences, not real client behavior.

## Demo path

In the public Pages demo, select `j-101`, analyse the synthetic React booking job, inspect evidence and the proposal, then approve the simulated submission. Select `j-103` to inspect free-work, off-platform and injection flags. No login is required for this public fixture. To demonstrate the real local graph, run `make demo` and the integration tests; this local path requires the private reviewer credentials if using the full web UI. The published Portfolio MCP can be tested independently with `initialize`, `tools/list` and `tools/call` at `/mcp` (use `ai_engineer`, `web_developer`, or `data_analyst` as persona IDs).

## Current gaps

The starter archive did not supply the promised instructor GigSim, labeled 200-job evaluation set, or hidden set. The replacement simulator has a small corpus and deterministic outcomes. Live Upwork OAuth/tool mapping, third-party GitHub MCP ingestion, **full backend** deployment, persistent sessions, tested worker-backed run execution, LLM judge calibration, 50-job agent baselines, and a measured hidden test are outstanding. The graph uses Postgres checkpoints in Docker; local tests use memory checkpoints. The public Portfolio MCP serves only synthetic read-only data; it has no bearer auth or production rate limit and must not be given private portfolios. Other MCP servers are internal to Compose.

See [architecture](docs/ARCHITECTURE.md), [data card](docs/DATA_CARD.md), [tools](docs/TOOLS.md), [runbook](docs/RUNBOOK.md), [extension](docs/EXTENSION.md), and [AI usage](docs/AI_USAGE.md).
