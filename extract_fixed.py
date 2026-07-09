#!/usr/bin/env python3
"""
extract_fixed.py - one-off: pull the NON-randomized region connections out of
Archipelago's pokemon_rb/regions.py and save them as rb_fixed_connections.json.

These are the fixed overworld / sub-region links (Pallet Town <-> Route 1 <->
Viridian City, gym interiors, cut/surf splits, elevators, etc.) that the spoiler
does NOT print because they are never shuffled. They are the same for every seed.

For each link we also capture its access RULE as a small boolean expression tree
(and/or over atoms) so the map can later gray out links you can't yet use. Atoms
are left raw here (e.g. "pred:can_surf", "has:Lift Key", "opt:not
all_elevators_locked"); er_map.py resolves the option-dependent ones using the
spoiler's settings.
"""
import json
import re
import sys

SRC = sys.argv[1] if len(sys.argv) > 1 else "regions_ap.py"

CALL = re.compile(r'^\s*connect\(multiworld,\s*player,\s*"([^"]+)",\s*"([^"]+)"(.*)$')

VIRTUAL = {"Fossil Level", "Fossil", "Evolution", "Pokedex", "Menu", "Trade"}


def is_noise(name):
    return (name.endswith("-Wild") or name.endswith("-Grass")
            or name.endswith("Fishing") or "Menu" in name or name in VIRTUAL)


# ---- lambda -> expression tree -------------------------------------------

def atomize(expr):
    """Replace recognised predicates with placeholders §i§; return (expr2, atoms)."""
    atoms = []

    def repl(a):
        atoms.append(a)
        return f"§{len(atoms) - 1}§"

    # logic.has_badges(state, world.options.OPT.value, player) -> badge atom
    expr = re.sub(r'logic\.has_badges\(state,\s*world\.options\.(\w+)\.value,\s*player\)',
                  lambda m: repl(f"pred:has_badges({m.group(1)})"), expr)
    # other logic.predicate(...) calls
    expr = re.sub(r'logic\.(\w+)\([^)]*\)',
                  lambda m: repl(f"pred:{m.group(1)}"), expr)
    # state.has("Name", player[, n])
    expr = re.sub(r'state\.has\("([^"]+)",\s*player(?:,\s*\d+)?\)',
                  lambda m: repl(f"has:{m.group(1)}"), expr)
    # not world.options.opt[.value]
    expr = re.sub(r'not\s+world\.options\.(\w+)(?:\.value)?',
                  lambda m: repl(f"opt:not {m.group(1)}"), expr)
    # world.options.opt[.value] == "val"  /  == N
    expr = re.sub(r'world\.options\.(\w+)(?:\.value)?\s*==\s*"?([\w]+)"?',
                  lambda m: repl(f"opt:{m.group(1)}=={m.group(2)}"), expr)
    # bare world.options.opt[.value]
    expr = re.sub(r'world\.options\.(\w+)(?:\.value)?',
                  lambda m: repl(f"opt:{m.group(1)}"), expr)
    return expr, atoms


TOK = re.compile(r'§\d+§|\(|\)|\band\b|\bor\b')


def parse(expr):
    expr2, atoms = atomize(expr)
    toks = TOK.findall(expr2)
    pos = 0

    def peek():
        return toks[pos] if pos < len(toks) else None

    def take():
        nonlocal pos
        t = toks[pos]; pos += 1
        return t

    def p_or():
        kids = [p_and()]
        while peek() == "or":
            take(); kids.append(p_and())
        return kids[0] if len(kids) == 1 else {"op": "or", "k": kids}

    def p_and():
        kids = [p_atom()]
        while peek() == "and":
            take(); kids.append(p_atom())
        return kids[0] if len(kids) == 1 else {"op": "and", "k": kids}

    def p_atom():
        t = peek()
        if t == "(":
            take(); node = p_or()
            if peek() == ")":
                take()
            return node
        take()
        idx = int(t.strip("§"))
        return {"a": atoms[idx]}

    if not toks:
        return None
    try:
        tree = p_or()
        if pos != len(toks):
            raise ValueError("unparsed tail")
        return tree
    except (IndexError, ValueError):
        # Complex rule (e.g. nested int()/multi-arg has) - fall back to a
        # conservative AND of every atom we recognised in it.
        FALLBACKS.append(expr)
        kids = [{"a": a} for a in atoms]
        if not kids:
            return None
        return kids[0] if len(kids) == 1 else {"op": "and", "k": kids}


FALLBACKS = []


def flatten_atoms(tree, out):
    if tree is None:
        return
    if "a" in tree:
        out.append(tree["a"])
    else:
        for k in tree["k"]:
            flatten_atoms(k, out)


def parse_outdoor_bases(text):
    """Base map names that are outdoor (towns/routes/Safari), per regions.py
    outdoor_map(): map id <= 0x24 or 0xD9..0xDC."""
    m = re.search(r'map_ids\s*=\s*\{(.*?)\n\}', text, re.S)
    bases = []
    if m:
        for line in m.group(1).splitlines():
            mm = re.match(r'\s*"([^"]+)":\s*(0x[0-9A-Fa-f]+)', line)
            if mm:
                v = int(mm.group(2), 16)
                if v <= 0x24 or 0xD9 <= v <= 0xDC:
                    bases.append(mm.group(1))
    return sorted(bases)


def main():
    text = open(SRC, encoding="utf-8").read()
    conns = []
    for ln in open(SRC, encoding="utf-8"):
        m = CALL.match(ln)
        if not m:
            continue
        a, b, tail = m.group(1), m.group(2), m.group(3)
        if is_noise(a) or is_noise(b):
            continue
        # strip the connect() call's own close: trailing whitespace, an optional
        # trailing comma, then exactly one ')'. What's left is the arg tail.
        raw = tail.rstrip()
        if raw.endswith(","):
            raw = raw[:-1].rstrip()
        if raw.endswith(")"):
            raw = raw[:-1]
        one_way = "one_way=True" in raw
        expr = None
        if "lambda state:" in raw:
            body = raw.split("lambda state:", 1)[1]
            body = body.split(", one_way=")[0].strip()
            expr = parse(body)
        conns.append({"a": a, "b": b, "two_way": not one_way, "rule": expr})

    out = {
        "source": "ArchipelagoMW/Archipelago worlds/pokemon_rb/regions.py (main)",
        "note": ("Fixed, non-randomized region connections. 'two_way' false => "
                 "one-directional. 'rule' is a boolean tree (op and/or, k children, "
                 "or leaf {a: atom}) describing access requirements; null = always "
                 "open. Atoms: pred:<logic fn>, has:<item/event>, opt:<setting>. "
                 "Wild/Grass/Fishing and Menu/virtual regions are omitted."),
        "connections": conns,
        "outdoor_bases": parse_outdoor_bases(text),
    }
    with open("rb_fixed_connections.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)

    nodes = {c["a"] for c in conns} | {c["b"] for c in conns}
    gated = [c for c in conns if c["rule"]]
    vocab = []
    for c in gated:
        flatten_atoms(c["rule"], vocab)
    from collections import Counter
    print(f"{len(conns)} connections, {len(nodes)} regions, {len(gated)} gated")
    if FALLBACKS:
        print(f"NOTE: {len(FALLBACKS)} rule(s) used the conservative AND-fallback "
              f"(couldn't parse exactly): {FALLBACKS}")
    print("atom vocabulary:")
    for k, v in Counter(vocab).most_common():
        print(f"  {v:3}  {k}")


if __name__ == "__main__":
    main()
