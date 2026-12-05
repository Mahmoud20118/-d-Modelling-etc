"""
Anatomical base presets (archetypes) for REI Fast Generator.
"""

ARCHETYPES = {
    "jungle_spirit": {
        "torso_scale": {"sx": 1.04, "su": 1.0, "sv": 1.04},
        "chest_depth": 1.18,
        "belly_tuck": 1.25,
        "leg_length": 1.06,
        "leg_thickness": 1.08,
        "neck_rise": 1.32,
        "head_style": "regal",
        "head_scale": 0.92,
        "snout_length": 0.88,
        "snout_width": 0.78,
        "jaw_reach": 0.86,
        "chin_tuft": True,
        "forehead_gem": True,
        "ears": {"type": "temple_swept", "height": 34, "width": 22, "spread": 42},
        "antlers": {"enabled": True, "span": 1.0, "crystals": True, "vines": True},
        "tail": {"type": "leaf_plume", "length": 1.05, "thickness": 1.0},
        "fur": {"style": "leaf_mane", "rows": 4},
        "armour": {"chest_gem": True, "pauldrons": True, "thigh_plates": True, "leg_vines": True},
        "fangs": False,
        "claws": True,
    },
    "feline": {
        "torso_scale": {"sx": 1.0, "su": 1.0, "sv": 1.0},
        "chest_depth": 1.05,
        "belly_tuck": 1.1,
        "leg_length": 1.0,
        "leg_thickness": 1.0,
        "neck_rise": 1.05,
        "head_style": "beast",
        "head_scale": 1.0,
        "snout_length": 0.88,
        "snout_width": 0.95,
        "jaw_reach": 0.92,
        "ears": {"type": "pointed", "height": 52, "width": 34, "spread": 28},
        "tail": {"type": "tube_tuft", "length": 1.0, "thickness": 1.0},
        "fur": {"style": "mane", "rows": 4},
        "fangs": True,
        "claws": True,
    },
    "canine": {
        "torso_scale": {"sx": 0.94, "su": 1.04, "sv": 1.0},
        "chest_depth": 1.08,
        "belly_tuck": 1.18,
        "leg_length": 1.06,
        "leg_thickness": 0.94,
        "neck_rise": 1.12,
        "head_style": "beast",
        "head_scale": 0.96,
        "snout_length": 1.18,
        "snout_width": 0.82,
        "jaw_reach": 0.90,
        "ears": {"type": "pointed", "height": 64, "width": 32, "spread": 22},
        "tail": {"type": "fluffy_brush", "length": 1.15, "thickness": 1.2},
        "fur": {"style": "ruff", "rows": 3},
        "fangs": True,
        "claws": True,
    },
    "fox": {
        "torso_scale": {"sx": 0.84, "su": 0.95, "sv": 0.94},
        "chest_depth": 0.9,
        "belly_tuck": 1.2,
        "leg_length": 0.95,
        "leg_thickness": 0.8,
        "neck_rise": 1.08,
        "head_style": "regal",
        "head_scale": 0.94,
        "snout_length": 1.22,
        "snout_width": 0.72,
        "jaw_reach": 0.90,
        "ears": {"type": "pointed", "height": 76, "width": 38, "spread": 24},
        "tail": {"type": "fluffy_brush", "length": 1.35, "thickness": 1.35},
        "fur": {"style": "cheek_tufts", "rows": 2},
        "fangs": False,
        "claws": True,
    },
    "bear": {
        "torso_scale": {"sx": 1.28, "su": 1.08, "sv": 1.12},
        "chest_depth": 1.22,
        "belly_tuck": 0.55,
        "leg_length": 0.92,
        "leg_thickness": 1.35,
        "neck_rise": 0.85,
        "head_style": "beast",
        "head_scale": 1.1,
        "snout_length": 0.98,
        "snout_width": 1.15,
        "jaw_reach": 0.92,
        "ears": {"type": "rounded", "height": 34, "width": 34, "spread": 32},
        "tail": {"type": "stub", "length": 0.4, "thickness": 1.2},
        "fur": {"style": "ruff", "rows": 2},
        "fangs": True,
        "claws": True,
    },
}


def resolve_recipe(recipe: dict) -> dict:
    arch_name = recipe.get("archetype", "canine")
    if arch_name not in ARCHETYPES:
        raise ValueError(f"Unknown archetype {arch_name!r}; known: {', '.join(ARCHETYPES)}")
    base = ARCHETYPES[arch_name]
    merged = {}
    for k, v in base.items():
        merged[k] = dict(v) if isinstance(v, dict) else v

    for section in ("proportions", "features"):
        for k, v in recipe.get(section, {}).items():
            if isinstance(v, dict) and isinstance(merged.get(k), dict):
                merged[k].update(v)
            else:
                merged[k] = v
    return merged
