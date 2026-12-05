"""Low-poly part kit. Points are (x, u, v) in reference-sheet pixels:
x = offset from the centre line in the front view, u = side-view column (nose left),
v = image row (ground at 995, grows downward). 100 px = 1 Blender unit, front is -Y.
"""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PX = 0.01
STUD_PNG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'roblox_square_studs.png')
STUD_TILE = 1.25          # world units covered by one texture tile
STUD_STRENGTH = 0.65

COLOURS = {
    'orange': 'd95e16', 'orange_light': 'ec7c22', 'orange_dark': 'a23e0e', 'orange_deep': 'bf4d11',
    'black': '29232a', 'charcoal': '423a44', 'cream': 'e9ddc6', 'stone': 'c4bbac',
    'gold': 'd09f33', 'gold_dark': '8f661b', 'slate': '5b5f76', 'red': '8d1d2d',
    'red_dark': '4b0e18', 'void': '120d10', 'cyan': '16cdbd', 'gem_light': '8ff5e6',
    'ivory': 'f7eedb', 'fur_pale': 'd3c8b6', 'fur_grey': '9d9388',
}
GLOWING = {'cyan': .62, 'gem_light': .9}

PROFILE = ((1, 0), (0, 1), (-1, 0), (0, -.75))       # ridged four-sided lock section
LOCK_RINGS = {3: ((0, .62), (.38, 1.0), (.72, .56)), 4: ((0, .62), (.26, 1.0), (.52, .84), (.76, .48))}

_SPACE = {'sx': 1.0, 'su': 1.0, 'sv': 1.0, 'du': 0.0, 'dv': 0.0, 'push': 0.0}


def space(sx=1.0, su=1.0, sv=1.0, du=0.0, dv=0.0, push=0.0):
    """transform for every point built after this call: scale about (u=720, ground), shift,
    and `push` off-centre points further out from the middle"""
    _SPACE.update(sx=sx, su=su, sv=sv, du=du, dv=dv, push=push)


def P(x, u, v):
    s = _SPACE
    if abs(x) > 1:
        x += s['push'] * math.copysign(1, x)          # negative push pulls the point inward
    u = 720 + (u - 720) * s['su'] + s['du']
    v = 995 + (v - 995) * s['sv'] + s['dv']
    return Vector((x * s['sx'] * PX, (u - 700) * PX, (995 - v) * PX))


def gray_stage(overrides=None):
    """the look for judging shapes: every colour becomes a gray of the same lightness, so pale and dark parts
    stay apart, with no studs and no glow. Call it after adding your colours and before building any part.
    `overrides` sets chosen names, e.g. a mid gray for red eyes, which lightness alone leaves nearly black."""
    global STUD_STRENGTH
    for name, value in list(COLOURS.items()):
        r, g, b = bytes.fromhex(value.lstrip('#'))
        tone = min(235, int(48 + .75 * (.2126 * r + .7152 * g + .0722 * b)))
        COLOURS[name] = f'{tone:02x}' * 3
    COLOURS.update(overrides or {})
    GLOWING.clear()
    STUD_STRENGTH = 0.0


def _linear(c):
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


def _hex(name):
    """six hex digits for a colour name in COLOURS, or for a hex code given as the name ('d95e16', '#d95e16')"""
    value = COLOURS.get(name, name).lstrip('#')
    if len(value) != 6 or any(c not in '0123456789abcdefABCDEF' for c in value):
        raise ValueError(f'unknown colour {name!r}: add it to kit.COLOURS as six hex digits, or pass a hex code')
    return value


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    value = _hex(name)
    rgb = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    colour = (*[_linear(c) for c in rgb], 1)
    m = bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0):          # Blender 5 materials always use nodes; the switch is deprecated
        m.use_nodes = True
    m.diffuse_color = colour
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = .72
    bsdf.inputs['Specular IOR Level'].default_value = .25
    if name in GLOWING:
        bsdf.inputs['Base Color'].default_value = colour
        bsdf.inputs['Emission Color'].default_value = colour
        bsdf.inputs['Emission Strength'].default_value = GLOWING[name]
        return m
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = _stud_image(name, np.array(colour[:3]))
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    return m


def _stud_image(name, base):
    """bake colour + stud overlay into one image, so .blend and .glb look the same"""
    stud = bpy.data.images.load(STUD_PNG, check_existing=True)
    stud.colorspace_settings.name = 'Non-Color'
    w, h = stud.size
    pixels = np.empty(w * h * 4, np.float32)
    stud.pixels.foreach_get(pixels)
    blend = pixels.reshape(h, w, 4)[..., :3]
    over = np.where(base < .5, 2 * base * blend, 1 - 2 * (1 - base) * (1 - blend))
    out = np.clip(base + (over - base) * STUD_STRENGTH, 0, 1)
    srgb = np.where(out <= .0031308, out * 12.92, 1.055 * out ** (1 / 2.4) - .055)
    image = bpy.data.images.new('stud ' + name, w, h, alpha=True)
    image.pixels.foreach_set(np.dstack([srgb, np.ones((h, w))]).astype(np.float32).ravel())
    image.pack()
    return image


def _finish(name, bm, colour, group):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    col = bpy.data.collections.get(group)
    if col is None:
        col = bpy.data.collections.new(group)
        bpy.context.scene.collection.children.link(col)
    col.objects.link(ob)
    me.materials.append(material(colour))
    return ob


def _sides(both):
    return ((1, ' R'), (-1, ' L')) if both else ((1, ''),)


FLAT = .5                 # px: half the thickness given to a hull whose points all lie in one plane


def _convex(points):
    bm = bmesh.new()
    verts = [bm.verts.new(p) for p in points]
    res = bmesh.ops.convex_hull(bm, input=verts)
    loose = [g for g in res['geom_interior'] + res['geom_unused']
             if isinstance(g, bmesh.types.BMVert) and g.is_valid]
    bmesh.ops.delete(bm, geom=list(set(loose)), context='VERTS')
    return bm


def hull(name, pts, colour, group, both=False):
    """convex faceted solid around the points. both=True adds the mirrored copy.
    Points in one plane get a thin slab (FLAT each way) instead of an open single face."""
    made = []
    for sign, tag in _sides(both):
        points = [P(sign * x, u, v) for x, u, v in pts]
        bm = _convex(points)
        if bm.faces and not all(e.is_manifold for e in bm.edges):
            bm.normal_update()
            bm.faces.ensure_lookup_table()
            lift = bm.faces[0].normal * FLAT * PX
            bm.free()
            bm = _convex([p + lift * s for p in points for s in (1, -1)])
        if not bm.faces:
            bm.free()
            raise ValueError(f'{name}: hull points lie on one line or one spot')
        bmesh.ops.dissolve_limit(bm, angle_limit=.03, verts=bm.verts, edges=bm.edges)
        made.append(_finish(name + tag, bm, colour, group))
    return made


def block(name, pts, colour, group):
    """symmetric hull: give only the right-hand points, the left side is mirrored in"""
    full = list(pts) + [(-x, u, v) for x, u, v in pts if x]
    return hull(name, full, colour, group)[0]


def loft(name, rings, colour, group, both=False):
    """skin a list of equal-length point rings and cap both ends"""
    return skin(name, rings, lambda band, side: colour, group, both=both, split=False)


def skin(name, rings, colour_of, group, both=False, split=True):
    """one closed surface through the rings, each face coloured by colour_of(band, side).
    With `split`, quads break on alternating diagonals, so uneven rings read as diamond facets."""
    made = []
    for sign, tag in _sides(both):
        bm = bmesh.new()
        vr = [[bm.verts.new(P(sign * x, u, v)) for x, u, v in ring] for ring in rings]
        n, slots = len(vr[0]), []

        def paint(verts, colour, slots=slots, bm=bm):
            if colour not in slots:
                slots.append(colour)
            bm.faces.new(verts).material_index = slots.index(colour)

        for i, (a, b) in enumerate(zip(vr, vr[1:])):
            for k in range(n):
                q = (a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])
                if not split:
                    cuts = ((0, 1, 2, 3),)
                elif (i + k) % 2:
                    cuts = ((0, 1, 2), (0, 2, 3))
                else:
                    cuts = ((0, 1, 3), (1, 2, 3))
                for face in cuts:
                    paint([q[t] for t in face], colour_of(i, k))
        paint(vr[0], colour_of(0, 0))
        paint(vr[-1], colour_of(len(vr) - 2, 0))
        ob = _finish(name + tag, bm, slots[0], group)
        for colour in slots[1:]:
            ob.data.materials.append(material(colour))
        made.append(ob)
    return made


def union(name, objects):
    """melt overlapping closed meshes into one seamless surface, keeping each face's colour"""
    base = objects[0]
    bpy.context.view_layer.objects.active = base
    for other in objects[1:]:
        mod = base.modifiers.new('merge', 'BOOLEAN')
        mod.operation, mod.object, mod.solver = 'UNION', other, 'EXACT'
        mod.material_mode = 'TRANSFER'
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(other, do_unlink=True)
    base.name = base.data.name = name
    return base


def oct_u(u, v_top, v_bot, half, cham, cx=0):
    """eight-sided body section across the length axis"""
    c = cham
    return [(cx - half + c, u, v_top), (cx + half - c, u, v_top), (cx + half, u, v_top + c),
            (cx + half, u, v_bot - c), (cx + half - c, u, v_bot), (cx - half + c, u, v_bot),
            (cx - half, u, v_bot - c), (cx - half, u, v_top + c)]


def oct_v(v, cx, cu, hx, hu, cham=.38):
    """eight-sided limb section across the vertical axis"""
    a, b = hx * cham, hu * cham
    return [(cx - hx + a, cu - hu, v), (cx + hx - a, cu - hu, v), (cx + hx, cu - hu + b, v),
            (cx + hx, cu + hu - b, v), (cx + hx - a, cu + hu, v), (cx - hx + a, cu + hu, v),
            (cx - hx, cu + hu - b, v), (cx - hx, cu - hu + b, v)]


def _frame(axis, normal):
    side = axis.cross(normal)
    if side.length < 1e-6:
        side = axis.cross(Vector((0, 1, 0)))
    if side.length < 1e-6:                   # axis, normal and Y all parallel
        side = axis.cross(Vector((1, 0, 0)))
    side.normalize()
    return side, side.cross(axis).normalized()


def _lock(name, centres, widths, tip, broad, width, thick, colour, group):
    """tapered four-sided lock through the ring centres to a sharp tip"""
    w, h = width * PX / 2, thick * PX / 2
    bm = bmesh.new()
    loops = []
    for (c, axis), k in zip(centres, widths):
        side, n = _frame(axis, broad)
        loops.append([bm.verts.new(c + side * sx * w * k + n * ny * h * k) for sx, ny in PROFILE])
    end = bm.verts.new(tip)
    for a, b in zip(loops, loops[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((a[i], a[j], b[j], b[i]))
    for i in range(4):
        bm.faces.new((loops[-1][i], loops[-1][(i + 1) % 4], end))
    bm.faces.new(loops[0])
    return _finish(name, bm, colour, group)


def _broad(root, normal, sign):
    """direction the flat face of a lock looks: given, else away from the centre line"""
    if normal is not None:
        return Vector((sign * normal[0], normal[1], normal[2]))
    outward = abs(root.x) > .25
    return Vector((root.x if outward else 0, 0, 0 if outward else 1))


def shard(name, base, tip, width, thick, colour, group, normal=None, both=False, belly=.32):
    """long four-sided crystal: narrow buried root, widest near `belly`, sharp tip"""
    made = []
    for sign, tag in _sides(both):
        b = P(sign * base[0], base[1], base[2])
        t = P(sign * tip[0], tip[1], tip[2])
        axis = (t - b).normalized()
        centres = [(b, axis), (b.lerp(t, belly), axis)]
        made.append(_lock(name + tag, centres, (.55, 1.0), t, _broad(b, normal, sign), width, thick, colour,
                          group))
    return made


def on_surface(ob, u, centre, turn):
    """where the surface of `ob` is, at station u, `turn` degrees round from the top (about row `centre`).

    Returns ((x, u, v), outward direction) to root leaves and plates on the real body, or None for a miss.
    Use only without a kit.space() shift.
    """
    angle = math.radians(turn)
    outward = Vector((math.sin(angle), 0, math.cos(angle)))
    middle = P(0, u, centre)
    surface = BVHTree.FromPolygons([v.co for v in ob.data.vertices], [list(f.vertices) for f in ob.data.polygons])
    hit = surface.ray_cast(middle + outward * 1000 * PX, -outward)[0]
    if hit is None:
        return None
    return (hit.x / PX, hit.y / PX + 700, 995 - hit.z / PX), outward


def leaf(name, root, tip, width, colour, group, normal=None, both=False, thick=.13, widest=.45):
    """a closed diamond of four triangles: leaves, feathers and layered pelts at the least cost.

    A raised midrib runs from root to tip; the two side corners sit behind it by `thick` of the length.
    Bury the root in what is underneath, and lay rows so each overlaps the next.
    """
    made = []
    for sign, tag in _sides(both):
        a = P(sign * root[0], root[1], root[2])
        b = P(sign * tip[0], tip[1], tip[2])
        axis = b - a
        side, out = _frame(axis.normalized(), _broad(a, normal, sign))
        middle = a.lerp(b, widest) - out * (axis.length * thick)
        half = side * (width * PX / 2)
        bm = bmesh.new()
        start, end, left, right = (bm.verts.new(p) for p in (a, b, middle + half, middle - half))
        for face in ((start, end, left), (end, start, right), (start, left, right), (end, right, left)):
            bm.faces.new(face)
        made.append(_finish(name + tag, bm, colour, group))
    return made


def flow(name, base, tip, width, thick, colour, group, normal=None, both=False, droop=.22, lift=.05,
         flick=.2, rings=3):
    """fur lock: leaves the root toward the tip, arches, hangs, then the end hooks back up (`flick`)"""
    bx, bu, bv = base
    tx, tu, tv = tip
    reach = math.hypot(tu - bu, tx - bx)
    length = math.hypot(reach, tv - bv)
    sag = droop * reach if tv < bv + .35 * reach else droop * .35 * reach
    profile = LOCK_RINGS[rings]
    low = profile[-1][0]                    # the last ring is the bottom of the hook

    def row(s):
        return bv + (tv - bv) * s + sag * s ** 2.1 - lift * length * math.sin(math.pi * s)

    def spine(s):
        v = row(s) if s <= low else row(low) - flick * length * (s - low) / (1 - low)
        return bx + (tx - bx) * s, bu + (tu - bu) * s, v

    made = []
    for sign, tag in _sides(both):
        at = lambda s, sign=sign: P(sign * spine(s)[0], spine(s)[1], spine(s)[2])
        centres = [(at(s), (at(min(s + .05, 1)) - at(max(s - .05, 0))).normalized()) for s, _ in profile]
        made.append(_lock(name + tag, centres, [k for _, k in profile], at(1), _broad(at(0), normal, sign),
                          width, thick, colour, group))
    return made


def tube(name, path, colour, group, sides=6, both=False):
    """faceted tapered tube; path = [((x,u,v), radius_px), ...]"""
    made = []
    for sign, tag in _sides(both):
        pts = [P(sign * p[0], p[1], p[2]) for p, _ in path]
        bm = bmesh.new()
        rings = []
        for i, (c, (_, r)) in enumerate(zip(pts, path)):
            axis = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            s, n = _frame(axis, Vector((1, 0, 0)))
            rings.append([bm.verts.new(c + (s * math.cos(a) + n * math.sin(a)) * r * PX)
                          for a in (math.tau * (k + .5) / sides for k in range(sides))])
        for a, b in zip(rings, rings[1:]):
            for i in range(sides):
                j = (i + 1) % sides
                bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1])
        made.append(_finish(name + tag, bm, colour, group))
    return made


def plate(name, outline, offset, colour, group, both=False, bevel=.18, chamfer=True):
    """polygon extruded by `offset` (dx,du,dv); `chamfer` adds a side wall below the sloped outer edge"""
    made = []
    for sign, tag in _sides(both):
        base = [P(sign * x, u, v) for x, u, v in outline]
        step = P(sign * offset[0], offset[1], offset[2]) - P(0, 0, 0)
        if abs(offset[0]) > 1:               # an offset is a direction, so the outward push cancels out
            step.x = sign * offset[0] * _SPACE['sx'] * PX
        centre = sum(base, Vector()) / len(base)
        bm = bmesh.new()
        r0 = [bm.verts.new(p) for p in base]
        r1 = [bm.verts.new(p + step * .6) for p in base] if chamfer else None
        r2 = [bm.verts.new(p.lerp(centre, bevel) + step) for p in base]
        n = len(base)
        for a, b in ((r0, r1), (r1, r2)) if chamfer else ((r0, r2),):
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(r0)
        bm.faces.new(r2)
        made.append(_finish(name + tag, bm, colour, group))
    return made


def rail(name, path, half_h, half_t, colour, group, both=False, closed=False):
    """chunky square-section strip swept through the points (crown band, armour rims, collar)"""
    made = []
    for sign, tag in _sides(both):
        pts = [P(sign * x, u, v) for x, u, v in path]
        n = len(pts)
        bm = bmesh.new()
        loops, carried = [], None
        for i, c in enumerate(pts):
            before = pts[i - 1] if closed or i else c
            after = pts[(i + 1) % n] if closed or i < n - 1 else c
            tangent = ((c - before).normalized() + (after - c).normalized()).normalized()
            up = Vector((0, 0, 1)) if abs(tangent.z) < .85 else Vector((0, 1, 0))
            up = (up - tangent * up.dot(tangent)).normalized()
            if carried is not None:          # keep the section from flipping where the path turns down or steep
                expected = carried[0].rotation_difference(tangent) @ carried[1]
                expected = (expected - tangent * expected.dot(tangent)).normalized()
                if up.dot(expected) < 0:
                    up = -up
                if up.dot(expected) < .7 and expected.length > .5:
                    up = expected
            carried = (tangent, up)
            side = tangent.cross(up).normalized()
            loops.append([bm.verts.new(c + (up * a * half_h + side * b * half_t) * PX)
                          for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))])
        ends = loops[1:] + loops[:1] if closed else loops[1:]
        for a, b in zip(loops, ends):
            for k in range(4):
                bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
        if not closed:
            bm.faces.new(loops[0])
            bm.faces.new(loops[-1])
        made.append(_finish(name + tag, bm, colour, group))
    return made


def gem(name, x, u, v, half_x, half_v, depth, colour, group, both=False):
    """flat-faceted diamond with an apex toward the front"""
    return hull(name, [(x, u, v - half_v), (x + half_x, u, v), (x, u, v + half_v), (x - half_x, u, v),
                (x, u - depth, v), (x, u + depth, v)], colour, group, both=both)


def cut(obj, pts, colour='void'):
    """boolean pocket: subtract the hull of pts from obj, inner walls take `colour`"""
    cutter = hull('cutter', pts, colour, 'cutters')[0]
    mod = obj.modifiers.new('pocket', 'BOOLEAN')
    mod.operation, mod.object, mod.solver = 'DIFFERENCE', cutter, 'EXACT'
    mod.material_mode = 'TRANSFER'
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def _jitter(co):
    """repeatable -1..1 noise, mirrored across x so both sides of the model facet alike"""
    return (math.sin(abs(co.x) * 91.7 + co.y * 47.3 + co.z * 63.1) * 43758.5453) % 2 - 1


def facet(obj, depth=.13, min_area=.045):
    """papercraft facets: fan each large face around a raised or sunk centre. Costs triangles,
    so it is used only on the few big flat faces of the head."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    big = [f for f in bm.faces if f.calc_area() > min_area]
    if big:
        before = [(f.calc_center_median(), f.normal.copy(), f.calc_area()) for f in big]
        res = bmesh.ops.poke(bm, faces=big)
        for vert in res['verts']:
            _, normal, area = min(before, key=lambda item: (item[0] - vert.co).length_squared)
            vert.co += normal * math.sqrt(area) * depth * (.3 + .7 * _jitter(vert.co))
    bm.normal_update()
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()


RAYS = (Vector((.5371, .6113, .5807)).normalized(), Vector((-.7213, .2087, .6604)).normalized(),
        Vector((.1291, -.8337, -.5369)).normalized())


def _buried(tree, point):
    """True when the point sits inside the closed solid (odd number of crossings, two of three rays agree)"""
    votes = 0
    for ray in RAYS:
        origin, crossings = point, 0
        while True:
            hit = tree.ray_cast(origin, ray)[0]
            if hit is None:
                break
            crossings += 1
            origin = hit + ray * 1e-4
        votes += crossings % 2
    return votes >= 2


def _samples(a, b, c, steps=8):
    """an even grid over the triangle, nudged inward so touching edges do not count"""
    centre = (a + b + c) / 3
    return [(a * i + b * j + c * (steps - i - j)) / steps * .98 + centre * .02
            for i in range(steps + 1) for j in range(steps + 1 - i)]


SKIN_GAP = .008           # how far in front of a face the space must be filled for it to count as hidden


def cull_hidden(objects):
    """delete every triangle that is covered all over by other parts: the space just in front of it,
    checked on an even grid, must be filled. Returns how many triangles were saved."""
    from mathutils.bvhtree import BVHTree
    solids = []
    for ob in objects:
        verts = [v.co.copy() for v in ob.data.vertices]
        low = Vector([min(v[i] for v in verts) for i in range(3)])
        high = Vector([max(v[i] for v in verts) for i in range(3)])
        solids.append((ob, BVHTree.FromPolygons(verts, [list(p.vertices) for p in ob.data.polygons]), low, high))
    saved = 0
    for ob in objects:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        others = [s for s in solids if s[0] is not ob]

        def covered(point, others=others):
            return any(all(lo[i] <= point[i] <= hi[i] for i in range(3)) and _buried(tree, point)
                       for _, tree, lo, hi in others)

        bm.normal_update()
        dead = [f for f in bm.faces
                if all(covered(p + f.normal * SKIN_GAP) for p in _samples(*[v.co for v in f.verts]))]
        saved += len(dead)
        bmesh.ops.delete(bm, geom=dead, context='FACES')
        bm.to_mesh(ob.data)
        bm.free()
    for ob in [o for o in objects if not o.data.polygons]:      # parts with nothing left to show
        bpy.data.objects.remove(ob, do_unlink=True)
    return saved


def clean_up(flat=2.0):
    """call before stud_uvs: merge same-colour faces within `flat` degrees of level, then triangulate.

    Joining bodies leaves flat areas split into many triangles (a tiger fell from 9,525 to 6,615 this way).
    """
    for ob in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        ob.data.transform(ob.matrix_basis)
        ob.matrix_basis.identity()
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0004)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=.0004)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(flat), verts=bm.verts, edges=bm.edges,
                                 delimit={'MATERIAL'})
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()


def stud_uvs():
    """box-projected UVs in world units, so studs stay square and the same size on every part"""
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH':
            continue
        me = ob.data
        layer = me.uv_layers.get('studs') or me.uv_layers.new(name='studs')
        for f in me.polygons:
            axis = max(range(3), key=lambda i: abs(f.normal[i]))
            a, b = [i for i in range(3) if i != axis]
            for li in f.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                layer.data[li].uv = (co[a] / STUD_TILE, co[b] / STUD_TILE)
