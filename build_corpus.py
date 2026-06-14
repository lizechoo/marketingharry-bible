#!/usr/bin/env python
"""Merge posts.json + OCR (.md) + transcripts (.txt) into one corpus.
Classify each post into teaching domains (keyword rules over caption+ocr).
Outputs:
  analysis/corpus.jsonl              (one record per post, w/ full text)
  analysis/by_domain/<domain>.md     (records grouped by domain, eng-sorted)
  analysis/corpus_summary.json       (counts)
"""
import json, os, re, glob
from collections import defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
OCR = f"{BASE}/ocr"; TR = f"{BASE}/transcripts"
posts = json.load(open(f"{BASE}/raw/posts.json"))

# index OCR md by shortCode
ocr_by_sc = defaultdict(list)
for f in glob.glob(f"{OCR}/*.md"):
    name = os.path.basename(f)[:-3]  # strip .md
    # carousel: <sc>__NN.jpg ; single: <sc>.jpg
    m = re.match(r"^(.*?)__(\d+)\.jpg$", name)
    if m:
        sc, idx = m.group(1), int(m.group(2))
    else:
        sc = re.sub(r"\.(jpg|jpeg|png|webp)$", "", name); idx = 0
    txt = open(f, errors="ignore").read().strip()
    if txt:
        ocr_by_sc[sc].append((idx, txt))
def ocr_text(sc):
    parts = sorted(ocr_by_sc.get(sc, []))
    return "\n--- slide ---\n".join(t for _, t in parts)

def tr_text(sc):
    p = f"{TR}/{sc}.txt"
    return open(p, errors="ignore").read().strip() if os.path.exists(p) else ""

# domain keyword rules (caption+ocr). multi-label allowed.
DOMAINS = {
  "growth_strategy": r"\b(grow|growth|algorithm|reach|niche|follower|followers|profile views|growth math)\b",
  "content_systems": r"\b(batch|repurpos|posts per|per day|per week|workflow|system|consisten|1400|1500|daily|every day|production|faster)\b",
  "carousels": r"\b(carousel|slide|swipe|alignment|post size|dimensions|cover slide)\b",
  "reels_video": r"\b(reel|reels|video|watch time|retention|hook.*video|b-roll|edit)\b",
  "hooks_copy": r"\b(hook|headline|first line|caption|copywrit|cta|call to action|words|writing)\b",
  "ai_tools": r"\b(ai|chatgpt|prompt|prompts|tool|tools|automation|gpt)\b",
  "bio_profile": r"\b(bio|profile pic|highlight|username|link in bio|profile optim)\b",
  "stories": r"\b(story|stories|story idea|sticker|poll)\b",
  "psychology_mindset": r"\b(psycholog|mindset|mental|cringe|quit|fear|discipline|motivat|consistency|belief|patience)\b",
  "quality_quantity": r"\b(quality|quantity|volume|perfection|good enough|done is better)\b",
  "collabs": r"\b(collab|collaboration|partnership|shoutout|dm script)\b",
  "leadgen_funnel": r"\b(comment\s+[A-Z0-9]{2,}|manychat|dm|newsletter|email list|lead magnet|free guide|funnel)\b",
  "engagement": r"\b(engagement|save|shares|comment|reply|community|engage)\b",
  "branding": r"\b(brand|branding|personal brand|identity|positioning|authority|trust)\b",
}

records = []
for p in posts:
    sc = p.get("shortCode") or p.get("id")
    cap = p.get("caption") or ""
    typ = p.get("type")
    ot = ocr_text(sc) if typ in ("Sidecar","Image") else ""
    tt = tr_text(sc) if (typ=="Video" or p.get("videoUrl")) else ""
    blob = f"{cap}\n{ot}\n{tt}".lower()
    doms = [d for d,rx in DOMAINS.items() if re.search(rx, blob, re.I)]
    if not doms: doms = ["uncategorized"]
    rec = {"sc":sc,"type":typ,"url":p.get("url"),
           "likes":p.get("likesCount"),"comments":p.get("commentsCount"),
           "plays":p.get("videoPlayCount"),
           "eng":(p.get("likesCount") or 0)+5*(p.get("commentsCount") or 0),
           "caption":cap,"ocr":ot,"transcript":tt,"domains":doms}
    records.append(rec)

records.sort(key=lambda r:r["eng"], reverse=True)
os.makedirs(f"{BASE}/analysis/by_domain", exist_ok=True)
with open(f"{BASE}/analysis/corpus.jsonl","w") as fh:
    for r in records: fh.write(json.dumps(r)+"\n")

# per-domain markdown (eng-sorted), include caption+ocr/transcript
by_dom = defaultdict(list)
for r in records:
    for d in r["domains"]: by_dom[d].append(r)
summary = {}
for d, rs in by_dom.items():
    summary[d] = len(rs)
    L = [f"# Domain: {d} ({len(rs)} posts)\n"]
    for r in rs:
        body = r["ocr"] or r["transcript"] or ""
        L.append(f"## {r['sc']} | {r['type']} | eng {r['eng']} (L{r['likes']} C{r['comments']}) | {r['url']}")
        L.append(f"CAPTION: {r['caption'][:1200]}")
        if body:
            L.append(f"SLIDES/TRANSCRIPT:\n{body[:4000]}")
        L.append("")
    open(f"{BASE}/analysis/by_domain/{d}.md","w").write("\n".join(L))
json.dump(summary, open(f"{BASE}/analysis/corpus_summary.json","w"), indent=1)
print("corpus records:", len(records))
print("domain counts:", json.dumps(summary, indent=1))
ocr_posts = sum(1 for r in records if r["ocr"])
tr_posts = sum(1 for r in records if r["transcript"])
print(f"posts with OCR: {ocr_posts} | with transcript: {tr_posts}")
