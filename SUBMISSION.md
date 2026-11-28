# SkyScout — Devpost submission copy

**Category:** Category 1 (VAL/GC) — VALORANT Tactical Scouting, Utility Placement & Operator Profiler
**Tagline:** One page of answers before the match.

**Repo:** <https://github.com/afei8732-hub/skyscout>
**Video:** <https://youtu.be/hAomJpkcUsA> (2:12, public)
**Devpost:** <https://devpost.com/software/skyscout-kqousd> (submitted)
**Working project:** judge-accessible build — clone the repo and follow the two-command Quick start; the app runs entirely on `127.0.0.1` with the official GRID data.

---

## Inspiration

A VALORANT coach does not need another dashboard. They need an answer at 9 p.m. the night before a match: *where does their Cypher actually put the trapwire on Lotus defence, and who is holding the Operator?*

Today that answer lives in hours of VOD. The official GRID feed already contains the truth — every ability cast with an exact position and aim vector, every buy-end position, every Operator kill — but it is event soup. SkyScout turns it into a **one-page dossier with a counter call sheet**, and attaches a sample size to every claim so a coach knows what to trust.

We built it for Cloud9's VALORANT and Game Changers staff, who prep both VCT Americas and GC opponents from the same workflow.

## What it does

- **Dossier** — pick opponent, map and side. It leads with one call ("Sentinels on Lotus defence: C Site is the anchor"), then five evidence sections and three counters. Every sentence carries `n=` and a confidence label.
- **Utility map** — every cell is real casts. Filter by player, agent, ability and round phase (early / mid / late). Zone bars and a cast timeline sit next to the map.
- **Setups** — all five players at the end of buy time, with loadout. Stack tells are computed: the share of rounds with 3+ players in one zone.
- **Operator profiler** — where the OP is held, and red sightlines from shooter to victim for every Operator kill; OP-round win rate, kills per OP round, median kill range.
- **Compare C9** — the same map and side for the opponent and Cloud9: zone share, OP economy, agent pool.
- **Personnel** — per player: main agent, where their utility concentrates, OP rounds and OP hold zone.
- **Export** — print the dossier or download it as Markdown for the team folder.

Coverage in the shipped index: **817 valid series, 1,983 games, 1,337,293 positioned ability casts, 40,624 rounds, 284,102 kills**, across 2025–2026 VCT Americas, Masters and Game Changers.

## How we built it

Python 3.13, FastAPI, SQLite, `zstandard` + `orjson` for the ingest, and a dependency-free front end (vanilla JS + hand-written SVG). No build step, no CDN, no telemetry.

The pipeline:

1. Stream every GRID series; extract round boundaries/winners from structural events.
2. Take buy-end positions and loadouts from the `round-ended-freezetime` full state.
3. Join each ability-supplement cast to its round, side, team and agent.
4. Derive site centres from real bomb plants (labelled by public map anchors), spawns from the densest bin of buy-end positions, and classify every point into `A Site` / `A Approach` / `Mid` / `Attacker Spawn`.
5. Serve filtered aggregates through FastAPI; generate the brief with deterministic templates, not an LLM.

## Methodology write-up

**The three questions, and how each is answered.**

*Where does utility land?* For every `player-used-ability` event, the GRID ability supplement gives the interpolated caster position and view vector. SkyScout bins those positions on the map's own coordinate bounds and classifies each into a zone. The numerator is real casts; the denominator is all casts in the current filter. The UI always shows both.

*Where do they stand?* The `round-ended-freezetime` full state arrives after the buy, with each player's position, inventory and agent. That is the closest observable thing to "setup": the shape at the moment the barriers drop. It is not inferred from movement or from cast positions.

*Who holds the Operator?* Two independent signals: (a) buy-end inventory containing `operator`, which gives hold positions and a per-round OP rate; (b) `player-killed-player` events whose weapon is `operator`, which give real shooter→victim sightlines. Win rate on OP rounds comes from the round ledger.

**Confidence.** Every aggregate carries its own sample size. `<30` casts/rounds is `low`, `<100` is `medium`, `≥100` is `high`. The brief refuses to lead with a zone when there is no sample and says so.

**What we deliberately do not do.** No VOD/OCR, no computer vision, no LLM-generated statistics. The brief is a template over SQL counts, so a number cannot be hallucinated. No Riot map art: the canvas is a schematic derived from plants and positions. No claim of intent — only observed positions, purchases and kills.

**Data hygiene.** The GRID dataset is proprietary and is never copied into the repo. It is read from `STL_DATA_DIR` at build time; the derived SQLite index lives in the git-ignored `var/`; `scripts/guard_data.sh` blocks committing `.zst`, `meta/`, `.sqlite` or `var/`. Tests use a synthetic fixture and need no licensed data.

## Challenges

1. **The round-number trap.** Inside a full state, the round segment's `sequenceNumber` is always 1 (round-relative). Using it silently assigns every kill, plant and setup to round 1. The real number only exists in the `game-started-round` delta; the ingest keeps a per-game round cursor. A regression test now locks this down.
2. **Plants without a position.** Some `player-completed-plantBomb` events omit the actor's position. Falling back to the full state attached to the same event recovered roughly a third of the site samples.
3. **Maps without art.** We refused to ship or scrape Riot map images. Site centres come from the data; public callout anchors are used only to attach the correct A/B/C letter. The result is licence-safe and works for new maps (Corrode, Summit) without hand-drawn polygons.
4. **Sample-size honesty.** Early prototypes produced confident-sounding nonsense from 4-round samples. Confidence labels and the "not enough data" headline fixed that.

## Accomplishments

- A complete, local, reproducible product from 1.4 GB of raw event data, built in one pass, with a one-command index build and a one-command run.
- 27 tests covering the ingest traps, site derivation, every aggregate, brief grounding and every API route — with no licensed data in the test loop.
- A brief that a coach can print; a UI that never hides its sample size.
- Strict licence compliance: no data in the repo, no external service, no public port.

## What we learned

- The hardest part of esports analytics is not the model; it is joining three representations of the same round (structural events, full states, supplements) without silently dropping context.
- Coaches trust a number with `n=` next to it far more than a prettier chart without one.
- An AI pair is excellent at running the "parse → assert → fix" loop on weird data, and bad at knowing when a confident sentence is overclaiming. Both need a human.

## What's next

- C9's own callout sheet as an optional overlay on the schematic zones.
- Live GRID API ingestion and per-patch deltas ("since 12.07 they moved the trapwire").
- A shared "game-plan" layer: pin three counters to a match and export a PDF for the team.
- Similarity search: "find the opponent whose Lotus defence looks most like this".

## Tooling explanation

Built with **PyCharm Community 2024.3.5** (free, no account). PyCharm supplied the project model, the committed run configurations (`SkyScout ingest`, `SkyScout server`, `Tests`) and an inspection pass over the package; its findings in our code (shadowed built-ins, unused imports/locals, a broad except) were fixed rather than muted. `.idea/` is committed as the rules encourage. JetBrains AI/Junie were not activated for this build; the full, honest tooling and AI-workflow account is in [`TOOLING.md`](TOOLING.md) and [`AI_SHOWCASE.md`](AI_SHOWCASE.md).

## Built with

`python` · `fastapi` · `sqlite` · `zstandard` · `orjson` · `pycharm` · `svg` · `pytest`

## Judging criteria — where to look

- **Technological Implementation:** `skyscout/ingest.py` (streaming, multiprocessing, the round cursor), `zones.py` (site inference), `analytics.py` (filtered aggregates), 27 tests.
- **Design:** one screen, three questions, every claim carries a sample size; print/export.
- **Potential Impact:** directly replaces VOD scrubbing for C9 VAL/GC prep; measured in rounds and casts, not vibes.
- **Quality of the Idea:** no map art, no LLM statistics, no dashboard sprawl — a dossier with counters and auditable counts.
- **Presentation:** the 3-minute demo follows a real prep session from opponent select to exported brief.

## Compliance

Match data is official esports data from GRID, © GRID eSports GmbH and Riot Games, Inc., used under the Sky's The Limit 2026 licence. It is not included in this repository and is never redistributed. SkyScout's code is MIT licensed. The app binds to `127.0.0.1` only and makes no outbound requests.
