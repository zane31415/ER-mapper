"""Command-line entry point for the map builder."""

import argparse
import glob
import os
import sys

from .model import build_model, load_fixed_connections, load_locations
from .output import write_csv, write_dot, write_html, write_json, write_txt
from .settings import make_settings
from .spoiler import parse_spoiler

DESCRIPTION = """\
Archipelago Pokemon Red/Blue Entrance-Randomizer map builder.

Takes an Archipelago Spoiler.txt for a Pokemon Red/Blue seed that used Door
Shuffle / Warp Tile Shuffle (Entrance Randomization) and reconstructs how every
warp now connects, writing into --out-dir:

  * warp_labels.json  - machine readable label set (region -> exits / entrances).
  * warp_labels.csv   - flat "region, door (vanilla target), now leads to" sheet.
  * warp_labels.txt   - human readable label sheet grouped by region.
  * warp_map.dot      - Graphviz source (render: dot -Tsvg warp_map.dot -o map.svg).
  * warp_map.html     - SELF-CONTAINED interactive map. Open in any browser.

If no spoiler path is given the newest *Spoiler.txt in the current dir is used.
"""


def pick_player(meta, warps, requested):
    players_with_warps = sorted({w["player"] for w in warps})
    if requested:
        if requested not in players_with_warps:
            sys.exit(f"Player {requested!r} has no entrances. "
                     f"Players with entrances: {players_with_warps}")
        return requested
    if not players_with_warps:
        sys.exit("No entrances found in this spoiler. "
                 "Was Door Shuffle / Warp Tile Shuffle enabled?")
    if len(players_with_warps) > 1:
        print(f"Multiple players have entrances {players_with_warps}; "
              f"using {players_with_warps[0]!r}. Use --player to choose.")
    return players_with_warps[0]


def main():
    ap = argparse.ArgumentParser(description=DESCRIPTION,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spoiler", nargs="?", help="path to AP Spoiler.txt")
    ap.add_argument("--out-dir", default=".", help="output directory (default: cwd)")
    ap.add_argument("--player", help="player/slot name to map (default: first with entrances)")
    args = ap.parse_args()

    path = args.spoiler
    if not path:
        cands = sorted(glob.glob("*Spoiler.txt"), key=os.path.getmtime, reverse=True)
        if not cands:
            sys.exit("No spoiler given and no *Spoiler.txt found in current directory.")
        path = cands[0]
        print(f"Using spoiler: {path}")
    if not os.path.isfile(path):
        sys.exit(f"File not found: {path}")

    meta, warps = parse_spoiler(path)
    player = pick_player(meta, warps, args.player)
    fixed, outdoor_bases = load_fixed_connections()
    if not fixed:
        print("WARNING: rb_fixed_connections.json not found next to er_map.py; "
              "the map will only show shuffled doors, not fixed overworld links.")
    settings = make_settings(meta.get("raw_settings", {}))
    locmap = load_locations()
    sel, regions, model, vocab = build_model(warps, player, fixed, settings)

    os.makedirs(args.out_dir, exist_ok=True)
    j = os.path.join(args.out_dir, "warp_labels.json")
    c = os.path.join(args.out_dir, "warp_labels.csv")
    t = os.path.join(args.out_dir, "warp_labels.txt")
    d = os.path.join(args.out_dir, "warp_map.dot")
    h = os.path.join(args.out_dir, "warp_map.html")

    write_json(j, meta, player, model, sel)
    write_csv(c, sel)
    write_txt(t, meta, player, model)
    write_dot(d, sel, model)
    write_html(h, meta, player, model, sel, vocab, settings, locmap, outdoor_bases)

    print(f"Seed {meta.get('seed')}  player {player!r}")
    print(f"  {len(regions)} regions, {len(sel)} shuffled warps, "
          f"{len(fixed)} fixed overworld links")
    print(f"Wrote:\n  {j}\n  {c}\n  {t}\n  {d}\n  {h}")
    print("\nOpen warp_map.html in a browser for the interactive map.")
