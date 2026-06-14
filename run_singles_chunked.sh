#!/usr/bin/env bash
# RAM-bounded singles OCR. Restarts a fresh python+Paddle process every CHUNK images
# so memory never accumulates across the full 337-image set (prevents the crash).
# Idempotent: only feeds images that don't already have ocr/<name>.jpg.md.
set -o pipefail
BASE="$(cd "$(dirname "$0")" && pwd)"
OCR="$BASE/ocr"; mkdir -p "$OCR"
PY="$BASE/.ocr-venv/bin/python"
CHUNK="${CHUNK:-30}"

# remaining = singles with no md yet
todo="$(mktemp)"
for f in "$BASE"/media/images/*.jpg; do
  [ -e "$f" ] || continue
  base="$(basename "$f")"
  [ -e "$OCR/$base.md" ] || echo "$f"
done > "$todo"

total=$(wc -l < "$todo" | tr -d ' ')
echo "singles remaining: $total  (chunk=$CHUNK, fresh process per chunk)"

# feed CHUNK files at a time, each as its own python invocation (paths have no spaces)
xargs -n "$CHUNK" "$PY" "$BASE/ocr_files.py" "$OCR" < "$todo"

rm -f "$todo"
done_ct=$(ls "$OCR"/*.jpg.md 2>/dev/null | grep -vc '__')
echo "singles md now: $done_ct / 337"
