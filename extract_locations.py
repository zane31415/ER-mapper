#!/usr/bin/env python3
"""
extract_locations.py - build rb_locations.json: a map from each AP Pokemon R/B
location's DISPLAY NAME (exactly as printed in the spoiler) to the REGION it
lives in. Used by the "Access Check" tab to tell whether a location is currently
reachable.

Source: worlds/pokemon_rb/locations.py. The display name is reconstructed the
same way LocationData does it:
    name == ""  -> region
    else        -> region.split("-")[0] + " - " + name
"""
import json
import re
import sys

SRC = sys.argv[1] if len(sys.argv) > 1 else "locations_ap.py"

# LocationData("region", "name", ... )  - capture the first two string args
LD = re.compile(r'LocationData\(\s*"((?:[^"\\]|\\.)*)"\s*,\s*"((?:[^"\\]|\\.)*)"')


def display_name(region, name):
    if name == "":
        return region
    if name == "Trainer Parties":
        return region + " - Trainer Parties"
    return region.split("-")[0] + " - " + name


def main():
    mapping = {}
    collisions = 0
    for ln in open(SRC, encoding="utf-8"):
        m = LD.search(ln)
        if not m:
            continue
        region, name = m.group(1), m.group(2)
        disp = display_name(region, name)
        if disp in mapping and mapping[disp] != region:
            collisions += 1
        mapping[disp] = region
    out = {
        "source": "ArchipelagoMW/Archipelago worlds/pokemon_rb/locations.py (main)",
        "note": ("display location name -> region it belongs to. Reachability of "
                 "that region (over reachable warps/walks) decides if it's gettable. "
                 "Note: this is region access only - it ignores per-location rules "
                 "like itemfinder/hidden-item/HM-field requirements."),
        "locations": mapping,
    }
    with open("rb_locations.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=0, ensure_ascii=False)
    print(f"{len(mapping)} locations mapped ({collisions} name collisions overwritten)")
    regions = sorted(set(mapping.values()))
    print(f"{len(regions)} distinct regions referenced")


if __name__ == "__main__":
    main()
