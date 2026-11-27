"""X2: repeatable synthetic proposal A/B experiment (no real clients)."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
JOBS=json.loads((ROOT/"gigsim/jobs.json").read_text())


def outcome(client: str, job: dict, strategy: str, trial: int) -> bool:
    """Fixed hidden preference: some clients dislike generic openings."""
    digest=int(hashlib.sha256(f"{client}:{job['id']}:{trial}".encode()).hexdigest()[:8],16)
    threshold=.32 if strategy=="evidence_first" else .22
    if job["id"]=="j-103": return False
    return (digest/0xffffffff)<threshold


def evaluate(n=60):
    # Pair each synthetic opportunity across strategies; no randomised human panel.
    rows=[]
    for trial in range(n):
        job=JOBS[trial%len(JOBS)]
        rows.append({"trial":trial,"job":job["id"],
                     "generic":outcome(job["client_id"],job,"generic",trial),
                     "evidence_first":outcome(job["client_id"],job,"evidence_first",trial)})
    a=sum(r["generic"] for r in rows)
    b=sum(r["evidence_first"] for r in rows)
    p1,p2=a/n,b/n
    b_only=sum(r["evidence_first"] and not r["generic"] for r in rows)
    a_only=sum(r["generic"] and not r["evidence_first"] for r in rows)
    discordant=a_only+b_only
    # Two-sided exact McNemar/binomial test on paired disagreements.
    p=min(1.0,2*sum(math.comb(discordant,k) for k in
          range(min(a_only,b_only)+1))/2**discordant) if discordant else 1.0
    return {"dataset":"60 deterministic synthetic paired opportunities from 6 local templates",
            "generic_replies":a,"evidence_first_replies":b,
            "generic_rate":round(p1,4),"evidence_first_rate":round(p2,4),
            "paired_exact_p":round(p,4),
            "note":"Exact paired test on deterministic simulator responses, not real client evidence.",
            "rows":rows}


if __name__=="__main__":
    path=ROOT/"evals/results/extension_ab.json"
    path.write_text(json.dumps(evaluate(),indent=2)+"\n")
    print(f"Wrote {path}")
