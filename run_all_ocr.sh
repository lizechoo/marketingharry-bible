#!/usr/bin/env bash
# Carousels -> native Vision OCR (fast, M3). Singles -> PaddleOCR PP-StructureV3.
# Both write *.md into ocr/. Idempotent (skip existing). bash 3.2 safe. Crash-resilient.
set -o pipefail
BASE="$(cd "$(dirname "$0")" && pwd)"
OCR="$BASE/ocr"; mkdir -p "$OCR"
cd "$BASE"

count_md(){ ls "$OCR"/*.md 2>/dev/null | wc -l | tr -d ' '; }

echo "=== VISION OCR: carousels ==="
N=$(find media/carousels -name '*.jpg' | wc -l | tr -d ' ')
echo "carousel slides: $N"
# retry until md count stops growing (resilient to any per-batch crash). small -n to bound mem.
prev=-1
for pass in 1 2 3 4 5 6 7 8; do
  find media/carousels -name '*.jpg' -print0 \
    | xargs -0 -n 80 "$BASE/bin/vision_ocr" "$OCR" >/dev/null 2>&1
  cur=$(count_md)
  echo "  vision pass $pass -> md: $cur"
  [ "$cur" = "$prev" ] && { echo "  no growth, stop"; break; }
  prev=$cur
done

echo "=== PADDLE OCR: singles ==="
for pass in 1 2 3; do
  "$BASE/.ocr-venv/bin/python" "$BASE/ocr_run.py" "$BASE/media/images" "$OCR" 2>&1 | tail -4
  echo "  paddle pass $pass -> md: $(count_md)"
done

echo "=== totals ==="
echo "ocr md files: $(count_md)"
