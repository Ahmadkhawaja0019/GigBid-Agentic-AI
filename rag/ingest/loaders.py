from __future__ import annotations
import json
from pathlib import Path
from agent.handoffs import Evidence

ROOT = Path(__file__).resolve().parents[2]


def persona(persona_id: str) -> dict:
    allowed = {"ai_engineer", "web_developer", "data_analyst"}
    if persona_id not in allowed:
        raise ValueError("Unknown persona")
    return json.loads((ROOT / "data" / "personas" / f"{persona_id}.json").read_text())


def evidence(persona_id: str) -> list[Evidence]:
    return [Evidence.model_validate(x) for x in persona(persona_id)["evidence"]]


def ingest_markdown(persona_id: str, path: Path, project: str) -> list[Evidence]:
    source = path.read_text(encoding="utf8")
    return [Evidence(id=f"{project}-{n}", persona=persona_id, type="markdown",
                     project=project, title=path.name, text=source[i:i+800],
                     source=str(path)) for n, i in enumerate(range(0, len(source), 650))]
