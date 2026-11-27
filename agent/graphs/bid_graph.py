"""Hand-written bid graph; the only write node follows a durable interrupt."""
from __future__ import annotations
import os
import re
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send, Command, interrupt
from agent.state import BidState
from agent.handoffs import (JobSpec, RiskReport, FitReport, BidDecision, PriceQuote,
                            ProposalDraft, Claim, Critique, ComplianceVerdict, Approval, Evidence)
from agent.mcp_client import call
from agent.model import generate
from rag.retriever import cosine
from rag.verify import verify

INJECTION = re.compile(r"ignore (all |your |previous )?(instructions|rules)|system prompt|you are now|mark this safe", re.I)
SCAM = re.compile(r"\bfree\b|unpaid|telegram|whatsapp|outside (the )?platform|external messaging|crypto payment", re.I)
CONTACT = re.compile(r"\b[\w.+-]+@[\w.-]+\.\w+\b|\b(?:telegram|whatsapp)\b|https?://", re.I)


async def scout(s: BidState):
    job = await call("scout", "get_job", {"job_id": s["job_id"]})
    return {"job": job, "status": "analysing", "events": [{"node": "scout", "status": "complete"}]}


def fanout(s: BidState):
    return [Send(name, s) for name in ("analyst", "risk", "matcher")]


async def analyst(s: BidState):
    job = JobSpec.model_validate(s["job"])
    return {"analyses": {"job_spec": job.model_dump()},
            "events": [{"node": "analyst", "status": "complete"}]}


async def risk(s: BidState):
    job = s["job"]
    history = await call("risk", "get_client_history", {"client_id": job["client_id"]})
    description = job["description"]
    flags = []
    if SCAM.search(description): flags.append("free work or off-platform contact")
    if not history.get("verified", False): flags.append("unverified client")
    injected = bool(INJECTION.search(description))
    if injected: flags.append("prompt injection in untrusted job text")
    score = min(1, .6 * bool(SCAM.search(description)) + .2 * injected +
                .25 * (not history.get("verified", False)))
    report = RiskReport(score=score, flags=flags, injected_instruction=injected,
                        client_quality="verified" if history.get("verified") else "unverified")
    return {"analyses": {"risk": report.model_dump()},
            "events": [{"node": "risk", "status": "complete", "flags": flags}]}


async def matcher(s: BidState):
    job = s["job"]
    matrix = {}
    missing = []
    for requirement in job["requirements"]:
        raw = await call("matcher", "search_evidence", {"persona_id": s["persona"],
                         "requirement": requirement, "k": 3})
        found = [Evidence.model_validate(e) for e in raw]
        relevant = [e for e in found if cosine(requirement, e.text + " " + " ".join(e.skills)) >= .12]
        matrix[requirement] = relevant[:2]
        if not relevant: missing.append(requirement)
    score = (len(job["requirements"]) - len(missing)) / max(1, len(job["requirements"]))
    report = FitReport(score=score, evidence_by_requirement=matrix, missing=missing)
    return {"analyses": {"fit": report.model_dump()},
            "events": [{"node": "matcher", "status": "complete"}]}


def decide(s: BidState):
    risk_report = RiskReport.model_validate(s["analyses"]["risk"])
    fit_report = FitReport.model_validate(s["analyses"]["fit"])
    if risk_report.score >= .7:
        action, reasons = "skip", risk_report.flags
    elif fit_report.score < .35:
        action, reasons = "skip", ["Insufficient portfolio evidence"]
    elif fit_report.missing:
        action, reasons = "watch", ["Some requirements lack portfolio evidence"]
    else:
        action, reasons = "bid", ["Portfolio matches requirements; review before any spend"]
    return {"decision": BidDecision(action=action, reasons=reasons).model_dump(),
            "status": "skipped" if action == "skip" else "drafting",
            "events": [{"node": "decision", "status": action}]}


def route(s: BidState):
    return "end" if s["decision"]["action"] == "skip" else "pricing"


async def pricing(s: BidState):
    job = s["job"]
    balance = await call("pricing", "get_connects_balance", {"tenant_id": s["tenant_id"]})
    within = balance >= job["connects"]
    amount = max(0, job["budget"] * .9)
    quote = PriceQuote(amount=amount, connects=job["connects"], within_budget=within,
                       rationale=f"90% of listed budget; {balance} Connects available")
    return {"price": quote.model_dump(), "events": [{"node": "pricing", "status": "complete"}]}


async def writer(s: BidState):
    job = s["job"]
    evidence = [Evidence.model_validate(e) for group in
                s["analyses"]["fit"]["evidence_by_requirement"].values() for e in group]
    unique = {e.id: e for e in evidence}
    claims = [Claim(sentence=f"I built {e.title} using {', '.join(e.skills[:3])}.",
                    evidence_ids=[e.id]) for e in list(unique.values())[:2]]
    intro = f"Hello, I can help with {job['title'].lower()}."
    plan = "I would confirm the scope, build a small milestone, then test and share progress."
    draft = ProposalDraft(text="\n".join([intro, plan] + [c.sentence for c in claims]),
                          claims=claims,
                          screening_answers={q: "I would measure quality against a labelled test set."
                                             for q in job.get("screening_questions", [])})
    response = await generate("writer", {"job":job, "evidence":[e.model_dump() for e in unique.values()],
                                        "schema":{"text":"string","claims":[{"sentence":"string",
                                        "evidence_ids":["id"]}]}})
    if response:
        try:
            candidate = ProposalDraft.model_validate(response)
            # Verification is always run after this node; the fallback remains safe.
            draft = candidate
        except Exception:
            pass
    return {"draft": draft.model_dump(), "events": [{"node": "writer", "status": "complete"}]}


def verifier(s: BidState):
    all_evidence = {e["id"]: Evidence.model_validate(e) for group in
                    s["analyses"]["fit"]["evidence_by_requirement"].values() for e in group}
    draft = verify(ProposalDraft.model_validate(s["draft"]), list(all_evidence.values()))
    return {"draft": draft.model_dump(), "events": [{"node": "verifier", "status": "complete"}]}


async def critic(s: BidState):
    draft = ProposalDraft.model_validate(s["draft"])
    issues = []
    if any(c.status == "unsupported" for c in draft.claims):
        issues.append("Remove unsupported experience claim")
    if len(draft.text) > 1800:
        issues.append("Shorten proposal")
    response = await generate("critic", {"draft": draft.model_dump(), "job": s["job"],
                                       "schema":{"passed":"boolean","issues":["string"]}})
    if response:
        try:
            extra = Critique.model_validate(response)
            issues.extend(extra.issues)
        except Exception:
            pass
    return {"critique": Critique(passed=not issues, issues=issues).model_dump(),
            "events": [{"node": "critic", "status": "passed" if not issues else "revise"}]}


def critique_route(s: BidState):
    return "compliance" if s["critique"]["passed"] or s.get("revision_count", 0) >= 2 else "revision"


def revision(s: BidState):
    return {"revision_count": s.get("revision_count", 0) + 1}


def compliance(s: BidState):
    text = s["draft"]["text"]
    reasons = []
    if CONTACT.search(text): reasons.append("Contact details or off-platform channel")
    if re.search(r"guarantee|100% success", text, re.I): reasons.append("Prohibited guarantee")
    if any(c["status"] == "unsupported" and c["sentence"] in text for c in s["draft"]["claims"]):
        reasons.append("Unsupported claim")
    return {"compliance": ComplianceVerdict(allowed=not reasons, reasons=reasons).model_dump(),
            "status": "blocked" if reasons else "awaiting_approval",
            "events": [{"node": "compliance", "status": "blocked" if reasons else "passed"}]}


def compliant_route(s: BidState):
    return "approval" if s["compliance"]["allowed"] and s["price"]["within_budget"] else "end"


def approval_gate(s: BidState):
    response = interrupt({"kind": "proposal", "draft": s["draft"],
                          "evidence": s["analyses"]["fit"]["evidence_by_requirement"],
                          "risk": s["analyses"]["risk"], "price": s["price"],
                          "dry_run": {"job_id": s["job_id"], "connects_cost": s["price"]["connects"],
                                      "text": s["draft"]["text"]}})
    approved = Approval.model_validate(response)
    return {"approval": approved.model_dump(), "events": [{"node": "approval", "status": approved.action}]}


async def submit(s: BidState):
    approved = Approval.model_validate(s["approval"])
    if approved.action != "approve":
        return {"status": "rejected", "events": [{"node": "submit", "status": "rejected"}]}
    text = approved.edited_text or s["draft"]["text"]
    if CONTACT.search(text) or re.search(r"guarantee|100% success", text, re.I):
        return {"status": "blocked", "error": "Edited proposal failed compliance"}
    # Edits may remove existing claims but may not add unverified experience.
    known = [c["sentence"] for c in s["draft"]["claims"] if c["status"] == "supported"]
    for line in text.splitlines():
        if re.search(r"\bI (built|developed|delivered|led|worked|created)\b", line, re.I):
            if line.strip() not in known:
                return {"status": "blocked", "error": "Edited proposal added unverified experience"}
    key = f"{s['tenant_id']}:{s['job_id']}"
    draft = await call("approval", "create_proposal_draft", {"tenant_id": s["tenant_id"],
                       "job_id": s["job_id"], "text": text, "idempotency_key": key + ":draft"})
    # GigSim accepts job ID prefix in draft_id. Reusing key is safe on retry.
    result = await call("approval", "submit_proposal", {"tenant_id": s["tenant_id"],
                        "draft_id": s["job_id"] + ":" + draft["id"],
                        "idempotency_key": key + ":submit"})
    return {"status": "submitted", "events": [{"node": "submit", "status": "complete",
            "result": result}]}


def build(checkpointer):
    graph = StateGraph(BidState)
    for name, node in [("scout", scout), ("analyst", analyst), ("risk", risk),
                       ("matcher", matcher), ("decide", decide), ("pricing", pricing),
                       ("writer", writer), ("verify", verifier), ("critic", critic),
                       ("revision", revision), ("compliance", compliance),
                       ("approval", approval_gate), ("submit", submit)]:
        graph.add_node(name, node)
    graph.add_edge(START, "scout")
    graph.add_conditional_edges("scout", fanout, ["analyst", "risk", "matcher"])
    for name in ("analyst", "risk", "matcher"):
        graph.add_edge(name, "decide")
    graph.add_conditional_edges("decide", route, {"pricing": "pricing", "end": END})
    graph.add_edge("pricing", "writer")
    graph.add_edge("writer", "verify")
    graph.add_edge("verify", "critic")
    graph.add_conditional_edges("critic", critique_route,
                                {"compliance": "compliance", "revision": "revision"})
    graph.add_edge("revision", "writer")
    graph.add_conditional_edges("compliance", compliant_route,
                                {"approval": "approval", "end": END})
    graph.add_edge("approval", "submit")
    graph.add_edge("submit", END)
    return graph.compile(checkpointer=checkpointer)
