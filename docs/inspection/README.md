# PyCharm inspection evidence

Run with PyCharm Community 2024.3.5, headless:

```bash
xvfb-run -a /path/to/pycharm-community-2024.3.5/bin/pycharm.sh \
  inspect . docs/inspection/profile.xml /tmp/inspection-out
python scripts/inspection_summary.py /tmp/inspection-out
```

`profile.xml` is the exact profile used (Python correctness inspections plus the standard HTML/Markdown inspectors; the cosmetic Markdown table rule is disabled).

## Result

- **35 project-level findings** on the first pass (excluding spell-checking and `tests/` fixture parameters). All findings in SkyScout's own code were fixed:
  - 10 × shadowed built-in `map` in `skyscout/api.py` → renamed to `map_name`, public query string preserved with `Query(alias="map")`
  - unused imports (`math`, `io`, `sqlite3`, `dataclasses.field`) and an unused local (`won`)
  - 2 × shadowed loop/comprehension variables
  - broad `except Exception` around `webbrowser.open`
  - unlisted dev dependency (`playwright`) moved to `requirements-dev.txt`
- **Final pass: 22 findings**, all environment-only:
  - 21 × *No Python interpreter configured for the project* — the `inspect` CLI runs without a project SDK, so PyCharm cannot resolve `fastapi`, `orjson`, `zstandard`, etc. This is an artefact of headless inspection, not a code issue.
  - 1 × `PyPep8Naming` false positive on the stdlib import `xml.etree.ElementTree`.

The raw XML is in `xml/`, the generated summary in [`summary.md`](summary.md).
