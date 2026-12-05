"""
Storm Griffin — Generated via REI Generator (Silhouette-First + Detail-Script Library).
Uses faceted-creature-kit/kit.py + rei-generator/details/:
  - wings_and_beaks.py (gold-trimmed layered bird wings + hooked ivory raptor beak)
  - eye_sockets.py (boolean-cut recessed eye orbits + flush brow ledge)
  - paws_and_claws.py (sculpted lion hind toes)
  - cleanup.py (vertex merge + coplanar cleanup + Roblox square-stud UVs)
"""
import math
import sys
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parents[3] / 'faceted-creature-kit'
GEN_DIR = Path(r"%USERPROFILE%\.gemini\config\plugins\migrated-settings\skills\rei\toolkits\rei-generator")
for p in (str(KIT_DIR), str(GEN_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import kit  # noqa: E402
from details import cleanup, eye_sockets, paws_and_claws, wings_and_beaks  # noqa: E402

BODY = "01 body"
HEAD = "02 head"
WINGS = "03 wings"
FX = "04 fx"

# Exact Storm Griffin palette from reference sheet
kit.COLOURS.update({
    "grif_blue": "5d7392",
    "grif_blue_dark": "3f506b",
    "grif_blue_light": "7c94b5",
    "grif_gold": "c49d56",
    "grif_gold_dark": "9a773c",
    "grif_gold_light": "e2c174",
    "grif_beak": "e3d7ae",
    "grif_talon": "d4ae52",
    "grif_claw": "1d212b",
    "grif_cyan": "35f2ff",
    "grif_cyan_bright": "b6fcff",
})
kit.GLOWING["grif_cyan"] = 0.95
kit.GLOWING["grif_cyan_bright"] = 1.15


def _torso_and_neck():
    """Proud storm-blue feathered eagle chest transitioning into lean sandy-gold lion loin & haunches."""
    # (u, top_v, bottom_v, half_w, cut) — front u=595, back u=855, ground v=995
    torso_rows = [
        (595, 815, 868, 28, 12),
        (618, 770, 898, 48, 20),
        (652, 764, 906, 52, 22),
        (692, 782, 888, 42, 18),
        (734, 796, 874, 35, 15),
        (778, 792, 870, 38, 16),
        (816, 784, 876, 46, 20),
        (848, 798, 864, 34, 15),
        (868, 816, 850, 16, 7),
    ]
    rings = [kit.oct_u(u, t, b, h, c) for u, t, b, h, c in torso_rows]
    # Bands 0..3 = storm-blue feathered front; bands 4.. = sandy-gold lion rear
    torso = kit.skin(
        "torso",
        rings,
        lambda band, side: "grif_blue" if band <= 3 else ("grif_gold_dark" if side in (4, 5) else "grif_gold"),
        BODY,
    )[0]

    # Upright proud eagle neck rising from chest to skull
    neck_rows = [
        (706, 588, 636, 0, 24),
        (732, 584, 646, 0, 30),
        (762, 586, 662, 0, 38),
        (794, 594, 676, 0, 44),
        (824, 608, 682, 0, 42),
    ]
    nrings = [kit.oct_v(v, cx, (f + b) * 0.5, hw, (b - f) * 0.5, cham=0.28) for v, f, b, cx, hw in neck_rows]
    neck = kit.skin("neck", nrings, lambda band, side: "grif_blue_light" if band == 0 else "grif_blue", BODY)[0]
    return torso, neck


def _legs_and_feet():
    """Feathered storm-blue eagle forelegs (with golden talons) + sandy-gold lion hindlegs."""
    # Forelegs: (v, front_u, back_u, cx, half_w)
    fore_table = [
        (828, 616, 676, 36, 20),
        (878, 618, 670, 39, 21),
        (916, 622, 664, 40, 17),
        (952, 620, 652, 40, 12),
        (978, 614, 648, 40, 13),
        (995, 612, 650, 40, 14),
    ]
    hind_table = [
        (824, 784, 854, 34, 20),
        (876, 788, 864, 40, 22),
        (914, 816, 870, 41, 17),
        (952, 822, 858, 41, 15),
        (976, 804, 858, 41, 19),
        (995, 802, 858, 41, 20),
    ]
    made = []
    for sign, tag in ((1, " R"), (-1, " L")):
        frings = [
            [(sign * x, u, row) for x, u, row in kit.oct_v(v, cx, (f + b) * 0.5, hw, (b - f) * 0.5, cham=0.38)]
            for v, f, b, cx, hw in fore_table
        ]
        # Top feathered blue, lower eagle shank golden
        made += kit.skin(
            "fore leg" + tag,
            frings,
            lambda band, side: "grif_blue_dark" if band == 1 else ("grif_blue" if band <= 2 else "grif_talon"),
            BODY,
        )
        hrings = [
            [(sign * x, u, row) for x, u, row in kit.oct_v(v, cx, (f + b) * 0.5, hw, (b - f) * 0.5, cham=0.38)]
            for v, f, b, cx, hw in hind_table
        ]
        made += kit.skin(
            "hind leg" + tag,
            hrings,
            lambda band, side: "grif_gold" if band <= 3 else "grif_gold_dark",
            BODY,
        )

    # Eagle foreleg talons: 3 forward-splayed golden toes + 1 rear dewclaw + dark curved claws
    for idx, (dx, tip_u, w) in enumerate(((-14, 586, 5.5), (0, 578, 6.2), (14, 586, 5.5))):
        tx = 40 + dx
        rings = [
            kit.oct_u(u, top, 995, half, 1.5, cx=tx)
            for u, top, half in ((tip_u, 984, w * 0.75), (tip_u + 14, 978, w), (618, 976, w * 0.95))
        ]
        made += kit.loft(f"eagle toe {idx}", rings, "grif_talon", BODY, both=True)
        kit.shard(f"eagle claw {idx}", (tx, tip_u + 2, 983), (tx, tip_u - 13, 995), 5.0, 4.5, "grif_claw", BODY, both=True)
    # Rear dewclaw on eagle foot
    kit.shard("eagle dewclaw", (40, 648, 984), (40, 668, 995), 5.5, 4.5, "grif_claw", BODY, both=True)

    # Sculpted lion hind paws (using details/paws_and_claws.py!)
    hind_toes = paws_and_claws.add_sculpted_toes(
        kit,
        "lion hind",
        [(28, 792, 6.2, 980), (41, 788, 6.8, 978), (54, 792, 6.2, 980)],
        ground_v=995,
        color="grif_gold_light",
        group=BODY,
        claw_color="grif_claw",
    )
    made += hind_toes
    return made


def _eagle_head():
    """Sculpted eagle skull with boolean-cut eye sockets, glowing cyan eyes, hooked ivory beak & ear tufts."""
    skull_rows = [
        (572, 666, 718, 24, 10),
        (594, 654, 728, 34, 14),
        (626, 656, 726, 33, 14),
        (652, 668, 716, 22, 9),
    ]
    skull = kit.skin("eagle skull", [kit.oct_u(u, t, b, h, c) for u, t, b, h, c in skull_rows], lambda b, s: "grif_blue", HEAD)[0]

    # Cut genuine recessed eye sockets & seat fierce glowing cyan eyes (details/eye_sockets.py)
    socket_pts = [
        (11, 574, 676), (26, 582, 668), (33, 592, 672),
        (31, 594, 686), (22, 586, 690), (11, 576, 686),
    ]
    eye_pts = [
        (13, 567, 678), (26, 576, 670), (34, 586, 674),
        (30, 586, 684), (15, 571, 686),
    ]
    eye_sockets.carve_eye_sockets_and_eyes(kit, skull, socket_pts, eye_pts, "grif_blue_dark", "grif_cyan_bright", HEAD)

    # Flush raptor brow ridge integrated smoothly over the socket (no pop-out shelf)
    brow_pts = [(10, 576, 674), (24, 584, 664), (35, 598, 664), (34, 598, 672), (22, 586, 672), (12, 578, 678)]
    eye_sockets.add_flush_relief_plane(kit, "raptor brow", brow_pts, (0, 12, 0), "grif_blue_light", HEAD, both=True)

    # Hooked curved ivory raptor beak (details/wings_and_beaks.py)
    wings_and_beaks.add_hooked_beak(kit, base_u=574, base_v=694, length=42, width=18, beak_col="grif_beak", cere_col="grif_gold", group=HEAD)

    # Swept-back temple ear-feather tufts + crown crest
    kit.shard("ear tuft", (26, 622, 664), (44, 654, 636), 14, 7, "grif_blue_light", HEAD, both=True)
    kit.shard("ear tuft lower", (28, 628, 676), (42, 656, 658), 11, 6, "grif_blue", HEAD, both=True)
    kit.leaf("crown crest", (0, 608, 654), (0, 656, 646), 24, "grif_blue_light", HEAD, normal=(0, 0, 1))


def _chest_feather_ruff():
    """Clean overlapping downward-hugging storm-blue scalloped chest & neck feathers."""
    tiers = (
        (734, 616, 32, 28, 38, 16, 30, ("grif_blue_light", "grif_blue")),
        (764, 624, 40, 34, 42, 18, 34, ("grif_blue", "grif_blue_dark")),
        (796, 632, 46, 38, 40, 16, 34, ("grif_blue_light", "grif_blue")),
    )
    for t_idx, (nv, cu, rx, ru, down, flare, lw, tone_pair) in enumerate(tiers):
        angles = (0, 32, 64, 96, 128, 160)
        phase = 16 if t_idx % 2 else 0
        for a_idx, deg in enumerate(angles):
            ang = math.radians(min(176, deg + (phase if deg > 0 else 0)))
            sx, cy = math.sin(ang), -math.cos(ang)
            root = (sx * rx * 0.58, cu + cy * ru * 0.58, nv - 4)
            tip = (sx * (rx + flare), cu + cy * (ru + flare * 0.7), nv + down)
            kit.leaf(
                f"chest feather {t_idx} {a_idx}",
                root, tip, lw, tone_pair[a_idx % 2], BODY,
                normal=(sx * 0.85, cy * 0.65, -0.35), both=sx > 0.05,
            )


def _wings_and_lightning_tail():
    """Grand sweeping gold-trimmed bird wings + S-curved tail with glowing cyan lightning-bolt tip."""
    wings_and_beaks.add_layered_bird_wing(
        kit,
        shoulder_pt=(44, 654, 774),
        wing_span=168.0,
        lift_v=132.0,
        sweep_u=78.0,
        primary_count=8,
        arm_col="grif_gold_light",
        feather_col="grif_blue",
        tip_col="grif_gold_light",
        group=WINGS,
        both=True,
    )

    # Slender S-curved storm-blue lion tail sweeping back and curling up
    tail_path = [
        ((0, 858, 824), 11),
        ((0, 892, 850), 8),
        ((0, 926, 876), 7),
        ((0, 956, 868), 6.5),
        ((0, 976, 842), 6),
    ]
    kit.tube("lion tail", tail_path, "grif_blue_dark", BODY, sides=8)

    # Jagged glowing electric-cyan lightning-bolt tail tip (2 sharp stepped zig-zag shards!)
    kit.shard("lightning base", (0, 974, 844), (0, 988, 804), 18, 9, "grif_cyan", FX)
    kit.shard("lightning tip", (0, 980, 816), (0, 1004, 770), 16, 7, "grif_cyan_bright", FX)


def build():
    torso, neck = _torso_and_neck()
    legs = _legs_and_feet()
    body = kit.union("griffin_body", [torso, neck] + legs)
    _eagle_head()
    _chest_feather_ruff()
    _wings_and_lightning_tail()
    cleanup.finalize_creature(kit, merge_dist=0.002, flat_angle=0.4, apply_studs=True)
    return body
