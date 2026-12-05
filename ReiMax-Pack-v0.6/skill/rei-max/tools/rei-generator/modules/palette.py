"""
Palette registration bridge for faceted-creature-kit.
Registers recipe hex colors directly into kit.COLOURS and kit.GLOWING so all generated parts
automatically inherit baked square-stud textures and emission shaders.
"""

DEFAULT_PALETTE = {
    "primary": "546072",
    "primary_dark": "394250",
    "primary_light": "728096",
    "secondary": "d7dde6",
    "belly": "eef2f7",
    "fur_a": "394250",
    "fur_b": "728096",
    "fur_c": "d7dde6",
    "eye": "16cdbd",
    "nose": "120d10",
    "mouth": "4b0e18",
    "ivory": "f7eedb",
    "claw": "29232a",
    "accent": "d09f33",
}


def register_palette(kit_module, recipe_palette: dict, glowing: dict = None) -> dict:
    """Register recipe colors into kit.COLOURS and return a role -> kit_colour_name map."""
    merged = dict(DEFAULT_PALETTE)
    if recipe_palette:
        for role, hex_val in recipe_palette.items():
            merged[role] = str(hex_val).lstrip("#").strip()

    # Auto-derive fur/primary_dark/primary_light if only primary/secondary were supplied
    if recipe_palette:
        if "primary" in recipe_palette and "primary_dark" not in recipe_palette:
            merged["primary_dark"] = _shade_hex(merged["primary"], 0.72)
        if "primary" in recipe_palette and "primary_light" not in recipe_palette:
            merged["primary_light"] = _shade_hex(merged["primary"], 1.22)
        if "fur_a" not in recipe_palette:
            merged["fur_a"] = merged["primary_dark"]
        if "fur_b" not in recipe_palette:
            merged["fur_b"] = merged["primary_light"]
        if "fur_c" not in recipe_palette:
            merged["fur_c"] = merged["secondary"]

    role_map = {}
    for role, hex_code in merged.items():
        key = f"gen_{role}"
        kit_module.COLOURS[key] = hex_code
        role_map[role] = key

    glow_cfg = glowing if glowing is not None else {"eye": 0.62}
    for role, strength in glow_cfg.items():
        key = role_map.get(role)
        if key:
            kit_module.GLOWING[key] = float(strength)

    return role_map


def _shade_hex(hex_str: str, factor: float) -> str:
    h = hex_str.lstrip("#")
    if len(h) != 6:
        return h
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    shaded = [max(0, min(255, int(c * factor))) for c in rgb]
    return "".join(f"{c:02x}" for c in shaded)
