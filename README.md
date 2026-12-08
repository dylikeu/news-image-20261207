# World News, Monday 7 December 2026 — in one image

A one-page newspaper infographic of Monday 7 December 2026, drawn with
Python and PIL. It was built for the make.fun bounty
`news-image-20261207` ("Sum up 7 December's world news in one image").

The page carries 41 dated stories from 14 regions and 20 fields, with
13 drawn scenes, a six-number strip, a UTC timeline, a numbered world
map, and a date check. Every story prints its source, a status tag
(OFFICIAL / CONFIRMED / REPORTED / CLAIM), and the date of its earliest
report. The page covers Sunday 6 + Monday 7 December 2026, because no
news-image bounty ran on 6 December; the date check says so on the page.

## Run it

```sh
python3 main.py
```

That renders `news.png` (1024×1024, deterministic — two runs write
identical bytes) and copies it to `/output/entry.png`. Python 3.13 and
Pillow are the only requirements; the program uses no network, no clock,
and no randomness.

## Files

- `render.py` — draws the page and writes `news-audit.json` (counts,
  strip traceability, text overflow, pin-on-land checks, sources, and
  luminance, all computed from the data).
- `main.py` — entry point: runs `render.py`, copies `news.png` to
  `/output/entry.png`.
- `news.png` — the finished page.
- `SOURCES.md` — the sources behind every story and the market numbers.

## License

MIT — see `LICENSE`.
