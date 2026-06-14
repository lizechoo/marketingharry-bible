#!/usr/bin/env python
"""Statistical teardown of all 1000 @marketingharry posts (metadata only).
Outputs analysis/metadata_stats.json (machine) + analysis/metadata_report.md (human).
Think-in-code: summarize, never dump raw."""
import json, re, os, statistics as st
from collections import Counter, defaultdict
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
items = json.load(open(f"{BASE}/raw/posts.json"))
def eng(i): return (i.get("likesCount") or 0) + 5*(i.get("commentsCount") or 0)
for i in items: i["_eng"] = eng(i)

def stats(xs):
    xs = [x for x in xs if x is not None]
    if not xs: return {}
    return {"n":len(xs),"min":min(xs),"median":round(st.median(xs),1),
            "mean":round(st.mean(xs),1),"p90":sorted(xs)[int(len(xs)*0.9)],"max":max(xs)}

out = {}

# 1) by type
bytype = defaultdict(list)
for i in items: bytype[i.get("type")].append(i)
out["by_type"] = {t:{"count":len(v),"likes":stats([x.get("likesCount") for x in v]),
                     "comments":stats([x.get("commentsCount") for x in v]),
                     "eng":stats([x["_eng"] for x in v])} for t,v in bytype.items()}

# 2) carousel slide count vs engagement
slide_eng = defaultdict(list)
for i in items:
    if i.get("type")=="Sidecar":
        n=len(i.get("childPosts") or i.get("images") or [])
        slide_eng[n].append(i["_eng"])
out["carousel_slidecount_vs_eng"] = {str(k):{"n":len(v),"median_eng":round(st.median(v),0)} for k,v in sorted(slide_eng.items())}

# 3) caption length vs engagement (buckets)
def clen(i): return len(i.get("caption") or "")
buckets=defaultdict(list)
for i in items:
    L=clen(i); b="0-100" if L<100 else "100-300" if L<300 else "300-600" if L<600 else "600-1000" if L<1000 else "1000+"
    buckets[b].append(i["_eng"])
out["caption_len_vs_eng"]={k:{"n":len(v),"median_eng":round(st.median(v),0)} for k,v in buckets.items()}

# 4) hook analysis: first line of caption
firstlines=[]
for i in items:
    cap=(i.get("caption") or "").strip()
    fl=cap.split("\n")[0][:120] if cap else ""
    if fl: firstlines.append((i["_eng"],fl,i.get("url")))
firstlines.sort(reverse=True)
out["top_hooks"]=[{"eng":e,"hook":fl,"url":u} for e,fl,u in firstlines[:40]]
# hook opener words
openers=Counter()
for _,fl,_ in firstlines:
    w=re.sub(r'[^a-zA-Z ]','',fl).strip().split()
    if w: openers[w[0].lower()]+=1
out["top_hook_opener_words"]=openers.most_common(25)

# 5) hashtags
htag_eng=defaultdict(list); htag_count=Counter()
for i in items:
    for h in (i.get("hashtags") or []):
        htag_count[h.lower()]+=1; htag_eng[h.lower()].append(i["_eng"])
out["hashtag_top_by_freq"]=htag_count.most_common(30)
out["hashtag_count_stats"]=stats([len(i.get("hashtags") or []) for i in items])

# 6) posting cadence
months=Counter(); dow=Counter(); hour=Counter()
for i in items:
    ts=i.get("timestamp")
    if not ts: continue
    try: d=datetime.fromisoformat(ts.replace("Z","+00:00"))
    except: continue
    months[d.strftime("%Y-%m")]+=1; dow[d.strftime("%a")]+=1; hour[d.hour]+=1
out["posts_per_month"]=dict(sorted(months.items()))
out["dow_counts"]=dict(dow); out["hour_counts_utc"]=dict(sorted(hour.items()))

# 7) top posts overall
tops=sorted(items,key=lambda x:x["_eng"],reverse=True)[:30]
out["top_posts"]=[{"eng":t["_eng"],"likes":t.get("likesCount"),"comments":t.get("commentsCount"),
                   "type":t.get("type"),"caption":(t.get("caption") or "")[:280],"url":t.get("url")} for t in tops]

# 8) reels top by plays
reels=sorted([i for i in items if (i.get("type") or '').lower()=='video' or i.get('videoUrl')],
             key=lambda x:(x.get("videoPlayCount") or x.get("videoViewCount") or 0),reverse=True)[:30]
out["top_reels"]=[{"plays":r.get("videoPlayCount"),"views":r.get("videoViewCount"),"likes":r.get("likesCount"),
                   "comments":r.get("commentsCount"),"caption":(r.get("caption") or "")[:200],"url":r.get("url")} for r in reels]

# 9) CTA / pattern signals in captions
sig=Counter()
pats={"asks_save":r'\bsave\b',"asks_share":r'\bshare\b',"asks_follow":r'\bfollow\b',"asks_comment":r'comment\b|drop a',
      "link_in_bio":r'link in bio',"question_hook":r'\?',"numbered":r'^\s*\d+[\).]',"emoji_arrow":r'→|👇|➡'}
for i in items:
    cap=i.get("caption") or ""
    for k,p in pats.items():
        if re.search(p,cap,re.I|re.M): sig[k]+=1
out["caption_signals"]=dict(sig)

# 10) comment themes (sample top-eng posts' latest comments)
comm=[]
for t in tops[:15]:
    for c in (t.get("latestComments") or [])[:5]:
        txt=c.get("text") if isinstance(c,dict) else str(c)
        if txt: comm.append(txt[:140])
out["sample_top_post_comments"]=comm[:40]

json.dump(out,open(f"{BASE}/analysis/metadata_stats.json","w"),indent=1)

# human report
def md():
    L=[]
    L.append("# @marketingharry — Metadata Teardown (1000 posts)\n")
    L.append(f"Span: {min(i.get('timestamp','') for i in items)[:10]} → {max(i.get('timestamp','') for i in items)[:10]}\n")
    L.append("## Engagement by format")
    for t,v in out["by_type"].items():
        L.append(f"- **{t}** ({v['count']}): median likes {v['likes'].get('median')}, p90 {v['likes'].get('p90')}, median eng {v['eng'].get('median')}")
    L.append("\n## Carousel slide count vs median engagement")
    for k,v in out["carousel_slidecount_vs_eng"].items():
        L.append(f"- {k} slides: n={v['n']}, median eng {v['median_eng']}")
    L.append("\n## Caption length vs median engagement")
    for k,v in out["caption_len_vs_eng"].items():
        L.append(f"- {k} chars: n={v['n']}, median eng {v['median_eng']}")
    L.append("\n## Caption signals (count of posts using)")
    for k,v in sorted(out["caption_signals"].items(),key=lambda x:-x[1]):
        L.append(f"- {k}: {v}")
    L.append("\n## Top 40 hooks (first line, by engagement)")
    for h in out["top_hooks"]:
        L.append(f"- [{h['eng']}] {h['hook']}")
    L.append("\n## Top hook opener words")
    L.append(", ".join(f"{w}({c})" for w,c in out["top_hook_opener_words"]))
    L.append("\n## Top 30 posts")
    for t in out["top_posts"]:
        L.append(f"- [{t['eng']} eng / {t['likes']}L {t['comments']}C / {t['type']}] {t['caption'][:160]}  {t['url']}")
    L.append("\n## Top 30 reels (by plays)")
    for r in out["top_reels"]:
        L.append(f"- [{r['plays']} plays / {r['likes']}L] {r['caption'][:140]}  {r['url']}")
    L.append("\n## Hashtag top by freq")
    L.append(", ".join(f"{h}({c})" for h,c in out["hashtag_top_by_freq"]))
    L.append(f"\nHashtags per post: {out['hashtag_count_stats']}")
    L.append("\n## Posts per month")
    L.append(", ".join(f"{k}:{v}" for k,v in out["posts_per_month"].items()))
    L.append(f"\nDOW: {out['dow_counts']}")
    L.append(f"Hour(UTC): {out['hour_counts_utc']}")
    L.append("\n## Sample comments on top posts")
    for c in out["sample_top_post_comments"]:
        L.append(f"- {c}")
    return "\n".join(L)
open(f"{BASE}/analysis/metadata_report.md","w").write(md())
print("wrote analysis/metadata_stats.json + metadata_report.md")
