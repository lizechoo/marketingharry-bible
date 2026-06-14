#!/usr/bin/env python
"""Merge all teachings + meta-signals into ONE clean markdown for NotebookLM ingestion.
NotebookLM reads markdown/plain text best (HTML tags pollute grounding). Output =
marketingharry-bible.md — a single source-of-truth document."""
import os
BASE = os.path.dirname(os.path.abspath(__file__)); AN = f"{BASE}/analysis"

ORDER = [
    ("growth_strategy","Growth Strategy"),("content_systems","Content Systems & Volume"),
    ("carousels","Carousel Mastery"),("hooks_copy","Hooks & Copywriting"),
    ("engagement","Engagement"),("reels_video","Reels & Video"),("ai_tools","AI for Content"),
    ("bio_stories","Bio & Stories"),("branding","Branding"),("leadgen_funnel","Lead-Gen Funnel"),
    ("psychology_collabs","Psychology & Collaborations"),
]
parts = []
parts.append("""# The MarketingHarry Bible — The Complete Teachings

A study textbook compiled from @marketingharry's own Instagram content: 1,000 posts
(577 carousels, 338 single images, 49 reels), OCR'd and reel-transcribed, then synthesized
into eleven teaching domains. He is an educator — his posts are the curriculum. The
education he delivers (named frameworks, step-by-step processes, rules, verbatim quotes)
is extracted below; engagement figures only rank which lessons landed hardest.

---
""")

# meta-signals up front (the empirical backbone)
mr = f"{AN}/metadata_report.md"
if os.path.exists(mr):
    parts.append("# PART 0 — The Evidence (data signals from 1,000 posts)\n")
    parts.append(open(mr, encoding="utf-8").read().strip())
    parts.append("\n\n---\n")

for i,(stem,title) in enumerate(ORDER,1):
    p = f"{AN}/teachings_{stem}.md"
    if not os.path.exists(p): continue
    body = open(p, encoding="utf-8").read().strip()
    parts.append(f"\n# PART {i} — {title}\n")
    parts.append(body)
    parts.append("\n\n---\n")

out = f"{BASE}/marketingharry-bible.md"
open(out,"w",encoding="utf-8").write("\n".join(parts))
print(f"[notebooklm] wrote {out} ({os.path.getsize(out):,} bytes)")
