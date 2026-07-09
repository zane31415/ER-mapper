"""Parse an Archipelago Pokémon R/B ``Spoiler.txt`` into ``(meta, warps)``.

A warp line in the spoiler looks like::

    BroneyRBER: Celadon City to Celadon Department Store 1F W => Pewter City

which means: in region "Celadon City", the door whose *vanilla* destination was
"Celadon Department Store 1F W" now actually leads to "Pewter City". (Door
Shuffle "Decoupled" => the reverse trip is an independent line.)
"""

import re

WARP_RE = re.compile(r"^(?P<player>[^:]+):\s*(?P<a>.+?)\s+to\s+(?P<b>.+?)\s*=>\s*(?P<c>.+?)\s*$")


def parse_spoiler(path):
    """Return (meta dict, list of warp dicts)."""
    with open(path, encoding="utf-8-sig") as fh:
        lines = fh.read().splitlines()

    meta = {"seed": None, "version": None, "players": {}, "options": {}}
    for ln in lines[:200]:
        m = re.match(r"Archipelago Version\s+(\S+)\s+-\s+Seed:\s+(\S+)", ln)
        if m:
            meta["version"], meta["seed"] = m.group(1), m.group(2)
        pm = re.match(r"Player (\d+):\s+(.+)", ln)
        if pm:
            meta["players"][pm.group(2).strip()] = {"slot": int(pm.group(1))}

    # a few options shown in the header of the map
    for ln in lines:
        for key in ("Door Shuffle", "Warp Tile Shuffle", "Randomize Rock Tunnel",
                    "Free Fly Location", "Town Map Fly Location"):
            if ln.strip().startswith(key + ":"):
                meta["options"][key] = ln.split(":", 1)[1].strip()

    # capture ALL "Label: value" settings lines (before Entrances) so the logic
    # resolver can read them. Keyed by the exact spoiler label.
    raw = {}
    for ln in lines:
        if ln.strip() == "Entrances:":
            break
        m = re.match(r"^([A-Z][^:]*?):\s{2,}(.+?)\s*$", ln)
        if m:
            raw[m.group(1).strip()] = m.group(2).strip()
    meta["raw_settings"] = raw

    # find the Entrances: block
    warps = []
    in_block = False
    for ln in lines:
        if ln.strip() == "Entrances:":
            in_block = True
            continue
        if not in_block:
            continue
        if not ln.strip():
            # blank line: tolerate (block may have internal spacing) but stop
            # once we have already collected warps and hit a non-warp section.
            continue
        m = WARP_RE.match(ln)
        if m:
            warps.append({
                "player": m.group("player").strip(),
                "region": m.group("a").strip(),
                "door":   m.group("b").strip(),   # vanilla target = door identity
                "dest":   m.group("c").strip(),
            })
        else:
            # first non-warp, non-blank line after the block => block ended
            if warps:
                break
    return meta, warps
