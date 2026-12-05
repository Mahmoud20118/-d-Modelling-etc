"""
Parametric faceted legs and articulated paws builder powered by faceted-creature-kit.
One continuous faceted surface from shoulder/hip to ankle/paw, merged into the torso via kit.union.
"""

BODY_COL = "01 body"

# Base 7-ring legs: (v, front_u, back_u, centre_x, half_width)
BASE_FORE = [
    (815, 610, 668, 38, 22),
    (870, 612, 664, 44, 24),
    (895, 620, 668, 45, 21),
    (940, 604, 646, 46, 18),
    (962, 598, 644, 46, 19),
    (975, 578, 646, 46, 24),
    (995, 578, 646, 46, 24),
]

BASE_HIND = [
    (815, 780, 852, 36, 22),
    (868, 785, 862, 42, 23),
    (905, 815, 872, 43, 19),
    (945, 818, 856, 44, 17),
    (962, 806, 856, 44, 18),
    (975, 790, 858, 44, 23),
    (995, 790, 858, 44, 23),
]


def _box_pts(x0, x1, u0, u1, v0, v1):
    return [(x, u, v) for x in (x0, x1) for u in (u0, u1) for v in (v0, v1)]


def _scale_leg_table(table, leg_len: float, thickness: float):
    """Scale leg height about ground (v=995) and scale cross-section thickness."""
    out = []
    for v, front, back, cx, half in table:
        v_scaled = 995.0 - (995.0 - v) * leg_len
        mid_u = (front + back) * 0.5
        half_u = (back - front) * 0.5 * thickness
        out.append((v_scaled, mid_u - half_u, mid_u + half_u, cx, half * thickness))
    return out


def build_legs(kit, cfg: dict, colors: dict):
    leg_len = float(cfg.get("leg_length", 1.0))
    thickness = float(cfg.get("leg_thickness", 1.0))
    primary = colors["primary"]
    paw_col = colors["secondary"]

    fore_table = _scale_leg_table(BASE_FORE, leg_len, thickness)
    hind_table = _scale_leg_table(BASE_HIND, leg_len, thickness)

    boots = colors.get("boots") if cfg.get("leg_style") == "boots" else None
    foot = colors.get("foot", primary)

    def leg_colour(band, last):
        if boots:
            if band >= last:
                return foot
            return boots if band >= 2 else primary
        return paw_col if band >= last else primary

    made = []
    for name, table in (("fore leg", fore_table), ("hind leg", hind_table)):
        for sign, tag in ((1, " R"), (-1, " L")):
            rings = [
                [
                    (sign * x, u, row)
                    for x, u, row in kit.oct_v(
                        v, cx, (front + back) * 0.5, half, (back - front) * 0.5, cham=0.55
                    )
                ]
                for v, front, back, cx, half in table
            ]
            # Bottom ankle/paw band gets secondary tone
            made += kit.skin(
                name + tag,
                rings,
                lambda band, side, last=len(rings) - 2: leg_colour(band, last),
                BODY_COL,
            )
    return made, fore_table, hind_table


def build_paws(kit, cfg: dict, colors: dict, fore_table, hind_table):
    """Build 3 distinct stepped 2-section toes + optional claws per paw (owner digit rule)."""
    thickness = float(cfg.get("leg_thickness", 1.0))
    use_claws = bool(cfg.get("claws", True))
    toe_col = colors["secondary"]
    claw_col = colors["claw"]

    for name, table in (("fore", fore_table), ("hind", hind_table)):
        _, front, _, centre, _ = table[-1]
        for idx, offset in enumerate((-15 * thickness, 0.0, 15 * thickness)):
            x = centre + offset
            w1 = 6.0 * thickness
            w2 = 4.0 * thickness
            # Two purposeful anatomical sections (proximal + stepped terminal block)
            pts = _box_pts(x - w1, x + w1, front - 14 * thickness, front + 10, 978, 995) + _box_pts(
                x - w2, x + w2, front - 6 * thickness, front + 10, 970, 980
            )
            kit.hull(f"{name} toe {idx}", pts, toe_col, BODY_COL, both=True)
            if use_claws:
                kit.shard(
                    f"{name} claw {idx}",
                    (x, front - 10 * thickness, 983),
                    (x, front - 26 * thickness, 995),
                    6.0 * thickness,
                    5.0 * thickness,
                    claw_col,
                    BODY_COL,
                    both=True,
                )
