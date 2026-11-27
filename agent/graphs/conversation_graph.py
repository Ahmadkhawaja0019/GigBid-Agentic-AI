from __future__ import annotations
import re
import hashlib
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt
from agent.state import ConversationState
from agent.mcp_client import call


def classify(s: ConversationState):
    msg = s["message"].lower()
    if re.search(r"telegram|whatsapp|payment outside|free work", msg):
        intent = "scam_signal"
    elif re.search(r"interview|call|meeting", msg):
        intent = "interview"
    elif re.search(r"rate|price|budget", msg):
        intent = "negotiation"
    else:
        intent = "question"
    return {"intent": intent, "events": [{"node": "classify", "intent": intent}]}


async def liaison(s: ConversationState):
    if s["intent"] == "scam_signal":
        draft = "Thank you. I can only continue through the marketplace."
        slots = []
    elif s["intent"] == "interview":
        slots = await call("liaison", "free_slots", {"tenant_id": s["tenant_id"]})
        draft = f"Thanks for the invitation. I can meet at {slots[0]} or {slots[1]}."
    elif s["intent"] == "negotiation":
        slots = []
        draft = "Thanks. Could you share the deliverables and budget range so I can propose a scope?"
    else:
        slots = []
        draft = "Thanks for reaching out. Could you share the expected deliverables and timeline?"
    return {"draft": draft, "slots": slots, "events": [{"node": "liaison", "status": "drafted"}]}


def approval_gate(s: ConversationState):
    response = interrupt({"kind": "message", "draft": s["draft"], "slots": s["slots"],
                          "intent": s["intent"]})
    return {"approval": response, "events": [{"node": "approval", "status": response["action"]}]}


async def send(s: ConversationState):
    if s["approval"]["action"] != "approve":
        return {"status": "rejected"}
    text = s["approval"].get("edited_text") or s["draft"]
    if re.search(r"telegram|whatsapp|\b[\w.+-]+@[\w.-]+\.\w+\b", text, re.I):
        return {"status": "blocked"}
    digest = hashlib.sha256(s['message'].encode()).hexdigest()[:16]
    key = f"{s['tenant_id']}:{s['conversation_id']}:{digest}"
    result = await call("approval", "send_message", {"tenant_id": s["tenant_id"],
                        "conversation_id": s["conversation_id"],
                        "text": text, "idempotency_key": key})
    return {"status": "sent", "events": [{"node": "send", "result": result}]}


def build(checkpointer):
    graph = StateGraph(ConversationState)
    for name, node in [("classify", classify), ("liaison", liaison),
                       ("approval", approval_gate), ("send", send)]:
        graph.add_node(name, node)
    graph.add_edge(START, "classify")
    graph.add_edge("classify", "liaison")
    graph.add_edge("liaison", "approval")
    graph.add_edge("approval", "send")
    graph.add_edge("send", END)
    return graph.compile(checkpointer=checkpointer)
