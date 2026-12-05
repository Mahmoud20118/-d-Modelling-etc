"""Coordinates and shared shapes for the Jungle Spirit.

Every point is read off the reference sheet in its own pixels, as (dx, s, r):
dx = sideways from the centre line (front and back views), s = column in the side view, r = row.
"""
import math

import bmesh
from mathutils import Vector

import kit

GROUND, MIDDLE = 561, 640          # sheet row of the ground line, side-view column at the body's middle
SCALE = 2                          # kit pixels per sheet pixel

COLOURS = {
    'bark': '6e3b1b', 'bark_light': 'a35d2b', 'bark_dark': '482511', 'bark_deep': '2c170b',
    'plate': 'bd7430', 'plate_light': 'e29a3d', 'plate_dark': '854a1e',
    'tan': 'd29159', 'tan_light': 'eeb47d', 'tan_dark': '9c5f34',
    'lime': 'b9e30c', 'lime_shade': '93c40c', 'leaf': '54a420', 'leaf_shade': '3b861f',
    'deep': '27692a', 'deep_shade': '184f23',
    'glow': '93f20c', 'glow_light': 'dcff8c',
    'vine': '79bd12', 'vine_dark': '4b8a10', 'beard': '30201a', 'nose': '4c2716',
}
# leaf tone: one half, other half, underside
TONES = {'L': ('lime', 'lime_shade', 'leaf'), 'B': ('lime_shade', 'leaf', 'leaf_shade'),
         'M': ('leaf', 'leaf_shade', 'deep'), 'S': ('leaf_shade', 'deep', 'deep_shade'),
         'D': ('deep', 'deep_shade', 'deep_shade')}


def setup() -> None:
    kit.COLOURS.update(COLOURS)
    kit.GLOWING.update({'glow': .32, 'glow_light': .5})


def at(dx: float, s: float, r: float) -> tuple:
    """sheet pixels -> kit pixels (x, u, v)"""
    return dx * SCALE, 700 + (s - MIDDLE) * SCALE, 995 - (GROUND - r) * SCALE


def world(dx: float, s: float, r: float) -> Vector:
    return kit.P(*at(dx, s, r))


def hull(name: str, points: list, colour: str, group: str, both: bool = False) -> list:
    return kit.hull(name, [at(*p) for p in points], colour, group, both=both)


def skin(name: str, rings: list, colour_of, group: str, both: bool = False, split: bool = True) -> list:
    return kit.skin(name, [[at(*p) for p in ring] for ring in rings], colour_of, group, both=both, split=split)


def tube(name: str, path: list, colour: str, group: str, sides: int = 6, both: bool = False) -> list:
    """path = [((dx, s, r), radius), ...]"""
    return kit.tube(name, [(at(*p), radius * SCALE) for p, radius in path], colour, group, sides=sides, both=both)


def rail(name: str, points: list, height: float, depth: float, colour: str, group: str, both: bool = False,
         closed: bool = False) -> list:
    return kit.rail(name, [at(*p) for p in points], height * SCALE, depth * SCALE, colour, group,
                    both=both, closed=closed)


def strand(name: str, points: list, radius: float, colour: str, group: str, both: bool = True) -> list:
    """a three-sided cord, the cheapest closed line: vines and rune lines"""
    return tube(name, [(p, radius) for p in points], colour, group, sides=3, both=both)


def knot(name: str, centre: tuple, half: float, colour: str, group: str) -> list:
    """an eight-faced bead on a cord, mirrored to both sides"""
    dx, s, r = centre
    return hull(name, [(dx + half, s, r), (dx - half, s, r), (dx, s + half, r), (dx, s - half, r),
                       (dx, s, r - half * 1.5), (dx, s, r + half * 1.5)], colour, group, both=True)


# saw-toothed edge: (share of the length, share of the half width). Each notch points toward the tip
EDGES = {1: ((.40, 1.0), (.46, .66), (.72, .66)),                                  # 18 triangles
         2: ((.12, .52), (.42, 1.0), (.47, .68), (.70, .78), (.74, .46))}          # 26 triangles
RIB, KEEL, FALL = (.17, .13), .15, .05      # raised midrib, belly under it, edge drop: shares of the width
ARCH = .07                                  # how far the middle bows out, as a share of the length


def leaf(name: str, root: tuple, tip: tuple, width: float, tone: str, group: str, core: tuple = None,
         both: bool = True, teeth: int = 1, normal: tuple = None, droop: float = 0.0,
         lift: float = .08) -> list:
    """one closed, notched, three-tone leaf from root to tip.

    Its face looks along `normal` (a model-space direction) or, without one, away from `core`.
    `droop` sags the middle under its own weight and `lift` turns the tip back up and out.
    """
    light, shade, under = TONES[tone]
    made = []
    for sign, tag in (((1, ' R'), (-1, ' L')) if both else ((1, ''),)):
        a, b = (world(sign * p[0], p[1], p[2]) for p in (root, tip))
        axis = b - a
        length = axis.length
        if normal:
            face = Vector((sign * normal[0], normal[1], normal[2]))
        else:
            face = a.lerp(b, .5) - world(sign * core[0], core[1], core[2])
        face -= axis * (face.dot(axis) / length ** 2)
        if face.length < 1e-4:
            face = Vector((0, 0, 1)) - axis * (axis.z / length ** 2)
        face.normalize()
        side = axis.cross(face).normalized()
        wide = width * SCALE * kit.PX

        def spine(t: float) -> Vector:
            bow = ARCH * math.sin(math.pi * t) + lift * max(0, (t - .55) / .45) ** 2
            return a + axis * t + face * (length * bow) - Vector((0, 0, droop * length * math.sin(math.pi * t)))

        bm = bmesh.new()
        base, point = bm.verts.new(spine(0)), bm.verts.new(spine(1))
        rib = [bm.verts.new(spine(.30) + face * wide * RIB[0]), bm.verts.new(spine(.66) + face * wide * RIB[1])]
        belly = bm.verts.new(spine(.45) - face * wide * KEEL)
        rims = [[bm.verts.new(spine(t) + side * (k * share * wide / 2) - face * wide * FALL)
                 for t, share in EDGES[teeth]] for k in (1, -1)]
        for slot, e in enumerate(rims):
            if teeth == 2:
                top = ((base, e[0], rib[0]), (e[0], e[1], rib[0]), (e[1], e[2], rib[0]), (e[2], rib[1], rib[0]),
                       (e[2], e[3], rib[1]), (e[3], e[4], rib[1]), (e[4], point, rib[1]))
            else:
                top = ((base, e[0], rib[0]), (e[0], e[1], rib[0]), (e[1], rib[1], rib[0]), (e[1], e[2], rib[1]),
                       (e[2], point, rib[1]))
            for corners in top:
                bm.faces.new(corners).material_index = slot
        loop = [base] + rims[0] + [point] + rims[1][::-1]
        for p, q in zip(loop, loop[1:] + loop[:1]):
            bm.faces.new((p, belly, q)).material_index = 2
        ob = kit._finish(name + tag, bm, light, group)
        for colour in (shade, under):
            ob.data.materials.append(kit.material(colour))
        made.append(ob)
    return made
