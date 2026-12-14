# Points of Failure / Weichenstellung

A bilingual (English/German) serious game about the operational resilience of railway stations,
for teaching at MSc level. The player is the infrastructure manager of a fictional mid-sized station
(Weichenau Hbf), spends a budget on crossovers or an extra platform, and watches switch failures and
platform closures play out on an animated interlocking-style panel.

Based on: Haque, M. T., Eisold, J., Bešinović, N. (2026). *A quantitative framework for assessing rail station
operational resilience under infrastructural modifications.* Transportation Research Part A 211, 105085.
https://doi.org/10.1016/j.tra.2026.105085

The station, timetable, costs and dispatching algorithms are simplified illustrations, not the paper's model.

## What is in the game

- Briefing, five levels and a debrief: a single weak switch, switch vs platform failures, planning for an
  unknown failure (with traffic forecasts), two simultaneous failures, and an investment case
  (cost-benefit with traffic growth).
- Dispatcher settings: one train at a time or look-ahead (4 trains), complete-route or sectional route
  release, and editable penalty weights (route change, platform change, delay, cancellation).
- Metrics from the paper: operational impact score (OIS), total delay, recovery time and the resilience
  curve, which is also drawn live during replays.

## Files

| Path | What it is |
|---|---|
| `engine.js` | Simulation: station graph and upgrades, timetable planner, dispatchers, metrics. Runs in Node and in the browser. |
| `page.src.html` | The game page, with the placeholder `/*ENGINE*/` where `engine.js` is inlined. |
| `index.html` | The built, self-contained page (the version that is published). |
| `build.py` | Builds `index.html` and `film/film.html` from the two source files. |
| `film/` | Scripts that film demo videos from the game, frame by frame (Playwright + ffmpeg). |

## Build

    python3 build.py

Edit `engine.js` or `page.src.html`, never `index.html` directly.

## Quick engine check (Node)

    node -e "const S=require('./engine.js'); console.log(S.evaluate([], {peak:1,hours:4,instances:[[{nodes:['E2'],t0:80,D:45}]]}).OIS)"

This prints the impact score of switch E2 failing 07:20–08:05 on the original layout (657.5 with the default settings).

Useful entry points: `SIM.evaluate(upgrades, level, opts)`, `SIM.simulate(layout, trains, disruptions, opts)`,
`SIM.timetable(level)`, `SIM.buildLayout(upgrades)`. Options: `{ rel: 'route'|'sect', look: 0|4, w: {route, plat, delay, cancel} }`.

## Demo videos

| Script | Video |
|---|---|
| `film/demo2.py` | One switch, one weak spot |
| `film/demo3.py` | More track can make things worse |
| `film/demo4.py` | Switch or platform: which hurts more? |
| `film/demo5.py` | Same failure, different values (penalty weights) |

`demo4.py` and `demo5.py` use the shared helpers in `film/film_lib.py`; `demo2.py` and `demo3.py` are older standalone scripts.

Requirements: Python 3 with Playwright, Google Chrome at `/usr/bin/google-chrome` (change `executable_path` otherwise), ffmpeg,
and the Barlow fonts in `film/fonts/`:

    cd film && mkdir -p fonts && cd fonts
    npm pack @fontsource/barlow @fontsource/barlow-condensed
    for f in *.tgz; do tar xzf "$f" && mv package "${f%.tgz}"; done

The scripts expect the folders `fontsource-barlow-5.3.1` and `fontsource-barlow-condensed-5.3.1`; adjust the version in the
scripts if npm installs a newer one. Then:

    python3 build.py
    cd film
    python3 demo4.py test   # a few still frames to check
    python3 demo4.py all    # full render, a few minutes
