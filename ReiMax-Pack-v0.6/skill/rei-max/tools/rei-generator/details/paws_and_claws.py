"""
Reusable Detail Script: Sculpted Multi-Toe Paws & Curved Claws.
Harvested from Jungle Spirit (lofted 4-toe pads unioned cleanly to the foot)
and Saber Tiger (faceted shards for claws).
"""


def add_sculpted_toes(kit, prefix, toe_specs, ground_v, color, group="01 body", claw_color=None):
    """Build lofted, rounded low-poly toes grounded at ground_v (both=True).
    toe_specs: list of (x, tip_u, half_width, crown_v)
    Returns list of created toe objects so they can be unioned directly into the body/legs.
    """
    made = []
    for idx, (x, tip, width, crown) in enumerate(toe_specs, 1):
        rings = [
            kit.oct_u(u, top, ground_v, half, cut, cx=x)
            for u, top, half, cut in (
                (tip, crown + 3.0, width * 0.88, 0.40),
                (tip + 4.0, crown, width, 0.55),
                (tip + 13.0, crown - 1.0, width * 0.99, 0.55),
            )
        ]
        made += kit.loft(f"{prefix} toe {idx}", rings, color, group, both=True)
        if claw_color:
            kit.shard(
                f"{prefix} claw {idx}",
                (x, tip + 1.0, crown + 4.0),
                (x, tip - 10.0, ground_v),
                width * 0.85,
                width * 0.75,
                claw_color,
                group,
                both=True,
            )
    return made
