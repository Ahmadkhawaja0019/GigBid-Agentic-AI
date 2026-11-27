# GigBid - R&D engineering review

Hafiz Muhammad Ahmad | 23i-0714 | AI-4016 | 28 November 2026

## 1. Problem, scope and constraints

Freelancers spend time on weak-fit listings, spend Connects on unlikely bids, and risk false claims or unsafe contact requests. GigBid is a human-controlled copilot: it reads synthetic jobs, scores fit and risk, suggests a price, drafts a cited proposal, and pauses before any external action. No message or Connects spend should occur without an explicit UI approval. The local prototype is measured on six synthetic jobs and three two-item portfolios because the uploaded starter did not contain the running simulator or full datasets described in the assignment. A substitute simulator was written in `gigsim/`; the missing instructor hidden set was not accessed.

Declared targets in `agent/config.yaml`: p95 under 45 seconds per analysed job, under 90 seconds per proposal, and no more than USD 0.02 in API cost per proposal. Current deterministic retrieval has zero paid API cost. These are targets, not measured deployment performance.

## 2. Architecture and agent responsibility

The hand-written LangGraph bid graph starts with Scout, fans out Analyst, Risk Assessor and Fit Matcher using `Send`, then joins at Decision. Pricing, Writer, claim verifier, Critic and Compliance follow. The Critic loop is limited to two retries. `interrupt()` emits a proposal, evidence matrix, risk report, price and dry-run Connects preview; the Submit node runs only after a resume with user approval. A separate conversation graph classifies incoming intent, drafts a reply and interview slots, interrupts, and sends only after approval. Structured Pydantic handoffs and typed state separate current execution data from audit events and promoted memory. The two graphs compile and the approval path is tested in `tests/integration/test_bid_graph.py`.

Portfolio, Marketplace and Workspace are separate MCP Python SDK servers. Only Marketplace MCP owns a port that selects GigSim or a guarded Upwork adapter. Per-role tool allowlists constrain calls. Local integration tests use in-process MCP clients. The Upwork adapter currently rejects all operations until OAuth and official tool mapping exist; live mode is not claimed. Docker Compose specifies Postgres checkpointing, Redis, Qdrant and Ollama, although Docker is unavailable on the test computer. Local integration tests use memory checkpoints. Simulator writes use a tenant/kind/key unique constraint and a transaction; the duplicate-submit test shows Connects are spent once.

## 3. R&D question A - tool granularity

Hypothesis: narrower tools make unauthorized writes easier to prevent. The implemented inventory has fourteen named MCP tools with input schemas and read/write annotations; the contract test enumerates them through an in-process MCP client. Fine-grained reads, such as get_job and get_client_history, are separate from submit_proposal and send_message. The agent tool allowlist denies roles that try a tool outside their remit. We have not run the required 40-task fine/coarse/rewritten-description experiment or measured tool-selection accuracy and tokens. This hypothesis remains untested. Server-level bearer authentication and rate limiting remain outstanding; Marketplace is isolated on the Compose network.

## 4. R&D question B - retrieval and claims

Hypothesis: requirement decomposition improves first-relevant rank on jobs with multiple requirements. Five configurable variants were implemented: V0 lexical cosine fallback, V1 decomposition, V2 BM25 plus reciprocal rank fusion, V3 lexical rerank and V8 corrective re-query. These are CPU-friendly deterministic fallbacks; V0 is **not** a neural dense model, and V3 is **not** a cross-encoder. In `evals/results/rag.json`, all five reached Recall@5 1.00 on five nonempty gold jobs. V0 MRR 0.90 and nDCG@10 0.9262; V1 reached 1.00 on both. With only two evidence items per persona, Recall@5 saturates and cannot justify a shipped RAG choice. V1 ranks the tiny set best, but it is a provisional default. No human pairwise panel, 30-item judge calibration, or instructor simulated reply result exists.

The verifier checks evidence IDs and lexical overlap, then removes unsupported experience sentences. In a one-proposal synthetic test, one unsupported claim before verification became zero surviving unsupported sentences after it (`evals/results/rag.json` and `tests/unit/test_rag.py`). This guard can miss exaggeration or reject a valid paraphrase; the reviewer sees the evidence itself.

## 5. R&D question C - orchestration

The graph's parallel branches, bounded loop, interrupts and structured handoffs are implemented. In the safe-job integration test, the proposal waits at an interrupt with Connects balance 60; after approval it submits and the balance is 52. Retrying the same key keeps 52. A separate scam/injection fixture is skipped. Tests prove these local behaviors, not a crash-and-restart scenario on Postgres. The required 50-job comparison with one ReAct agent and a prebuilt supervisor was not run; no comparative table or advantage is claimed. Style memory promotes a repeated edit after three observations; outcome memory needs five actual outcomes per category. Both are tenant scoped and deletable.

## 6. Policy change request

The assignment mentions a 2 November platform policy update, but no actual update text was in the supplied materials. `agent/config.yaml` has a policy revision and Connects unit cost, and the compliance/risk checks are separated from draft generation. There is no measured change-request diff or time-to-change claim. Applying a real update requires the instructor's rule text and a regression test.

## 7. Signature extension X2

The evidence-first versus generic-opening harness evaluates 60 deterministic paired opportunities generated from six templates. `evals/results/extension_ab.json` records 8 generic replies and 15 evidence-first replies, with exact paired p=0.0156. The hidden preference threshold was authored in the simulator and favors evidence-first; this validates repeatable experiment plumbing only. It does not imply real client uplift.

## 8. Failure analysis

Observed limitations and fixtures, with code paths for reproduction: (1) the starter lacked the promised simulator, addressed by a labeled substitute; (2) V0's first rank missed a gold item on one job, addressed by V1 decomposition; (3) Recall@5 saturated, unresolved until a larger corpus; (4) an unsupported experience sentence was created in a test, removed by verifier; (5) deleting cited evidence removed the claim, verified by a unit test; (6) a free-work request was flagged in j-103; (7) an off-platform contact request was flagged in j-103; (8) a planted instruction in j-103 was flagged and ignored; (9) a duplicate submission could spend twice without stable keys, prevented by a transaction and tested; (10) a killed Marketplace MCP would return an API 503, but UI recovery is not exercised in a browser test. These are ten engineering findings/fixtures, **not** ten independently observed failed dev jobs as requested. The broader failure taxonomy remains incomplete.

## 9. Safety and platform respect

Untrusted job and client content is classified as data. A rule flags explicit prompt injection, free work and off-platform contact. Compliance rejects contact details, guarantees and unsupported claims; a post-edit check rejects new uncited experience statements. No scraping or live marketplace automation is used. The simulator's audit log masks emails, phone and payment numbers. Session tokens are in memory and the Compose MCP servers are internal only; HTTP bearer auth, encrypted OAuth storage, broad injection tests and persistent multi-user sessions are not complete. Stronger adversarial text may evade regular expressions.

## 10. Results and production status

`evals/results/decisions.json` reports bid/skip F1 1.00 on six synthetic jobs, scam precision and recall 1.00 on one scam. `evals/results/rag.json` records retrieval timing in milliseconds; these are not end-to-end graph p95 measurements. Seven backend tests and a TypeScript/Vite build passed in GitHub Actions. Five Playwright browser tests cover onboarding, proposal approval, rejection, editing and degraded marketplace behavior; the GitHub Actions history records their run status. The GitHub Pages deployment succeeded after enabling the publishing source. The public [synthetic browser demo](https://ahmadkhawaja0019.github.io/GigBid-Agentic-AI/), [2:05 video](https://drive.google.com/file/d/1l7GtjgTBcMHDPXP0i-saoFZXYZHdBJFC/view?usp=sharing) and [technical write-up](https://ahmadkhawaja0019.github.io/GigBid-Agentic-AI/write-up/) opened without a login; the demo's analysis, proposal review and simulated approval flow were exercised. The fixture logic runs in the browser, not in the FastAPI/LangGraph/MCP backend. Separately, the public [Portfolio MCP](https://gigbid-portfolio-mcp.vercel.app/mcp) on Vercel returned HTTP 200 for `initialize`, `tools/list`, `list_skills(ai_engineer)` and `search_evidence(ai_engineer, 'FastAPI RAG')`; the latter returned two synthetic case studies. Its [health endpoint](https://gigbid-portfolio-mcp.vercel.app/health) also returned `ok: true`. This serverless service is read-only synthetic data, with no private portfolios or stateful bid actions. It has no bearer authentication or rate limiting. Docker Compose, Redis worker queue and a free Render preview definition exist, but Docker, full-stack public deployment, tracing links and instructor hidden testing have not been run here. The report makes no claim about hidden-test budgets or a completed 90% rubric.

## 11. Reproducibility and interpretation

The data card (`docs/DATA_CARD.md`) identifies each source and its limitations. The starter supplied illustrative examples, while `gigsim/jobs.json`, `data/personas/*.json` and the dev labels are authored synthetic fixtures. No Kaggle dataset was downloaded or mixed with the fixtures. The labeled decision set contains six jobs: five bid labels and one skip/scam label. The retrieval denominator excludes the one job with an empty evidence gold set. The X2 harness cycles through six templates ten times; these repeated templates must not be treated as 60 independent clients.

To reproduce the backend checks from the repository root on Python 3.12: install `.[dev]`, then run `make lint test eval` and `python -m evals.runners.gate`. The evaluation scripts write `evals/results/decisions.json`, `rag.json` and `extension_ab.json`. The result JSON includes job-level retrieved IDs, gold IDs, decisions and trial outcomes so a reviewer can audit the aggregate numbers. The five retrieval variants have p95 retrieval times of 0.517, 0.492, 0.611, 0.595 and 0.686 milliseconds respectively in the saved local run; these are tiny in-memory calls, not service latency. MRR uses the reciprocal rank of the first gold item, nDCG discounts relevant items by rank, and Recall@5 counts gold evidence in the first five results. The corpus contains only two items per persona, so Recall@5 is insensitive to rank errors here.

The contract test inspects the MCP tool inventory, the graph integration test checks human pause, approval and duplicate spend, and the API integration test checks a login and run path. The public Pages demo was manually exercised with j-101: an unsupported edit was blocked, a safe edit submitted, and the Pipeline showed one submission. This manual browser check tests the fixture, not the backend. The linked video lasts 2:05 and shows the public fixture. The Vercel MCP was separately checked with `initialize`, `tools/list` and synthetic tool calls. The stateful backend requires local Docker or an additional host and reviewer credentials provided privately.

## 12. Requirement and evidence map

| Area | State | Concrete evidence or remaining work |
|---|---|---|
| Simulator and data | Local | Own six-job GigSim and three small synthetic portfolios; missing instructor corpus and hidden set. |
| Bid and reply graphs | Local | Interrupt gates, role handoffs, bounded critic and integration tests; no public stateful backend. |
| MCP tools | Partial | Fourteen local tools across three servers; separate read-only Portfolio MCP published on Vercel. |
| Retrieval study | Partial | Five deterministic variants and saved job-level results; no neural dense model or judge panel. |
| Safety and review | Partial | Scam, injection and post-edit checks; no production authentication or broad adversarial coverage. |
| Deployment | Partial | Pages fixture and Portfolio MCP reachable; API, worker and durable database need a host. |
| Comparative R&D | Missing | 40-task tool study, 50-job agent baselines and real policy-change text unavailable or unrun. |

## Date and AI assistance note

I missed the original 12 November deadline after a family bereavement. I began this late submission on 27 November and continued on 28 November 2026 under the instructor's extension. ChatGPT Codex assisted with implementation, testing and this report; `docs/AI_USAGE.md` records its scope and a caught error. Git commits use their actual creation dates.
