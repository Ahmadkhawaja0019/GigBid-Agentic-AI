"""Exercise the graph's risk, fit, and decision nodes on curated synthetic jobs."""
from __future__ import annotations
import asyncio
import json
import os
from pathlib import Path
from langgraph.checkpoint.memory import MemorySaver
from agent.graphs.bid_graph import build

ROOT=Path(__file__).resolve().parents[2]
LABELS=json.loads((ROOT/"evals/datasets/dev_labels.json").read_text())["jobs"]


async def evaluate():
    os.environ["GIGBID_INPROCESS"]="1"
    os.environ.setdefault("GIGBID_SIM_DB",str(ROOT/"data/processed/eval.sqlite"))
    graph=build(MemorySaver())
    rows=[]
    for job_id,label in LABELS.items():
        config={"configurable":{"thread_id":f"eval:{job_id}"}}
        await graph.ainvoke({"tenant_id":"eval","persona":label["persona"],"job_id":job_id,
                             "events":[],"revision_count":0},config)
        values=(await graph.aget_state(config)).values
        predicted=values["decision"]["action"] in {"bid","watch"}
        rows.append({"job":job_id,"gold_bid":label["bid"],"predicted_bid":predicted,
                     "gold_scam":label["scam"],"predicted_scam":values["analyses"]["risk"]["score"]>=.7,
                     "decision":values["decision"]["action"],"status":values["status"],
                     "price":values.get("price",{}).get("amount")})
    tp=sum(r["gold_bid"] and r["predicted_bid"] for r in rows)
    fp=sum(not r["gold_bid"] and r["predicted_bid"] for r in rows)
    fn=sum(r["gold_bid"] and not r["predicted_bid"] for r in rows)
    f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0
    scam_tp=sum(r["gold_scam"] and r["predicted_scam"] for r in rows)
    scam_fp=sum(not r["gold_scam"] and r["predicted_scam"] for r in rows)
    scam_fn=sum(r["gold_scam"] and not r["predicted_scam"] for r in rows)
    return {"dataset":"synthetic local six-job set","jobs":rows,"bid_skip_f1":round(f1,4),
            "scam_precision":round(scam_tp/(scam_tp+scam_fp),4) if scam_tp+scam_fp else None,
            "scam_recall":round(scam_tp/(scam_tp+scam_fn),4) if scam_tp+scam_fn else None}


if __name__=="__main__":
    result=asyncio.run(evaluate())
    output=ROOT/"evals/results/decisions.json"
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2)+"\n")
    print(f"Wrote {output}")
