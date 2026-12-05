"""
Hero-Grade Traced Quadruped / Jungle Spirit Module for REI Fast Generator.
Powered directly by the owner's proven traced layered anatomy from
library/jungle_spirit/model.py:
  - 12-ring sculpted torso + 7-ring arched neck + 10/11-ring tapered legs
  - 4 lofted anatomical toes per paw (unioned into the foot, no boxy stubs)
  - Layered shoulder/rib/haunch/shin/ankle/breast/back terraces
  - Real boolean-cut eye sockets (kit.cut) with flush brow ledge, crown step,
    nose bridge, muzzle pads, cheek planes, fitted lower jaw, chin step & throat point
  - 7-branch faceted antlers + crystals + vines
  - Smoothly shingled, downward-draping leaf mane & cascading frond tail rooted to
    the actual neck and tail core geometry (no protruding spikes)
"""
import math

BODY_COL = "01 body"
HEAD_COL = "02 head"
FUR_COL = "03 fur"
GEAR_COL = "04 armour"

# Exact traced coordinates from library/jungle_spirit/model.py (paws grounded at Z=0)
U_OFFSET = 420.0
V_OFFSET = 763.0

TORSO = (
    (209, 124, 137, 11), (214, 111, 146, 22), (224, 103, 154, 31),
    (237, 98, 161, 39), (251, 102, 161, 42), (268, 109, 162, 39),
    (287, 115, 160, 33), (307, 115, 157, 31), (323, 114, 155, 39),
    (339, 119, 151, 44), (350, 124, 146, 36), (358, 130, 137, 14),
)
SKULL = (
    (211, 65, 83, 9), (218, 62, 89, 14.5), (226, 63, 89, 15),
    (234, 65, 85, 13.5), (239, 69, 83, 9),
)
JAW = (
    (199, 84.4, 86.8, 5.1), (204, 83.6, 89.5, 7.9),
    (212, 82.5, 90, 9), (222, 77, 88.5, 10.5),
)
NECK = (
    (74, 215, 234, 0, 12), (83, 213, 235, 0, 14), (93, 215, 241, 0, 16),
    (103, 213, 249, 0, 21), (115, 210, 261, 0, 27),
    (128, 209, 269, 0, 32), (140, 214, 265, 0, 30),
)
FORELEG = (
    (116, 239, 257, 24, 10), (133, 231, 264, 26, 14.5),
    (154, 228, 268, 28, 17.5), (169, 231, 266, 27.5, 17),
    (180, 229.5, 265, 27.5, 17.5), (194, 229, 262, 28, 16),
    (208, 228, 261, 29, 16), (216, 225, 258, 30, 17.5),
    (222, 219, 258, 31, 21), (232, 218, 257, 31, 22),
)
HINDLEG = (
    (129, 326, 346, 23, 10), (139, 321, 351, 25, 13),
    (149, 314, 354, 27, 16.5), (159, 309, 355, 29, 17),
    (173, 315, 363, 31, 17), (182, 323, 367, 33, 16),
    (190, 331, 367, 34, 15), (201, 330, 366, 34, 15),
    (215, 328, 367, 34, 16.5), (222, 320, 366, 34, 20),
    (232, 319, 366, 34, 21),
)
TAIL_PATH = (
    (341, 133, 10.5), (356, 136, 8.4), (369, 145, 7.4),
    (380, 159, 6.5), (387, 176, 5.1), (392, 191, 4.0),
    (395, 204, 2.5), (395, 210, 1.2),
)


def _baked(points):
    return [(x, u + U_OFFSET, v + V_OFFSET) for x, u, v in points]


def _lengthwise(kit, name, sections, color, group=BODY_COL):
    rings = [
        kit.oct_u(
            u + U_OFFSET,
            top + V_OFFSET,
            bottom + V_OFFSET,
            half,
            min(half * 0.16, (bottom - top) * 0.21, 3.3),
        )
        for u, top, bottom, half in sections
    ]
    return kit.loft(name, rings, color, group)[0]


def _vertical(kit, name, sections, color, paired=False):
    rings = [
        kit.oct_v(
            v + V_OFFSET,
            x,
            (front + back) / 2 + U_OFFSET,
            half,
            (back - front) / 2,
            cham=0.16 if paired else 0.24,
        )
        for v, front, back, x, half in sections
    ]
    return kit.loft(name, rings, color, BODY_COL, both=paired)


def _toe_pair(kit, name, x, tip, width, crown, color):
    rings = [
        kit.oct_u(u + U_OFFSET, top + V_OFFSET, 995, half, cut, cx=x)
        for u, top, half, cut in (
            (tip, crown + 3.0, width * 0.88, 0.40),
            (tip + 4, crown, width, 0.55),
            (tip + 13, crown - 1.0, width * 0.99, 0.55),
        )
    ]
    return kit.loft(name, rings, color, BODY_COL, both=True)


def _relief(kit, name, face, seat, color, group=BODY_COL, both=True):
    dx, du, dv = seat
    points = list(face) + [(x + dx, u + du, v + dv) for x, u, v in face]
    return kit.hull(name, _baked(points), color, group, both=both)


def _build_body_layers(kit, colors):
    bark = colors["primary"]
    bark_light = colors["primary_light"]
    bark_dark = colors["primary_dark"]

    layers = (
        ("Shoulder shelf", bark_light, ((34, 223, 130), (41, 237, 113), (45, 254, 113),
          (45, 269, 123), (45, 265, 145), (43, 246, 159), (39, 231, 147))),
        ("Shoulder step", bark, ((38, 230, 137), (45, 243, 124), (47, 254, 123),
          (47, 263, 131), (47, 259, 145), (45, 247, 152), (41, 238, 146))),
        ("Front edge of ribs", bark_dark, ((39, 265, 123), (39, 276, 119), (37, 284, 126),
          (37, 282, 145), (39, 274, 157), (40, 266, 153))),
        ("Middle rib", bark, ((35, 282, 125), (34, 292, 122), (33, 301, 127),
          (33, 300, 144), (34, 294, 154), (35, 285, 154))),
        ("Flank step", bark_dark, ((33, 299, 127), (35, 312, 121), (39, 325, 125),
          (37, 323, 143), (35, 318, 150), (33, 301, 151))),
        ("Haunch shelf", bark_light, ((39, 316, 145), (45, 328, 128), (46, 343, 127),
          (46, 352, 135), (46, 353, 153), (44, 344, 171),
          (42, 334, 175), (41, 324, 165))),
        ("Haunch step", bark, ((43, 327, 148), (47, 336, 137), (48, 347, 136),
          (48, 351, 141), (47, 350, 153), (44, 340, 165), (43, 332, 161))),
        ("Fore shin overlap", bark_light, ((43, 230, 185), (46, 254, 172), (45, 262, 169),
          (46, 259, 178), (46, 239, 191), (44, 229, 195))),
        ("Fore ankle step", bark_dark, ((44, 228, 208), (46, 231, 201), (47, 241, 206),
          (47, 254, 209), (47, 258, 216), (44, 232, 216))),
        ("Hind hock overlap", bark_light, ((45, 331, 192), (49, 351, 181), (49, 363, 174),
          (50, 366, 182), (50, 356, 191), (49, 342, 200), (47, 333, 200))),
        ("Hind ankle step", bark_dark, ((48, 329, 209), (50, 346, 205), (51, 363, 205),
          (52, 365, 212), (51, 356, 217), (49, 331, 216))),
    )
    for name, col, face in layers:
        outer = max(x for x, _, _ in face)
        outline = _baked([(outer - 13, u, v) for _, u, v in face])
        kit.plate(name, outline, (13, 0, 0), col, BODY_COL, both=True, bevel=0, chamfer=False)

    for name, outline, front_u, slope in (
        ("Upper breast plane", ((-15, 118), (-25, 124), (-24, 142), (-16, 153),
          (16, 153), (24, 142), (25, 124), (15, 118)), 208, 0.23),
        ("Lower breast step", ((-19, 145), (-18, 153), (-10, 162), (0, 165),
          (10, 162), (18, 153), (19, 145), (0, 150)), 211.5, 0.34),
    ):
        back = [(x, front_u + 16 + (v - 118) * slope, v) for x, v in outline]
        kit.plate(name, _baked(back), (0, -16, 0), bark_light, BODY_COL, bevel=0, chamfer=False)

    for name, rows in (
        ("Nape step", ((229, 78, 97, 13), (240, 88, 109, 17), (249, 96, 115, 22))),
        ("Withers terrace", ((237, 95, 113, 20), (247, 99, 115, 28), (263, 106, 121, 25))),
        ("Back terrace", ((260, 105, 120, 22), (275, 110, 124, 23), (293, 112, 123, 20),
                          (310, 111, 122, 21), (325, 112, 126, 23))),
        ("Rump terrace", ((318, 112, 126, 20), (332, 113, 128, 27), (348, 120, 134, 23))),
    ):
        _lengthwise(kit, name, rows, bark_dark, BODY_COL)


def _build_sculpted_head(kit, cfg, colors):
    """Real skull with boolean-cut eye sockets & flush anatomical planes (no pop-out eyebrows)."""
    bark = colors["primary"]
    bark_light = colors["primary_light"]
    bark_dark = colors["primary_dark"]
    recess = colors["nose"]
    eye_col = colors["eye"]

    skull = _lengthwise(kit, "Skull", SKULL, bark, HEAD_COL)
    sockets = (
        (3.8, 202, 70.5), (13.5, 209, 65.5), (17.3, 209, 67.4),
        (16.3, 209, 72.1), (12.5, 208, 74.8), (4.3, 202.7, 77.4),
    )
    rims = (
        (2.6, 209, 67), (11.2, 214, 64), (15.3, 215, 66),
        (16.3, 218, 74), (13.8, 217, 79), (4, 208, 77),
    )
    orbit = _relief(kit, "Temple rim", rims, (0, 12, 0), bark, HEAD_COL)
    skull = kit.union("Skull and temples", [skull, *orbit])

    # Cut genuine recessed eye sockets directly into the skull
    for sign in (1, -1):
        pocket = [(sign * x, u + du, v) for x, u, v in sockets for du in (0, 9)]
        kit.cut(skull, _baked(pocket), recess)

    # Flush cranial brow ledge & crown step seated smoothly into the skull
    _relief(kit, "Brow ledge", ((2.5, 206, 69.2), (7.5, 207.6, 67.5), (12, 210.4, 64),
            (16, 215, 63.2), (15.1, 213, 67), (11.4, 210.1, 68),
            (5.2, 206.9, 71.2)), (0, 6.5, 0), bark_dark, HEAD_COL)
    _relief(kit, "Crown step", ((2.4, 208.8, 66), (8, 211, 63), (13, 215, 60.8),
            (17, 220, 60), (17, 222, 63.2), (11.2, 215, 66.5),
            (5, 210, 69)), (0, 8, 0), bark, HEAD_COL)

    # Glowing eyes seated cleanly inside the cut eye sockets
    _relief(kit, "eye", ((4.55, 207.2, 72.4), (7.7, 208.7, 71.4), (13.7, 213.6, 68.5),
            (12.5, 212.6, 71.35), (7.2, 208.8, 74.25), (4.65, 207.3, 74.7)),
            (0, 4.8, 0), eye_col, HEAD_COL)

    # Tapered nose bridge, nose tip, muzzle pads, and cheek planes
    _lengthwise(kit, "Nose bridge", ((194.6, 77.4, 82.1, 3.7), (199, 73.5, 83, 3.75),
                (205, 68.4, 82, 3.9), (212.4, 64.7, 79, 3.8), (221, 63.4, 77, 4.1)),
                bark_light, HEAD_COL)
    _relief(kit, "Nose tip", ((-3.6, 194.3, 78.2), (3.6, 194.3, 78.2),
            (3.4, 194.5, 81.2), (0, 194.6, 83.15), (-3.4, 194.5, 81.2)),
            (0, 2.8, 0), recess, HEAD_COL, both=False)
    _relief(kit, "Muzzle pad", ((2.3, 197.6, 79.1), (5.9, 199.6, 76.25),
            (9.8, 203.2, 76.4), (10.1, 203.9, 82), (7.2, 201.7, 85.8),
            (4.2, 198.9, 85.2), (1.8, 197.1, 83.2)), (0, 9, 0), bark_light, HEAD_COL)
    _relief(kit, "Cheek plane", ((6, 209.4, 75.65), (11.8, 213.2, 73.9),
            (15.9, 222, 72.8), (16.4, 224, 77.7), (13.1, 217, 84.7),
            (9, 208, 84.1)), (0, 8, 0), bark, HEAD_COL)
    _relief(kit, "Cheek lower step", ((8.7, 203.8, 82), (12.2, 212.6, 78.7),
            (14.1, 216.5, 80.3), (12.5, 215.5, 85.4), (9.3, 209, 88)),
            (0, 6, 0), bark_dark, HEAD_COL)

    # Sculpted fitted lower jaw, chin step, and throat beard point
    _lengthwise(kit, "Lower jaw", JAW, bark_light, HEAD_COL)
    _lengthwise(kit, "Chin step", ((202, 86, 91, 4.5), (208, 86.4, 93, 5.8),
                (215, 85.3, 91.8, 7.3)), bark, HEAD_COL)
    throat = (
        (-4.8, 205, 89), (4.8, 205, 89), (6, 216, 87.5), (-6, 216, 87.5),
        (-3.0, 205.7, 94), (3.0, 205.7, 94), (-0.6, 208.6, 99),
        (0.6, 208.6, 99), (0, 212, 98.1), (0, 219, 92),
    )
    kit.hull("Throat point", _baked(throat), colors["claw"], HEAD_COL)

    # Sculpted ears with recessed dark inner plane
    for name, col, points in (
        ("Ear shell", bark_light, ((11, 219, 66), (14, 224, 62.5), (22, 229, 62.2),
                       (29, 240, 61), (26, 238, 65.5), (21, 232, 69),
                       (16.2, 228, 72), (11.5, 222.5, 71.7), (15.6, 233, 68.4))),
        ("Ear inner plane", recess, ((14, 223, 68), (17, 225, 65), (24, 231, 64.6),
                             (26.5, 236.5, 63.3), (22.4, 232, 66.7), (17, 226, 69.8))),
    ):
        kit.hull(name, _baked(points), col, HEAD_COL, both=True)

    # Optional forehead diamond gem seated cleanly on crown
    if cfg.get("forehead_gem", True):
        kit.gem("Forehead gem", 0, 209 + U_OFFSET, 62.5 + V_OFFSET, 4.5, 7.5, 4.0, eye_col, GEAR_COL)


def _build_traced_antlers(kit, cfg, colors):
    ant_cfg = cfg.get("antlers")
    if not ant_cfg or not ant_cfg.get("enabled", False):
        return
    wood = colors.get("antler", colors["primary_dark"])
    gem_col = colors["eye"]
    vine_col = colors["fur_b"]

    branch_paths = (
        ("Beam", ((9, 215, 64, 5.3), (14, 224, 54.5, 6), (23, 238, 48, 5.6),
                  (34, 245, 46.5, 4.6), (47, 251, 46.4, 4.25), (57, 254, 46.0, 4.3),
                  (64, 258, 42, 4.1), (64, 258, 31, 3.8))),
        ("High fork", ((34, 247, 47, 4.7), (36.5, 256, 38, 4.5), (36, 256, 27, 4),
                       (32, 253, 19, 3.4), (23, 242, 10.3, 1.65))),
        ("Inner fork", ((24, 238, 50, 4.5), (19, 232, 43, 3.5), (17, 230, 36, 3.4),
                        (11.2, 222, 29.2, 1.8))),
        ("Outer fork", ((43, 249, 46, 4.25), (47, 277, 34, 4.1),
                        (54, 284, 22, 3.7), (48, 278, 12.4, 2.1))),
        ("Rear tine", ((49, 283, 33, 3.5), (53, 290, 25, 2.6), (55.3, 298, 17.4, 1.45))),
        ("Rear sweep", ((40, 252, 47, 4.5), (46, 270, 45, 4.1), (47, 290, 45.5, 4.3),
                        (53, 308, 43, 3.8), (57, 317, 30, 3.2))),
        ("Outer tine", ((48, 292, 45, 3.65), (48, 298, 38, 3.3), (45, 296, 32, 1.9))),
    )
    for name, rows in branch_paths:
        path = [(p, row[3]) for p, row in zip(_baked([row[:3] for row in rows]), rows)]
        kit.tube(name, path, wood, GEAR_COL, sides=4, both=True)

    if ant_cfg.get("crystals", True):
        for sign, tag in ((1, " R"), (-1, " L")):
            kit.gem(f"Antler crystal{tag}", sign * 28, 242 + U_OFFSET, 41 + V_OFFSET, 5.5, 11.5, 5.0, gem_col, GEAR_COL)

    if ant_cfg.get("vines", True):
        kit.rail(
            "Antler vine loop",
            _baked([(34, 246, 47), (45, 258, 60), (56, 268, 56), (62, 260, 44)]),
            2.4, 2.4, vine_col, FUR_COL, both=True,
        )
        for idx, (vx, vu, vtop, vdrop) in enumerate(((26, 238, 49, 22), (50, 252, 47, 26))):
            kit.shard(
                f"Antler vine drop {idx}",
                (vx, vu + U_OFFSET, vtop + V_OFFSET),
                (vx, vu + U_OFFSET, vtop + vdrop + V_OFFSET),
                3.6, 2.6, vine_col, FUR_COL, both=True,
            )


def _build_shingled_foliage_and_gems(kit, body_obj, cfg, colors):
    """Smoothly draped, body-hugging shingled leaf cape + cascading frond tail + chest emerald."""
    fa, fb, fc = colors["fur_a"], colors["fur_b"], colors["fur_c"]
    gem = colors["eye"]

    # 1. Chest Emerald Gem seated cleanly on the Upper breast plane
    arm_cfg = cfg.get("armour", {})
    if arm_cfg.get("chest_gem", True):
        kit.gem("Chest emerald", 0, 206 + U_OFFSET, 138 + V_OFFSET, 10.5, 16.0, 8.5, gem, GEAR_COL)

    # 2. Shingled Neck-to-Shoulder Leaf Cape (hugging the real NECK rings, sweeping cleanly DOWNWARD)
    fur_cfg = cfg.get("fur", {})
    if fur_cfg.get("style", "leaf_mane") != "none":
        # (neck_v, center_u, rx, ru, leaf_len_down, flare_out, width, tone_pair)
        tiers = (
            (84, 224, 15, 13, 28, 13, 18, (fb, fc)),
            (98, 231, 22, 19, 34, 17, 22, (fa, fb)),
            (114, 236, 30, 25, 38, 18, 24, (fb, fc)),
        )
        for t_idx, (nv, cu, rx, ru, down, flare, lw, tone_pair) in enumerate(tiers):
            angles = (0, 30, 60, 90, 120, 150, 180)
            phase = 15 if t_idx % 2 else 0
            for a_idx, deg in enumerate(angles):
                ang = math.radians(min(180, deg + (phase if 0 < deg < 180 else 0)))
                sx = math.sin(ang)
                cy = -math.cos(ang)  # -1 front chest, +1 upper back
                # Root seated firmly inside the neck/shoulder surface so ZERO leaves float
                root = (sx * rx * 0.55, cu + cy * ru * 0.55 + U_OFFSET, nv - 3 + V_OFFSET)
                # Tip hugs the body downward like layered shingles (gentle outward flare, not horizontal spikes)
                tip = (
                    sx * (rx + flare),
                    cu + cy * (ru + flare * 0.85) + (14 if cy > 0 else 0) + U_OFFSET,
                    nv + down + V_OFFSET,
                )
                nrm = (sx * 0.85, cy * 0.65, -0.35)
                col = tone_pair[a_idx % 2]
                kit.leaf(
                    f"Cape leaf {t_idx} {a_idx}",
                    root, tip, lw, col, FUR_COL, normal=nrm, both=sx > 0.05,
                )

    # 3. Cascading Leaf Plume Tail rooted directly along TAIL_PATH (following its graceful downward arch!)
    tail_cfg = cfg.get("tail", {})
    if tail_cfg.get("type", "leaf_plume") == "leaf_plume":
        fronds = (
            # (root_u, root_v, tip_x, tip_u, tip_v, width, color, both)
            (342, 130, 0, 388, 144, 28, fc, False),
            (354, 135, 0, 404, 166, 30, fb, False),
            (366, 146, 0, 412, 192, 30, fc, False),
            (378, 162, 0, 408, 218, 26, fa, False),
            (348, 134, 18, 386, 156, 24, fb, True),
            (362, 146, 20, 396, 184, 24, fa, True),
            (374, 164, 15, 396, 210, 22, fb, True),
        )
        for i, (ru, rv, tx, tu, tv, w, col, both) in enumerate(fronds):
            kit.leaf(
                f"Tail frond {i}",
                (tx * 0.25, ru + U_OFFSET, rv + V_OFFSET),
                (tx, tu + U_OFFSET, tv + V_OFFSET),
                w, col, FUR_COL, normal=(0.35 if both else 0.0, 0.35, 0.85), both=both,
            )

    # 4. Spiral Green Leg Vine Bands seated tightly on FORELEG & HINDLEG
    if arm_cfg.get("leg_vines", True):
        for prefix, table in (("Fore", FORELEG), ("Hind", HINDLEG)):
            for b_idx, r_i in enumerate((4, 7)):
                v, front, back, cx, half = table[r_i]
                mid_u = (front + back) * 0.5
                rx = half + 2.2
                ru = (back - front) * 0.5 + 2.2
                pts = _baked([
                    (cx + rx, mid_u - ru * 0.35, v - 4),
                    (cx, mid_u - ru, v - 1),
                    (cx - rx, mid_u, v + 3),
                    (cx, mid_u + ru, v + 5),
                    (cx + rx, mid_u + ru * 0.3, v + 1),
                ])
                kit.rail(f"{prefix} vine {b_idx}", pts, 3.2, 2.8, fb, FUR_COL, both=True)


def build_hero_spirit(kit, cfg: dict, colors: dict):
    """Build the complete traced hero Jungle Spirit / Guardian using kit.py."""
    bark = colors["primary"]
    paw_col = colors["secondary"]

    parts = [_lengthwise(kit, "Torso", TORSO, bark, BODY_COL)]
    parts += _vertical(kit, "Neck", NECK, bark, paired=False)
    parts += _vertical(kit, "Foreleg", FORELEG, bark, paired=True)
    parts += _vertical(kit, "Hind leg", HINDLEG, bark, paired=True)
    parts += kit.tube(
        "Tail core",
        [((0, u + U_OFFSET, v + V_OFFSET), radius) for u, v, radius in TAIL_PATH],
        bark, BODY_COL, sides=8,
    )

    # 4 sculpted lofted toes per paw (unioned cleanly into the feet — no boxy stubs!)
    for digit, (x, tip, width, crown) in enumerate(
        ((16, 217, 4.4, 225), (26, 213.3, 4.8, 221.5), (36, 213, 4.7, 220.5), (46, 215, 4.2, 222)), 1
    ):
        parts += _toe_pair(kit, f"Fore toe {digit}", x, tip, width, crown, paw_col)
    for digit, (x, tip, width, crown) in enumerate(
        ((19.5, 318, 4.2, 225), (29, 314.5, 4.7, 222.5), (39, 314, 4.7, 221.3), (48.5, 316, 4.0, 222.5)), 1
    ):
        parts += _toe_pair(kit, f"Hind toe {digit}", x, tip, width, crown, paw_col)

    body = kit.union("Hero connected anatomy", parts)
    _build_body_layers(kit, colors)
    _build_sculpted_head(kit, cfg, colors)
    _build_traced_antlers(kit, cfg, colors)
    _build_shingled_foliage_and_gems(kit, body, cfg, colors)
