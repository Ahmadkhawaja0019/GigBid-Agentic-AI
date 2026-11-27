from __future__ import annotations
import operator
from typing import Annotated, TypedDict


class BidState(TypedDict, total=False):
    tenant_id: str
    persona: str
    job_id: str
    job: dict
    analyses: Annotated[dict, lambda a, b: {**a, **b}]
    events: Annotated[list[dict], operator.add]
    decision: dict
    price: dict
    draft: dict
    critique: dict
    compliance: dict
    approval: dict
    revision_count: int
    status: str
    error: str


class ConversationState(TypedDict, total=False):
    tenant_id: str
    conversation_id: str
    message: str
    intent: str
    draft: str
    slots: list[str]
    approval: dict
    status: str
    events: Annotated[list[dict], operator.add]
