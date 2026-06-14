#!/usr/bin/env bash
# Transcribe downloaded reels with parakeet-mlx (local, Apple Silicon).
# 1) ffmpeg extract 16k mono wav  2) parakeet-mlx batch -> txt in transcripts/
set -uo pipefail
BASE="$(cd "$(dirname "$0")" && pwd)"
REELS="$BASE/media/reels"
WAV="$BASE/media/reels/_wav"; mkdir -p "$WAV"
OUT="$BASE/transcripts"; mkdir -p "$OUT"
PK="/Users/lizechoo/.local/bin/parakeet-mlx"

shopt -s nullglob
mp4s=("$REELS"/*.mp4)
echo "reels found: ${#mp4s[@]}"
[ ${#mp4s[@]} -eq 0 ] && { echo "no reels"; exit 0; }

for f in "${mp4s[@]}"; do
  b=$(basename "$f" .mp4)
  w="$WAV/$b.wav"
  [ -f "$w" ] && continue
  ffmpeg -nostdin -y -i "$f" -ac 1 -ar 16000 -vn "$w" >/dev/null 2>&1 || echo "ffmpeg err $b"
done

wavs=("$WAV"/*.wav)
echo "wavs ready: ${#wavs[@]} -> transcribing"
# parakeet accepts many files; txt output into transcripts/
"$PK" --output-dir "$OUT" --output-format txt "${wavs[@]}" 2>&1 | tail -20
echo "transcripts -> $OUT"
ls "$OUT"/*.txt 2>/dev/null | wc -l
