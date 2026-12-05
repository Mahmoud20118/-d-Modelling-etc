"""Blender: turn the outlines part_trace.py saved into thin solid pieces, so the model uses the measurements.

    from traced_pieces import load, fitted, registered, leaves

    pieces = load(trace_folder / 'pieces.json', view='mantle')
    place = fitted(pieces, across=(-1.2, .4), up=(2.0, 3.1))            # an add-on drawing, sized to the model
    place = registered(pixel=(800, 900), model=(0.0, 1.5), size=.004)   # a drawing of the whole creature
    leaves(pieces, place, depth=lambda a, b: 1.1, thickness=.1, colours={'fur_orange': 'd96a2b'},
           layers={'fur_cream': 0, 'fur_orange': 1}, facing='side', mirror=True)

The creature faces -Y, Z up. `across` is Y for facing='side' and X for facing='front'; `depth(across, up)` is
how far out from the middle (side) or forward (front) the piece sits there, so it can wrap the body.
Every object is named after its piece (mirrored copies end in " L"), which is what the gate checks.
"""
import json
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

BACK = .35                      # how far the back sits behind the rim, as a share of the front ridge
RIDGE = (.32, .68)              # where the midrib points sit between the two ends of a piece


def load(path: Path, view: str, kinds: tuple = ()) -> list:
    pieces = json.loads(Path(path).read_text(encoding='utf-8'))['pieces']
    chosen = [p for p in pieces if p['view'] == view and (not kinds or p['type'] in kinds)]
    if not chosen:
        raise ValueError(f'no traced pieces for view "{view}" {kinds}')
    return chosen


def registered(pixel: tuple, model: tuple, size: float):
    """crop pixel `pixel` lands on (across, up) = `model`; one crop pixel is `size` Blender units"""
    return lambda x, y: (model[0] + (x - pixel[0]) * size, model[1] - (y - pixel[1]) * size)


def fitted(pieces: list, across: tuple, up: tuple, flip: bool = False):
    """the whole traced group centred in a box on the model, as large as fits without stretching"""
    xs = [x for p in pieces for x, _ in p['points']]
    ys = [y for p in pieces for _, y in p['points']]
    size = min((across[1] - across[0]) / (max(xs) - min(xs)), (up[1] - up[0]) / (max(ys) - min(ys)))
    turn = -1 if flip else 1
    middle = ((across[0] + across[1]) / 2, (up[0] + up[1]) / 2)
    centre = ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2)
    return lambda x, y: (middle[0] + turn * (x - centre[0]) * size, middle[1] - (y - centre[1]) * size)


def _inside(point: Vector, outline: list) -> bool:
    crossings = 0
    for a, b in zip(outline, outline[1:] + outline[:1]):
        if (a.y > point.y) != (b.y > point.y):
            crossings += point.x < a.x + (point.y - a.y) / (b.y - a.y) * (b.x - a.x)
    return crossings % 2 == 1


def _midrib(outline: list) -> tuple:
    """one crease from end to end: (inner points along it, edges that hold the crease in the surface)"""
    count = len(outline)
    first, last = max(((i, j) for i in range(count) for j in range(i + 1, count)),
                      key=lambda pair: (outline[pair[0]] - outline[pair[1]]).length)
    found = [outline[first].lerp(outline[last], t) for t in RIDGE]
    if all(_inside(p, outline) for p in found):
        return found, [(first, count), (count, count + 1), (count + 1, last)]
    found = [p for p in found if _inside(p, outline)]
    centre = sum(outline, Vector((0, 0))) / count
    if not found and _inside(centre, outline):
        found = [centre]
    return found, []


def _surface(outline: list) -> tuple:
    """triangles covering the outline and its midrib: (points, triangles, boundary edges in face order)"""
    count = len(outline)
    inner, crease = _midrib(outline)
    edges = [(i, (i + 1) % count) for i in range(count)] + crease
    result = delaunay_2d_cdt(outline + inner, edges, [list(range(count))], 1, 1e-7)
    points, triangles = result[0], result[2]
    directed = {(t[i], t[(i + 1) % 3]) for t in triangles for i in range(3)}
    return points, triangles, [(a, b) for a, b in directed if (b, a) not in directed]


def solid(name: str, outline: list, world, depth, thickness: float):
    """one closed thin solid: front raised along its midrib, flat back, joined round the rim"""
    points, triangles, boundary = _surface([Vector(p) for p in outline])
    if not triangles:
        raise ValueError(f'{name}: its outline encloses nothing')
    rim = {i for edge in boundary for i in edge}
    bm = bmesh.new()
    front = [bm.verts.new(world(p.x, p.y, depth(p.x, p.y) + (0 if i in rim else thickness)))
             for i, p in enumerate(points)]
    back = [bm.verts.new(world(p.x, p.y, depth(p.x, p.y) - thickness * BACK)) for p in points]
    for tri in triangles:
        bm.faces.new([front[i] for i in tri])
        bm.faces.new([back[i] for i in reversed(tri)])
    for a, b in boundary:
        bm.faces.new((front[b], front[a], back[a], back[b]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return bpy.data.objects.new(name, mesh)


def _material(hex_colour: str):
    name = f'traced {hex_colour}'
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    made = bpy.data.materials.new(name)
    rgb = [int(hex_colour.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb]
    if bpy.app.version < (5, 0, 0):          # Blender 5 materials always use nodes; the switch is deprecated
        made.use_nodes = True
    made.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*linear, 1)
    made.diffuse_color = (*linear, 1)
    return made


def _collection(name: str):
    group = bpy.data.collections.get(name)
    if group is None:
        group = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(group)
    return group


def leaves(pieces: list, place, depth, thickness: float, colours: dict, layers: dict | None = None,
           facing: str = 'side', mirror: bool = False, group: str = 'traced', grow: float = 1.08) -> list:
    """build every traced piece; `layers` stacks one type over another by half a thickness per step,
    and `grow` widens each outline about its middle so neighbours overlap instead of leaving slits"""
    made = []
    for piece in pieces:
        traced = [place(x, y) for x, y in piece['points']]
        middle = [sum(p[i] for p in traced) / len(traced) for i in (0, 1)]
        outline = [tuple(middle[i] + (p[i] - middle[i]) * grow for i in (0, 1)) for p in traced]
        raise_by = (layers or {}).get(piece['type'], 0) * thickness * .5
        for sign, tag in (((1, ''), (-1, ' L')) if mirror else ((1, ''),)):
            def world(a, b, d, sign=sign):
                return (sign * d, a, b) if facing == 'side' else (sign * a, -d, b)

            ob = solid(piece['id'] + tag, outline, world,
                       lambda a, b, extra=raise_by: depth(a, b) + extra, thickness)
            ob.data.materials.append(_material(colours.get(piece['type'], '999999')))
            _collection(group).objects.link(ob)
            made.append(ob)
    return made
