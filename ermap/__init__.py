"""ermap - Archipelago Pokémon Red/Blue Entrance-Randomizer map builder.

Takes an Archipelago Spoiler.txt for a Pokémon Red/Blue seed that used
Door Shuffle / Warp Tile Shuffle (Entrance Randomization) and reconstructs how
every warp now connects, emitting label sheets and a self-contained interactive
HTML map.

The package is organised into cohesive modules:

* :mod:`ermap.spoiler`  - parse a Spoiler.txt into ``(meta, warps)``.
* :mod:`ermap.areas`    - group regions into areas + the colour palette.
* :mod:`ermap.settings` - normalise the seed settings the logic depends on.
* :mod:`ermap.logic`    - resolve raw rule atoms into item/badge requirements.
* :mod:`ermap.model`    - load the bundled data files + build the warp model.
* :mod:`ermap.output`   - write the JSON/CSV/TXT/DOT/HTML outputs.
* :mod:`ermap.cli`      - the command-line entry point.
"""

__version__ = "1.0.0"
