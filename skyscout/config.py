"""Configuration and paths for SkyScout.

The GRID data is proprietary and must never be copied into this repository.
It lives outside the project and is located through ``STL_DATA_DIR``.
"""
from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _default_data_dir() -> Path:
    candidates = [
        PROJECT_ROOT.parent / "_stl-data" / "gridrepo",
        PROJECT_ROOT.parent / "stl-hackathon-2026-grid-starter",
        PROJECT_ROOT.parent / "_stl-data" / "grid",
    ]
    for candidate in candidates:
        if (candidate / "val" / "series.csv").is_file():
            return candidate
    return candidates[0]


DATA_DIR = Path(os.environ.get("STL_DATA_DIR", _default_data_dir())).expanduser()
VAR_DIR = Path(os.environ.get("SKYSCOUT_VAR", PROJECT_ROOT / "var")).expanduser()
DB_PATH = Path(os.environ.get("SKYSCOUT_DB", VAR_DIR / "skyscout.sqlite")).expanduser()

HOST = "127.0.0.1"
PORT = int(os.environ.get("SKYSCOUT_PORT", "8760"))

# Number of bombsites per map (public map knowledge).
SITE_COUNT = {
    "haven": 3,
    "lotus": 3,
    "ascent": 2,
    "bind": 2,
    "split": 2,
    "icebox": 2,
    "breeze": 2,
    "fracture": 2,
    "pearl": 2,
    "sunset": 2,
    "abyss": 2,
    "corrode": 2,
    "summit": 2,
}

# How site clusters are mapped to A/B/C letters, keyed by a sort rule.
# Cluster centroids are ordered by the value of the rule; first = A.
# Calibrated against the real data (see scripts/plot_sites.py).
SITE_ORDER = {
    "ascent": ("x", True),     # A east
    "bind": ("x", False),      # A west
    "breeze": ("x", False),
    "corrode": ("x", True),
    "fracture": ("x", True),
    "haven": ("x", True),      # A east, C west
    "icebox": ("x", False),
    "lotus": ("x", True),
    "pearl": ("x", True),
    "split": ("y", True),
    "sunset": ("x", True),
    "abyss": ("y", True),
    "summit": ("x", True),
}

MAP_LABELS = {
    "ascent": "Ascent",
    "bind": "Bind",
    "breeze": "Breeze",
    "corrode": "Corrode",
    "fracture": "Fracture",
    "haven": "Haven",
    "icebox": "Icebox",
    "lotus": "Lotus",
    "pearl": "Pearl",
    "split": "Split",
    "sunset": "Sunset",
    "abyss": "Abyss",
    "summit": "Summit",
}

PHASES = [
    ("early", "Early", 0, 30),
    ("mid", "Mid", 30, 70),
    ("late", "Late", 70, 10_000),
]

# Weapon name -> display, grouped for the loadout filter.
PRIMARY_WEAPONS = [
    "operator", "outlaw", "vandal", "phantom", "ak", "marshall", "marshal",
    "spectre", "bulldog", "guardian", "odin", "ares", "judge", "bucky",
    "stinger", "frenzy", "ghost", "sheriff", "shorty", "classic",
]


def map_label(name: str) -> str:
    return MAP_LABELS.get(name, name.title())
