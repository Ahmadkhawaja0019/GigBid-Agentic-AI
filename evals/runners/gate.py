import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]/"results"
rag=json.loads((root/"rag.json").read_text())
decisions=json.loads((root/"decisions.json").read_text())
assert decisions["bid_skip_f1"] >= .7, "Decision F1 regressed"
assert rag["variants"]["claim_check"]["after_unsupported_in_text"] == 0, "Unsupported claim survived"
print("Synthetic smoke gates passed")
