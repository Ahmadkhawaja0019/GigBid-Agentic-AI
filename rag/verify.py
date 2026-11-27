from __future__ import annotations
import re
from agent.handoffs import Claim, Evidence, ProposalDraft
from rag.retriever import cosine

EXPERIENCE = re.compile(r"\b(I|we)\s+(have|built|developed|delivered|led|worked|created)\b", re.I)


def verify(draft: ProposalDraft, evidence: list[Evidence]) -> ProposalDraft:
    by_id = {e.id: e for e in evidence}
    claims = []
    kept = []
    for claim in draft.claims:
        matched = [by_id[i] for i in claim.evidence_ids if i in by_id]
        supported = bool(matched) and max(
            cosine(claim.sentence, e.text + " " + e.title + " " + " ".join(e.skills))
            for e in matched
        ) >= .12
        status = "supported" if supported else "unsupported"
        claims.append(claim.model_copy(update={"status": status}))
        if supported:
            kept.append(claim.sentence)
    # Keep client-facing plan lines; drop any new experience claim without a citation.
    other = [line for line in draft.text.splitlines() if
             line.strip() and not EXPERIENCE.search(line) and
             line.strip() not in {c.sentence for c in draft.claims}]
    return draft.model_copy(update={"text": "\n".join(other + kept), "claims": claims})
