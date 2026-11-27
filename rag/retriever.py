"""Deterministic CPU retrieval fallback; V0 uses hashed text vectors.

The open embedding/reranker services can replace these scoring functions without
changing the variant interface. Scores from this fallback must be labelled as such.
"""
from __future__ import annotations
from collections import Counter
from math import log, sqrt
import re
from agent.handoffs import Evidence

TOKEN = re.compile(r"[a-z0-9][a-z0-9.+#-]*", re.I)


def words(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


def cosine(a: str, b: str) -> float:
    aa, bb = Counter(words(a)), Counter(words(b))
    dot = sum(v * bb.get(k, 0) for k, v in aa.items())
    na = sqrt(sum(v * v for v in aa.values()))
    nb = sqrt(sum(v * v for v in bb.values()))
    return dot / (na * nb) if na and nb else 0.0


def bm25(query: str, items: list[Evidence]) -> list[float]:
    docs = [words(i.text + " " + i.title + " " + " ".join(i.skills)) for i in items]
    n = len(docs)
    if not n:
        return []
    avg = sum(map(len, docs)) / n or 1
    df = Counter(t for d in docs for t in set(d))
    out = []
    for doc in docs:
        tf = Counter(doc)
        length = len(doc)
        out.append(sum(
            log(1 + (n - df[t] + .5) / (df[t] + .5)) *
            tf[t] * 2.2 / (tf[t] + 1.2 * (.25 + .75 * length / avg))
            for t in set(words(query)) if tf[t]
        ))
    return out


def rank(query: str, items: list[Evidence], variant: str = "v8", k: int = 5,
         requirements: list[str] | None = None) -> list[Evidence]:
    if not items:
        return []
    if variant == "v0":
        scores = [cosine(query, i.text) for i in items]
    elif variant == "v1":
        queries = requirements or [query]
        scores = [sum(cosine(q, i.text + " " + i.title + " " + " ".join(i.skills))
                      for q in queries) for i in items]
    else:
        dense = sorted(range(len(items)), key=lambda j: cosine(query, items[j].text), reverse=True)
        sparse_scores = bm25(query, items)
        sparse = sorted(range(len(items)), key=lambda j: sparse_scores[j], reverse=True)
        dr, sr = {j: p for p, j in enumerate(dense)}, {j: p for p, j in enumerate(sparse)}
        scores = [1 / (60 + dr[j] + 1) + 1 / (60 + sr[j] + 1) for j in range(len(items))]
        if variant in {"v3", "v8"}:
            scores = [s + .08 * max(
                [cosine(r, i.text + " " + " ".join(i.skills))
                 for r in (requirements or [query])], default=0)
                for s, i in zip(scores, items)]
    result = [items[j] for j in sorted(range(len(items)), key=lambda j: (-scores[j], items[j].id))[:k]]
    if variant == "v8" and requirements:
        missing = [r for r in requirements if max(
            [cosine(r, i.text + " " + " ".join(i.skills)) for i in result], default=0) < .12]
        if missing:
            extra = [i for i in rank(" ".join(missing), items, "v2", k) if i.id not in {x.id for x in result}]
            result = (result + extra)[:k]
    return result
