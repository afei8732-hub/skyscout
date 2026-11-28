# SkyScout

**One page of answers before the match.** A tactical scouting cockpit for VALORANT and Game Changers coaches, built on the official GRID event data from the Cloud9 × JetBrains *Sky's The Limit 2026* hackathon.

![SkyScout dossier](docs/screenshot-dossier.png)

---

## The problem

A coach has one evening to answer questions like:

- Where does their Cypher actually put the trapwire on Ascent defence?
- Which site do they hit when the OP is up, and who is holding it?
- Do they stack B at buy time, or is that just one round I remember from the VOD?

Answering that from film means hours of scrubbing. Answering it from a spreadsheet means exporting events nobody has time to read. SkyScout turns the raw GRID feed into the three things a coach actually needs: a **heatmap**, a **setup picture**, and a **one-page brief with sample sizes attached**.

## What it does

| View | Question it answers |
|---|---|
| **Dossier** | What is this team's signature setup on this map and side, and what do we call against it? |
| **Utility map** | Where does every ability actually land? Filter by player, agent, ability and round phase. |
| **Setups** | Where do they stand when the buy phase ends, what do they buy, and who takes the Operator? |
| **Operator** | Where are the OP holds, and where did the OP kills come from? Red lines are real shooter→victim sightlines. |
| **Compare C9** | Same map and side, opponent vs Cloud9: zone share, OP economy, agent pool. |

Every insight carries its sample size and a confidence label (`low` < 30, `medium` < 100, `high` ≥ 100 casts/rounds). The brief can be printed or exported as Markdown for the team folder.

No VOD. No OCR. No hand-written callout polygons. The map canvas is a **schematic derived from the data itself** — site centres come from where bombs were planted, spawns from where players stand at the end of buy time. No Riot Games art is used or redistributed.

## Quick start

You need Python 3.11+ and the official GRID starter repository (≈1.4 GB, proprietary — it is **not** part of this repo).

```bash
# 1. this project
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. official data, outside the project directory
git clone --filter=blob:none --sparse \
  https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git ../stl-hackathon-2026-grid-starter
cd ../stl-hackathon-2026-grid-starter
git sparse-checkout set val val-ability-supplements meta
cd -

# 3. build the index (streams 857 series, ~10–15 min on 8 cores)
export STL_DATA_DIR=../stl-hackathon-2026-grid-starter
python -m skyscout.ingest

# 4. run
python -m skyscout          # http://127.0.0.1:8760
```

`STL_DATA_DIR` also accepts an absolute path. The derived SQLite index is written to `var/`, which is git-ignored on purpose. Nothing binds to a public interface: the server uses `127.0.0.1` only.

### Verify the install

```bash
curl -s http://127.0.0.1:8760/api/health
pytest -q
```

## How it works

```
GRID val/events_*.jsonl.zst ─┐
                             ├─► ingest.py ─► SQLite (var/) ─► analytics.py ─► FastAPI ─► SVG UI
GRID ability supplements ────┘        │                              │
meta/games.csv, rosters.csv ──────────┘                              └─► brief.py (rule-based)
```

1. **Ingest** (`skyscout/ingest.py`) streams every series with `zstandard` + `orjson` in a process pool. It extracts round boundaries and winners from structural events, player positions and loadouts from the `round-ended-freezetime` full state, bomb plants, and every kill with its weapon and both endpoints' positions.
2. **Ability supplements** (`val-ability-supplements/`) add the exact caster position and aim vector for each cast, joined to the round by timestamp and to team/side/agent via the round ledger.
3. **Sites and spawns** (`skyscout/zones.py`) are inferred: deterministic k-means over real bomb plants gives site centres and radii; the densest buy-end bin gives each spawn. A point becomes `A Site`, `A Approach`, `Mid`, `Attacker Spawn` or `Rotate / Other`.
4. **Analysis** (`skyscout/analytics.py`) is plain SQL + Python with dynamic filters, binning and zone aggregation.
5. **Brief** (`skyscout/brief.py`) is a deterministic template engine, not an LLM: every sentence is backed by a count you can audit.

### Two data traps worth knowing

- **Round numbers reset inside full states.** A `seriesState` game's round segment always reports `sequenceNumber: 1` (it is round-relative). The real round only exists in the structural `game-started-round` delta. Using the full state directly silently puts every kill, plant and setup in round 1; the ingest keeps a per-game round cursor instead. There is a regression test for this (`tests/test_ingest.py`).
- **Some plant events omit the actor position.** Falls back to the attached full state, otherwise the map loses a third of its site samples.

## JetBrains tooling

Built with **PyCharm Community 2024.3.5**. `.idea/` is committed (personal workspace state excluded), including run configurations for ingest, serve and tests. PyCharm's inspection engine was run over the package and the findings were fixed; see [`TOOLING.md`](TOOLING.md) for the exact commands, what each tool did, and the report.

## Tests

```bash
pytest -q      # 22 tests
```

Coverage includes the round-number trap, site derivation, every analytics aggregate, brief grounding, and every API route. Fixtures use a synthetic in-memory dataset — no GRID data is needed to run the tests.

## Data licence, attribution and privacy

- Match data: **official esports data from GRID**, © GRID eSports GmbH and Riot Games, Inc., distributed by Cloud9 for this hackathon under a proprietary licence. It is used only to build and demonstrate this project, is **never committed**, and is never redistributed. See the starter repo's `LICENSE.md`.
- The app reads the data locally. There is no telemetry, no external API call, no upload. The only outbound requests in the repo are the documented `git clone` of the official dataset.
- Code: MIT (see [`LICENSE`](LICENSE)). GRID data is not covered by that licence.

## Limitations

- Scouting is limited to teams that appear in the 2025–2026 GRID sample; a map/side with a handful of rounds is labelled `low` confidence on purpose.
- `Approach`/`Mid` are geometric labels, not official callouts. They are stable and comparable, but a coach should map them to their own callout sheet.
- The Operator read is based on buy-end inventory and Operator kills; it does not claim to know the player's intent.
- GRID sometimes splits one organisation into two team IDs (e.g. `MIBR (2)`). SkyScout keeps them separate rather than guessing a merge.
