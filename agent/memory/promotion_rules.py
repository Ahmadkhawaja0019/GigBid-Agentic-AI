"""Only explicit, repeated user actions become durable style memory."""
from __future__ import annotations


def promote_style(edits: list[dict]) -> list[str]:
    counts: dict[str, int] = {}
    for edit in edits:
        before, after = edit.get("before", ""), edit.get("after", "")
        if before.startswith("Hello,") and not after.startswith("Hello,"):
            counts["skip generic greeting"] = counts.get("skip generic greeting", 0) + 1
        if "passionate" in before.lower() and "passionate" not in after.lower():
            counts["avoid passionate"] = counts.get("avoid passionate", 0) + 1
    return [rule for rule, count in counts.items() if count >= 3]


def promote_outcome(records: list[dict]) -> dict[str, float]:
    """Require 5 observed outcomes per category before storing a smoothed reply rate."""
    categories: dict[str, list[bool]] = {}
    for record in records:
        if record.get("status") in {"replied", "ignored"}:
            categories.setdefault(record["category"], []).append(record["status"] == "replied")
    return {category: (sum(values) + 1) / (len(values) + 2)
            for category, values in categories.items() if len(values) >= 5}
