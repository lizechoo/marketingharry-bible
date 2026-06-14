#!/usr/bin/env python
"""Assemble marketingharry-bible.html from analysis/teachings_*.md + metadata signals.
Self-contained: includes a small Markdown->HTML converter (no deps) tuned to the
subset the teachings use (headings, bold/italic, code, blockquote, hr, lists, tables,
fenced code, links). Distinctive editorial 'operator's field manual' design, single file.
"""
import os, re, json, html

BASE = os.path.dirname(os.path.abspath(__file__))
AN = f"{BASE}/analysis"

# ---- domain sections in pedagogical order: (file_stem, num, title, kicker) ----
SECTIONS = [
    ("growth_strategy",   "01", "Growth Strategy",        "The algorithm, the math, the plan"),
    ("content_systems",   "02", "Content Systems & Volume","Batching, repurposing, the streak"),
    ("carousels",         "03", "Carousel Mastery",        "2,500 carousels of hard-won craft"),
    ("hooks_copy",        "04", "Hooks & Copywriting",     "Stop the scroll, earn the swipe"),
    ("engagement",        "05", "Engagement",              "Saves, shares, comments, DMs"),
    ("reels_video",       "06", "Reels & Video",           "The viral-reel mechanics"),
    ("ai_tools",          "07", "AI for Content",          "Prompts, workflows, the right way"),
    ("bio_stories",       "08", "Bio & Stories",           "The profile that converts"),
    ("branding",          "09", "Branding",                "Empire, not kingdom"),
    ("leadgen_funnel",    "10", "Lead-Gen Funnel",         "Comment → DM → email → sale"),
    ("psychology_collabs","11", "Psychology & Collabs",    "Growth is 80% mental"),
]

# ======================= minimal markdown -> html =======================
INLINE_CODE = re.compile(r"`([^`]+)`")
BOLD = re.compile(r"\*\*([^*]+)\*\*")
ITAL = re.compile(r"(?<![\*\w])\*([^*\n]+)\*(?!\*)")
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")

def inline(t):
    t = html.escape(t, quote=False)
    t = INLINE_CODE.sub(lambda m: f"<code>{m.group(1)}</code>", t)
    t = BOLD.sub(lambda m: f"<strong>{m.group(1)}</strong>", t)
    t = ITAL.sub(lambda m: f"<em>{m.group(1)}</em>", t)
    t = LINK.sub(lambda m: f'<a href="{m.group(2)}" target="_blank" rel="noopener">{m.group(1)}</a>', t)
    # surface instagram shortcodes / engagement tags subtly
    return t

def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")

def md_to_html(md, hprefix):
    """Convert a teachings markdown body to html. hprefix scopes heading anchors."""
    lines = md.split("\n")
    out, i, n = [], 0, len(lines)
    def close_list(stack):
        while stack:
            out.append(f"</{stack.pop()}>")
    list_stack = []
    while i < n:
        ln = lines[i]
        # fenced code
        if ln.strip().startswith("```"):
            close_list(list_stack)
            buf = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(html.escape(lines[i])); i += 1
            i += 1
            out.append('<pre class="prompt"><code>' + "\n".join(buf) + "</code></pre>")
            continue
        # table
        if ln.strip().startswith("|") and i+1 < n and re.match(r"^\s*\|?[\s:|-]+\|", lines[i+1]):
            close_list(list_stack)
            header = [c.strip() for c in ln.strip().strip("|").split("|")]
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            t = ['<div class="tbl-wrap"><table><thead><tr>']
            t += [f"<th>{inline(h)}</th>" for h in header]
            t.append("</tr></thead><tbody>")
            for r in rows:
                t.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
            t.append("</tbody></table></div>")
            out.append("".join(t)); continue
        # hr
        if re.match(r"^\s*(---|\*\*\*|___)\s*$", ln):
            close_list(list_stack); out.append('<hr class="rule">'); i += 1; continue
        # headings
        m = re.match(r"^(#{1,6})\s+(.*)$", ln)
        if m:
            close_list(list_stack)
            lvl = len(m.group(1)); txt = m.group(2).strip()
            txt = re.sub(r"\s*\{#.*\}\s*$", "", txt)
            aid = f"{hprefix}-{slug(txt)}"
            if lvl <= 2:
                out.append(f'<h3 id="{aid}" class="h-major">{inline(txt)}</h3>')
            elif lvl == 3:
                out.append(f'<h4 id="{aid}" class="h-mid">{inline(txt)}</h4>')
            else:
                out.append(f'<h5 class="h-min">{inline(txt)}</h5>')
            i += 1; continue
        # blockquote (collect consecutive)
        if ln.strip().startswith(">"):
            close_list(list_stack)
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip()[1:].strip()); i += 1
            out.append(f'<blockquote class="pull">{inline(" ".join(buf))}</blockquote>')
            continue
        # lists
        mu = re.match(r"^(\s*)([-*+])\s+(.*)$", ln)
        mo = re.match(r"^(\s*)(\d+)[.)]\s+(.*)$", ln)
        if mu or mo:
            tag = "ul" if mu else "ol"
            txt = (mu or mo).group(3)
            if not list_stack or list_stack[-1] != tag:
                if list_stack: close_list(list_stack)
                out.append(f'<{tag}>'); list_stack.append(tag)
            out.append(f"<li>{inline(txt)}</li>")
            i += 1; continue
        # blank
        if not ln.strip():
            close_list(list_stack); i += 1; continue
        # paragraph (gather until blank/block)
        close_list(list_stack)
        buf = [ln]
        i += 1
        while i < n and lines[i].strip() and not re.match(r"^(#{1,6}\s|\s*[-*+]\s|\s*\d+[.)]\s|>|\||```|---)", lines[i]):
            buf.append(lines[i]); i += 1
        out.append(f"<p>{inline(' '.join(buf))}</p>")
    close_list(list_stack)
    return "\n".join(out)

# ======================= load + build sections =======================
def load_section(stem):
    p = f"{AN}/teachings_{stem}.md"
    raw = open(p, encoding="utf-8").read()
    # drop the auto TOC block if present (we build our own nav)
    raw = re.sub(r"(?is)^.*?\n## (?:TABLE OF CONTENTS|Table of Contents).*?(?=\n##? |\Z)", "", raw, count=0) if False else raw
    # strip leading H1 (we render our own header)
    raw = re.sub(r"^\s*#\s+.*\n", "", raw, count=1)
    return raw

def extract_quotes(stem, raw):
    qs = []
    for m in re.finditer(r"^>\s?(.+)$", raw, re.M):
        q = m.group(1).strip()
        if 25 <= len(q) <= 240 and not q.lower().startswith("extracted"):
            qs.append(q)
    return qs

# ======================= metadata dashboard =======================
def bar_rows(data, label_key=None, val_key=None, fmt=lambda v: f"{v:,}", items=None):
    return data

def build_dashboard():
    d = json.load(open(f"{AN}/metadata_stats.json"))
    bt = d["by_type"]
    def med(t): return int(bt[t]["eng"]["median"]) if t in bt else 0
    type_rows = [("Carousel", med("Sidecar"), bt.get("Sidecar",{}).get("count",0)),
                 ("Single image", med("Image"), bt.get("Image",{}).get("count",0)),
                 ("Reel / video", med("Video"), bt.get("Video",{}).get("count",0))]
    tmax = max(v for _,v,_ in type_rows) or 1
    type_html = "".join(
        f'<div class="bar-row"><span class="bar-lab">{l}</span>'
        f'<span class="bar-track"><span class="bar-fill" style="width:{int(v/tmax*100)}%"></span></span>'
        f'<span class="bar-val">{v:,}<small>/{c}</small></span></div>' for l,v,c in type_rows)

    sc = d["carousel_slidecount_vs_eng"]
    sc_items = sorted(((int(k), v["median_eng"], v["n"]) for k,v in sc.items() if v["n"]>=15), key=lambda x:x[0])
    smax = max(v for _,v,_ in sc_items) or 1
    slide_html = "".join(
        f'<div class="bar-row"><span class="bar-lab">{k} slides</span>'
        f'<span class="bar-track"><span class="bar-fill{" hot" if k==10 else ""}" style="width:{int(v/smax*100)}%"></span></span>'
        f'<span class="bar-val">{int(v):,}<small>n{c}</small></span></div>' for k,v,c in sc_items)

    cl = d["caption_len_vs_eng"]
    order = ["0-100","100-300","300-600","600-1000","1000+"]
    cl_items = [(k, cl[k]["median_eng"], cl[k]["n"]) for k in order if k in cl]
    cmax = max(v for _,v,_ in cl_items) or 1
    cap_html = "".join(
        f'<div class="bar-row"><span class="bar-lab">{k} ch</span>'
        f'<span class="bar-track"><span class="bar-fill{" hot" if k=="600-1000" else ""}" style="width:{int(v/cmax*100)}%"></span></span>'
        f'<span class="bar-val">{int(v):,}<small>n{c}</small></span></div>' for k,v,c in cl_items)

    cs = d["caption_signals"]
    sig = [("Asks save",cs["asks_save"]),("Asks comment",cs["asks_comment"]),("Asks share",cs["asks_share"]),
           ("Question hook",cs["question_hook"]),("Emoji arrow",cs["emoji_arrow"]),("Asks follow",cs["asks_follow"])]
    gmax = max(v for _,v in sig) or 1
    sig_html = "".join(
        f'<div class="bar-row"><span class="bar-lab">{l}</span>'
        f'<span class="bar-track"><span class="bar-fill" style="width:{int(v/gmax*100)}%"></span></span>'
        f'<span class="bar-val">{v}</span></div>' for l,v in sig)

    hooks = d["top_hooks"][:6]
    hook_html = "".join(
        f'<li><a href="{h["url"]}" target="_blank" rel="noopener"><span class="hk-eng">{h["eng"]:,}</span>'
        f'<span class="hk-txt">{html.escape(h["hook"])}</span></a></li>' for h in hooks)

    hsh = d["hashtag_count_stats"]
    return type_html, slide_html, cap_html, sig_html, hook_html, hsh

# ======================= assemble =======================
def main():
    sec_html, nav_items, all_quotes = [], [], []
    for stem, num, title, kicker in SECTIONS:
        raw = load_section(stem)
        all_quotes += [(q, title) for q in extract_quotes(stem, raw)]
        body = md_to_html(raw, stem)
        anchor = f"sec-{stem}"
        nav_items.append((anchor, num, title))
        sec_html.append(f'''
<section id="{anchor}" class="domain" data-num="{num}">
  <header class="domain-head">
    <span class="domain-num">{num}</span>
    <div>
      <h2 class="domain-title">{title}</h2>
      <p class="domain-kicker">{kicker}</p>
    </div>
  </header>
  <div class="prose">{body}</div>
</section>''')

    type_html, slide_html, cap_html, sig_html, hook_html, hsh = build_dashboard()

    nav_html = "".join(f'<li><a href="#{a}"><span class="nv-num">{nm}</span>{t}</a></li>' for a,nm,t in nav_items)

    # curated quote wall (dedupe, longest-first, cap)
    seen, wall = set(), []
    for q, dom in sorted(all_quotes, key=lambda x:-len(x[0])):
        key = re.sub(r"\W+","",q.lower())[:60]
        if key in seen: continue
        seen.add(key); wall.append((q,dom))
        if len(wall) >= 28: break
    quote_wall = "".join(
        f'<figure class="qw"><blockquote>{html.escape(q)}</blockquote><figcaption>{dom}</figcaption></figure>'
        for q,dom in wall)

    repl = {
        "[[nav]]": nav_html, "[[sections]]": "\n".join(sec_html),
        "[[type_bars]]": type_html, "[[slide_bars]]": slide_html, "[[cap_bars]]": cap_html,
        "[[sig_bars]]": sig_html, "[[hooks]]": hook_html, "[[ht_median]]": str(int(hsh["median"])),
        "[[ht_mean]]": str(hsh["mean"]), "[[ht_max]]": str(hsh["max"]), "[[quote_wall]]": quote_wall,
    }
    htmldoc = TEMPLATE
    for k, v in repl.items():
        htmldoc = htmldoc.replace(k, v)
    out = f"{BASE}/marketingharry-bible.html"
    open(out, "w", encoding="utf-8").write(htmldoc)
    print(f"[bible] wrote {out} ({len(htmldoc):,} bytes, {len(SECTIONS)} domains, {len(wall)} quotes)")

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The MarketingHarry Bible &mdash; The Complete Teachings</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300..900;1,9..144,300..900&family=Spline+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet">
<style>
:root{
  --paper:#f3ede1; --paper-2:#ece3d2;
  --ink:#191512; --ink-soft:#4a423a; --ink-faint:#8a7f70;
  --accent:#e8501f; --accent-deep:#b8350f; --green:#1f5c4d;
  --rule:rgba(25,21,18,.14); --rule-2:rgba(25,21,18,.08);
  --shadow:0 1px 0 rgba(25,21,18,.06), 0 18px 40px -28px rgba(25,21,18,.5);
  --maxw:760px;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{
  margin:0; background:var(--paper); color:var(--ink);
  font-family:'Spline Sans',system-ui,sans-serif; font-size:17px; line-height:1.65;
  -webkit-font-smoothing:antialiased;
  background-image:
    radial-gradient(circle at 12% 8%, rgba(232,80,31,.06), transparent 38%),
    radial-gradient(circle at 92% 18%, rgba(31,92,77,.05), transparent 40%);
}
/* subtle paper grain */
body::before{content:"";position:fixed;inset:0;pointer-events:none;z-index:9999;opacity:.035;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");}
a{color:var(--accent-deep);text-decoration:none}
.prose a{border-bottom:1px solid rgba(184,53,15,.35)}
.prose a:hover{background:rgba(232,80,31,.1)}
code{font-family:'JetBrains Mono',monospace;font-size:.86em;background:var(--paper-2);
  padding:.08em .4em;border-radius:3px;border:1px solid var(--rule-2)}

/* ---------- shell ---------- */
.layout{display:grid;grid-template-columns:300px 1fr;max-width:1320px;margin:0 auto}
aside{position:sticky;top:0;align-self:start;height:100vh;overflow-y:auto;
  padding:34px 26px 60px;border-right:1px solid var(--rule);background:linear-gradient(180deg,var(--paper),var(--paper-2));}
aside .brand{font-family:'Fraunces',serif;font-weight:600;font-size:21px;line-height:1.1;letter-spacing:-.01em;margin-bottom:4px}
aside .brand b{color:var(--accent-deep)}
aside .sub{font-size:11px;text-transform:uppercase;letter-spacing:.18em;color:var(--ink-faint);margin-bottom:26px}
nav ul{list-style:none;margin:0;padding:0}
nav li a{display:flex;gap:11px;align-items:baseline;padding:7px 0;color:var(--ink-soft);font-size:14.5px;
  border-bottom:1px solid var(--rule-2);transition:.18s}
nav li a:hover{color:var(--ink);padding-left:5px}
nav .nv-num{font-family:'JetBrains Mono',monospace;font-size:11px;color:var(--accent);font-weight:700}
.aside-foot{margin-top:30px;font-size:11.5px;color:var(--ink-faint);line-height:1.55}

main{padding:0 clamp(20px,5vw,76px) 120px;min-width:0}

/* ---------- hero ---------- */
.hero{padding:96px 0 60px;border-bottom:2px solid var(--ink)}
.eyebrow{font-family:'JetBrains Mono',monospace;font-size:12px;letter-spacing:.24em;
  text-transform:uppercase;color:var(--accent-deep);margin-bottom:26px}
.hero h1{font-family:'Fraunces',serif;font-weight:600;font-size:clamp(46px,8vw,92px);
  line-height:.96;letter-spacing:-.025em;margin:0 0 6px}
.hero h1 .it{font-style:italic;font-weight:400;color:var(--accent-deep)}
.hero .lede{font-size:clamp(18px,2.4vw,22px);max-width:600px;color:var(--ink-soft);margin:28px 0 0}
.hero .lede b{color:var(--ink);font-weight:600}
.statline{display:flex;flex-wrap:wrap;gap:34px;margin-top:46px;padding-top:30px;border-top:1px solid var(--rule)}
.stat{display:flex;flex-direction:column}
.stat .n{font-family:'Fraunces',serif;font-size:34px;font-weight:600;line-height:1;letter-spacing:-.02em}
.stat .l{font-size:11.5px;text-transform:uppercase;letter-spacing:.12em;color:var(--ink-faint);margin-top:7px}

/* ---------- framing note ---------- */
.framing{margin:60px 0;padding:30px 34px;background:var(--ink);color:var(--paper);border-radius:4px;
  box-shadow:var(--shadow)}
.framing h2{font-family:'Fraunces',serif;font-weight:500;font-size:25px;margin:0 0 12px;color:#fff}
.framing p{margin:0;color:#d9cfc0;font-size:16px}
.framing .tag{font-family:'JetBrains Mono',monospace;font-size:11px;letter-spacing:.2em;
  text-transform:uppercase;color:var(--accent);display:block;margin-bottom:14px}

/* ---------- data dashboard ---------- */
.dash{margin:70px 0}
.section-label{font-family:'JetBrains Mono',monospace;font-size:12px;letter-spacing:.22em;
  text-transform:uppercase;color:var(--accent-deep);margin-bottom:8px}
.dash h2,.wall-wrap h2{font-family:'Fraunces',serif;font-weight:600;font-size:clamp(30px,4.4vw,42px);
  letter-spacing:-.02em;margin:0 0 8px;line-height:1.02}
.dash .dintro{color:var(--ink-soft);max-width:620px;margin:0 0 36px}
.dgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:26px}
.card{background:var(--paper-2);border:1px solid var(--rule);border-radius:5px;padding:24px 24px 28px;box-shadow:var(--shadow)}
.card h3{font-family:'Spline Sans',sans-serif;font-size:13px;text-transform:uppercase;letter-spacing:.08em;
  margin:0 0 4px;color:var(--ink)}
.card .ch-note{font-size:12.5px;color:var(--ink-faint);margin:0 0 18px}
.bar-row{display:grid;grid-template-columns:84px 1fr auto;align-items:center;gap:11px;margin:9px 0;font-size:13px}
.bar-lab{color:var(--ink-soft);font-weight:500}
.bar-track{height:9px;background:rgba(25,21,18,.08);border-radius:6px;overflow:hidden}
.bar-fill{display:block;height:100%;background:var(--green);border-radius:6px}
.bar-fill.hot{background:var(--accent)}
.bar-val{font-family:'JetBrains Mono',monospace;font-size:12px;font-weight:500;text-align:right}
.bar-val small{color:var(--ink-faint);font-weight:400}
.hooks{list-style:none;margin:0;padding:0}
.hooks li a{display:flex;gap:12px;align-items:baseline;padding:9px 0;border-bottom:1px solid var(--rule-2);border-bottom-color:var(--rule-2)}
.hooks .hk-eng{font-family:'JetBrains Mono',monospace;font-size:12px;color:var(--accent-deep);font-weight:700;min-width:54px}
.hooks .hk-txt{color:var(--ink);font-size:14px}
.bignum{grid-column:1/-1;display:flex;gap:26px;flex-wrap:wrap;align-items:flex-end;
  background:var(--ink);color:var(--paper);border-radius:5px;padding:26px 30px}
.bignum .b{display:flex;flex-direction:column}
.bignum .b .n{font-family:'Fraunces',serif;font-size:42px;font-weight:600;line-height:1;color:#fff}
.bignum .b .l{font-size:11.5px;text-transform:uppercase;letter-spacing:.1em;color:#bcae9c;margin-top:6px}
.bignum .say{margin-left:auto;max-width:280px;font-size:14px;color:#d9cfc0;font-style:italic;font-family:'Fraunces',serif}

/* ---------- domains ---------- */
.domain{padding:78px 0;border-top:1px solid var(--rule)}
.domain-head{display:flex;gap:22px;align-items:flex-start;margin-bottom:30px}
.domain-num{font-family:'Fraunces',serif;font-size:clamp(40px,7vw,76px);font-weight:300;line-height:.8;
  color:var(--accent);font-style:italic;flex:none}
.domain-title{font-family:'Fraunces',serif;font-weight:600;font-size:clamp(30px,5vw,48px);
  letter-spacing:-.02em;margin:0;line-height:1}
.domain-kicker{margin:8px 0 0;color:var(--ink-faint);font-size:15px;font-style:italic}

.prose{max-width:var(--maxw)}
.prose .h-major{font-family:'Fraunces',serif;font-weight:600;font-size:27px;letter-spacing:-.01em;
  margin:48px 0 14px;padding-top:18px;border-top:1px solid var(--rule);line-height:1.12}
.prose .h-mid{font-family:'Spline Sans',sans-serif;font-weight:700;font-size:18px;margin:30px 0 8px;
  color:var(--ink);letter-spacing:.005em}
.prose .h-min{font-weight:700;font-size:14px;text-transform:uppercase;letter-spacing:.08em;
  color:var(--accent-deep);margin:22px 0 6px}
.prose p{margin:13px 0}
.prose ul,.prose ol{margin:13px 0;padding-left:24px}
.prose li{margin:6px 0}
.prose ul li::marker{color:var(--accent)}
.prose ol li::marker{color:var(--accent-deep);font-family:'JetBrains Mono',monospace;font-weight:700}
.prose strong{font-weight:700;color:var(--ink)}
.prose .rule{border:0;border-top:1px solid var(--rule-2);margin:26px 0}
blockquote.pull{margin:26px 0;padding:6px 0 6px 26px;border-left:3px solid var(--accent);
  font-family:'Fraunces',serif;font-style:italic;font-size:21px;line-height:1.4;color:var(--ink)}
pre.prompt{background:var(--ink);color:#ece3d2;border-radius:5px;padding:18px 20px;overflow-x:auto;
  font-family:'JetBrains Mono',monospace;font-size:13px;line-height:1.55;margin:18px 0;box-shadow:var(--shadow)}
pre.prompt code{background:none;border:0;color:inherit;padding:0}
.tbl-wrap{overflow-x:auto;margin:22px 0}
table{border-collapse:collapse;width:100%;font-size:14px}
th{background:var(--ink);color:var(--paper);text-align:left;padding:10px 13px;font-weight:600;
  font-size:12px;text-transform:uppercase;letter-spacing:.04em}
td{padding:10px 13px;border-bottom:1px solid var(--rule);vertical-align:top}
tr:nth-child(even) td{background:var(--paper-2)}

/* ---------- quote wall ---------- */
.wall-wrap{padding:80px 0 0;border-top:2px solid var(--ink)}
.wall-wrap .dintro{color:var(--ink-soft);max-width:620px;margin:0 0 38px}
.wall{columns:2;column-gap:26px}
@media(max-width:760px){.wall{columns:1}}
.qw{break-inside:avoid;margin:0 0 22px;padding:22px 24px;background:var(--paper-2);
  border:1px solid var(--rule);border-radius:5px;box-shadow:var(--shadow)}
.qw blockquote{margin:0;font-family:'Fraunces',serif;font-size:18px;line-height:1.42;font-style:italic;color:var(--ink)}
.qw figcaption{margin-top:13px;font-family:'JetBrains Mono',monospace;font-size:10.5px;
  text-transform:uppercase;letter-spacing:.14em;color:var(--accent-deep)}

footer{margin-top:90px;padding-top:30px;border-top:1px solid var(--rule);font-size:13px;color:var(--ink-faint)}
footer b{color:var(--ink-soft)}

@media(max-width:980px){
  .layout{grid-template-columns:1fr}
  aside{position:static;height:auto;border-right:0;border-bottom:1px solid var(--rule)}
  nav ul{columns:2;column-gap:20px}
}
</style>
</head>
<body>
<div class="layout">
<aside>
  <div class="brand">The <b>MarketingHarry</b><br>Bible</div>
  <div class="sub">The Complete Teachings</div>
  <nav><ul>
    <li><a href="#dash"><span class="nv-num">00</span>The Evidence</a></li>
    [[nav]]
    <li><a href="#wall"><span class="nv-num">12</span>The Quote Wall</a></li>
  </ul></nav>
  <div class="aside-foot">Synthesized from 1,000 of his posts &middot; 902 OCR&rsquo;d &middot; eng-ranked.<br><br>
  His posts are the curriculum. This is the textbook compiled from them.</div>
</aside>

<main>
  <section class="hero">
    <div class="eyebrow">Instagram Growth &middot; A Field Manual</div>
    <h1>What Harry<br><span class="it">actually</span> teaches.</h1>
    <p class="lede">Not a teardown of his posting tricks &mdash; a <b>distilled curriculum</b> of the marketing, branding and content knowledge @marketingharry has taught across 1,000+ posts and 2,500+ carousels. Organized into eleven domains, sourced and ranked by what landed hardest.</p>
    <div class="statline">
      <div class="stat"><span class="n">2,500+</span><span class="l">Carousels made</span></div>
      <div class="stat"><span class="n">1,000</span><span class="l">Posts analyzed</span></div>
      <div class="stat"><span class="n">630K+</span><span class="l">Followers grown</span></div>
      <div class="stat"><span class="n">11</span><span class="l">Teaching domains</span></div>
    </div>
  </section>

  <div class="framing">
    <span class="tag">How to read this</span>
    <h2>He is an educator. Every post teaches something.</h2>
    <p>Carousels, singles and reels are his lecture notes on Instagram growth, content systems, hooks, AI, bios, stories and psychology. We extracted the <em>education</em> &mdash; named frameworks, step-by-step processes and verbatim rules &mdash; and used engagement only to rank which lessons resonated most.</p>
  </div>

  <section id="dash" class="dash">
    <div class="section-label">00 &middot; The Evidence</div>
    <h2>What his own data already proves</h2>
    <p class="dintro">Before the lessons, the receipts. These are median-engagement signals pulled straight from his 1,000 posts &mdash; the empirical backbone under everything he teaches.</p>
    <div class="dgrid">
      <div class="card"><h3>Format &rarr; median engagement</h3><p class="ch-note">Carousels beat everything. It&rsquo;s not close.</p>[[type_bars]]</div>
      <div class="card"><h3>Carousel slide count</h3><p class="ch-note">8&ndash;10 slides is the sweet spot &middot; 10 is his workhorse.</p>[[slide_bars]]</div>
      <div class="card"><h3>Caption length &rarr; engagement</h3><p class="ch-note">Long captions win. 600&ndash;1000 chars peaks.</p>[[cap_bars]]</div>
      <div class="card"><h3>Caption CTA signals</h3><p class="ch-note">&ldquo;Save&rdquo; leads, then comment, then share.</p>[[sig_bars]]</div>
      <div class="card"><h3>Top-performing hooks</h3><p class="ch-note">Almost all route to a comment&rarr;DM funnel.</p><ul class="hooks">[[hooks]]</ul></div>
      <div class="bignum">
        <div class="b"><span class="n">[[ht_median]]</span><span class="l">Median hashtags / post</span></div>
        <div class="b"><span class="n">[[ht_mean]]</span><span class="l">Mean hashtags</span></div>
        <div class="b"><span class="n">[[ht_max]]</span><span class="l">Most he ever used</span></div>
        <div class="say">&ldquo;Hashtags barely move growth.&rdquo; &mdash; a teaching he proves by example.</div>
      </div>
    </div>
  </section>

  [[sections]]

  <section id="wall" class="wall-wrap">
    <div class="section-label">12 &middot; The Quote Wall</div>
    <h2>In his own words</h2>
    <p class="dintro">The verbatim lines that recur across his teaching &mdash; the load-bearing one-liners of the whole system.</p>
    <div class="wall">[[quote_wall]]</div>
    <footer>
      <b>The MarketingHarry Bible</b> &mdash; compiled from 1,000 posts (577 carousels, 338 singles, 49 reels), OCR&rsquo;d and reel-transcribed, synthesized into eleven teaching domains. Engagement figures are medians/totals from the scraped set. Built as a study artifact; all teachings and quotes are @marketingharry&rsquo;s own.
    </footer>
  </section>
</main>
</div>
<script>
// scroll-spy: highlight active nav item
const links=[...document.querySelectorAll('nav a')];
const map=new Map(links.map(a=>[a.getAttribute('href').slice(1),a]));
const io=new IntersectionObserver((es)=>{es.forEach(e=>{const a=map.get(e.target.id);
 if(a&&e.isIntersecting){links.forEach(l=>l.style.color='');a.style.color='var(--accent-deep)';}});},
 {rootMargin:'-10% 0px -80% 0px'});
document.querySelectorAll('section[id]').forEach(s=>io.observe(s));
</script>
</body>
</html>"""

if __name__ == "__main__":
    main()
