"""The Blender half of depth.py: how far forward named parts sit, and a front depth grid.

Not run by hand. depth.py starts it as:
    blender -b --factory-startup --python-exit-code 1 --python depth_blender.py -- job.json
The creature faces -Y with Z up. Nothing is saved over the model.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import studio_blender  # noqa: E402  (found through the line above)

FEATURE_GRID = (80, 80)      # rays down and across one feature
PICTURE_WIDTH = 420
MARGIN = .25                 # extra room around the features in the picture


def stem(name: str) -> str:
    """'brow rim L' and 'tuft leaf 3' without their side letter or number"""
    return re.sub(r'([ _.\-]+([LlRr]|\d+))+$', '', name).strip().lower()


def matches(name: str, entry: str) -> bool:
    entry = entry.lower()
    if entry.endswith('*'):
        return name.lower().startswith(entry[:-1])
    return entry in (stem(name), name.lower())


def surface(parts: list) -> tuple:
    verts, faces = [], []
    for ob in parts:
        offset = len(verts)
        verts += studio_blender.points(ob)
        faces += [[offset + v for v in face] for face in studio_blender.face_lists(ob)]
    low, high = studio_blender.extent(verts)
    return BVHTree.FromPolygons(verts, faces), low, high


def centres(low: float, high: float, count: int) -> np.ndarray:
    step = (high - low) / count
    return low + step * (np.arange(count) + .5)


def front_hits(tree, xs: np.ndarray, zs: np.ndarray, start: float) -> np.ndarray:
    """for each (z, x): the first surface met looking back along +Y, or NaN"""
    ahead = Vector((0, 1, 0))
    found = np.full((len(zs), len(xs)), np.nan, np.float32)
    for row, z in enumerate(zs.tolist()):
        for column, x in enumerate(xs.tolist()):
            hit = tree.ray_cast(Vector((x, start, z)), ahead)[0]
            if hit is not None:
                found[row, column] = hit.y
    return found


def feature_depth(parts: list, start: float):
    """the front surface on every height row, then the middle value: the same rule the side outline uses"""
    tree, low, high = surface(parts)
    hits = front_hits(tree, centres(low.x, high.x, FEATURE_GRID[1]), centres(low.z, high.z, FEATURE_GRID[0]), start)
    rows = [row[~np.isnan(row)].min() for row in hits if not np.isnan(row).all()]
    return float(np.median(rows)) if rows else None


def run(job: dict) -> dict:
    studio_blender.load(Path(job['model']))
    parts, _ = studio_blender.creature()
    tree, low, high = surface(parts)
    start = low.y - max((high - low).length, 1.0)
    measured, used, framed = {}, {}, []
    for name, entries in job['features'].items():
        mine = [o for o in parts if any(matches(o.name, e) for e in entries)]
        used[name] = sorted(o.name for o in mine)
        measured[name] = feature_depth(mine, start) if mine else None
        framed += mine
    _, near, far = surface(framed or parts)
    pad = max(far.x - near.x, far.z - near.z) * MARGIN
    width, height = far.x - near.x + 2 * pad, far.z - near.z + 2 * pad
    rows = max(1, round(PICTURE_WIDTH * height / width))
    xs = centres(near.x - pad, far.x + pad, PICTURE_WIDTH)
    zs = centres(near.z - pad, far.z + pad, rows)[::-1]              # picture rows run from the top down
    np.save(Path(job['out']) / 'model_y.npy', front_hits(tree, xs, zs, start))
    return {'features': measured, 'parts': used}


def main() -> None:
    job = json.loads(Path(sys.argv[sys.argv.index('--') + 1]).read_text(encoding='utf-8'))
    report = run(job)
    (Path(job['out']) / 'blender_report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print('DEPTH_BLENDER_OK')


if __name__ == '__main__':
    main()
