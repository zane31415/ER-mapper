#!/usr/bin/env python3
"""er_map.py - Archipelago Pokemon Red/Blue Entrance-Randomizer map builder.

Thin entry point. All the logic lives in the :mod:`ermap` package; see
``ermap/__init__.py`` for the module layout.

Usage:
    python er_map.py [Spoiler.txt] [--out-dir DIR] [--player NAME]
"""

from ermap.cli import main

if __name__ == "__main__":
    main()
