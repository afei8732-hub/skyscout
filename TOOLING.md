# Tooling explanation (JetBrains requirement)

## What was used

| Tool                  | Version                                     | What it actually did                                                                                                                                 |
| --------------------- | ------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| **PyCharm Community** | 2024.3.5 (free, no account, no licence key) | Opened the project, provided the Python project model and run configurations, and ran its inspection engine over the package. `.idea/` is committed. |
| Python                | 3.13.5                                      | Runtime for ingest, analytics, API and tests.                                                                                                        |
| pytest                | 9.1.1                                       | 27 tests, all on synthetic fixtures (no GRID data needed).                                                                                           |

JetBrains AI / Junie / Air were **not** used: no JetBrains AI licence was activated during this build, and the workflow did not require one. The rules allow any one JetBrains tool; PyCharm Community is that tool. The honest account of the AI pair (Claude Code alongside PyCharm) is in [`AI_SHOWCASE.md`](AI_SHOWCASE.md).

## Run configurations (committed)

`.idea/runConfigurations/` contains three shared configurations:

- **SkyScout ingest** — `python -m skyscout.ingest`, working dir = project root, env `STL_DATA_DIR=../stl-hackathon-2026-grid-starter`.
- **SkyScout server** — `python -m skyscout`, serves `http://127.0.0.1:8760`.
- **Tests** — pytest over `tests/`.

They are committed so a judge can open the project in PyCharm and press Run without configuring anything.

## Inspections

Run from the project root:

```bash
xvfb-run -a /path/to/pycharm-community-2024.3.5/bin/pycharm.sh \
  inspect . /path/to/profile.xml /tmp/inspection-out
```

The profile enabled PyCharm's Python correctness inspections (unresolved references, argument lists, type checker, unused imports/locals, shadowing, broad excepts, redundant constructs) plus the HTML/Markdown inspectors.

### What the first pass found

35 project-level problems (excluding spell-checking and the `.raw/` research folder, which is not part of the repo). The ones that mattered:

| Finding                                           | Where                           | Fix                                                                                                       |
| ------------------------------------------------- | ------------------------------- | --------------------------------------------------------------------------------------------------------- |
| Shadowed built-in `map`                           | `skyscout/api.py`, 10 endpoints | Renamed the parameter to `map_name` and kept the public query string as `?map=` via `Query(alias="map")`. |
| Unused local `won`                                | `skyscout/analytics.py`         | Removed; the value is computed by the following query.                                                    |
| Unused imports (`math`, `io`, `sqlite3`, `field`) | scripts, tests, analytics       | Removed.                                                                                                  |
| Shadowed loop variable `i`                        | `skyscout/zones.py`             | Renamed to `idx`.                                                                                         |
| Broad `except Exception` around `webbrowser.open` | `skyscout/__main__.py`          | Narrowed to `(OSError, webbrowser.Error)`.                                                                |
| Unused / unlisted dev dependency (`playwright`)   | `scripts/map_diagnostics.py`    | Moved to `requirements-dev.txt`.                                                                          |

After the fixes the final pass reports **22 findings, all environment-only**: 21 × *No Python interpreter configured for the project* (the headless `inspect` CLI runs without a project SDK, so third-party imports cannot resolve) and 1 × `PyPep8Naming` false positive on the stdlib import `xml.etree.ElementTree`. Everything the inspections found in SkyScout's own code was fixed rather than suppressed. The cosmetic Markdown table rule was disabled in the profile. The raw report and summary are archived in `docs/inspection/`.

## Reproducing the IDE evidence

```bash
git clone <repo> && cd skyscout
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# PyCharm: File > Open > this folder, choose .venv interpreter
# then run the "Tests" configuration
pytest -q
```

The `.idea/` directory is intentionally committed (workspace state excluded via `.gitignore`), as the hackathon rules encourage.
