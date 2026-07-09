"""Normalise the spoiler settings the access logic depends on, plus the item
vocabulary used by the tracker UI."""


def yn(v, default=False):
    if v is None:
        return default
    return str(v).strip().lower() in ("yes", "true", "on", "1")


TOWNS = {"Pallet Town", "Viridian City", "Pewter City", "Cerulean City",
         "Lavender Town", "Vermilion City", "Celadon City", "Fuchsia City",
         "Cinnabar Island", "Saffron City", "Indigo Plateau"}


def fly_town(val):
    """A fly-grant location is a real town other than the start (Pallet Town);
    'Yes'/'No'/'' mean the grant is off."""
    v = (val or "").strip()
    return v if (v in TOWNS and v != "Pallet Town") else None


def make_settings(raw):
    """Normalise the spoiler settings the logic actually depends on."""
    g = raw.get
    return {
        "all_elevators_locked": yn(g("All Elevators Locked")),
        "extra_key_items": yn(g("Extra Key Items")),
        "extra_strength_boulders": yn(g("Extra Strength Boulders")),
        "dark_rock_tunnel_logic": yn(g("Dark Rock Tunnel Logic")),
        "require_pokedex": yn(g("Require Pokedex")),
        "require_item_finder": yn(g("Require Item Finder")),
        "randomize_hidden_items": (g("Randomize Hidden Items") or "off").strip().lower() != "off",
        "bicycle_gate_skips": (g("Bicycle Gate Skips") or "").strip().lower(),
        "poke_doll_skip": (g("Poke Doll Skip") or "").strip().lower(),
        "old_man": (g("Old Man") or "").strip().lower(),
        # badge thresholds (named after the AP option each rule references)
        "elite_four_badges_condition": int(g("Elite Four Badges Condition", 8) or 8),
        "victory_road_condition": int(g("Route 23 Condition", 7) or 7),
        "free_fly_location": (g("Free Fly Location") or "").strip(),
        "town_map_fly_location": (g("Town Map Fly Location") or "").strip(),
    }


# state.has("X") canonical display names for the tracker
ITEM_NAMES = {
    "Poke Flute": "Poké Flute",
    "Buy Poke Doll": "Poké Doll",
    "Silph Co Liberated": "Liberate Silph Co",
    "Fuji Saved": "Save Mr. Fuji",
    "Help Bill": "Help Bill",
    "Defeat Viridian Gym Giovanni": "Defeat Viridian Giovanni",
    "Seafoam Exit Boulder": "Seafoam Exit Boulders",
    "Victory Road Boulder": "Victory Road Boulder",
}

# tracker categories (only tokens actually used get shown; HMs/badges always)
ITEM_CATEGORIES = [
    ("HMs", ["Cut", "Surf", "Strength", "Flash", "Fly"]),
    ("Key Items", ["Bicycle", "Poké Flute", "Silph Scope", "Lift Key", "Card Key",
                   "Secret Key", "Mansion Key", "Plant Key", "Hideout Key",
                   "Safari Pass", "S.S. Ticket", "Oak's Parcel", "Poké Doll",
                   "Item Finder", "Coin Case", "Town Map"]),
    ("Events", ["Help Bill", "Save Mr. Fuji", "Liberate Silph Co", "Saffron Guards",
                "Defeat Brock", "Defeat Viridian Giovanni", "Seafoam Exit Boulders",
                "Victory Road Boulder"]),
]
