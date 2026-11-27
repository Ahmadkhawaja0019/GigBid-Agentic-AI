from __future__ import annotations

from pydantic import BaseModel, Field


class Evidence(BaseModel):
    id: str
    persona: str
    type: str
    project: str
    title: str
    text: str
    source: str
    date: str = ""
    skills: list[str] = Field(default_factory=list)
    outcome: str = ""


class JobSpec(BaseModel):
    id: str
    title: str
    description: str
    requirements: list[str]
    budget: float = Field(ge=0)
    connects: int = Field(ge=0)
    client_id: str
    screening_questions: list[str] = Field(default_factory=list)
    timeline: str = ""


class RiskReport(BaseModel):
    score: float = Field(ge=0, le=1)
    flags: list[str] = Field(default_factory=list)
    injected_instruction: bool = False
    client_quality: str = ""


class FitReport(BaseModel):
    score: float = Field(ge=0, le=1)
    evidence_by_requirement: dict[str, list[Evidence]] = Field(default_factory=dict)
    missing: list[str] = Field(default_factory=list)


class BidDecision(BaseModel):
    action: str
    reasons: list[str]


class PriceQuote(BaseModel):
    amount: float = Field(ge=0)
    connects: int = Field(ge=0)
    rationale: str
    within_budget: bool


class Claim(BaseModel):
    sentence: str
    evidence_ids: list[str]
    status: str = "supported"


class ProposalDraft(BaseModel):
    text: str
    claims: list[Claim]
    screening_answers: dict[str, str] = Field(default_factory=dict)


class Critique(BaseModel):
    passed: bool
    issues: list[str] = Field(default_factory=list)


class ComplianceVerdict(BaseModel):
    allowed: bool
    reasons: list[str] = Field(default_factory=list)


class Approval(BaseModel):
    action: str
    edited_text: str | None = None
    reason: str = ""
