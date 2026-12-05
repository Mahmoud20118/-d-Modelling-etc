"""
Parametric faceted head builder powered by faceted-creature-kit.

NOTE (Owner Rule): The old stock 'beast' face, skull, and jaw preset was removed because
it reused the same generic face and jaw across creatures. Build each creature's face and
jaw custom from its Stage 1 reference (or pass explicit 'skull_rings' + 'jaw_rings' with
head_style='custom').
"""

HEAD_COL = "02 head"
FUR_COL = "03 fur"
GEAR_COL = "04 armour"


def _box_pts(x0, x1, u0, u1, v0, v1):
    return [(x, u, v) for x in (x0, x1) for u in (u0, u1) for v in (v0, v1)]


def _wedge(kit, name, rows, colour, group=HEAD_COL):
    rings = [kit.oct_u(u, top, bottom, half, cut) for u, top, bottom, half, cut in rows]
    return kit.skin(name, rings, lambda band, side: colour, group)[0]


def build_head(kit, cfg: dict, colors: dict):
    style = cfg.get("head_style", "custom_required")
    hscale = float(cfg.get("head_scale", 1.0))
    snout_l = float(cfg.get("snout_length", 1.0))
    snout_w = float(cfg.get("snout_width", 1.0))
    jaw_reach = float(cfg.get("jaw_reach", 0.90))
    leg_len = float(cfg.get("leg_length", 1.0))
    neck_rise = float(cfg.get("neck_rise", 1.0))

    anchor_u = 535.0
    anchor_v = 742.0 + (1.0 - leg_len) * 145.0 - (neck_rise - 1.0) * 52.0

    def su(u):
        return anchor_u + (u - 535.0) * hscale

    def sv(v):
        return anchor_v + (v - 742.0) * hscale

    def sx(x):
        return x * hscale

    def mu(u):
        return su(498.0 - (498.0 - u) * snout_l)

    if style == "regal":
        # Sleek, cohesive noble skull tapering cleanly into the nose bridge (Jungle Spirit)
        skull_rows = [
            (mu(462), sv(748), sv(776), sx(14 * snout_w), sx(6 * snout_w)),
            (mu(482), sv(734), sv(782), sx(21 * snout_w), sx(9 * snout_w)),
            (su(502), sv(710), sv(782), sx(32), sx(13)),
            (su(528), sv(696), sv(784), sx(38), sx(16)),
            (su(560), sv(698), sv(778), sx(34), sx(14)),
            (su(590), sv(712), sv(768), sx(22), sx(10)),
        ]
        _wedge(kit, "skull", skull_rows, colors["primary"])

        # Sculpted wooden nose bridge crest flowing down from forehead
        bridge_rows = [
            (mu(458), sv(746), sv(760), sx(10 * snout_w), sx(4 * snout_w)),
            (su(494), sv(724), sv(746), sx(15 * snout_w), sx(6 * snout_w)),
            (su(522), sv(704), sv(726), sx(18), sx(7)),
        ]
        _wedge(kit, "nose bridge", bridge_rows, colors["primary_light"])

        # Compact dark nose tip
        nose_pts = [
            (sign * sx(x * snout_w), mu(u), sv(v))
            for sign in (-1, 1)
            for x, u, v in ((9, 454, 756), (9, 464, 752), (4, 453, 768), (6, 464, 766))
        ]
        kit.hull("nose", nose_pts, colors["nose"], HEAD_COL)

        # Fitted, regal lower jaw (sits cleanly flush under upper snout — NO shovel underbite!)
        jaw_tip = mu(464) + (su(540) - mu(464)) * (1.0 - jaw_reach)
        jaw_mid = jaw_tip + (su(540) - jaw_tip) * 0.45
        jaw_rows = [
            (jaw_tip, sv(778), sv(794), sx(11 * snout_w), sx(5 * snout_w)),
            (jaw_mid, sv(776), sv(798), sx(17 * snout_w), sx(7 * snout_w)),
            (su(540), sv(766), sv(794), sx(21), sx(9)),
        ]
        _wedge(kit, "lower jaw", jaw_rows, colors["primary_dark"])

        # Optional pointed chin beard tuft (Jungle Spirit signature)
        if cfg.get("chin_tuft", True):
            kit.shard(
                "chin tuft",
                (0, jaw_tip + sx(8), sv(790)),
                (0, jaw_tip + sx(14), sv(822)),
                sx(13),
                sx(10),
                colors["claw"],
                FUR_COL,
            )

        # Fierce slanted glowing eyes tucked right under V-shaped brows (clear of skull)
        eye_pts = [
            (sx(x), su(u), sv(v))
            for u in (482, 495)
            for x, v in ((9, 736), (28, 725), (30, 734), (12, 742))
        ]
        kit.hull("eye", eye_pts, colors["eye"], HEAD_COL, both=True)

        # Sharp V-brow ridge framing eyes
        brow_pts = [
            (sx(x), su(u), sv(v))
            for x, v in ((4, 730), (6, 718), (34, 706), (36, 720))
            for u in (482, 506)
        ] + [(sx(18), su(478), sv(718))]
        kit.hull("brow", brow_pts, colors["primary_dark"], HEAD_COL, both=True)

        # Sculpted wooden cheekbones
        cheek_pts = [
            (sx(x), su(u), sv(v))
            for x, u, v in (
                (16, 492, 748),
                (34, 492, 740),
                (40, 514, 750),
                (34, 512, 766),
                (18, 488, 758),
                (20, 514, 766),
            )
        ]
        kit.hull("cheek", cheek_pts, colors["primary_light"], HEAD_COL, both=True)

        # Optional glowing forehead diamond gem & wooden crown crest
        if cfg.get("forehead_gem", True):
            kit.hull(
                "crown mount",
                [
                    (sx(x), su(u), sv(v))
                    for x, u, v in (
                        (-14, 502, 704),
                        (14, 502, 704),
                        (0, 492, 682),
                        (0, 494, 720),
                        (-12, 518, 704),
                        (12, 518, 704),
                    )
                ],
                colors["primary_light"],
                GEAR_COL,
            )
            kit.gem("forehead gem", 0, su(490), sv(702), sx(8), sx(14), sx(7), colors["eye"], GEAR_COL)
    elif style == "custom" and cfg.get("skull_rings") and cfg.get("jaw_rings"):
        _wedge(kit, "skull", cfg["skull_rings"], colors["primary"])
        _wedge(kit, "lower jaw", cfg["jaw_rings"], colors.get("secondary", colors["primary_dark"]))
    else:
        raise ValueError(
            "Stock 'beast' face and jaw preset was removed by owner. Build this creature's "
            "face, skull, and jaw custom from its Stage 1 reference (or pass custom 'skull_rings' "
            "and 'jaw_rings' with head_style='custom')."
        )

    # Ears
    ear_cfg = cfg.get("ears", {})
    ear_type = ear_cfg.get("type", "pointed")
    ear_h = float(ear_cfg.get("height", 52)) * hscale
    ear_w = float(ear_cfg.get("width", 34)) * hscale
    ear_spread = float(ear_cfg.get("spread", 28)) * hscale

    if ear_type == "temple_swept":
        # Sleek outward-swept stag/lynx ears (Jungle Spirit)
        kit.shard(
            "ear",
            (sx(30), su(530), sv(716)),
            (sx(30) + ear_spread, su(552), sv(716) - ear_h * 0.45),
            ear_w,
            12 * hscale,
            colors["primary_light"],
            HEAD_COL,
            both=True,
        )
    elif ear_type == "rounded":
        base_x, base_u, base_v = sx(32), su(542), sv(704)
        pts = [
            (base_x + dx, base_u + du, base_v + dv)
            for du in (-8 * hscale, 8 * hscale)
            for dx, dv in (
                (-ear_w * 0.45, 0),
                (ear_w * 0.45, 0),
                (ear_w * 0.55, -ear_h * 0.55),
                (0, -ear_h),
                (-ear_w * 0.55, -ear_h * 0.55),
            )
        ]
        kit.hull("ear", pts, colors["primary"], HEAD_COL, both=True)
    elif ear_type == "floppy":
        kit.shard(
            "ear",
            (sx(38), su(545), sv(712)),
            (sx(38) + ear_spread * 0.6, su(552), sv(712) + ear_h),
            ear_w * 0.85,
            14 * hscale,
            colors["primary_dark"],
            HEAD_COL,
            both=True,
        )
    else:
        kit.shard(
            "ear",
            (sx(28), su(545), sv(707)),
            (sx(28) + ear_spread, su(560), sv(707) - ear_h),
            ear_w,
            15 * hscale,
            colors["primary"],
            HEAD_COL,
            both=True,
        )

    # Return head anchor so antlers/crown accessories attach cleanly to the skull
    return {"anchor_u": anchor_u, "anchor_v": anchor_v, "hscale": hscale}
