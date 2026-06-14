#!/usr/bin/env python
"""PP-StructureV3 layout-aware OCR over marketingharry carousel/post images.
Outputs one markdown file per image (reading-order + tables) into ocr/.
Usage: ocr_run.py <images_dir> <out_dir>
"""
import sys, os, json, glob, time, traceback

def main(images_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    from paddleocr import PPStructureV3
    # Layout + OCR + tables. Drop formula/chart/seal for speed (infographics rarely need them).
    pipe = PPStructureV3(
        use_formula_recognition=False,
        use_seal_recognition=False,
        use_chart_recognition=False,
    )
    exts = ("*.jpg", "*.jpeg", "*.png", "*.webp")
    files = []
    for e in exts:
        files += glob.glob(os.path.join(images_dir, "**", e), recursive=True)
    files = sorted(set(files))
    print(f"[ocr] {len(files)} images")
    index = {}
    for i, f in enumerate(files, 1):
        rel = os.path.relpath(f, images_dir)
        safe = rel.replace(os.sep, "__")
        md_path = os.path.join(out_dir, safe + ".md")
        if os.path.exists(md_path):
            index[rel] = md_path
            continue
        t0 = time.time()
        try:
            results = pipe.predict(f)
            md_parts = []
            for res in results:
                md = getattr(res, "markdown", None)
                if isinstance(md, dict):
                    md = md.get("markdown_texts") or md.get("markdown") or ""
                if md:
                    md_parts.append(md if isinstance(md, str) else json.dumps(md))
            text = "\n\n".join(md_parts).strip()
            with open(md_path, "w") as fh:
                fh.write(text)
            index[rel] = md_path
            print(f"[{i}/{len(files)}] {rel} ({time.time()-t0:.1f}s, {len(text)}c)")
        except Exception:
            print(f"[{i}/{len(files)}] ERR {rel}")
            traceback.print_exc()
    with open(os.path.join(out_dir, "_index.json"), "w") as fh:
        json.dump(index, fh, indent=2)
    print(f"[ocr] done -> {out_dir}/_index.json")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
