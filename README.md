# The MarketingHarry Bible

A study textbook compiled from **@marketingharry's** own Instagram content — 1,000 posts
(577 carousels, 338 single images, 49 reels), OCR'd and reel-transcribed, then synthesized
into **eleven teaching domains**.

He is an educator: his posts *are* the curriculum. This project extracts the education he
delivers — named frameworks, step-by-step processes, rules, and verbatim quotes — and uses
engagement only to rank which lessons landed hardest.

## What's here

- **`marketingharry-bible.html`** — the bible as a polished, navigable single-file site.
- **`marketingharry-bible.md`** — the same teachings as one clean markdown document
  (ideal for feeding into NotebookLM / any LLM for grounded Q&A).
- **`analysis/teachings_*.md`** — per-domain synthesized teachings (cited with post
  shortCode + engagement).
- **`analysis/metadata_report.md`** — empirical signals across all 1,000 posts.
- Pipeline scripts — `download_media.py`, `ocr_files.py`, `ocr_run.py`, `vision_ocr.swift`,
  `build_corpus.py`, `build_bible.py`, `build_notebooklm_doc.py`.

## Method (summary)

1. Scrape 1,000 posts (Apify) → metadata teardown.
2. OCR carousels + singles (native macOS Vision OCR) · transcribe reels.
3. Merge into a corpus, classify into domains.
4. Synthesize per-domain teachings.
5. Assemble the HTML bible + the merged markdown.

> All teachings and quotes are @marketingharry's own. This is a non-commercial study artifact.
