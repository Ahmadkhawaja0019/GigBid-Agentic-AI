PYTHON ?= python
.PHONY: dev test eval seed demo lint
dev:
	docker compose -f infra/docker-compose.yml up --build
test:
	$(PYTHON) -m pytest -q
eval:
	$(PYTHON) -m evals.runners.rag_eval
	$(PYTHON) -m evals.runners.decision_eval
	$(PYTHON) -m evals.runners.ab_test
seed:
	@echo "Synthetic jobs and personas are versioned under gigsim/ and data/personas/"
demo:
	$(PYTHON) -m pytest tests/integration/test_bid_graph.py -v
lint:
	$(PYTHON) -m compileall -q agent rag apps/api mcp_servers gigsim worker evals
