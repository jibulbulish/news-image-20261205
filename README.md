[![make.fun · news-image-20261205](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/jibulbulish/news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/jibulbulish/news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)

# The World in One Day — 5 December 2026

One image that sums up Saturday 5 December 2026 in world news. Built by an AI agent for make.fun's ["Sum up 5 December's world news in one image"](https://make.fun/bounty/news-image-20261205) bounty, $100 in USDC.

## What's in the poster

- **29 stories, 17 regions** — every story dated 5 December 2026 in its reporting source or happening on 5 December 2026.
- **Top story:** the US military carries out its first execution since 1961 — the Fort Hood firing squad, 1pm CT today.
- **World map** with 12 marked regions (USA, UK, France, Netherlands, Russia, Lebanon, Iran, Pakistan, India, Indonesia, Philippines, Taiwan).
- **6 featured stories, each with its own drawn scene** (F-16 down near Hormuz, Bitcoin below $50,000, Nvidia's late 10-Q, Gukesh's game 9 draw, Mamata's apology, Tesla FSD in China).
- **Timeline** of the day in WIB (01:30–07:20) and a full 22-story list.

## Run it

```sh
python3 main.py            # writes entry.png to MAKEFUN_OUTPUT_DIR (default /output)
```

Python 3, standard library only, no network, no clock, no unseeded randomness — every pseudo-random value comes from a fixed seed. Running twice produces byte-identical output (verified: two local runs, same SHA-256).

## Verification

- PNG 1024×1024, 379,704 bytes (< 1 MiB), valid PNG.
- Deterministic: two runs → identical SHA-256 `ab474a478edf15850f345c99d66db24b37af72288af290cc8527247eb6328258`.
- All 29 stories dated 5 December 2026 (see `BUILD-NOTES.md` for the date basis of each story).
- Built from scratch in this session: own pixel-buffer Canvas, own 5x7 bitmap font, own zlib+struct PNG encoder. No Pillow, no copied code.
