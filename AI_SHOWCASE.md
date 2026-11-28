# Building SkyScout with an AI pair

*An honest account of how the project was actually made: PyCharm Community as the IDE, an AI coding agent (Claude Code) as the pair, and a human making the product calls. Written for the **Best AI-Powered Workflow Story** bonus.*

## The setup

Three things were fixed before a line of product code was written:

1. **The data contract.** The official starter repo's `AGENTS.md` was pasted into the agent's working brief verbatim: never commit any data, keep the dataset outside the project, write derived data to a git-ignored directory, and check `git diff --cached --name-only` before every commit. That one page prevented the most expensive possible mistake in this hackathon.
2. **The scope.** Category 1, and only three coach questions: *where does utility land*, *where do they stand at buy end*, *who holds the Operator*. Everything else was cut.
3. **A synthetic test fixture.** The agent was told to never test against the real dataset; it had to build a tiny fake GRID series and make the parser pass on that. This turned out to matter more than any prompt.

## Where the AI actually earned its keep

### 1. Finding the round-number trap

The first smoke run looked plausible — 49 rounds parsed — but every kill and setup had landed in round 1. The agent had assumed the round number inside a full state was authoritative. It is not: inside `seriesState`, the round segment's `sequenceNumber` is **always 1** (it is round-relative). Only the structural `game-started-round` delta carries the real number.

The fix was small — a per-game `active_round` cursor — but finding it required writing a regression test that asserted *three different rounds* survived a parse. `tests/test_ingest.py` now fails loudly if anyone reintroduces the shortcut. This is exactly the kind of bug an AI pair is good at surfacing and a human is bad at noticing, because the output looks fine until you group by round.

### 2. Two crashes in twenty minutes

- `zstandard`'s stream reader does not support line iteration directly; wrapping it in `io.BufferedReader` fixed an `io.UnsupportedOperation` that the first ingest hit immediately.
- Some `player-completed-plantBomb` events omit the actor's position. Falling back to the full state attached to the same event recovered a third of the site samples.

Both were found by running, not by reading. The agent's loop — run, read the traceback, fix, re-run — compressed what would have been an evening of debugging into minutes.

### 3. A design decision the AI proposed and the human kept

No Riot map art is used. Instead, site centres are calibrated to public **callout coordinates** (numbers only), each radius is the spread of **real bomb plants** around that anchor, spawns are the densest bin of buy-end positions, and a point is labelled `A Site` / `A Approach` / `Mid`. It is reproducible, licence-safe, and it generalises to new maps (Corrode, Summit) without hand-digitising polygons. The agent proposed the geometry; the human rejected the first version, which tried to fake official callouts with k-means-only labels (they put Lotus A in the wrong place), and kept the calibrated schematic.

## Where the human stayed in the loop

- Choosing Category 1 over the LoL draft tool, because the VAL data has exact cast positions and aim — a visual product, not a form.
- The product framing: a **dossier with counters**, not a dashboard of charts. The brief leads with a call and a sample size.
- Every line of copy that overclaimed was cut. "The OP is part of their win condition" is now conditional on the actual win rate.
- The visual system (dark tactical cockpit, confidence dots, no chartjunk) and the decision to keep the stack dependency-free: FastAPI + hand-written SVG, no build step for judges to fight.

## Guardrails that made the speed safe

- Data lives at `../stl-hackathon-2026-grid-starter`, never in the repo; `var/` is git-ignored; `scripts/guard_data.sh` refuses to commit `.zst`, `meta/`, `.sqlite` or `var/` (install it as a pre-commit hook).
- Tests run on synthetic data, so CI (and judges) need no licensed dataset.
- No network calls from the app, no telemetry, no API keys. The only outbound request in the whole project is the documented `git clone` of the official dataset.
- PyCharm's inspection engine was run over the package; its findings (shadowed built-ins, unused imports, broad excepts, unused locals) were fixed rather than muted. The report is in `docs/inspection/`.

## What we would tell another team

1. **Give the agent the data licence verbatim.** It will follow it more reliably than a summary.
2. **Make it write the weird test first.** The round-number bug is invisible in aggregate numbers.
3. **Keep the AI out of the product copy until the numbers exist.** Every sentence in the brief is a template over a count, so it cannot hallucinate a stat.
4. **Use the IDE's inspections as a second reviewer.** PyCharm caught things the agent's own style discipline did not.

## Honest note on tooling

The AI pair here was Claude Code running alongside PyCharm Community, not JetBrains Junie. PyCharm Community supplied the project model, run configurations (ingest / server / tests) and the inspection pass; Junie was not used because no JetBrains AI licence was activated for this build. If you replicate the workflow with Junie, everything in this document applies unchanged — the value came from the constraints and the test loop, not from a particular model.
