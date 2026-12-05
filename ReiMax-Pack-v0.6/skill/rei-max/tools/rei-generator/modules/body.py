"""
Parametric faceted torso and neck builder powered by faceted-creature-kit.
"""

BODY_COL = "01 body"

# Base 8-ring quadruped torso: (u, top_v, bottom_v, half_w, cut)
BASE_TORSO = [
    (575, 790, 850, 25, 12),
    (610, 750, 885, 48, 24),
    (655, 765, 888, 52, 26),
    (705, 782, 868, 40, 20),
    (755, 785, 855, 36, 18),
    (810, 768, 862, 48, 24),
    (850, 780, 850, 38, 19),
    (875, 800, 835, 18, 9),
]

BASE_NECK = [
    (545, 735, 800, 24),
    (585, 745, 830, 34),
    (630, 765, 860, 40),
]


def build_torso(kit, cfg: dict, colors: dict):
    chest_depth = float(cfg.get("chest_depth", 1.0))
    belly_tuck = float(cfg.get("belly_tuck", 1.0))
    leg_len = float(cfg.get("leg_length", 1.0))
    # Shift torso vertically when legs are shorter/longer
    v_shift = (1.0 - leg_len) * 145.0

    rings = []
    for idx, (u, top, bottom, half, cut) in enumerate(BASE_TORSO):
        # Deepen chest on front rings (idx 1-2), adjust belly tuck on mid rings (idx 3-5)
        b = bottom
        if idx in (1, 2):
            b = top + (bottom - top) * chest_depth
        elif idx in (3, 4, 5):
            # Higher belly_tuck raises the belly (smaller v)
            b = bottom - (belly_tuck - 1.0) * 28.0
        rings.append(kit.oct_u(u, top + v_shift, b + v_shift, half, cut))

    primary = colors["primary"]
    belly = colors["belly"]

    def pick_colour(band, side):
        # Lower underside facets get belly tone
        if side in (4, 5):
            return belly
        return primary

    return kit.skin("torso", rings, pick_colour, BODY_COL)[0]


def build_neck(kit, cfg: dict, colors: dict):
    neck_rise = float(cfg.get("neck_rise", 1.0))
    leg_len = float(cfg.get("leg_length", 1.0))
    v_shift = (1.0 - leg_len) * 145.0

    rings = []
    for idx, (u, top, bottom, half) in enumerate(BASE_NECK):
        # Front-most neck ring rises higher if neck_rise > 1
        rise = (2 - idx) * (neck_rise - 1.0) * 18.0
        rings.append(kit.oct_u(u, top - rise + v_shift, bottom - rise * 0.5 + v_shift, half, half * 0.5))

    neck_col = colors.get("primary_dark", colors["primary"])
    return kit.skin("neck", rings, lambda band, side: neck_col, BODY_COL)[0]
