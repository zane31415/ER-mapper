# Pokémon R/B Entrance-Rando Map Builder

`er_map.py` reads an Archipelago **Pokémon Red/Blue** `Spoiler.txt` that used
Entrance Randomization (Door Shuffle / Warp Tile Shuffle) and rebuilds how the
warps actually connect — so you can stop guessing and just *read the map*.

## Usage

Needs only Python 3 (standard library — no dependencies to install).

```sh
python er_map.py AP_xxxxx_Spoiler.txt --out-dir out
```

* If you omit the spoiler path it grabs the newest `*Spoiler.txt` in the folder.
  The repo ships a `sample_Spoiler.txt`, so `python er_map.py` works out of the
  box — try it, then open `warp_map.html`.
* If more than one player has entrances, pick one with `--player "SlotName"`.

## Repository layout

`er_map.py` is a thin entry point; the logic lives in the `ermap/` package:

| Module | Responsibility |
|--------|----------------|
| `ermap/spoiler.py`  | Parse a `Spoiler.txt` into `(meta, warps)`. |
| `ermap/areas.py`    | Group regions into areas + the colour palette. |
| `ermap/settings.py` | Normalise the seed settings the logic depends on. |
| `ermap/logic.py`    | Resolve raw rule atoms into item/badge requirements. |
| `ermap/model.py`    | Load the bundled data files + build the warp model. |
| `ermap/output.py`   | Write the JSON/CSV/TXT/DOT/HTML outputs. |
| `ermap/cli.py`      | Command-line entry point. |
| `ermap/templates/warp_map.html` | The interactive app; seed data is injected at `/*__DATA__*/`. |

## What it produces (in `out/`)

| File | What it is |
|------|------------|
| **`warp_map.html`** | **The map.** Self-contained, no internet/deps — just open it in a browser. |
| `warp_labels.json` | Machine-readable labels, keyed by AP/rb_tracker region names. |
| `warp_labels.csv`  | Flat `Region, Door (vanilla label), Now leads to` sheet. |
| `warp_labels.txt`  | Human-readable label sheet grouped by region. |
| `warp_map.dot`     | Graphviz source for a static poster: `dot -Tsvg warp_map.dot -o map.svg`. |

## How to read it

Every warp is identified by **(region, door)**:

```
Celadon City to Celadon Department Store 1F W => Pewter City
```

* **Region** = where you're standing (`Celadon City`).
* **Door** = the warp's *vanilla* destination (`Celadon Department Store 1F W`).
  That's just its **stable label** — it's how you recognise which door it is
  in-game, *not* where it goes anymore.
* **Now leads to** = where that door **actually** takes you now (`Pewter City`).

Door Shuffle here is **Decoupled**, so the trip back is a *separate* warp and may
go somewhere completely different. The map shows each region's **exits** and the
warps that **arrive** there as two independent lists.

### Fixed overworld links ("walk")

The spoiler only prints the **shuffled** warps. The fixed overworld walking paths
(Pallet Town ↔ Route 1 ↔ Viridian City, gym interiors, Cut/Surf splits, etc.) are
never randomized, so AP omits them — but you still need them to actually traverse
the map. The tool merges them back in from `rb_fixed_connections.json` (extracted
from Archipelago's `pokemon_rb/regions.py`; identical for every seed). They show
up as a third **"Walk / overworld links"** list per region and as grey dashed
edges in the graph. A green tag (e.g. `Surf`, `Cut`, `Badge(s)`) marks an
ability/item the *logic* needs for that link.

> `rb_fixed_connections.json` must sit next to `er_map.py`. To refresh it against
> a newer AP version: download `worlds/pokemon_rb/regions.py` and run
> `python extract_fixed.py regions.py`.

### Item tracker & reachability

The bar across the top of `warp_map.html` is a live item tracker. Toggle the HMs
(Cut/Surf/Strength/Flash/Fly), key items, and events you have, and set your badge
count, and the map updates instantly:

* Walk links you can't use yet are **crossed out** with a 🔒 and the missing
  requirement (e.g. *need Surf*).
* Regions you can't reach yet (BFS from your start over every usable door + walk
  link) are **greyed out** in the sidebar, dimmed in the graph, and the detail
  pane shows a ✓/✗ reachability banner. Untick *dim unreachable* to turn this off.
* Your selections persist per-seed (localStorage); **Reset** clears them.

The requirements come straight from the apworld's `connect()` rules, with the
seed's settings (elevators locked, extra key items, dark Rock Tunnel, badge
thresholds, etc.) read from the spoiler header and folded in. Caveats, since this
is an approximation of AP's logic rather than a port of it:

* Shuffled **doors** are treated as free to use — gating lives on the
  sub-region/overworld links that lead to them, which is where AP puts it.
* HM toggles assume you can actually use the HM (right badge + a Pokémon that
  learns it); the tracker doesn't model HM-compatibility.
* **Fly**, if toggled, adds a 1-step "fly" hop to any town you can already reach
  on foot (plus the free-fly town) — used by the **Route** and **collection-route**
  pathfinders as a shortcut. It does *not* unlock new regions (you can only fly to
  towns you'd have visited), so it never changes what's reachable, only how far.
  You can only Fly from **outdoors** (towns / routes / Safari Zone, per the
  apworld's `outdoor_map`), so a route out of a cave or building walks out first.
  Fly legs show as *✈ Fly → Town* and as a dashed gold line on the graph.
* **Free-fly / Town-map-fly grants.** The seed's *Free Fly Location* is a town you
  can fly to without having visited it — but it still needs the **Fly** HM. The
  *Town Map Fly Location* needs **Fly + Town Map**. Unlike normal fly (which only
  revisits towns you'd already reach on foot), these grants can unlock a town —
  and everything downstream of it — that's otherwise cut off, so they feed into
  reachability. **Town Map** is in the tracker's Key Items when the seed uses
  town-map fly.
* The Elite Four lobby gate is simplified to its badge requirement.
* **Elevators** (Silph Co, Rocket Hideout, Celadon Dept. Store): with the elevator
  locked and no **Lift Key**, you just step back out the door you came in, so the
  elevator can't be used as transit. The shuffled door *out* of each elevator floor
  is therefore gated by the Lift Key (always for Rocket Hideout; for Silph/Celadon
  only when *All Elevators Locked* is on).
* **Item-specific check rules** are being added gradually. So far: **hidden items**
  need the **Item Finder** when *Require Item Finder* is on (Celadon Game Corner
  hidden items also need the **Coin Case**). In the Access tab a reachable-but-
  item-blocked check shows ✗ with *"reachable, need Item Finder"*. Other per-check
  rules (field moves, other key items) are still ignored for now.

### Route finder ("I'm at X, how do I get to Y?")

The **Route** tab finds the shortest path between two regions using your current
items. Type/pick a **From** and **To** (or click regions in the left list to drop
them into the focused box) and hit **Find route**. Each step tells you exactly
what to do — *take door `Vermilion Pokemart` warp → Route 2-SW*, or *walk
overworld → Viridian City* — with clickable region names.

* If you can already make it, the route is green.
* If not, it falls back to a path that **ignores gates** and tells you which items
  you're still missing (e.g. *you still need: S.S. Ticket, Help Bill, Flash*),
  marking the locked steps with 🔒.
* If no path exists even ignoring items, it says so (decoupled doors are one-way,
  so a route may only exist in the other direction — try swapping with ⇅).
* Open the **Graph** tab to see the chosen route highlighted in gold.

### Access check ("which of these are gettable?")

The **Access Check** tab takes a paste of spoiler-style location lines, one per
line, e.g.:

```
Route 3 - Lass 2 (Jake13Snake_PRB): Power Bracelet (UselessLinkOoS)
Cerulean Cave 1F - Item (Jake13Snake_PRB): Ultra Ball (Broney)
```

and marks each ✓ gettable / ✗ not yet / ? unrecognised, with a running summary,
based on whether you can **reach the region** the check sits in with your current
items. A *show only gettable* filter and live updates on item toggles make it a
quick "what can I clear right now?" sweep — handy for a list of hinted items.

It maps location → region using `rb_locations.json` (from the apworld's
`locations.py`). **Region access only** — exactly as you asked, it deliberately
ignores per-check rules like itemfinder, hidden-item, and field-move requirements,
so a ✓ means "you can stand there", not "the check's own logic is satisfied".

> Regenerate `rb_locations.json` for a new AP version with
> `python extract_locations.py locations.py`.

#### Collection route (covering tour)

Under the access list, set a **start** region and hit **Plan a route to collect
them**. It builds one reasonable tour that picks up as many of the pasted,
reachable locations as possible:

* Locations are collapsed to their distinct **regions** (several items in one
  region = one stop).
* It computes directed shortest paths (respecting your items) from the start and
  between every stop, then orders them with **nearest-neighbour + or-opt** — an
  *approximate* solver (this is an asymmetric travelling-salesman-style problem;
  exact is infeasible and unnecessary here).
* Because decoupled doors are one-way, a stop can be a dead-end you can't *continue*
  from — but it's still reachable from your start, so instead of dropping it the
  planner **re-stages**: it Fly/Escapes back to your start region and approaches the
  stop fresh. Such legs are marked *↻ re-stage to <start>* and counted in the
  summary (*incl. N re-stages*). A stop is only ever listed as un-collectable if
  it's unreachable from your start *at all* with current items.
* Each stop lists its items and an expandable leg showing the exact doors/walks to
  get there; the whole tour is drawn in gold on the **Graph** tab.

### `warp_map.html`
* **Explorer tab** — search/click any region; see its exits and what arrives
  there. Click a destination to jump to it and trace the whole map by hand.
* **Graph tab** — force-directed graph of all 360 regions / 614 warps, coloured
  by area. Click a node to focus it (its exits highlight blue, incoming green,
  everything else dims). Drag nodes, pan the background, scroll to zoom.

## About rb_tracker

[rb_tracker](https://github.com/palex00/rb_tracker) is a PopTracker pack. It has
an ER **logic** toggle (`opt_er_on`) that loosens accessibility rules when ER is
on, but it does **not** model or display the actual warp connections — it
explicitly ignores `door_shuffle` / `warp_tile_shuffle`, and PopTracker can't
render an arbitrary connection graph. So there is no native file you can drop
into the pack to "label the warps".

That's why the warp map is delivered as the standalone `warp_map.html`, and the
`warp_labels.*` files use the **same region names** AP/rb_tracker use, so you can
keep the map open beside the tracker and cross-reference by region.

## Roadmap: browser version

The interactive app (`ermap/templates/warp_map.html`) already runs entirely in
the browser off a single injected JSON payload. The remaining piece for a
zero-install, GitHub-Pages-hosted version is to port the spoiler parsing and
model-building (`ermap/spoiler.py` + `ermap/model.py` + `ermap/logic.py`, ~450
lines) to JavaScript, so a visitor can upload their own `Spoiler.txt` and get the
map in-browser. The two bundled data files (`rb_fixed_connections.json`,
`rb_locations.json`) would be fetched as static assets. Until then this is a
local Python CLI.

## Data files & attribution

`rb_fixed_connections.json` and `rb_locations.json` are derived from
[Archipelago](https://github.com/ArchipelagoMW/Archipelago)'s `worlds/pokemon_rb`
source (MIT licensed) via the one-off `extract_fixed.py` / `extract_locations.py`
scripts. The upstream `regions.py` / `locations.py` / `logic.py` are **not**
vendored here — download them from Archipelago when regenerating (see the notes
above). [rb_tracker](https://github.com/palex00/rb_tracker) is a separate project
and is not included.

## License

MIT — see [LICENSE](LICENSE).
