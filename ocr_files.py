#!/usr/bin/env python
"""PP-StructureV3 OCR over an explicit list of image files (one md each into out_dir).
Memory-bounded: caller invokes this in small batches so the heavy Paddle model is
torn down with the process between batches. Idempotent (skips existing md).
Usage: ocr_files.py <out_dir> <img1> [img2 ...]
md naming matches ocr_run.py: relpath-from-images-dir flattened with '__', here we
just use the basename of the single image (singles live flat in media/images/).
"""
import sys, os, json, time, traceback

def main(out_dir, files):
    os.makedirs(out_dir, exist_ok=True)
    from paddleocr import PPStructureV3
    pipe = PPStructureV3(
        use_formula_recognition=False,
        use_seal_recognition=False,
        use_chart_recognition=False,
    )
    for f in files:
        safe = os.path.basename(f)              # singles are flat -> basename == relpath
        md_path = os.path.join(out_dir, safe + ".md")
        if os.path.exists(md_path):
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
            print(f"  OK {safe} ({time.time()-t0:.1f}s, {len(text)}c)")
        except Exception:
            print(f"  ERR {safe}")
            traceback.print_exc()

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
