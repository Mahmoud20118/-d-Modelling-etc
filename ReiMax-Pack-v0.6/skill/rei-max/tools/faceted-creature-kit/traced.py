"""Covering traced from the reference: one solid per fur lock or armour plate.

Trace each large piece from the view that shows it best, in that view's sheet pixels. Used on the
second Frost Warden wolf build (November 2026). The owner found its fur short of a pelt: pieces as thick
as narrow read as stones. Use this for armour and chunky pieces; build fur and leaves as thin layered
blades (see the playbook). Distances (`lift`, `depth`, `inset`) are in sheet
pixels and were tuned on a side view about 400 px wide: scale them with your own sheet.
"""
import math

import bmesh

from kit import _finish, hull, material


def pointed(outline, ridge, grow=.14):
    """the same outline with its tip (the corner farthest from the first ridge point) drawn out a little"""
    ra, rb = ridge[0]
    tip = max(range(len(outline)), key=lambda i: (outline[i][0] - ra) ** 2 + (outline[i][1] - rb) ** 2)
    a, b = outline[tip]
    return tuple(outline[:tip]) + ((a + (a - ra) * grow, b + (b - rb) * grow),) + tuple(outline[tip + 1:])


def traced(name, outline, ridge, colour, group, face, lift=11, depth=18, shrink=.62, facing='side',
           both=False, crease=False):
    """a chunky wedge traced from one view of the sheet.

    facing 'side': outline and ridge are (u, v) and the face looks out along x.
    facing 'front' / 'rear': they are (x, v) and the face looks forward / backward along u.
    `face` is how deep the outline sits (a number, or a function of the two picture coordinates).
    `lift` raises the ridge points beyond it and `depth` sinks the shrunken back into the body.
    `crease` runs the ridge on toward the tip, so a fur lock reads as a blade, not a rounded stone.
    `both` mirrors the piece across the centre line.
    """
    level = face if callable(face) else (lambda a, b: face)
    out = {'side': 1, 'front': -1, 'rear': 1}[facing]
    ca = sum(p[0] for p in outline) / len(outline)
    cb = sum(p[1] for p in outline) / len(outline)
    layers = [(a, b, level(a, b)) for a, b in outline]
    layers += [(a, b, level(a, b) + out * lift) for a, b in ridge]
    if crease:
        ra, rb = ridge[0]
        ta, tb = max(outline, key=lambda p: (p[0] - ra) ** 2 + (p[1] - rb) ** 2)
        root = max(outline, key=lambda p: (p[0] - ta) ** 2 + (p[1] - tb) ** 2)
        for (ea, eb), reach in (((ta, tb), .72), (root, .58)):      # one ridge from near the root to the tip
            a, b = ra + (ea - ra) * reach, rb + (eb - rb) * reach
            layers.append((a, b, level(a, b) + out * lift * .62))
    for a, b in outline:
        sa, sb = ca + (a - ca) * shrink, cb + (b - cb) * shrink
        layers.append((sa, sb, level(sa, sb) - out * depth))
    made = []
    for sign, tag in (((1, ' R'), (-1, ' L')) if both else ((1, ''),)):
        if facing == 'side':
            points = [(sign * d, a, b) for a, b, d in layers]
        else:
            points = [(sign * a, d, b) for a, b, d in layers]
        made += hull(name + tag, points, colour, group)
    return made


def relief(name, outline, place, colour, side_colour, group, levels, inset=2.0, both=False, peak=None):
    """a hard-edged slab cut to a traced outline, notches allowed (armour plates, crown pieces).

    place(a, b, level, sign) maps picture coordinates to a world-space point.
    levels = (back, shoulder, front). The front is inset by `inset` px to make a crisp bevel.
    `peak` = (a, b, level) facets the front face around a raised point.
    """
    outline = [p for i, p in enumerate(outline) if tuple(p) != tuple(outline[i - 1])]   # repeated corners
    n = len(outline)
    area = sum(outline[i][0] * outline[(i + 1) % n][1] - outline[(i + 1) % n][0] * outline[i][1]
               for i in range(n))
    turn = 1 if area > 0 else -1
    inner = []
    for i, (a, b) in enumerate(outline):
        normals = []
        for p, q in ((outline[i - 1], (a, b)), ((a, b), outline[(i + 1) % n])):
            length = math.hypot(q[0] - p[0], q[1] - p[1])
            normals.append((-(q[1] - p[1]) / length * turn, (q[0] - p[0]) / length * turn))
        mx, my = normals[0][0] + normals[1][0], normals[0][1] + normals[1][1]
        length = math.hypot(mx, my) or 1.0
        cos_half = max((mx * normals[0][0] + my * normals[0][1]) / length, .45)
        inner.append((a + mx / length * inset / cos_half, b + my / length * inset / cos_half))
    made = []
    for sign, tag in (((1, ' R'), (-1, ' L')) if both else ((1, ''),)):
        bm = bmesh.new()
        loops = [[bm.verts.new(place(a, b, level, sign)) for a, b in points]
                 for points, level in ((outline, levels[0]), (outline, levels[1]), (inner, levels[2]))]
        for band, (lower, upper) in enumerate(zip(loops, loops[1:])):
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((lower[i], lower[j], upper[j], upper[i])).material_index = 1 if band == 0 else 0
        bm.faces.new(loops[0]).material_index = 1
        if peak is None:
            bm.faces.new(loops[2])
        else:
            tip = bm.verts.new(place(peak[0], peak[1], peak[2], sign))
            for i in range(n):
                bm.faces.new((loops[2][i], loops[2][(i + 1) % n], tip))
        ob = _finish(name + tag, bm, colour, group)
        ob.data.materials.append(material(side_colour))
        made.append(ob)
    return made
