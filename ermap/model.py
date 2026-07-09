"""Load the bundled data files and build the warp model.

``rb_fixed_connections.json`` and ``rb_locations.json`` ship at the repository
root (next to ``er_map.py``); they are the same for every seed. See
``extract_fixed.py`` / ``extract_locations.py`` for how they are regenerated
against a newer Archipelago version.
"""

import json
import os
from collections import defaultdict

from .areas import area_of
from .logic import elevator_warp_rule, resolve_rule, rule_items, rule_to_label
from .settings import fly_town

# Repository root = parent of this package directory. The data files live there.
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_fixed_connections():
    """Load the fixed (non-randomized) overworld connections that ship with the
    project. Returns ([], []) if the data file is missing."""
    path = os.path.join(_ROOT, "rb_fixed_connections.json")
    if not os.path.isfile(path):
        return [], []
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return data.get("connections", []), data.get("outdoor_bases", [])


def load_locations():
    """Load the location-name -> region map that ships with the project.
    Returns {} if absent."""
    path = os.path.join(_ROOT, "rb_locations.json")
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh).get("locations", {})


def build_model(warps, player, fixed, settings):
    sel = [w for w in warps if w["player"] == player]

    # nodes = everything the shuffled warps touch, plus everything the fixed
    # overworld links touch (Route 1, sub-regions, etc. that have no door).
    regions = set()
    for w in sel:
        regions.add(w["region"]); regions.add(w["dest"])
    for c in fixed:
        regions.add(c["a"]); regions.add(c["b"])
    regions = sorted(regions)

    exits = defaultdict(list)        # region -> [{door, dest, rule}]  (shuffled)
    entrances = defaultdict(list)    # region -> [{from, door}]  (shuffled)
    for w in sel:
        w["rule"] = elevator_warp_rule(w["region"], settings)   # elevator gating
        exits[w["region"]].append({"door": w["door"], "dest": w["dest"],
                                   "rule": w["rule"], "label": rule_to_label(w["rule"] or True)})
        entrances[w["dest"]].append({"from": w["region"], "door": w["door"]})

    # directed fixed edges (with resolved access rule), collapse per region.
    walk_out = defaultdict(dict)     # region -> {neighbour: rule}
    walk_in = defaultdict(dict)
    for c in fixed:
        a, b = c["a"], c["b"]
        rule = resolve_rule(c.get("rule"), settings)
        walk_out[a][b] = rule
        walk_in[b][a] = rule
        if c.get("two_way"):
            walk_out[b][a] = rule
            walk_in[a][b] = rule

    used_items, used_badges = set(), set()
    model = {}
    for r in regions:
        nb = set(walk_out[r]) | set(walk_in[r])
        walks = []
        for m in sorted(nb):
            o, i = m in walk_out[r], m in walk_in[r]
            direction = "both" if (o and i) else ("out" if o else "in")
            rule = walk_out[r].get(m, walk_in[r].get(m))
            rule_items(rule, used_items, used_badges)
            walks.append({"to": m, "dir": direction,
                          "rule": None if rule is True else rule,
                          "label": rule_to_label(rule)})
        model[r] = {
            "area": area_of(r),
            "exits": sorted(exits[r], key=lambda x: x["door"]),
            "entrances": sorted(entrances[r], key=lambda x: (x["from"], x["door"])),
            "walks": walks,
        }

    # item-specific CHECK restrictions (not edges) -> ensure their toggles show
    if settings.get("randomize_hidden_items"):
        if settings.get("require_item_finder"):
            used_items.add("Item Finder")
        used_items.add("Coin Case")  # Celadon Game Corner hidden items need it
    # Town Map unlocks the town-map fly destination
    if fly_town(settings.get("town_map_fly_location")):
        used_items.add("Town Map")

    vocab = {"items": sorted(used_items),
             "max_badges": max(used_badges) if used_badges else 0}
    return sel, regions, model, vocab
