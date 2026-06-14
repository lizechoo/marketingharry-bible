#!/usr/bin/env python
"""Download @marketingharry media from Apify dataset.
- Pulls full dataset (paginated) -> raw/posts.json (cleaned).
- Carousels/images: every slide -> media/carousels/<shortCode>/NN.jpg (webp->jpg).
- Single images -> media/images/<shortCode>.jpg.
- Videos: rank by play/view count, download TOP_N reels mp4 -> media/reels/<shortCode>.mp4.
Writes manifests: raw/images_manifest.json, raw/reels_manifest.json.
"""
import os, sys, json, io, urllib.request, urllib.error, ssl

TOKEN = os.environ["APIFY_TOKEN"]
DATASET = os.environ["APIFY_DATASET"]
BASE = os.path.dirname(os.path.abspath(__file__))
TOP_N_REELS = int(os.environ.get("TOP_N_REELS", "50"))
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def fetch_all():
    items, off = [], 0
    while True:
        url = f"https://api.apify.com/v2/datasets/{DATASET}/items?token={TOKEN}&clean=true&offset={off}&limit=1000"
        with urllib.request.urlopen(url, context=ctx) as r:
            batch = json.load(r)
        if not batch: break
        items += batch; off += len(batch)
        if len(batch) < 1000: break
    return items

def get_bytes(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, context=ctx, timeout=60) as r:
        return r.read()

def save_jpg(data, path):
    from PIL import Image
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.save(path, "JPEG", quality=90)

TOP_CAROUSELS = int(os.environ.get("TOP_CAROUSELS", "150"))
TOP_SINGLES = int(os.environ.get("TOP_SINGLES", "50"))

def eng(it):
    return (it.get("likesCount") or 0) + 5 * (it.get("commentsCount") or 0)

def main():
    from PIL import Image  # ensure available
    items = fetch_all()
    print(f"[dl] {len(items)} posts")
    # cleaned metadata for ALL 1000 (statistical analysis corpus)
    json.dump(items, open(f"{BASE}/raw/posts.json", "w"), indent=1)

    # rank + cap image posts by engagement (avoid downloading ~5000 slides)
    carousels = sorted([i for i in items if i.get("type") == "Sidecar"], key=eng, reverse=True)[:TOP_CAROUSELS]
    singles = sorted([i for i in items if i.get("type") == "Image"], key=eng, reverse=True)[:TOP_SINGLES]
    keep_ids = {(i.get("shortCode") or i.get("id")) for i in carousels + singles}
    print(f"[dl] OCR corpus: {len(carousels)} carousels + {len(singles)} singles")

    img_manifest, videos = {}, []
    for it in items:
        if (it.get("type") or "").lower() == "video" or it.get("videoUrl"):
            videos.append(it)
        if (it.get("shortCode") or it.get("id")) not in keep_ids:
            continue
        sc = it.get("shortCode") or it.get("id")
        # collect images for carousels + single image posts (a video post has no slide images we OCR)
        urls = []
        if it.get("type") == "Sidecar":
            # gather each child slide's best image; childPosts may hold per-slide
            kids = it.get("childPosts") or []
            if kids:
                for k in kids:
                    u = (k.get("images") or [None])[0] or k.get("displayUrl")
                    if u: urls.append(u)
            else:
                urls = list(it.get("images") or [])
            outdir = f"{BASE}/media/carousels/{sc}"
        elif it.get("type") == "Image":
            urls = [it.get("displayUrl")] if it.get("displayUrl") else list(it.get("images") or [])
            outdir = f"{BASE}/media/images"
        else:
            continue  # pure video: handled in reels
        os.makedirs(outdir, exist_ok=True)
        saved = []
        for i, u in enumerate(urls, 1):
            if not u: continue
            if it.get("type") == "Sidecar":
                p = f"{outdir}/{i:02d}.jpg"
            else:
                p = f"{outdir}/{sc}.jpg"
            if os.path.exists(p): saved.append(p); continue
            try:
                save_jpg(get_bytes(u), p); saved.append(p)
            except Exception as e:
                print(f"  img err {sc} #{i}: {e}")
        if saved:
            img_manifest[sc] = {"type": it.get("type"), "paths": saved,
                                "likes": it.get("likesCount"), "comments": it.get("commentsCount"),
                                "caption": it.get("caption"), "url": it.get("url")}
    json.dump(img_manifest, open(f"{BASE}/raw/images_manifest.json", "w"), indent=1)
    print(f"[dl] image posts saved: {len(img_manifest)}")

    # rank videos
    def vscore(it):
        return it.get("videoPlayCount") or it.get("videoViewCount") or it.get("likesCount") or 0
    videos.sort(key=vscore, reverse=True)
    top = videos[:TOP_N_REELS]
    reel_manifest = {}
    os.makedirs(f"{BASE}/media/reels", exist_ok=True)
    for it in top:
        sc = it.get("shortCode") or it.get("id"); vu = it.get("videoUrl")
        if not vu: continue
        p = f"{BASE}/media/reels/{sc}.mp4"
        if not os.path.exists(p):
            try:
                open(p, "wb").write(get_bytes(vu))
            except Exception as e:
                print(f"  reel err {sc}: {e}"); continue
        reel_manifest[sc] = {"plays": it.get("videoPlayCount"), "views": it.get("videoViewCount"),
                             "likes": it.get("likesCount"), "comments": it.get("commentsCount"),
                             "caption": it.get("caption"), "url": it.get("url"), "path": p}
    json.dump(reel_manifest, open(f"{BASE}/raw/reels_manifest.json", "w"), indent=1)
    print(f"[dl] reels downloaded: {len(reel_manifest)} (of {len(videos)} videos)")

if __name__ == "__main__":
    main()
