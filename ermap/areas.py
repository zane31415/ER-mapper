"""Group regions into areas (for the sidebar buckets / graph colouring)."""

# Ordered most-specific-first so e.g. "Cerulean Cave" wins over "Cerulean".
AREA_RULES = [
    ("Cerulean Cave", "Cerulean Cave"),
    ("Pokemon Tower", "Pokemon Tower"),
    ("Pokemon Mansion", "Pokemon Mansion"),
    ("Rocket Hideout", "Rocket Hideout"),
    ("Rock Tunnel", "Rock Tunnel"),
    ("Silph Co", "Silph Co"),
    ("S.S. Anne", "S.S. Anne"),
    ("Safari Zone", "Safari Zone"),
    ("Seafoam Islands", "Seafoam Islands"),
    ("Victory Road", "Victory Road"),
    ("Mt Moon", "Mt Moon"),
    ("Indigo Plateau", "Indigo Plateau"),
    ("Underground Path", "Underground Path"),
    ("Diglett", "Diglett's Cave"),
    ("Viridian Forest", "Viridian Forest"),
    ("Celadon", "Celadon"),
    ("Cerulean", "Cerulean"),
    ("Vermilion", "Vermilion"),
    ("Fuchsia", "Fuchsia"),
    ("Saffron", "Saffron"),
    ("Cinnabar", "Cinnabar"),
    ("Lavender", "Lavender"),
    ("Pewter", "Pewter"),
    ("Viridian", "Viridian"),
    ("Pallet", "Pallet Town"),
    ("Player's House", "Pallet Town"),
    ("Rival's House", "Pallet Town"),
    ("Oak's Lab", "Pallet Town"),
    ("Power Plant", "Power Plant"),
    ("Daycare", "Routes & Gates"),
    ("Bill's House", "Routes & Gates"),
    ("Route", "Routes & Gates"),
]


def area_of(region):
    for needle, area in AREA_RULES:
        if needle in region:
            return area
    return "Other"


# Distinct colours assigned to areas, cycled if there are more areas than colours.
PALETTE = [
    "#e6194B", "#3cb44b", "#ffe119", "#4363d8", "#f58231", "#911eb4",
    "#42d4f4", "#f032e6", "#bfef45", "#fabed4", "#469990", "#dcbeff",
    "#9A6324", "#fffac8", "#800000", "#aaffc3", "#808000", "#ffd8b1",
    "#000075", "#a9a9a9", "#e6beff", "#00b894", "#fdcb6e", "#6c5ce7",
    "#fd79a8", "#00cec9",
]
