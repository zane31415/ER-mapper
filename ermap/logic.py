"""Access-logic resolver: turn raw rule atoms into item/badge requirements,
folding away seed-constant option settings read from the spoiler.

A raw rule (as extracted into ``rb_fixed_connections.json``) is a small boolean
tree: ``{"op": "and"/"or", "k": [...children]}`` or a leaf ``{"a": atom}``.
Resolving it against the seed settings ``S`` yields ``True`` (always open),
``False`` (blocked), or a requirement tree whose leaves are ``{"item": name}`` /
``{"badge": n}``.
"""

from .settings import ITEM_NAMES


def _truthy_option(name, S):
    v = S.get(name)
    if isinstance(v, bool):
        return v
    if isinstance(v, int):
        return v != 0
    return str(v).strip().lower() not in ("", "patched", "off", "false", "0", "vanilla")


def resolve_atom(atom, S):
    """Return True, False, {'item':name} or {'badge':N}."""
    if atom.startswith("has:"):
        name = atom[4:]
        return {"item": ITEM_NAMES.get(name, name)}
    if atom.startswith("opt:"):
        body = atom[4:]
        if body.startswith("not "):
            return not _truthy_option(body[4:].strip(), S)
        if "==" in body:
            name, val = [x.strip() for x in body.split("==", 1)]
            sv = S.get(name)
            # numeric or string compare
            if val.isdigit():
                try:
                    return int(sv) == int(val)
                except (TypeError, ValueError):
                    return False
            return str(sv).strip().lower() == val.lower()
        return _truthy_option(body, S)
    if atom.startswith("pred:"):
        p = atom[5:]
        simple = {"can_surf": "Surf", "can_cut": "Cut", "can_strength": "Strength",
                  "can_fly": "Fly", "card_key": "Card Key",
                  "can_pass_guards": "Saffron Guards", "route": "Defeat Brock"}
        if p in simple:
            return {"item": simple[p]}
        if p == "rock_tunnel":
            return {"item": "Flash"} if S["dark_rock_tunnel_logic"] else True
        if p.startswith("has_badges("):
            opt = p[len("has_badges("):-1]
            return {"badge": int(S.get(opt, 8))}
        # E4 dex/key-item checks: thresholds are 0 here -> trivially satisfiable
        if p in ("has_pokemon", "has_key_items", "fossil_checks"):
            return True
    return True  # unknown -> don't block


def resolve_rule(node, S):
    """Fold a raw rule tree into True / False / requirement tree."""
    if node is None:
        return True
    if "a" in node:
        return resolve_atom(node["a"], S)
    op = node["op"]
    kids = [resolve_rule(k, S) for k in node["k"]]
    if op == "or":
        if any(k is True for k in kids):
            return True
        kids = [k for k in kids if k is not False]
        if not kids:
            return False
    else:  # and
        if any(k is False for k in kids):
            return False
        kids = [k for k in kids if k is not True]
        if not kids:
            return True
    return kids[0] if len(kids) == 1 else {"op": op, "k": kids}


def elevator_warp_rule(region, S):
    """A shuffled door LEAVING an elevator floor is dead unless the elevator
    works: Rocket Hideout always needs the Lift Key; Silph/Celadon need it only
    when All Elevators Locked. (Without it you just step back out the way you
    came, so the elevator can't be used as transit.) Returns rule or None."""
    if "Elevator-" not in region:
        return None
    if "Rocket Hideout Elevator-" in region:
        return {"item": "Lift Key"}
    if S.get("all_elevators_locked"):
        return {"item": "Lift Key"}
    return None


def rule_items(node, items, badges):
    """Collect item names / badge thresholds referenced by a resolved rule."""
    if node in (True, False, None):
        return
    if "item" in node:
        items.add(node["item"]); return
    if "badge" in node:
        badges.add(node["badge"]); return
    for k in node["k"]:
        rule_items(k, items, badges)


def rule_to_label(rule):
    """Short human label for a resolved rule (for txt/csv)."""
    if rule in (True, None):
        return ""
    if rule is False:
        return "(blocked)"
    if "item" in rule:
        return rule["item"]
    if "badge" in rule:
        return f"{rule['badge']} badges"
    sep = " / " if rule["op"] == "or" else " + "
    return "(" + sep.join(rule_to_label(k) for k in rule["k"]) + ")"
