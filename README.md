# World News in One Image — 4 December 2026

[![make.fun · news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/mcfuryamen/news-image-20261204-mcfury/rank.svg)](https://make.fun/bounty/news-image-20261204/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/mcfuryamen/news-image-20261204-mcfury/reward.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)

A single newspaper-style page that gathers the day's biggest developments from Friday, 4 December 2026. Forty-nine reports were picked from twelve regions and ten topic areas, then laid out as one dense broadsheet: a headline band, a row of key figures, thirteen featured stories with a locator map, a longer list of further items, and a date-check strip at the foot.

## What is in this repository

- `main.py` — the program that paints the page and saves it as `entry.png`. It uses only the Python standard library and never touches the network, so the picture is fully reproducible from this file alone.
- `entry.png` — the finished page, 1024 by 1024 pixels.
- `LICENSE` — the MIT licence.

To build the picture yourself:

    MAKEFUN_OUTPUT_DIR=out python3 main.py
