from __future__ import annotations
from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from rag.ingest.loaders import evidence, persona
from rag.retriever import rank

mcp = MCPServer("GigBid Portfolio", instructions="Read-only, synthetic evidence")
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True)


@mcp.tool(annotations=READ)
def search_evidence(persona_id: str, requirement: str, k: int = 5,
                    filters: dict | None = None) -> list[dict]:
    """Search portfolio evidence for a requirement; returns provenance and outcome."""
    if not 1 <= k <= 20:
        raise ValueError("k must be 1..20")
    items = evidence(persona_id)
    if filters:
        items = [i for i in items if all(getattr(i, key, None) == val
                 for key, val in filters.items() if key in {"type", "project", "outcome"})]
    return [e.model_dump() for e in rank(requirement, items, k=k)]


@mcp.tool(annotations=READ)
def get_case_study(persona_id: str, item_id: str) -> dict:
    """Get a complete portfolio item by ID."""
    return next(e.model_dump() for e in evidence(persona_id) if e.id == item_id)


@mcp.tool(annotations=READ)
def list_skills(persona_id: str) -> list[str]:
    """List skills the freelancer explicitly lists."""
    return persona(persona_id)["skills"]


@mcp.resource("portfolio://case/{persona_id}/{item_id}")
def case_resource(persona_id: str, item_id: str) -> str:
    return get_case_study(persona_id, item_id)["text"]


@mcp.resource("portfolio://proposal/{persona_id}/{item_id}")
def proposal_resource(persona_id: str, item_id: str) -> str:
    return get_case_study(persona_id, item_id)["text"]


@mcp.prompt(title="Answer a screening question from portfolio")
def answer_screening(question: str, persona_id: str) -> str:
    return (f"Answer {question!r} using only cited evidence from the "
            f"{persona_id} portfolio. Say when evidence is missing.")


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8022)
