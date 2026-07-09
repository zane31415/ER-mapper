"""Write the output artifacts: JSON/CSV/TXT label sheets, a Graphviz DOT source,
and the self-contained interactive HTML map."""

import csv
import json
import os

from .areas import PALETTE
from .settings import ITEM_CATEGORIES, fly_town

# The HTML app template; the seed's data is injected at the /*__DATA__*/ marker.
_TEMPLATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "templates", "warp_map.html")


def _load_template():
    with open(_TEMPLATE_PATH, encoding="utf-8") as fh:
        return fh.read()


def write_json(path, meta, player, model, warps):
    data = {
        "seed": meta.get("seed"),
        "archipelago_version": meta.get("version"),
        "player": player,
        "game": "Pokemon Red and Blue",
        "options": meta.get("options", {}),
        "note": ("Each warp is identified by (region, door). 'door' is the warp's "
                 "VANILLA destination and serves as its stable label. 'leads_to' is "
                 "where it actually goes after entrance randomization. Door Shuffle is "
                 "decoupled, so a region's exits and entrances are independent. 'walks' "
                 "are the fixed, non-randomized overworld/sub-region links (dir: both/"
                 "out/in; req: abilities or items the logic needs)."),
        "regions": model,
        "warps": [{"region": w["region"], "door": w["door"], "dest": w["dest"]}
                  for w in warps],
    }
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)


def write_csv(path, warps):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Region", "Door (vanilla destination / label)", "Now leads to"])
        for rec in sorted(warps, key=lambda x: (x["region"], x["door"])):
            w.writerow([rec["region"], rec["door"], rec["dest"]])


def write_txt(path, meta, player, model):
    lines = []
    lines.append(f"Pokemon Red/Blue Entrance Randomizer - Warp Labels")
    lines.append(f"Seed {meta.get('seed')}  |  Player: {player}")
    opts = "  ".join(f"{k}: {v}" for k, v in meta.get("options", {}).items())
    if opts:
        lines.append(opts)
    lines.append("=" * 72)
    lines.append("Door names are the VANILLA destination of each warp (its label).")
    lines.append("'->' shows where that warp actually leads now.  '<=' shows what")
    lines.append("arrives here (decoupled: exits and entrances are independent).")
    lines.append("WALK = fixed, non-randomized overworld/sub-region links.")
    lines.append("")
    arrow = {"both": "<->", "out": " ->", "in": " <-"}
    for region in sorted(model):
        info = model[region]
        lines.append(f"### {region}   [{info['area']}]")
        if info["exits"]:
            lines.append("  EXITS (door):")
            for e in info["exits"]:
                lines.append(f"    [{e['door']}]  ->  {e['dest']}")
        if info["entrances"]:
            lines.append("  YOU ARRIVE HERE FROM (door):")
            for e in info["entrances"]:
                lines.append(f"    {e['from']}  <=  [{e['door']}]")
        if info["walks"]:
            lines.append("  WALK (fixed):")
            for e in info["walks"]:
                req = ("  needs " + e["label"]) if e.get("label") else ""
                lines.append(f"    {arrow[e['dir']]}  {e['to']}{req}")
        lines.append("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def esc_dot(s):
    return s.replace('"', '\\"')


def write_dot(path, warps, model):
    # Build area -> color map
    areas = sorted({info["area"] for info in model.values()})
    palette = PALETTE
    color = {a: palette[i % len(palette)] for i, a in enumerate(areas)}
    out = ["digraph ER {", '  rankdir=LR;', '  node [shape=box style=filled '
           'fontname="Helvetica" fontsize=10];', '  edge [fontsize=8];']
    for region, info in sorted(model.items()):
        c = color[info["area"]]
        out.append(f'  "{region}" [fillcolor="{c}"];')
    # fixed overworld links (gray, undirected-looking); skip reverse duplicates
    seen = set()
    for region, info in sorted(model.items()):
        for e in info["walks"]:
            if e["dir"] == "both":
                key = tuple(sorted((region, e["to"])))
                if key in seen:
                    continue
                seen.add(key)
                out.append(f'  "{region}" -> "{e["to"]}" [color="#999999" dir=none];')
            elif e["dir"] == "out":
                out.append(f'  "{region}" -> "{e["to"]}" [color="#999999" style=dashed];')
    # shuffled door warps (colored, directed)
    for w in warps:
        out.append(f'  "{w["region"]}" -> "{w["dest"]}" '
                   f'[label="{esc_dot(w["door"])}" color="#cc3333"];')
    out.append("}")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))


def write_html(path, meta, player, model, warps, vocab, settings, locmap, outdoor_bases):
    areas = sorted({info["area"] for info in model.values()})
    color = {a: PALETTE[i % len(PALETTE)] for i, a in enumerate(areas)}
    # flat walk-edge list for the graph (dedupe two-way pairs)
    walk_edges, seen = [], set()
    for region, info in model.items():
        for e in info["walks"]:
            if e["dir"] == "in":
                continue  # captured as the partner's "out"/"both"
            key = (tuple(sorted((region, e["to"]))) if e["dir"] == "both"
                   else (region, e["to"]))
            if key in seen:
                continue
            seen.add(key)
            walk_edges.append({"a": region, "b": e["to"],
                               "two": e["dir"] == "both", "rule": e["rule"]})

    # tracker UI: group the used item tokens into categories (keep HMs always)
    used = set(vocab["items"])
    cats = []
    for cat, names in ITEM_CATEGORIES:
        shown = [n for n in names if n in used or cat == "HMs"]
        if shown:
            cats.append({"cat": cat, "items": shown})
    leftover = sorted(used - {n for _, ns in ITEM_CATEGORIES for n in ns})
    if leftover:
        cats.append({"cat": "Other", "items": leftover})

    # The free-fly / town-map-fly towns are NOT free start anchors: they require
    # Fly (and Town Map) and are handled as fly destinations in the JS.
    free_fly = fly_town(settings.get("free_fly_location"))
    town_map_fly = fly_town(settings.get("town_map_fly_location"))

    payload = {
        "seed": meta.get("seed"),
        "version": meta.get("version"),
        "player": player,
        "options": meta.get("options", {}),
        "areaColors": color,
        "regions": model,
        "warps": [{"s": w["region"], "d": w["dest"], "l": w["door"],
                   **({"rule": w["rule"]} if w.get("rule") else {})} for w in warps],
        "walks": walk_edges,
        "tracker": cats,
        "maxBadges": vocab["max_badges"],
        "start": ["Pallet Town"],
        "freeFly": free_fly,
        "townMapFly": town_map_fly,
        "outdoorBases": outdoor_bases,
        "locmap": locmap,
        "settings": {
            "require_item_finder": settings.get("require_item_finder", False),
            "randomize_hidden_items": settings.get("randomize_hidden_items", False),
        },
    }
    data_json = json.dumps(payload, ensure_ascii=False)
    html = _load_template().replace("/*__DATA__*/", data_json)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html)
