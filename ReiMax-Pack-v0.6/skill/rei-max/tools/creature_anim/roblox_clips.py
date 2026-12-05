"""Turn <model>_anim.json (tools/creature_anim/roblox_export.py) into Roblox animation files, one KeyframeSequence
.rbxmx per clip, in %USERPROFILE%\\Documents\\RoReiExport (owner standing rule).
  python tools/creature_anim/roblox_clips.py <model> <measured.json>
measured.json: {"root": [x, y, z], "parts": {"<joint>__<part>": [x, y, z], ...}} read from the inserted model in
Studio (MeshPart positions, a handful is enough). The Blender -> Roblox map (one of the 24 axis turns, a scale and a
shift) is fitted to those parts, so no import convention is assumed.

Rig the clips expect (built in Studio): an anchored 'RootPart' at "root" with world-aligned axes; one 'J_<joint>' part
per joint on a Motor6D (Part0 RootPart, C0 = offset to the joint pivot, C1 = identity); every MeshPart welded to its
joint part. Pose for a joint = CF(P)^-1 * D' * CF(P), D' the joint's world delta in Roblox space, P its pivot."""
import itertools
import json
import math
import os
import sys

OUT_DIR = __import__('os').path.join(__import__('os').path.expanduser('~'), 'Documents', 'RoReiExport')
PRIORITY = {'walk': 1}            # Enum.AnimationPriority: Idle 0, Movement 1


def axis_turns() -> list:
    out = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            m = [[0.0] * 3 for _ in range(3)]
            for r, (c, s) in enumerate(zip(perm, signs)):
                m[r][c] = float(s)
            det = (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
                   + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
            if det > 0:
                out.append(m)
    return out


def mv(m, v):
    return [sum(m[r][c] * v[c] for c in range(3)) for r in range(3)]


def mm(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(3)) for c in range(3)] for r in range(3)]


def tr(m):
    return [[m[c][r] for c in range(3)] for r in range(3)]


def fit(pairs: list):
    """best axis turn R, scale s, shift t with roblox = s R blender + t (least squares over the pairs)"""
    best = None
    bc = [sum(p[0][i] for p in pairs) / len(pairs) for i in range(3)]
    rc = [sum(p[1][i] for p in pairs) / len(pairs) for i in range(3)]
    for R in axis_turns():
        a = [mv(R, [b[i] - bc[i] for i in range(3)]) for b, _ in pairs]
        r = [[x[i] - rc[i] for i in range(3)] for _, x in pairs]
        num = sum(ai[i] * ri[i] for ai, ri in zip(a, r) for i in range(3))
        den = sum(ai[i] ** 2 for ai in a for i in range(3))
        s = num / den
        err = sum((s * ai[i] - ri[i]) ** 2 for ai, ri in zip(a, r) for i in range(3))
        if best is None or err < best[0]:
            best = (err, R, s)
    err, R, s = best
    # then the exact turn about Roblox's up axis (Y): the model is turned to face forward from two parts, which
    # leaves a degree or two (2D Procrustes in X-Z)
    a = [mv(R, [b[i] - bc[i] for i in range(3)]) for b, _ in pairs]
    r = [[x[i] - rc[i] for i in range(3)] for _, x in pairs]
    th = math.atan2(sum(ai[2] * ri[0] - ai[0] * ri[2] for ai, ri in zip(a, r)),
                    sum(ai[0] * ri[0] + ai[2] * ri[2] for ai, ri in zip(a, r)))
    Y = [[math.cos(th), 0.0, math.sin(th)], [0.0, 1.0, 0.0], [-math.sin(th), 0.0, math.cos(th)]]
    R = mm(Y, R)
    a = [mv(R, [b[i] - bc[i] for i in range(3)]) for b, _ in pairs]
    s = sum(ai[i] * ri[i] for ai, ri in zip(a, r) for i in range(3)) / sum(ai[i] ** 2 for ai in a for i in range(3))
    err = sum((s * ai[i] - ri[i]) ** 2 for ai, ri in zip(a, r) for i in range(3))
    t = [rc[i] - s * mv(R, bc)[i] for i in range(3)]
    print(f'extra turn about Y {math.degrees(th):.2f} deg')
    return R, s, t, math.sqrt(err / len(pairs))


def quat_mat(w, x, y, z):
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]


def cframe(name: str, pos, rot) -> str:
    vals = ''.join(f'<{k}>{v:.6f}</{k}>' for k, v in zip(('X', 'Y', 'Z'), pos))
    vals += ''.join(f'<R{r}{c}>{rot[r][c]:.6f}</R{r}{c}>' for r in range(3) for c in range(3))
    return f'<CoordinateFrame name="{name}">{vals}</CoordinateFrame>'


def write_clip(path: str, name: str, frames: list, fps: int, joints: list, pivots: dict, R, s, t, priority: int):
    ident = [[1.0 if r == c else 0.0 for c in range(3)] for r in range(3)]
    ref = itertools.count()
    out = ['<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" version="4">',
           f'<Item class="KeyframeSequence" referent="RBX{next(ref)}"><Properties><string name="Name">{name}</string>'
           f'<bool name="Loop">true</bool><token name="Priority">{priority}</token></Properties>']
    for f, pose in enumerate(frames):
        out.append(f'<Item class="Keyframe" referent="RBX{next(ref)}"><Properties><string name="Name">Keyframe</string>'
                   f'<float name="Time">{f / fps:.5f}</float></Properties>')
        out.append(f'<Item class="Pose" referent="RBX{next(ref)}"><Properties><string name="Name">RootPart</string>'
                   f'{cframe("CFrame", (0, 0, 0), ident)}<token name="EasingDirection">0</token>'
                   f'<token name="EasingStyle">0</token><float name="Weight">0</float></Properties>')
        for j in joints:
            lx, ly, lz, qw, qx, qy, qz = pose[j]
            Rd = quat_mat(qw, qx, qy, qz)
            R2 = mm(mm(R, Rd), tr(R))                        # D' = M D M^-1
            sRt = [s * v for v in mv(R, [lx, ly, lz])]
            t2 = [-v for v in mv(R2, t)]
            t2 = [t2[i] + sRt[i] + t[i] for i in range(3)]
            P = pivots[j]
            pos = [v + t2[i] - P[i] for i, v in enumerate(mv(R2, P))]   # CF(P)^-1 D' CF(P)
            out.append(f'<Item class="Pose" referent="RBX{next(ref)}"><Properties><string name="Name">J_{j}</string>'
                       f'{cframe("CFrame", pos, R2)}<token name="EasingDirection">0</token>'
                       f'<token name="EasingStyle">0</token><float name="Weight">1</float></Properties></Item>')
        out.append('</Item></Item>')
    out.append('</Item></roblox>')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(''.join(out))


def main() -> None:
    model, measured = sys.argv[1], json.load(open(sys.argv[2], encoding='utf-8'))
    data = json.load(open(os.path.join(OUT_DIR, model + '_anim.json'), encoding='utf-8'))
    pairs = [(data['centres'][n], p) for n, p in measured['parts'].items() if n in data['centres']]
    R, s, t, rms = fit(pairs)
    print(f'fit: {len(pairs)} parts, scale {s:.4f}, rms {rms:.4f} studs, turn {R}')
    pivots = {j: [s * v + t[i] for i, v in enumerate(mv(R, p))] for j, p in data['pivots'].items()}
    joints = sorted(pivots)
    rig = {'root': measured['root'], 'pivots': pivots, 'scale': s}
    with open(os.path.join(OUT_DIR, model + '_rig.json'), 'w', encoding='utf-8') as fh:
        json.dump(rig, fh)
    for name, clip in data['clips'].items():
        path = os.path.join(OUT_DIR, f'{model}_{name}.rbxmx')
        write_clip(path, name, clip['frames'], data['fps'], joints, pivots, R, s, t, PRIORITY.get(name, 0))
        print(name, len(clip['frames']), 'keys', round(os.path.getsize(path) / 1e6, 2), 'MB')


if __name__ == '__main__':
    main()
