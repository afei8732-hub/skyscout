#!/usr/bin/env bash
# Refuse to commit GRID data or the derived index.
# Install: ln -sf ../../scripts/guard_data.sh .git/hooks/pre-commit
set -euo pipefail
bad="$(git diff --cached --name-only --diff-filter=ACMR | grep -E '(^|/)meta/|\.zst$|\.sqlite3?$|(^|/)var/' || true)"
if [ -n "$bad" ]; then
  echo "Refusing to commit GRID data or derived indexes:" >&2
  echo "$bad" >&2
  echo "These files are licensed for local hackathon use only and must not be redistributed." >&2
  exit 1
fi
