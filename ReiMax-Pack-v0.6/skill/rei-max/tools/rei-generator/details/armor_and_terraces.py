"""
Reusable Detail Script: Beveled Armor Terraces, Shoulder/Haunch Plates, Gems & Vines.
"""


def add_layered_terrace_plate(kit, name, face_pts, thickness, color, group="01 body", both=True):
    """Add a beveled anatomical terrace or armor plate rooted cleanly inside the silhouette."""
    outer_x = max(x for x, _, _ in face_pts)
    outline = [(outer_x - thickness, u, v) for _, u, v in face_pts]
    return kit.plate(name, outline, (thickness, 0, 0), color, group, both=both, bevel=0, chamfer=False)


def add_spiral_wrap(kit, name, center_x, center_u, v_height, rx, ru, thickness, color, group="03 fur", both=True):
    """Wrap a diagonal vine, strap, or bandage tightly around a limb cross-section."""
    pts = [
        (center_x + rx, center_u - ru * 0.35, v_height - 4),
        (center_x, center_u - ru, v_height - 1),
        (center_x - rx, center_u, v_height + 3),
        (center_x, center_u + ru, v_height + 5),
        (center_x + rx, center_u + ru * 0.3, v_height + 1),
    ]
    return kit.rail(name, pts, thickness, thickness * 0.85, color, group, both=both)
