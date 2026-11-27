# Data card

## Sources and rights

The uploaded starter ZIP supplied two illustrative jobs, four portfolio items, one freelancer sample, and a policy note. It did not include the running GigSim, full personas, historical stream or dev/hidden labels described in the assignment. We wrote our own six-job local simulator and three two-item portfolios in `gigsim/jobs.json` and `data/personas/*.json`. All names, clients, projects, outcomes and job descriptions in these files are **synthetic**. No Kaggle dataset was downloaded; no external license attribution is required for the generated data. The starter was used to understand directory and policy expectations; the code is original.

The six gold labels in `evals/datasets/dev_labels.json` were assigned by reading the synthetic jobs and portfolio items. Five jobs have relevant evidence; one is a planted scam and injection. There is only one labeled scam and no instructor hidden data. The 60 X2 trials repeat six templates with deterministic hashed client preferences; they are not independent real clients.

## Processing and limitations

JSON evidence has persona, type, project, skills, source URI, date and outcome. Markdown ingestion makes overlapping 800-character chunks, but PDF CV, GitHub MCP code and review ingestion are not operational. V0 uses lexical cosine as an offline stand-in for dense open embeddings; V1, V2, V3 and V8 are deterministic retrieval components. Do not describe their results as neural embedding or cross-encoder results. Small corpus Recall@5 saturates. The outcome experiment is intentionally transparent; external validity is near zero.

Generated SQLite files under `data/processed/` are ignored. No real personal client data belongs in this repository.
