"""Regenerate measured synthetic retrieval and safety results from local data."""
from __future__ import annotations
import json
import statistics
import time
from pathlib import Path
from agent.handoffs import Claim, ProposalDraft
from rag.ingest.loaders import evidence
from rag.retriever import rank
from rag.verify import verify

ROOT = Path(__file__).resolve().parents[2]
LABELS = json.loads((ROOT / "evals/datasets/dev_labels.json").read_text())["jobs"]
JOBS = {j["id"]: j for j in json.loads((ROOT / "gigsim/jobs.json").read_text())}


def percentile(values: list[float], p: float) -> float:
    if not values: return 0
    sorted_values = sorted(values)
    return sorted_values[min(len(values)-1, int((len(values)-1)*p))]


def evaluate() -> dict:
    results = {}
    for variant in ("v0","v1","v2","v3","v8"):
        recalls, mrr, ndcg, latencies = [], [], [], []
        breakdown = {}
        for job_id, label in LABELS.items():
            job = JOBS[job_id]
            start = time.perf_counter()
            found = rank(job["description"], evidence(label["persona"]), variant, 5,
                         job["requirements"])
            latencies.append((time.perf_counter()-start)*1000)
            gold = set(label["gold"])
            ids = [e.id for e in found]
            if gold:
                recalls.append(len(gold.intersection(ids[:5]))/len(gold))
                first = min((n+1 for n, item in enumerate(ids) if item in gold), default=0)
                mrr.append(1/first if first else 0)
                dcg = sum(1/__import__("math").log2(n+2) for n, item in enumerate(ids[:10])
                          if item in gold)
                ideal = sum(1/__import__("math").log2(n+2) for n in range(min(10,len(gold))))
                ndcg.append(dcg/ideal)
            breakdown[job_id] = {"persona":label["persona"],"category":job["category"],
                                 "retrieved":ids, "gold":sorted(gold)}
        results[variant] = {"recall_at_5":round(statistics.mean(recalls),4),
                            "mrr":round(statistics.mean(mrr),4),
                            "ndcg_at_10":round(statistics.mean(ndcg),4),
                            "p50_ms":round(statistics.median(latencies),3),
                            "p95_ms":round(percentile(latencies,.95),3),
                            "usd_per_proposal":0.0,
                            "num_labeled_nonempty_jobs":len(recalls),
                            "by_job":breakdown}
    sample = ProposalDraft(text="I built an unverified payment system.\nI built Support Search RAG using Python, FastAPI, RAG.",
                           claims=[Claim(sentence="I built an unverified payment system.",evidence_ids=[]),
                                   Claim(sentence="I built Support Search RAG using Python, FastAPI, RAG.",
                                         evidence_ids=["ai-01"])])
    after = verify(sample,evidence("ai_engineer"))
    results["claim_check"] = {"before_unsupported":1,"after_unsupported_in_text":
                              int("unverified payment" in after.text),
                              "sample_size":1, "after_text":after.text}
    return {"dataset":"synthetic local six-job set", "method":"deterministic lexical fallback; no LLM",
            "variants":results}


if __name__ == "__main__":
    output = ROOT/"evals/results/rag.json"
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(evaluate(),indent=2)+"\n")
    print(f"Wrote {output}")
