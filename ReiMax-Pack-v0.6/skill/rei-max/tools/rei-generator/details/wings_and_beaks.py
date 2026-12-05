"""
Reusable Detail Script: Layered Bird Wings & Hooked Raptor Beaks.
Bare-outline parametric builders for griffins, owls, phoenixes, and winged creatures.
"""
import math


def add_layered_bird_wing(
    kit,
    shoulder_pt,
    wing_span=165.0,
    lift_v=125.0,
    sweep_u=70.0,
    primary_count=8,
    arm_col="gold",
    feather_col="blue",
    tip_col="gold",
    group="03 wings",
    both=True,
):
    """Build a sculpted low-poly bird wing:
    1. Gold-trimmed leading-edge wing arm (shoulder -> wrist -> wingtip).
    2. Row of primary/secondary flight feathers fanning cleanly back and down.
    3. Overlapping upper covert feather row hugging the wing arm.
    """
    sx, su, sv = shoulder_pt

    # 1. Leading-edge wing arm with crisp wrist bend
    p_sh = (sx, su, sv)
    p_el = (sx + wing_span * 0.28, su + sweep_u * 0.12, sv - lift_v * 0.42)
    p_wr = (sx + wing_span * 0.56, su + sweep_u * 0.20, sv - lift_v * 0.78)
    p_tip = (sx + wing_span * 1.00, su + sweep_u * 0.55, sv - lift_v * 1.08)

    kit.tube(
        "wing arm",
        [(p_sh, 10.5), (p_el, 9.0), (p_wr, 7.5), (p_tip, 3.8)],
        arm_col,
        group,
        sides=6,
        both=both,
    )

    def _lerp3(a, b, t):
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)

    def _sample_arm(t):
        if t < 0.35:
            return _lerp3(p_sh, p_el, t / 0.35)
        if t < 0.65:
            return _lerp3(p_el, p_wr, (t - 0.35) / 0.30)
        return _lerp3(p_wr, p_tip, (t - 0.65) / 0.35)

    # 2. Solid inner wing web backing the covert zone so wings never look see-through
    web_pts = [
        p_sh, p_el, p_wr, p_tip,
        (sx + wing_span * 0.14, su + sweep_u * 0.45 + 36, sv + 18),
        (sx + wing_span * 0.48, su + sweep_u * 0.55 + 42, sv - lift_v * 0.32),
        (sx + wing_span * 0.80, su + sweep_u * 0.72 + 34, sv - lift_v * 0.68),
    ]
    kit.hull("wing web", web_pts, feather_col, group, both=both)

    # 3. Primary & secondary flight feathers — broad faces oriented along the wing plane (front-to-back)
    for i in range(primary_count):
        t = 0.10 + 0.88 * (i / max(1, primary_count - 1))
        root = _sample_arm(t)
        flen = 64.0 + 52.0 * math.sin(t * math.pi * 0.78)
        fwidth = 28.0 + 6.0 * (1.0 - t)
        out_x = 0.34 + 0.50 * t
        back_u = 0.82 - 0.18 * t
        drop_v = 0.44 - 0.58 * t
        tip = (root[0] + flen * out_x, root[1] + flen * back_u, root[2] + flen * drop_v)
        # Broad face normal points forward (-Y) so feathers read as solid overlapping wing blades from Front, Side & 3/4
        wing_nrm = (-0.25, -0.92, 0.28)
        kit.leaf(f"wing feather {i}", root, tip, fwidth, feather_col, group, normal=wing_nrm, both=both)
        tip_root = _lerp3(root, tip, 0.70)
        tip_end = _lerp3(root, tip, 1.08)
        kit.leaf(f"wing tip {i}", tip_root, tip_end, fwidth * 0.68, tip_col, group, normal=wing_nrm, both=both)

    # 4. Upper covert feather layer overlapping the upper wing half
    cov_count = max(5, primary_count - 2)
    for i in range(cov_count):
        t = 0.10 + 0.72 * (i / max(1, cov_count - 1))
        root = _sample_arm(t)
        flen = 40.0 + 20.0 * math.sin(t * math.pi)
        tip = (root[0] + flen * (0.26 + 0.34 * t), root[1] + flen * 0.78, root[2] + flen * (0.30 - 0.28 * t))
        kit.leaf(f"wing covert {i}", root, tip, 25.0, feather_col, group, normal=(-0.25, -0.92, 0.28), both=both)


def add_hooked_beak(kit, base_u, base_v, length=38.0, width=18.0, beak_col="ivory", cere_col="gold", group="02 head"):
    """Build a sculpted curved raptor beak: upper hooked mandible + tucked lower mandible."""
    # Upper hooked beak lofted through 4 tapering rings curving downward at the tip
    upper_rows = [
        (base_u, base_v - 11, base_v + 7, width * 0.85, 5.0),
        (base_u - length * 0.42, base_v - 8, base_v + 8, width * 0.62, 4.0),
        (base_u - length * 0.78, base_v - 1, base_v + 12, width * 0.36, 2.5),
        (base_u - length * 1.00, base_v + 10, base_v + 20, width * 0.12, 0.8),
    ]
    rings = [kit.oct_u(u, t, b, h, c) for u, t, b, h, c in upper_rows]
    kit.skin("upper beak", rings, lambda band, side: beak_col, group)

    # Tucked lower mandible cleanly seated under upper beak
    lower_rows = [
        (base_u + 4, base_v + 6, base_v + 16, width * 0.68, 4.0),
        (base_u - length * 0.38, base_v + 7, base_v + 15, width * 0.45, 3.0),
        (base_u - length * 0.66, base_v + 8, base_v + 14, width * 0.20, 1.5),
    ]
    lrings = [kit.oct_u(u, t, b, h, c) for u, t, b, h, c in lower_rows]
    kit.skin("lower beak", lrings, lambda band, side: cere_col, group)
