"""Summarise a PyCharm `inspect` output directory into Markdown."""
from __future__ import annotations

import collections
import sys
# noinspection PyPep8Naming
import xml.etree.ElementTree as element_tree
from pathlib import Path

SKIP_PREFIXES = ("SpellChecking", "Grazie", "MarkdownUnresolvedFileReference")


def main(directory: str) -> int:
    rows = []
    for path in sorted(Path(directory).glob("*.xml")):
        if any(token in path.name for token in SKIP_PREFIXES):
            continue
        try:
            root = element_tree.parse(path).getroot()
        except ET.ParseError:
            continue
        for problem in root.iter("problem"):
            file = (problem.findtext("file") or "").replace("file://$PROJECT_DIR$/", "")
            if file.startswith(".raw/"):
                continue
            rows.append({
                "inspection": path.stem,
                "file": file,
                "line": problem.findtext("line"),
                "severity": problem.find("problem_class").get("severity"),
                "message": (problem.findtext("description") or "").replace("\n", " ").strip(),
            })

    print("# PyCharm inspection summary\n")
    print(f"Total findings (project files, excluding spell-checking): **{len(rows)}**\n")
    by_inspection = collections.Counter(r["inspection"] for r in rows)
    print("| Inspection | Findings |")
    print("|---|---|")
    for name, count in by_inspection.most_common():
        print(f"| `{name}` | {count} |")
    print("\n## Details\n")
    for r in rows:
        print(f"- `{r['file']}:{r['line']}` **{r['severity']}** {r['message']} (`{r['inspection']}`)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "/tmp/inspection-out"))
