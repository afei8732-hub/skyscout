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

# Site centre anchors in game-world units. These are the "Site" callout
# locations from public map metadata (valorant-api.com), used only to label the
# site clusters that SkyScout derives from real bomb plants. Coordinates only;
# no map art is used or redistributed.
SITE_ANCHORS = {
    "ascent": {"A": (6153.6, -6626.2), "B": (-2344.1, -7548.5)},
    "bind": {"A": (10747.9, 2664.4), "B": (11108.1, -4831.5)},
    "breeze": {"A": (4825.0, 6325.0), "B": (6450.0, -5650.0)},
    "corrode": {"A": (3458.3, -1824.5), "B": (-2716.7, -1174.5)},
    "fracture": {"A": (8125.8, 3373.8), "B": (8178.0, -5942.0)},
    "haven": {"A": (6309.3, -9225.7), "B": (1884.7, -9231.3), "C": (-2378.1, -9010.6)},
    "icebox": {"A": (-6400.0, 3200.0), "B": (1725.0, 2575.0)},
    "lotus": {"A": (7735.5, 5557.3), "B": (6368.0, 668.2), "C": (6676.7, -4265.9)},
    "pearl": {"A": (6613.8, 5569.5), "B": (5800.0, -2850.0)},
    "split": {"A": (6588.7, -6761.1), "B": (-2167.2, -6264.8)},
    "sunset": {"A": (1000.0, 3200.0), "B": (-600.0, -5850.0)},
    "abyss": {"A": (4300.0, -200.0), "B": (-4425.0, -1175.0)},
    "summit": {"A": (7675.0, 11600.0), "B": (8550.0, 1375.0)},
}

# Fallback ordering if a map has no anchors: (axis, descending).
SITE_ORDER = {
    "ascent": ("x", True),
    "bind": ("y", True),
    "breeze": ("x", True),
    "corrode": ("x", True),
    "fracture": ("y", True),
    "haven": ("x", True),
    "icebox": ("x", False),
    "lotus": ("y", True),
    "pearl": ("y", True),
    "split": ("x", True),
    "sunset": ("x", True),
    "abyss": ("x", True),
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
