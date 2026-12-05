"""Seat the mane on the REAL body: ray-cast the exported body (out/s2/model.glb) from behind and write the surface as a
height field (s, normal) on a (dx, row) grid, in sheet px. Same idea as the Lure a Pet Vault fur kit ('tufts ray-cast onto
the body parts'). Run: python build/seat_mane.py   -> build/mane_seats.json"""
import json
import sys

import numpy as np
import trimesh

PX, S0, GROUND = 0.02, 590, 509
GLB = sys.argv[1] if len(sys.argv) > 1 else 'out/s2/model.glb'
DX = list(range(-140, 141, 6))
ROWS = list(range(186, 446, 6))


def to_sheet(v):
    """glTF (Y up, front +Z) -> sheet px (dx, s, row)"""
    return np.stack([v[:, 0] / PX, -v[:, 2] / PX + S0, GROUND - v[:, 1] / PX], axis=1)


def load_tris():
    scene = trimesh.load(GLB)
    tris = []
    for g in scene.dump():
        name = getattr(g, 'metadata', {}).get('name', '')
        if name.startswith('head_') or '_toe' in name or 'heel' in name or 'chest_slab' in name:
            pass
        v = to_sheet(np.asarray(g.vertices))
        tris.append(v[np.asarray(g.faces)])
    return np.concatenate(tris)


def cast(tris, dx, row):
    """first hit of a ray from far behind (s=1200) heading toward the front (-s)"""
    o = np.array([dx, 1200.0, row]); d = np.array([0.0, -1.0, 0.0])
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    e1, e2 = b - a, c - a
    p = np.cross(d, e2)
    det = (e1 * p).sum(1)
    ok = np.abs(det) > 1e-9
    inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
    t_vec = o - a
    u = (t_vec * p).sum(1) * inv
    q = np.cross(t_vec, e1)
    v = (d * q).sum(1) * inv
    t = (e2 * q).sum(1) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
    if not hit.any():
        return None
    k = np.where(hit)[0][np.argmin(t[hit])]
    n = np.cross(e1[k], e2[k]); n = n / (np.linalg.norm(n) or 1)
    if n[1] < 0:
        n = -n
    return float(o[1] - t[k]), [float(x) for x in n]


if __name__ == '__main__':
    tris = load_tris()
    print('triangles', len(tris), 'sheet bounds', tris.reshape(-1, 3).min(0).round(0), tris.reshape(-1, 3).max(0).round(0))
    grid = {}
    for r in ROWS:
        for x in DX:
            hit = cast(tris, x, r)
            if hit:
                grid[f'{x},{r}'] = hit
    print('raw seats', len(grid), 'of', len(DX) * len(ROWS))
    # smooth: fill misses with the nearest hit, blur, and take the normals from the smoothed height field (clean lift directions)
    from scipy import ndimage as ndi
    S = np.full((len(ROWS), len(DX)), np.nan)
    for i, r in enumerate(ROWS):
        for j, x in enumerate(DX):
            if f'{x},{r}' in grid:
                S[i, j] = grid[f'{x},{r}'][0]
    bad = np.isnan(S)
    idx = ndi.distance_transform_edt(bad, return_distances=False, return_indices=True)
    S = S[tuple(idx)]
    S = ndi.gaussian_filter(S, sigma=2.0, mode='nearest')
    step = DX[1] - DX[0]
    dS_drow, dS_ddx = np.gradient(S, step, step)
    smooth = {}
    for i, r in enumerate(ROWS):
        for j, x in enumerate(DX):
            n = np.array([-dS_ddx[i, j], 1.0, -dS_drow[i, j]]); n = n / np.linalg.norm(n)
            smooth[f'{x},{r}'] = [float(S[i, j]), [float(v) for v in n]]
    json.dump({'dx': DX, 'rows': ROWS, 'grid': smooth}, open('build/mane_seats.json', 'w'))
    print('smoothed seats', len(smooth))
