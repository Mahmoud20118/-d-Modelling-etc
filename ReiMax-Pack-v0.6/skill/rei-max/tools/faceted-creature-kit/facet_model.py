"""Turn facet planes into a 3D head: one closed solid per facet (system Python with OpenCV).

  python facet_model.py <depth_job.json> <facets folder> [--out head.py]

Reads facets.json from facet_depth.py. Writes head.json and head.py (build(), for studio.py).
Each facet's outline stands at its own tilted depth and is pulled back toward one point behind the head,
so solids overlap and stay attached. Colour is the facet's own middle colour, snapped to a flat kit colour.
Only the front is measured: the sides and back are made up by the pull-back. Faces -Y, Z up.
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

import depth

UNIT = .01               # model units per picture pixel
GROW = 1.05              # facets are widened a little so neighbours overlap instead of leaving slivers
CORNER = 4.0             # outlines are straightened to within this many pixels
PULL = .55               # how far each back corner moves toward the hub
BEHIND = .35             # the hub sits this many nose-to-ear lengths behind the deepest front corner
PALETTE = {'orange': 'd95e16', 'orange_light': 'ec7c22', 'orange_dark': 'a23e0e', 'black': '29232a',
           'charcoal': '423a44', 'cream': 'e9ddc6', 'stone': 'c4bbac', 'gold': 'd09f33', 'gold_dark': '8f661b',
           'red_dark': '4b0e18', 'red': '8d1d2d', 'cyan': '16cdbd'}

SCRIPT = '''"""Facet head made by facet_model.py. Faces -Y, Z up."""
import json
import sys
from pathlib import Path

import bmesh
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, r'{kit}')
import kit  # noqa: E402


def solid(name, front, back, colour):
    bm = bmesh.new()
    near = [bm.verts.new(p) for p in front]
    far = [bm.verts.new(p) for p in back]
    count = len(near)
    cap = tessellate_polygon([[Vector((p[0], p[2], 0)) for p in front]])
    for a, b, c in cap:
        bm.faces.new((near[a], near[b], near[c]))
        bm.faces.new((far[c], far[b], far[a]))
    for i in range(count):
        j = (i + 1) % count
        bm.faces.new((near[i], near[j], far[j], far[i]))
    kit._finish(name, bm, colour, '02 head')


def build():
    data = json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf-8'))
    for number, item in enumerate(data['solids']):
        solid(f'facet {{number}}', item['front'], item['back'], item['colour'])
    kit.stud_uvs()
'''


def lab_of(bgr: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(np.uint8([[bgr]]), cv2.COLOR_BGR2LAB)[0, 0].astype(float)


def nearest_colour(bgr: np.ndarray) -> str:
    wanted = lab_of(bgr)
    swatch = {n: lab_of([int(h[4:], 16), int(h[2:4], 16), int(h[:2], 16)]) for n, h in PALETTE.items()}
    return min(swatch, key=lambda n: np.linalg.norm(swatch[n] - wanted))


def outline(polygon: list) -> np.ndarray:
    """a straightened, slightly widened version of the facet's outline"""
    points = np.array(polygon, np.float32)
    straight = cv2.approxPolyDP(points.reshape(-1, 1, 2), CORNER, True)[:, 0, :]
    if len(straight) < 3:
        straight = points
    centre = straight.mean(axis=0)
    return centre + (straight - centre) * GROW


def simple(points: np.ndarray) -> bool:
    """no two edges of the outline cross"""
    def turn(a, b, c):
        return np.sign((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
    n = len(points)
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            a, b, c, d = points[i], points[(i + 1) % n], points[j], points[(j + 1) % n]
            if turn(a, b, c) != turn(a, b, d) and turn(c, d, a) != turn(c, d, b):
                return False
    return True


def solids(job: dict, traced: dict, facets: list, picture: np.ndarray) -> list:
    _, length = depth.ruler(job, traced)
    centre = picture.shape[1] / 2
    height = picture.shape[0]
    shaped = []
    for facet in facets:
        points = outline(facet['polygon'])
        if not simple(points):
            points = cv2.convexHull(points)[:, 0, :]
        mask = np.zeros(picture.shape[:2], np.uint8)
        cv2.fillPoly(mask, [np.int32(facet['polygon'])], 1)
        if len(points) < 3 or not mask.any() or cv2.contourArea(points.astype(np.float32)) < 20:
            continue
        a, b, c = facet['plane']
        front = [[float((x - centre) * UNIT), float((a * x + b * y + c) * length * UNIT),
                  float((height - y) * UNIT)] for x, y in points]
        colour = nearest_colour(np.median(picture[mask > 0], axis=0).astype(np.uint8))
        shaped.append({'colour': colour, 'front': front})
    deepest = max(p[1] for s in shaped for p in s['front'])
    middle = np.mean([p for s in shaped for p in s['front']], axis=0)
    hub = np.array([0.0, deepest + BEHIND * length * UNIT, middle[2]])
    for item in shaped:
        back = [np.array(p) + (hub - np.array(p)) * PULL for p in item['front']]
        floor = deepest + .05
        item['back'] = [[round(float(q[0]), 5), round(float(max(q[1], floor)), 5), round(float(q[2]), 5)]
                        for q in back]
        item['front'] = [[round(v, 5) for v in p] for p in item['front']]
    return shaped


def main(argv: list) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('job', type=Path)
    parser.add_argument('facets', type=Path)
    parser.add_argument('--out', type=Path)
    arguments = parser.parse_args(argv)
    try:
        job = depth.load_job(arguments.job)
        traced = depth.load_pieces(job)
        picture = depth.front_colour(job, traced['sizes'][job['front']])
        listed = json.loads((arguments.facets / 'facets.json').read_text(encoding='utf-8'))['facets']
        if picture is None or not listed:
            raise depth.DepthError('needs a front_picture in the job and facets in facets.json')
        found = solids(job, traced, listed, picture)
    except (OSError, ValueError, KeyError, depth.DepthError) as error:
        print('FAIL:', error)
        return 1
    out = (arguments.out or arguments.facets / 'head.py').resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix('.json').write_text(json.dumps({'solids': found}), encoding='utf-8')
    out.write_text(SCRIPT.format(kit=Path(__file__).resolve().parent), encoding='utf-8')
    triangles = sum(4 * len(s['front']) - 4 for s in found)
    print(f'{len(found)} solids, about {triangles} triangles: {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
