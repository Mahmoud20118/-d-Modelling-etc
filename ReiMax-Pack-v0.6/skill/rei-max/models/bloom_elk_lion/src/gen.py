"""Generates ../build_0N_*.js for the Bloom Elk-Lion Forma port.
Run from this folder:  python -I extract_leaves.py ; python -I dump_calls.py ; python -I gen.py
  dump_calls.py  replays the OLD Blender scripts (elk_body.py, elk_head.py, retry 1, 29 Nov 18:40) against a stub kit and records every
                 hull / block / tube / loft call with its exact sheet numbers (x px from centre, u = side-view column, row).
  extract_leaves.py reads the final old GLB (out/final, 29 Nov 18:37) and keeps the 8 seated points of every leaf; the old build seated
                 them with Blender ray-casts (elk_cover.py / elk_ruff.py), which Forma cannot do, so the GLB result is reused as data.
Nothing here is retyped by eye."""
import json, os, re

HELPERS = r'''
const f = (n) => Number(n).toFixed(4);
const hex = (h) => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const COL = %COL%;
const U = 0.02;                                   // world = sheet px * 0.02 (same scale as the Jungle Spirit port)
const W = (x, u, r) => [x * U, (u - 700) * U, (666 - r) * U];   // sheet (x from centre line, u side column, row; ground 666) -> Forma (Z up, faces -Y)
const P3 = (p) => `(${f(p[0])},${f(p[1])},${f(p[2])})`;
const H = (pts) => `hull([${pts.map(P3).join(',')}])`;
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = (a) => Math.hypot(...a), nrm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, add3 = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const PRE = { body: 'body_', head: 'head_', leg: 'leg_', tail: 'tail_', mane: 'mane_', antler: 'antler_', glyph: 'glyph_', moss: 'moss_' };
const parts = [];
const add = (name, expr, c) => parts.push([name, `${expr} | color(${hex(COL[c]).map(f).join(',')}) | flat()`]);
const mx = (p) => [-p[0], p[1], p[2]];
const ring = (p, t, n, r, N) => { const b = cross(t, n); const o = []; for (let k = 0; k < N; k++) { const th = (k + .5) * 2 * Math.PI / N; o.push(add3(p, add3(mul(n, r * Math.cos(th)), mul(b, r * Math.sin(th))))); } return o; };
const tubeExpr = (path, N) => { const pts = path.map(([c, r]) => [W(...c), r * U]); const rings = []; let n = null; for (let i = 0; i < pts.length; i++) { const t = nrm(sub(pts[Math.min(i + 1, pts.length - 1)][0], pts[Math.max(i - 1, 0)][0])); n = n ? nrm(sub(n, mul(t, dot(n, t)))) : nrm(cross(t, Math.abs(t[2]) < .9 ? [0, 0, 1] : [1, 0, 0])); rings.push(ring(pts[i][0], t, n, pts[i][1], N)); } return `skin([${rings.map(rg => '[' + rg.map(P3).join(',') + ']').join(',')}])`; };
// replay one recorded call of the old Blender build: k = hull | block (right half, mirrored in) | tube | loft; both = also the mirrored copy
const play = (c) => { const nm = PRE[c.g] + c.name;
  if (c.k === 'hull') { const r = c.pts.map(p => W(...p)); if (c.both) { add(nm + ' R', H(r), c.c); add(nm + ' L', H(r.map(mx)), c.c); } else add(nm, H(r), c.c); }
  else if (c.k === 'block') { const full = c.pts.concat(c.pts.filter(p => p[0]).map(p => [-p[0], p[1], p[2]])); add(nm, H(full.map(p => W(...p))), c.c); }
  else if (c.k === 'tube') add(nm, tubeExpr(c.path, c.sides), c.c);
  else if (c.k === 'loft') add(nm, `skin([${c.rings.map(rg => '[' + rg.map(p => P3(W(...p))).join(',') + ']').join(',')}])`, c.c); };
// one leaf = hull of the 8 seated points the old build gave it (root, tip, 2 base shoulders, 2 widest corners, raised rib, underside); points are Forma world x100
const leaf = ([name, c, q]) => { const pts = []; for (let i = 0; i < q.length; i += 3) pts.push([q[i] / 100, q[i + 1] / 100, q[i + 2] / 100]); add(name, H(pts), c); };
const errs = []; const ev = async (n, e) => { try { await forma.eval(`${n.replace(/[^A-Za-z0-9_]/g, '_')} = ${e}`); } catch (x) { errs.push(n + ': ' + String(x.message).slice(0, 90)); } };
const finish = async () => { for (const [n, e] of parts) await ev(n, e); return { parts: parts.length, errs, tris: String(await forma.inspect('tris')).split('\n')[0] }; };
'''

COLS = {  # elk_common.py kit.COLOURS.update (retry 1)
    'core': '5a3518', 'mane_core': '8a4f1a', 'bark': '7a4a24', 'bark_d': '5e381a', 'bark_l': '93602f',
    'mane_d': 'f6c24a', 'mane_a': 'eea232', 'mane_c': 'de8a26', 'mane_ds': 'e2a83a', 'mane_as': 'd68a22',
    'mane_cs': 'c4741c', 'mane_base': 'a8601c', 'cream': 'f0e0b2', 'cream_s': 'dcc594', 'cream_b': 'c9ad7a',
    'leaf': '93c23c', 'leaf_d': '6c9a2c', 'moss': '58762a', 'leaf_l': 'aad64a', 'glyph': '63e039',
    'glyph_d': '2f8f22', 'wood_d': '4e2e16', 'wood': '7a4a26', 'wood_l': '9a6434', 'antler': '6e4122',
    'eye_c': '5df03a', 'nose': '3e271a', 'claw': 'efe2bc', 'claw_s': 'd8c79c', 'face': 'b4793c',
    'face_l': 'c99248', 'face_d': '8c5a2a', 'brow': '6a4220', 'ear_in': 'e6cc92', 'mouth': '2a1a10',
    'socket': '3a2414', 'belly': 'd9c08a'}

HEAD = {
    1: ['Bloom Elk-Lion in Forma, script 1 of 4: torso masses, belly, mane core, bib core, legs, paws, toes, tail stem + tuft core, shoulder glyphs.',
        'SOURCE: Documents/Creatures/Bloom Elk-Lion/ retry 1 (29 Nov 18:40): elk_body.py via model.py. Numbers are replayed from the old script by src/dump_calls.py (sheet px: x from centre line, u side column, row; ground 666), never retyped.',
        'RUN ORDER: 01 (resets the scene), 02 head+antlers, 03 mane leaves, 04 other leaves. Each file is one forma_code call.',
        'RESULT (2026-12-03, all 4 scripts): 439 parts, 0 errors, 6,158 triangles (about 5,900 after hidden-face removal; budget 7,000). Not owner-reviewed.',
        'KNOWN GAPS: old kit.facet() bark facets not ported (torso masses are flat slabs); no thigh moss patch or flank plates beyond the traced ones; mane still thinner than the sheet; see STATUS.md.'],
    2: ['Bloom Elk-Lion in Forma, script 2 of 4: head (skull, brow, eyes, muzzle, jaw, cheeks, ears) and branch antlers with moss wraps.',
        'SOURCE: elk_head.py (retry 1) replayed by src/dump_calls.py. Appends to the scene built by script 1.',
        'KNOWN GAPS: beard and antler leaves are in script 4 (traced leaves from the old GLB).'],
    3: ['Bloom Elk-Lion in Forma, script 3 of 4: golden mane leaves (ruff rings, neck rows, front/side/back traced plates), cream bib leaves, tail tuft leaves.',
        'SOURCE: final old GLB (out/final, 29 Nov 18:37), the leaves the old build seated by Blender ray-casts from petals.json + elk_ruff.py. Each leaf is the hull of its 8 seated points (src/extract_leaves.py).',
        'Leaf colour = the lit tone of the old 3-tone leaf. BY-EYE FIX: leaves are widened x1.45 across and x1.1 along (WIDEN_MANE in src/gen.py) because the old leaves read as thin shards. Appends to scenes of scripts 1 and 2.'],
    4: ['Bloom Elk-Lion in Forma, script 4 of 4: bark plates, moss mantle, leg cuffs, beard, antler leaves.',
        'SOURCE: same as script 3 (final old GLB leaves). Appends to scenes of scripts 1 to 3.'],
}


def head(n):
    return '\n'.join('// ' + l for l in HEAD[n]) + '\n'


def helpers():
    return HELPERS.replace('%COL%', json.dumps(COLS))


calls = json.load(open('calls.json'))
nodes = json.load(open('nodes.json'))
S1 = {'body', 'mane', 'leg', 'tail', 'glyph'}
c1 = [c for c in calls if c['g'] in S1]
c2 = [c for c in calls if c['g'] not in S1]


def rnd(c):
    return round(c, 2)


def pack(call):
    c = dict(call)
    if 'pts' in c:
        c['pts'] = [[rnd(v) for v in p] for p in c['pts']]
    if 'rings' in c:
        c['rings'] = [[[rnd(v) for v in p] for p in r] for r in c['rings']]
    if 'path' in c:
        k = ANTLER_THICK if c['g'] == 'antler' else 1.0     # by-eye fix: the sheet's branches are thicker
        c['path'] = [[[rnd(v) for v in p], round(r * k, 1)] for p, r in c['path']]
    return c


WIDEN_MANE, LONGEN_MANE, WIDEN_COVER, ANTLER_THICK = 1.45, 1.1, 1.2, 1.35


def widen(pts, kw, ka):
    """scale a leaf about its centre: kw across its axis (width and thickness), ka along it (axis = longest pair)"""
    c = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    best = max(((a, b) for a in pts for b in pts), key=lambda ab: sum((ab[0][i] - ab[1][i]) ** 2 for i in range(3)))
    ax = [best[1][i] - best[0][i] for i in range(3)]
    L = sum(v * v for v in ax) ** .5 or 1
    ax = [v / L for v in ax]
    out = []
    for p in pts:
        d = [p[i] - c[i] for i in range(3)]
        t = sum(d[i] * ax[i] for i in range(3))
        out.append([c[i] + ax[i] * t * ka + (d[i] - ax[i] * t) * kw for i in range(3)])
    return out


LEAFRE = re.compile(r'^(side|front|back)-|^ruff|^mane row|^mantle|^cuff|^beard|^antler (moss )?leaf')
leaves = []
for n in nodes:
    if not LEAFRE.match(n['name']) or len(n['pts']) < 4:
        continue
    lit = (n['cols'][1] if len(n['cols']) > 1 else n['cols'][0])[0]
    nm = n['name']
    cu = sum(p[1] for p in n['pts']) / len(n['pts'])
    if nm.startswith('beard'):
        pre, grp = 'head_', 4
    elif nm.startswith('antler'):
        pre, grp = 'antler_', 4
    elif nm.startswith('cuff'):
        pre, grp = 'leg_', 4
    elif lit.startswith('mane') or lit.startswith('cream'):
        pre, grp = ('tail_' if cu > 800 else 'mane_'), 3
    elif lit.startswith('bark'):
        pre, grp = 'plate_', 4
    else:
        pre, grp = 'moss_', 4
    # by-eye fix against the sheet: the old leaves read as thin shards, the sheet's leaves are broad and overlap
    kw, ka = (WIDEN_MANE, LONGEN_MANE) if grp == 3 else (WIDEN_COVER, 1.0)
    n['pts'] = widen(n['pts'], kw, ka)
    q = []
    for p in n['pts']:
        q += [round(p[0] * 2), round((p[1] - 700) * 2), round((666 - p[2]) * 2)]
    leaves.append((grp, [pre + nm, lit, q]))


def body_script(n, cl):
    return head(n) + ('await forma.reset();\n' if n == 1 else '') + helpers() + \
        'const CALLS = ' + json.dumps([pack(c) for c in cl], separators=(',', ':')) + ';\nCALLS.forEach(play);\n' + \
        'return await finish();\n'


def leaf_script(n, ls):
    data = ',\n'.join(json.dumps(x, separators=(',', ':')) for x in ls)
    return head(n) + helpers() + 'const LEAVES = [\n' + data + '\n];\nLEAVES.forEach(leaf);\nreturn await finish();\n'


out = '..'
for fn, txt in (('build_01_body.js', body_script(1, c1)), ('build_02_head.js', body_script(2, c2)),
                ('build_03_mane_leaves.js', leaf_script(3, [x for g, x in leaves if g == 3])),
                ('build_04_cover_leaves.js', leaf_script(4, [x for g, x in leaves if g == 4]))):
    open(os.path.join(out, fn), 'w', encoding='utf-8').write(txt)
print({k: len([1 for g, _ in leaves if g == k]) for k in (3, 4)}, len(c1), len(c2))
