"""
Carved wooden bark armor plates, chest emerald breastplate, and spiral leg vine wraps.
Built directly on faceted-creature-kit primitives.
"""

GEAR_COL = "04 armour"
FUR_COL = "03 fur"


def build_armour(kit, cfg: dict, colors: dict, fore_table, hind_table):
    arm_cfg = cfg.get("armour")
    if not arm_cfg:
        return

    leg_len = float(cfg.get("leg_length", 1.0))
    v_shift = (1.0 - leg_len) * 145.0
    bark = colors.get("primary_light", colors["primary"])
    bark_dark = colors.get("primary_dark", colors["primary"])
    gem = colors["eye"]
    vine = colors.get("fur_b", colors["secondary"])

    # 1. Central Chest Breastplate + Large Faceted Emerald Gem
    if arm_cfg.get("chest_gem", False):
        # Armored wooden frame around chest gem
        chest_pts = [
            (x, u, v + v_shift)
            for x, u, v in (
                (-28, 594, 834),
                (28, 594, 834),
                (-36, 606, 858),
                (36, 606, 858),
                (-24, 598, 886),
                (24, 598, 886),
                (0, 588, 896),
                (0, 586, 824),
                (-30, 622, 858),
                (30, 622, 858),
            )
        ]
        kit.hull("chest plate", chest_pts, bark, GEAR_COL)
        kit.gem("chest emerald", 0, 580, 858 + v_shift, 17, 26, 14, gem, GEAR_COL)

    # 2. Shoulder Pauldrons (beveled wood plates + glowing rune gem)
    if arm_cfg.get("pauldrons", False):
        pauldron_pts = [
            (x, u, v + v_shift)
            for x, u, v in (
                (44, 604, 790),
                (64, 616, 804),
                (66, 654, 808),
                (52, 668, 836),
                (62, 636, 858),
                (44, 608, 854),
                (40, 636, 822),
            )
        ]
        kit.hull("shoulder pauldron", pauldron_pts, bark, GEAR_COL, both=True)
        # Glowing rune accent on shoulder
        for sign, tag in ((1, " R"), (-1, " L")):
            kit.gem(f"shoulder rune{tag}", sign * 65, 634, 826 + v_shift, 6, 14, 14, gem, GEAR_COL)

    # 3. Hind Thigh Armor Plates
    if arm_cfg.get("thigh_plates", False):
        thigh_pts = [
            (x, u, v + v_shift)
            for x, u, v in (
                (42, 782, 796),
                (60, 796, 806),
                (58, 846, 816),
                (44, 856, 852),
                (56, 824, 868),
                (40, 788, 856),
                (38, 818, 828),
            )
        ]
        kit.hull("thigh plate", thigh_pts, bark_dark, GEAR_COL, both=True)
        for sign, tag in ((1, " R"), (-1, " L")):
            kit.gem(f"thigh rune{tag}", sign * 60, 818, 834 + v_shift, 5, 13, 13, gem, GEAR_COL)

    # 4. Spiral Green Vine Wraps on Forelegs and Hindlegs
    if arm_cfg.get("leg_vines", False):
        for prefix, table in (("fore", fore_table), ("hind", hind_table)):
            # Wrap two diagonal vine bands around mid-leg and lower shin
            for band_idx, row_i in enumerate((2, 4)):
                v, front, back, cx, half = table[row_i]
                mid_u = (front + back) * 0.5
                r_x = half + 4.5
                r_u = (back - front) * 0.5 + 4.5
                pts = [
                    (cx + r_x, mid_u - r_u * 0.4, v - 8),
                    (cx, mid_u - r_u, v - 2),
                    (cx - r_x, mid_u, v + 4),
                    (cx, mid_u + r_u, v + 8),
                    (cx + r_x, mid_u + r_u * 0.3, v + 2),
                ]
                kit.rail(f"{prefix} vine {band_idx}", pts, 6.0, 5.0, vine, FUR_COL, both=True)
