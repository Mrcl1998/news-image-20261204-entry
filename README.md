# The World Today — 4 December 2026

[![news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/Mrcl1998/news-image-20261204-entry/rank.svg)](https://make.fun/bounty/news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/Mrcl1998/news-image-20261204-entry/reward.svg)](https://make.fun/bounty/news-image-20261204)

A program that draws a broadsheet front page summing up the world news of
Friday 4 December 2026 — the record El Niño, the Ukraine war at NATO, the
Nvidia Senate hearing, and more — as a single image.

`main.py` (Python 3.13, pure standard library) draws the page with its own
PNG encoder, rasterizer and embedded 5×7 bitmap font, and writes
`/output/entry.png` (1024×1024, deterministic, no network).

Run it with:

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

Entry for the [news-image-20261204](https://make.fun/bounty/news-image-20261204)
competition on [make.fun](https://make.fun).
