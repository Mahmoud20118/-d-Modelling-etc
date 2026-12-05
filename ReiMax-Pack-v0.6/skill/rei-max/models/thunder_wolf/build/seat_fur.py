"""Seat the S3 fur on the REAL bare body (the approved S2 export, out/s2v3/model.glb): ray-cast it from five sides and write
one height field per side, in sheet px, with the part each ray hit (so fur only grows on parts that carry fur).
Same idea as models/skull_gorilla/build/seat_mane.py and the Lure a Pet Vault fur kit (tufts ray-cast onto the body).
  python models/thunder_wolf/build/seat_fur.py   -> build/fur_seats.json
Fields (u, v grid -> depth along the ray):
  side  : rays from +dx toward the centre, grid (s, row)       -> dx  (the left side is this field mirrored)
  top   : rays from above heading down, grid (dx, s)           -> row
  under : rays from below heading up, grid (dx, s)             -> row
  front : rays from in front heading back (+s), grid (dx, row) -> s
  back  : rays from behind heading forward, grid (dx, row)     -> s
Normals come from the smoothed depth field (raw hit normals make neighbouring tufts point every which way)."""
import json
import os

import numpy as np
import trimesh
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
GLB = os.path.join(HERE, '..', 'out', 's2v3', 'model.glb')      # the approved bare body, never a furred export
OUT = os.path.join(HERE, 'fur_seats.json')
PX = 0.02                                                     # world units per sheet px (common.at + forma_kit.P)
S_ZERO, GROUND = 263, 388                                     # GLB z = (263 - s) * PX, y = (388 - row) * PX
STEP = 3                                                      # grid spacing, sheet px
SMOOTH = 1.2                                                  # gaussian sigma (cells), normals only
FAR = 2000.0
# name: (u range, v range, ray direction in (dx, s, row)); the origin sits FAR back along the direction
FIELDS = {'side': ((-10, 545), (50, 392), (-1, 0, 0)), 'top': ((-130, 131), (-10, 545), (0, 0, 1)),
          'under': ((-130, 131), (-10, 545), (0, 0, -1)), 'front': ((-130, 131), (50, 392), (0, 1, 0)),
          'back': ((-130, 131), (50, 392), (0, -1, 0))}
UV_AXES = {'side': (1, 2), 'top': (0, 1), 'under': (0, 1), 'front': (0, 2), 'back': (0, 2)}


def load():
    tris, names = [], []
    for g in trimesh.load(GLB).dump():
        v = np.asarray(g.vertices) / PX
        sheet = np.stack([v[:, 0], S_ZERO - v[:, 2], GROUND - v[:, 1]], axis=1)
        tris.append(sheet[np.asarray(g.faces)])
        names += [g.metadata.get('name', '')] * len(g.faces)
    return np.concatenate(tris), np.array(names)


def cast(tris, o, d):
    """Moller-Trumbore against every triangle: (t, index) of the nearest hit, or None"""
    a = tris[:, 0]
    e1, e2 = tris[:, 1] - a, tris[:, 2] - a
    p = np.cross(d, e2)
    det = (e1 * p).sum(1)
    ok = np.abs(det) > 1e-9
    inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
    tv = o - a
    u = (tv * p).sum(1) * inv
    q = np.cross(tv, e1)
    w = (d * q).sum(1) * inv
    t = (e2 * q).sum(1) * inv
    hit = ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 0)
    if not hit.any():
        return None
    k = np.where(hit)[0][np.argmin(t[hit])]
    return float(t[k]), int(k)


def field_of(name: str, tris, names) -> dict:
    (u0, u1), (v0, v1), d = FIELDS[name]
    d = np.array(d, dtype=float)
    axis = int(np.argmax(np.abs(d)))
    sign = float(np.sign(d[axis]))
    ua, va = UV_AXES[name]
    us, vs = list(range(u0, u1, STEP)), list(range(v0, v1, STEP))
    depth = np.full((len(vs), len(us)), np.nan)
    part = [[''] * len(us) for _ in vs]
    for i, v in enumerate(vs):
        for j, u in enumerate(us):
            o = np.zeros(3)
            o[ua], o[va], o[axis] = u, v, -sign * FAR
            hit = cast(tris, o, d)
            if hit:
                depth[i, j] = o[axis] + sign * hit[0]
                part[i][j] = str(names[hit[1]])
    filled = depth[tuple(ndi.distance_transform_edt(np.isnan(depth), return_distances=False, return_indices=True))]
    g_v, g_u = np.gradient(ndi.gaussian_filter(filled, sigma=SMOOTH, mode='nearest'), STEP, STEP)
    normals = []
    for i in range(len(vs)):
        row = []
        for j in range(len(us)):
            n = np.zeros(3)
            n[axis] = -sign                                # outward = back toward the ray origin
            n[ua], n[va] = sign * g_u[i, j], sign * g_v[i, j]
            row.append([round(float(x), 4) for x in n / np.linalg.norm(n)])
        normals.append(row)
    print(f'{name}: {int((~np.isnan(depth)).sum())} hits of {depth.size}')
    return {'u0': u0, 'v0': v0, 'step': STEP, 'nu': len(us), 'nv': len(vs), 'axis': axis, 'uv': [ua, va],
            'depth': [[None if np.isnan(x) else round(float(x), 2) for x in r] for r in depth],
            'normal': normals, 'part': part}


def main() -> None:
    tris, names = load()
    print('triangles', len(tris))
    json.dump({k: field_of(k, tris, names) for k in FIELDS}, open(OUT, 'w'))
    print('wrote', OUT)


if __name__ == '__main__':
    main()
