"""
Reusable Detail Script: Fur Locks, Shingled Capes, Feathers & Plume Tails.
Apply onto ANY fresh creature silhouette by passing the body object and anchor stations.
"""
import math


def add_surface_fur_rows(kit, body_obj, rows, turns, tones, width=48, group="03 fur"):
    """Root overlapping 4-triangle fur/feather locks directly onto a silhouette mesh via kit.on_surface.
    rows: list of (u, v_center, lock_length)
    turns: list of angles in degrees around the torso/neck (0 = top, 90 = side, 138 = underside)
    tones: tuple of color-name tuples for alternating shades
    """
    for r_idx, (u, centre, length) in enumerate(rows):
        for p_idx, turn in enumerate(turns):
            t = turn + (14 if r_idx % 2 and 0 < turn < 130 else 0)
            found = kit.on_surface(body_obj, u, centre, t)
            if found is None:
                continue
            (x, at, v), out = found
            # on_surface returns world-space px; undo kit.space() so kit.leaf does not scale it twice
            s = kit._SPACE
            x = x / s["sx"]
            at = 720 + (at - s["du"] - 720) / s["su"]
            v = 995 + (v - s["dv"] - 995) / s["sv"]
            root = (x - 4 * out.x, at, v + 4 * out.z)
            tip = (x + 22 * out.x, at + length, v - 22 * out.z + 15)
            col = tones[r_idx % len(tones)][p_idx % len(tones[r_idx % len(tones)])]
            kit.leaf(
                f"fur {r_idx} {p_idx}",
                root, tip, width, col, group,
                normal=(out.x, 0, out.z), both=t > 0,
            )


def add_shingled_cape(kit, tiers, group="03 fur"):
    """Drape downward-hugging shingled leaf/feather tiers around a neck/shoulder silhouette.
    tiers: list of (v_top, u_center, rx, ru, drop_down, flare_out, leaf_w, (col_a, col_b))
    """
    for t_idx, (nv, cu, rx, ru, down, flare, lw, tone_pair) in enumerate(tiers):
        angles = (0, 30, 60, 90, 120, 150, 180)
        phase = 15 if t_idx % 2 else 0
        for a_idx, deg in enumerate(angles):
            ang = math.radians(min(180, deg + (phase if 0 < deg < 180 else 0)))
            sx, cy = math.sin(ang), -math.cos(ang)
            root = (sx * rx * 0.55, cu + cy * ru * 0.55, nv - 3)
            tip = (sx * (rx + flare), cu + cy * (ru + flare * 0.85) + (14 if cy > 0 else 0), nv + down)
            kit.leaf(
                f"cape {t_idx} {a_idx}",
                root, tip, lw, tone_pair[a_idx % 2], group,
                normal=(sx * 0.85, cy * 0.65, -0.35), both=sx > 0.05,
            )


def add_feather_fan(kit, origin, count, length, width, spread_deg, colors, group="03 fur", both=True):
    """Build a fanned cluster of overlapping low-poly feathers (wings, crests, tail fans)."""
    ox, ou, ov = origin
    for i in range(count):
        frac = (i / max(1, count - 1)) - 0.5
        ang = math.radians(frac * spread_deg)
        tip = (
            ox + math.cos(ang) * length * 0.85,
            ou + math.sin(ang) * length * 0.65 + length * 0.35,
            ov - frac * length * 0.25,
        )
        col = colors[i % len(colors)]
        kit.leaf(f"feather {i}", origin, tip, width, col, group, normal=(0, 0.3, 0.9), both=both)
