"""
Surface-rooted fur/leaf manes, cascading frond tails, and gear powered by faceted-creature-kit.
"""
import math

BODY_COL = "01 body"
FUR_COL = "03 fur"
GEAR_COL = "04 armour"


def build_fur(kit, body_obj, cfg: dict, colors: dict):
    fur_cfg = cfg.get("fur", {})
    style = fur_cfg.get("style", "ruff")
    if style == "none":
        return

    leg_len = float(cfg.get("leg_length", 1.0))
    neck_rise = float(cfg.get("neck_rise", 1.0))
    v_shift = (1.0 - leg_len) * 145.0
    neck_shift = -(neck_rise - 1.0) * 32.0

    fa, fb, fc = colors["fur_a"], colors["fur_b"], colors["fur_c"]
    tones = (
        (fa, fb, fa),
        (fb, fc, fb),
        (fc, fb, fa),
        (fb, fc, fb),
        (fa, fb, fc),
    )

    if style == "leaf_mane":
        # Jungle Spirit lush 4-tier radial overlapping leaf mane wrapping neck, chest, and shoulders
        tiers = [
            # (u_center, v_center, radius_x, radius_u, leaf_len, leaf_w, droop_v, colour_row)
            (548, 728 + v_shift + neck_shift, 36, 30, 62, 34, 42, 0),
            (566, 754 + v_shift + neck_shift * 0.7, 46, 36, 78, 42, 54, 1),
            (590, 778 + v_shift + neck_shift * 0.4, 56, 42, 92, 48, 66, 2),
            (622, 800 + v_shift + neck_shift * 0.1, 60, 44, 88, 48, 56, 3),
        ]
        for tier_idx, (cu, cv, rx, ru, llen, lw, droop, crow) in enumerate(tiers):
            # Radial angles from front-chest (0 deg) around side (90 deg) to upper-back (180 deg)
            angles = (0, 26, 52, 78, 104, 130, 156, 180)
            offset = 13 if tier_idx % 2 else 0
            for idx, deg in enumerate(angles):
                ang = math.radians(min(180, deg + (offset if 0 < deg < 180 else 0)))
                sx = math.sin(ang)
                cy = -math.cos(ang)  # -1 at front chest (-u), +1 at back (+u)
                root = (sx * rx * 0.38, cu + cy * ru * 0.38, cv - 8)
                # Leaves sweep outward, slightly back, and downward like a lush cape
                tip = (
                    sx * (rx + llen * 0.58),
                    cu + cy * (ru + llen * 0.42) + (llen * 0.35 if cy >= 0 else 0),
                    cv + droop,
                )
                nrm = (sx, cy * 0.5, -0.45)
                col = tones[crow % len(tones)][idx % 3]
                kit.leaf(
                    f"mane leaf {tier_idx} {idx}",
                    root,
                    tip,
                    lw,
                    col,
                    FUR_COL,
                    normal=nrm,
                    both=sx > 0.05,
                )

        # Central leafy ridge cascading down the spine from neck to hips
        spine_leaves = (
            (576, 724 + v_shift + neck_shift * 0.6, 636, 742 + v_shift, 52, fb),
            (620, 744 + v_shift, 690, 756 + v_shift, 58, fc),
            (672, 756 + v_shift, 744, 766 + v_shift, 56, fb),
            (728, 764 + v_shift, 802, 772 + v_shift, 54, fc),
        )
        for i, (u0, v0, u1, v1, w, col) in enumerate(spine_leaves):
            kit.leaf(f"spine leaf {i}", (0, u0, v0), (0, u1, v1), w, col, FUR_COL, normal=(0, 0, 1))
        return

    if style == "mane":
        all_rows = ((552, 778, 56), (576, 790, 64), (602, 802, 72), (632, 812, 76), (664, 818, 70))
        num_rows = min(len(all_rows), int(fur_cfg.get("rows", 4)))
        rows = all_rows[:num_rows]
        turns = (0, 28, 56, 84, 112, 138)
    elif style == "ruff":
        all_rows = ((562, 788, 48), (588, 798, 56), (616, 808, 52))
        num_rows = min(len(all_rows), int(fur_cfg.get("rows", 3)))
        rows = all_rows[:num_rows]
        turns = (0, 32, 64, 96, 128)
    else:
        rows = ((568, 790, 42), (595, 800, 44))
        turns = (36, 72, 108)

    for row_idx, (u, centre, length) in enumerate(rows):
        for place, turn in enumerate(turns):
            t = turn + (14 if row_idx % 2 and 0 < turn < 130 else 0)
            found = kit.on_surface(body_obj, u, centre + v_shift, t)
            if found is None:
                continue
            (x, at, v), out = found
            # on_surface returns world-space px; undo kit.space() so kit.leaf does not scale it twice
            s = kit._SPACE
            x = x / s["sx"]
            at = 720 + (at - s["du"] - 720) / s["su"]
            v = 995 + (v - s["dv"] - 995) / s["sv"]
            root = (x - 4 * out.x, at, v + 4 * out.z)
            tip = (x + 24 * out.x, at + length, v - 24 * out.z + 16)
            kit.leaf(
                f"fur {row_idx} {place}",
                root,
                tip,
                50,
                tones[row_idx % len(tones)][place % 3],
                FUR_COL,
                normal=(out.x, 0, out.z),
                both=t > 0,
            )


def build_tail_and_gear(kit, cfg: dict, colors: dict):
    leg_len = float(cfg.get("leg_length", 1.0))
    v_shift = (1.0 - leg_len) * 145.0

    tail_cfg = cfg.get("tail", {})
    tail_type = tail_cfg.get("type", "fluffy_brush")
    tlen = float(tail_cfg.get("length", 1.0))
    tthick = float(tail_cfg.get("thickness", 1.0))

    primary = colors["primary"]
    tip_col = colors["secondary"]
    fa, fb, fc = colors["fur_a"], colors["fur_b"], colors["fur_c"]

    if tail_type == "leaf_plume":
        # Jungle Spirit lush cascading multi-frond leaf plume arching from rump to hocks
        # Top arching center fronds
        center_fronds = (
            ((0, 818, 774 + v_shift), (0, 818 + 115 * tlen, 780 + v_shift), 56 * tthick, fc),
            ((0, 838, 786 + v_shift), (0, 838 + 130 * tlen, 836 + v_shift), 62 * tthick, fb),
            ((0, 852, 804 + v_shift), (0, 852 + 125 * tlen, 898 + v_shift), 60 * tthick, fc),
            ((0, 860, 824 + v_shift), (0, 860 + 105 * tlen, 956 + v_shift), 52 * tthick, fa),
        )
        for i, (r, t, w, col) in enumerate(center_fronds):
            kit.leaf(f"tail frond c {i}", r, t, w, col, FUR_COL, normal=(0, 0.35, 0.9))

        # Flared side fronds framing the plume (mirrored both=True)
        side_fronds = (
            ((16, 830, 782 + v_shift), (44 * tthick, 830 + 108 * tlen, 814 + v_shift), 48 * tthick, fb),
            ((18, 846, 800 + v_shift), (48 * tthick, 846 + 112 * tlen, 874 + v_shift), 50 * tthick, fa),
            ((14, 856, 822 + v_shift), (34 * tthick, 856 + 92 * tlen, 934 + v_shift), 44 * tthick, fb),
        )
        for i, (r, t, w, col) in enumerate(side_fronds):
            kit.leaf(f"tail frond s {i}", r, t, w, col, FUR_COL, normal=(0.55, 0.25, 0.75), both=True)
    elif tail_type == "stub":
        kit.tube(
            "tail",
            [
                ((0, 862, 800 + v_shift), 16 * tthick),
                ((0, 888, 792 + v_shift), 18 * tthick),
                ((0, 902, 798 + v_shift), 10 * tthick),
            ],
            tip_col,
            BODY_COL,
            sides=8,
        )
    elif tail_type == "fluffy_brush":
        # Graceful S-curved bushy tail (not a stiff straight stick!)
        kit.tube(
            "tail",
            [
                ((0, 862, 800 + v_shift), 14 * tthick),
                ((0, 862 + 32 * tlen, 818 + v_shift), 22 * tthick),
                ((0, 862 + 72 * tlen, 812 + v_shift), 28 * tthick),
                ((0, 862 + 106 * tlen, 784 + v_shift), 20 * tthick),
                ((0, 862 + 128 * tlen, 756 + v_shift), 9 * tthick),
            ],
            primary,
            BODY_COL,
            sides=8,
        )
        kit.shard(
            "tail tip",
            (0, 862 + 112 * tlen, 774 + v_shift),
            (0, 862 + 148 * tlen, 738 + v_shift),
            24 * tthick,
            22 * tthick,
            tip_col,
            FUR_COL,
        )
    elif tail_type == "whip":
        kit.tube(
            "tail",
            [
                ((0, 862, 800 + v_shift), 12 * tthick),
                ((0, 862 + 45 * tlen, 824 + v_shift), 9 * tthick),
                ((0, 862 + 85 * tlen, 855 + v_shift), 7 * tthick),
                ((0, 862 + 115 * tlen, 825 + v_shift), 6 * tthick),
            ],
            primary,
            BODY_COL,
            sides=8,
        )
    else:
        kit.tube(
            "tail",
            [
                ((0, 862, 800 + v_shift), 16 * tthick),
                ((0, 862 + 38 * tlen, 818 + v_shift), 13 * tthick),
                ((0, 862 + 58 * tlen, 862 + v_shift), 10 * tthick),
                ((0, 862 + 70 * tlen, 898 + v_shift), 9 * tthick),
            ],
            primary,
            BODY_COL,
            sides=8,
        )
        kit.shard(
            "tail tuft",
            (0, 862 + 66 * tlen, 888 + v_shift),
            (0, 862 + 88 * tlen, 945 + v_shift),
            30 * tthick,
            22 * tthick,
            fa,
            FUR_COL,
        )

    if cfg.get("collar", False):
        kit.rail(
            "collar",
            [
                (0, 590, 856 + v_shift),
                (30, 596, 848 + v_shift),
                (46, 606, 815 + v_shift),
            ],
            7,
            5,
            colors["accent"],
            GEAR_COL,
            both=True,
        )
        kit.gem("collar gem", 0, 583, 856 + v_shift, 9, 14, 8, colors["eye"], GEAR_COL)
