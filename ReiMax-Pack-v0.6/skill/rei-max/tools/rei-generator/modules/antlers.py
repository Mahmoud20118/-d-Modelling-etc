"""
Branching wooden stag antlers, nestled emerald crystals, and hanging vines.
Built directly on faceted-creature-kit primitives (kit.tube, kit.gem, kit.rail).
"""

GEAR_COL = "04 armour"
FUR_COL = "03 fur"


def build_antlers(kit, head_info: dict, cfg: dict, colors: dict):
    ant_cfg = cfg.get("antlers")
    if not ant_cfg or not ant_cfg.get("enabled", False):
        return

    span = float(ant_cfg.get("span", 1.0))
    au = head_info["anchor_u"]
    av = head_info["anchor_v"]
    hs = head_info["hscale"]

    def P(x, du, dv):
        return (x * hs * span, au + du * hs, av + dv * hs)

    wood = colors.get("antler", colors["primary"])
    gem_col = colors["eye"]
    vine_col = colors.get("fur_b", colors["secondary"])

    # Main sweeping antler beam (mirrored both=True)
    main_beam = [
        (P(14, -4, -46), 11 * hs),
        (P(38, 12, -74), 10 * hs),
        (P(72, 34, -92), 9 * hs),
        (P(98, 56, -118), 7 * hs),
        (P(112, 72, -156), 5 * hs),
        (P(106, 78, -182), 3 * hs),
    ]
    kit.tube("antler beam", main_beam, wood, GEAR_COL, sides=6, both=True)

    # Brow tine (sweeps forward and up)
    brow_tine = [
        (P(34, 10, -70), 8 * hs),
        (P(42, -14, -98), 6 * hs),
        (P(46, -26, -132), 3 * hs),
    ]
    kit.tube("antler brow tine", brow_tine, wood, GEAR_COL, sides=6, both=True)

    # Mid tine (rises tall from mid-beam)
    mid_tine = [
        (P(68, 30, -90), 8 * hs),
        (P(64, 24, -126), 6 * hs),
        (P(54, 18, -162), 3 * hs),
    ]
    kit.tube("antler mid tine", mid_tine, wood, GEAR_COL, sides=6, both=True)

    # Outer fork tine (branches outward from upper beam)
    outer_tine = [
        (P(92, 50, -112), 7 * hs),
        (P(118, 42, -128), 5 * hs),
        (P(132, 34, -154), 3 * hs),
    ]
    kit.tube("antler outer tine", outer_tine, wood, GEAR_COL, sides=6, both=True)

    # Back fork tine
    back_tine = [
        (P(86, 48, -106), 6 * hs),
        (P(86, 76, -134), 4 * hs),
        (P(80, 96, -158), 2.5 * hs),
    ]
    kit.tube("antler back tine", back_tine, wood, GEAR_COL, sides=6, both=True)

    # Nestled glowing emerald crystals in the antler forks
    if ant_cfg.get("crystals", True):
        for sign, tag in ((1, " R"), (-1, " L")):
            cx, cu, cv = P(52, 18, -94)
            kit.gem(f"antler crystal{tag}", sign * cx, cu, cv, 10 * hs, 24 * hs, 9 * hs, gem_col, GEAR_COL)

    # Hanging mossy vines draping cleanly from antler beams
    if ant_cfg.get("vines", True):
        # Hanging loop vine between mid and outer beam
        kit.rail(
            "antler vine loop",
            [
                P(52, 22, -80),
                P(74, 38, -56),
                P(96, 52, -74),
                P(106, 62, -112),
            ],
            4.5 * hs,
            4.5 * hs,
            vine_col,
            FUR_COL,
            both=True,
        )
        # Vertical hanging vine tendrils
        for idx, (vx, vu, vtop, vdrop) in enumerate(((44, 14, -74, 48), (82, 42, -92, 56), (110, 40, -124, 52))):
            p0 = P(vx, vu, vtop)
            p1 = P(vx, vu, vtop + vdrop)
            kit.shard(f"vine drop {idx}", p0, p1, 7 * hs, 5 * hs, vine_col, FUR_COL, both=True)
