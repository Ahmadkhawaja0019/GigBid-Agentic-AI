"""Render the reviewed write-up into the static public site with stdlib only."""
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / "docs/TECHNICAL_WRITEUP_DRAFT.md").read_text(encoding="utf-8")
sections = []
for block in source.strip().split("\n\n"):
    block = block.strip()
    if block.startswith("# "):
        sections.append(f"<h1>{escape(block[2:])}</h1>")
    elif block.startswith("* "):
        sections.append(f"<p>{escape(block)}</p>")
    else:
        sections.append(f"<p>{escape(block.strip('*'))}</p>")
target = ROOT / "apps/web/public/write-up/index.html"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text("""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>GigBid | R&D write-up</title>
<style>body{margin:0;background:#f5f7f4;color:#203633;font:18px/1.7 system-ui,sans-serif}
main{max-width:760px;margin:40px auto;padding:30px 32px;background:white;border-radius:14px}
h1{font-size:clamp(32px,5vw,50px);line-height:1.13;color:#175b4f}
.note{font-size:14px;color:#536660;border-bottom:1px solid #dce6df;padding-bottom:20px}
p{margin:1.25em 0}a{color:#176957}footer{font-size:14px;border-top:1px solid #dce6df;padding-top:18px}
@media(max-width:800px){main{margin:0;padding:24px;border-radius:0}}</style></head><body><main>
<div class="note">GigBid · AI-4016 · Synthetic local evaluation</div>""" +
"\n".join(sections) + "\n<footer>Source and reproducible results: "
"<a href=\"https://github.com/Ahmadkhawaja0019/GigBid-Agentic-AI\">GitHub repository</a>. "
"<a href=\"../\">Explore the synthetic demo</a>.</footer></main></body></html>", encoding="utf-8")
print(target)
