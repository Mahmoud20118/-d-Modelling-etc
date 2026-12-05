"""Traced pieces become solids on the model, each with its own outline (Blender).

    place = relief.place(view_box, enlarged_size, units=2.0, zero=column_where_the_coordinate_is_0, ground=row)
    relief.build([body, head], pieces, 'side', place, {'leaf_lime': relief.Style('9ad62a', lift=18, ridge=8)})

`pieces` is the list from part_trace.py's pieces.json. Only types named in the styles are built.
A side piece stands on the model's flank at its traced place and is mirrored to the other side; a front piece
stands on the front. Parts of an outline that hang past the body keep the depth of the nearest point that
touches it. A piece touching nowhere is placed at the style's `free` depth. Use without a kit.space() shift.
view_box is the view's box in the parts job; enlarged_size is pieces.json "sizes" for that view.
"""
from typing import NamedTuple

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

import kit

FAR = 3000           # kit pixels: rays start this far outside the model
THIN = 4             # half the thickness of a piece that touches nothing


class Style(NamedTuple):
    colour: str                  # six hex digits
    lift: float = 12             # how far the face stands out of the surface, kit pixels
    ridge: float = 0             # a raised middle point on top of the lift: leaves, gems, vines
    bevel: float = 0             # a sloped rim this high round a flat face: plates and bars
    bury: float = 8              # how deep the back sits inside the surface
    corners: int = 9             # most corners an outline keeps
    glow: float = 0.0
    free: float = 20             # depth for a piece that touches nothing (side: x, front: u)
    spread: float = 40           # most one outline's depth may differ from its middle value


def place(box: list, size: list, units: float, zero: float, ground: float):
    """picture pixel of an enlarged view -> (along, row) in kit pixels"""
    scale = size[0] / (box[2] - box[0])

    def to_kit(x: float, y: float) -> tuple:
        return (box[0] + x / scale - zero) * units, 995 - (ground - (box[1] + y / scale)) * units

    return to_kit


def straighten(points: list, corners: int) -> list:
    """drop the corner that changes the outline least until few enough remain"""
    found = [Vector(p) for p in points]
    found = [p for i, p in enumerate(found) if (p - found[i - 1]).length > .5]

    def weight(i: int) -> float:
        a, b, c = found[i - 1], found[i], found[(i + 1) % len(found)]
        return abs((b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x))

    while len(found) > max(corners, 3):
        found.pop(min(range(len(found)), key=weight))
    return found


def surface(targets: list) -> BVHTree:
    verts, faces = [], []
    for ob in targets:
        offset = len(verts)
        verts += [ob.matrix_world @ v.co for v in ob.data.vertices]
        faces += [[offset + i for i in f.vertices] for f in ob.data.polygons]
    return BVHTree.FromPolygons(verts, faces)


def hit_depth(tree: BVHTree, view: str, spot: Vector):
    """the model's depth behind a traced point: x seen from the side, u seen from the front"""
    if view == 'front':
        hit = tree.ray_cast(kit.P(spot.x, 700 - FAR, spot.y), Vector((0, 1, 0)))[0]
        return None if hit is None else hit.y / kit.PX + 700
    hit = tree.ray_cast(kit.P(FAR, spot.x, spot.y), Vector((-1, 0, 0)))[0]
    return None if hit is None else hit.x / kit.PX


def depths(tree: BVHTree, view: str, outline: list, style: Style) -> tuple:
    """(depth at each corner, depth at the middle)"""
    middle = sum(outline, Vector((0, 0))) / len(outline)
    spots = outline + [middle]
    found = [hit_depth(tree, view, s) for s in spots]
    known = [(s, d) for s, d in zip(spots, found) if d is not None]
    if not known:
        return None, None
    ranked = sorted(d for _, d in known)
    usual = ranked[len(ranked) // 2]
    filled = [d if d is not None else min(known, key=lambda k: (k[0] - s).length)[1] for s, d in zip(spots, found)]
    held = [min(max(d, usual - style.spread), usual + style.spread) for d in filled]
    return held[:-1], held[-1]


def point(view: str, spot: Vector, depth: float, out: float, sign: int = 1) -> Vector:
    """a kit point `out` pixels outward (toward the viewer of that view) from `depth`"""
    if view == 'front':
        return kit.P(spot.x, depth - out, spot.y)
    return kit.P(sign * (depth + out), spot.x, spot.y)


def sees_all(middle: Vector, outline: list) -> bool:
    """can every edge be joined to the middle without crossing the outline"""
    turns = []
    for a, b in zip(outline, outline[1:] + outline[:1]):
        turns.append((a - middle).x * (b - middle).y - (a - middle).y * (b - middle).x)
    return all(t > 0 for t in turns) or all(t < 0 for t in turns)


def solid(name: str, view: str, outline: list, deep: list, centre: float, style: Style, sign: int,
          colour: str, group: str):
    middle = sum(outline, Vector((0, 0))) / len(outline)
    count = len(outline)
    bm = bmesh.new()

    def ring(points: list, base: list, out: float) -> list:
        return [bm.verts.new(point(view, p, d, out, sign)) for p, d in zip(points, base)]

    def band(a: list, b: list) -> None:
        for i in range(count):
            j = (i + 1) % count
            bm.faces.new((a[i], a[j], b[j], b[i]))

    def cap(verts: list, points: list) -> None:
        for a, b, c in tessellate_polygon([[Vector((p.x, p.y, 0)) for p in points]]):
            bm.faces.new((verts[a], verts[b], verts[c]))

    back = ring(outline, deep, -style.bury)
    edge = ring(outline, deep, style.lift)
    band(back, edge)
    cap(back, outline)
    top, shown = edge, outline
    if style.bevel:
        shown = [middle + (p - middle) * .78 for p in outline]
        top = ring(shown, deep, style.lift + style.bevel)
        band(edge, top)
    if style.ridge and sees_all(middle, shown):
        tip = bm.verts.new(point(view, middle, centre, style.lift + style.bevel + style.ridge, sign))
        for i in range(count):
            bm.faces.new((top[i], top[(i + 1) % count], tip))
    else:
        cap(top, shown)
    return kit._finish(name, bm, colour, group)


def build(targets: list, pieces: list, view: str, to_kit, styles: dict, group: str = '05 relief') -> list:
    """make every piece of `view` whose type has a style. Returns the new objects"""
    tree = surface(targets)
    made = []
    for piece in (p for p in pieces if p['view'] == view and p['type'] in styles):
        style = styles[piece['type']]
        colour = f'trace {style.colour}' + (' glow' if style.glow else '')
        kit.COLOURS[colour] = style.colour
        if style.glow:
            kit.GLOWING[colour] = style.glow
        outline = straighten([to_kit(x, y) for x, y in piece['points']], style.corners)
        if len(outline) < 3:
            continue
        deep, centre = depths(tree, view, outline, style)
        if deep is None:        # hangs in the air: place it at the free depth and keep it thin
            deep, centre = [style.free] * len(outline), style.free
            style = style._replace(lift=THIN, bury=THIN, ridge=min(style.ridge, THIN), bevel=0)
        sides = ((1, ''),) if view == 'front' else ((1, ' R'), (-1, ' L'))
        for sign, tag in sides:
            made.append(solid(piece['id'] + tag, view, outline, deep, centre, style, sign, colour, group))
    return made
