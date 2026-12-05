"""forma_kit: the owner's Blender faceted-creature-kit API, answered by Forma instead of Blender.

Pure standard library. A creature script written in the kit style (at(), hull, skin, shard, leaf, rail, tube,
cut, mass/pair, named colours, groups) does `import kit` under Blender, or this module without it. Every call
collects a part; the part list becomes one Forma JS file (hull / skin solids, one flat colour each), which a
headless forma-mcp builds and renders. Nothing here touches Blender.

Run:  python -I tools/forma_kit.py models/saber_head/saber_head.py [--out DIR] [--no-render]
Points are (x, u, v) kit pixels exactly as in kit.py: x = sideways from the centre line, u = side-view column,
v = image row (ground 995, grows downward), 100 px = 1 unit, creature faces -Y, Z up.
"""
import math
import os
import re
import os
import runpy
import shutil
import subprocess
import sys

IS_FORMA = True
PX = 0.01
FLAT = .5                  # px of thickness given to a hull whose points all lie in one plane
NODE = shutil.which('node') or r'C:\Program Files\nodejs\node.exe'
FORMA_BIN = os.environ.get('FORMA_MCP_BIN') or os.path.join(os.path.expanduser('~'), 'ReiMax', 'forma', 'bin', 'forma-mcp.exe')
RUN_TIMEOUT = 300          # seconds for one headless build + three exports

COLOURS = {
    'orange': 'd95e16', 'orange_light': 'ec7c22', 'orange_dark': 'a23e0e', 'orange_deep': 'bf4d11',
    'black': '29232a', 'charcoal': '423a44', 'cream': 'e9ddc6', 'stone': 'c4bbac',
    'gold': 'd09f33', 'gold_dark': '8f661b', 'slate': '5b5f76', 'red': '8d1d2d',
    'red_dark': '4b0e18', 'void': '120d10', 'cyan': '16cdbd', 'gem_light': '8ff5e6',
    'ivory': 'f7eedb', 'fur_pale': 'd3c8b6', 'fur_grey': '9d9388',
}
GLOWING = {'cyan': .62, 'gem_light': .9}      # kept for API parity; Forma draws flat colour, no emission
PROFILE = ((1, 0), (0, 1), (-1, 0), (0, -.75))
_SPACE = {'sx': 1.0, 'su': 1.0, 'sv': 1.0, 'du': 0.0, 'dv': 0.0, 'push': 0.0}
STUD_STRENGTH = 0.0
STUD_PITCH = 0.0           # >0: flat stud texture (Forma studs(), world units per stud, GLB only; style-studs.md)

PARTS = []                                    # every Part built so far, in order
_USED = {}


# ---------------------------------------------------------------- tiny vector helpers (tuples)
def _sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def _add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def _mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def _dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def _cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def _len(a): return math.sqrt(_dot(a, a))
def _lerp(a, b, t): return _add(a, _mul(_sub(b, a), t))


def _norm(a):
    n = _len(a)
    return (0.0, 0.0, 0.0) if n < 1e-12 else _mul(a, 1 / n)


def space(sx=1.0, su=1.0, sv=1.0, du=0.0, dv=0.0, push=0.0):
    _SPACE.update(sx=sx, su=su, sv=sv, du=du, dv=dv, push=push)


def P(x, u, v):
    """kit pixels -> Forma world (X sideways, Y along -nose, Z up)"""
    s = _SPACE
    if abs(x) > 1:
        x += s['push'] * math.copysign(1, x)
    u = 720 + (u - 720) * s['su'] + s['du']
    v = 995 + (v - 995) * s['sv'] + s['dv']
    return (x * s['sx'] * PX, (u - 700) * PX, (995 - v) * PX)


def gray_stage(overrides=None):
    for name, value in list(COLOURS.items()):
        r, g, b = bytes.fromhex(value.lstrip('#'))
        tone = min(235, int(48 + .75 * (.2126 * r + .7152 * g + .0722 * b)))
        COLOURS[name] = f'{tone:02x}' * 3
    COLOURS.update(overrides or {})
    GLOWING.clear()


def _hex(name):
    value = COLOURS.get(name, name).lstrip('#')
    if len(value) != 6 or any(c not in '0123456789abcdefABCDEF' for c in value):
        raise ValueError(f'unknown colour {name!r}: add it to kit.COLOURS as six hex digits, or pass a hex code')
    return value


def material(name):
    return _hex(name)


# ---------------------------------------------------------------- parts
class Part:
    """one Forma solid: a base expression, optional boolean pockets, one flat colour"""

    def __init__(self, name, base, colour, group):
        self.base, self.colour, self.group, self.cuts = base, colour, group, []
        slug = re.sub(r'[^A-Za-z0-9]+', '_', re.sub(r'^[0-9 ]+', '', group)).strip('_') or 'part'
        full = re.sub(r'[^A-Za-z0-9_]+', '_', f'{slug}_{name}').strip('_')
        _USED[full] = _USED.get(full, 0) + 1
        self.name = full if _USED[full] == 1 else f'{full}_{_USED[full]}'
        PARTS.append(self)

    def expr(self):
        r, g, b = (int(_hex(self.colour)[i:i + 2], 16) / 255 for i in (0, 2, 4))
        text = self.base + ''.join(f' | cut({c})' for c in self.cuts)
        studs = f' | studs({STUD_PITCH:.4f})' if STUD_PITCH > 0 else ''
        return f'{text} | color({r:.4f},{g:.4f},{b:.4f}) | flat(){studs}'


def _sides(both):
    return ((1, ' R'), (-1, ' L')) if both else ((1, ''),)


def _f(n):
    return f'{n:.4f}'


def _p3(p):
    return f'({_f(p[0])},{_f(p[1])},{_f(p[2])})'


def _hull_expr(points):
    """hull([...]) text; a set of points all in one plane becomes a thin slab (as kit.hull does)"""
    pts = []
    for p in points:                                          # drop duplicates, Forma would anyway
        if not any(_len(_sub(p, q)) < 1e-6 for q in pts):
            pts.append(p)
    p0 = pts[0]
    p1 = max(pts, key=lambda p: _len(_sub(p, p0)))
    if _len(_sub(p1, p0)) < 1e-6:
        raise ValueError('hull points lie on one spot')
    d = _norm(_sub(p1, p0))
    p2 = max(pts, key=lambda p: _len(_cross(d, _sub(p, p0))))
    n = _norm(_cross(d, _sub(p2, p0)))
    if _len(n) < 1e-9:
        raise ValueError('hull points lie on one line')
    if max(abs(_dot(n, _sub(p, p0))) for p in pts) < 1e-5:
        lift = _mul(n, FLAT * PX)
        pts = [_add(p, _mul(lift, s)) for p in pts for s in (1, -1)]
    return 'hull([' + ','.join(_p3(p) for p in pts) + '])'


def _skin_expr(rings):
    return 'skin([' + ','.join('[' + ','.join(_p3(p) for p in ring) + ']' for ring in rings) + '])'


def hull(name, pts, colour, group, both=False):
    made = []
    for sign, tag in _sides(both):
        made.append(Part(name + tag, _hull_expr([P(sign * x, u, v) for x, u, v in pts]), colour, group))
    return made


def block(name, pts, colour, group):
    full = list(pts) + [(-x, u, v) for x, u, v in pts if x]
    return hull(name, full, colour, group)[0]


def skin(name, rings, colour_of, group, both=False, split=True):
    """one closed Forma skin through equal-length rings. Forma gives one flat colour per part, so a skin whose
    faces ask for several colours takes the most common one (the Blender kit paints per face)."""
    made = []
    votes = {}
    for i in range(len(rings) - 1):
        for k in range(len(rings[0])):
            c = colour_of(i, k)
            votes[c] = votes.get(c, 0) + 1
    colour = max(votes, key=votes.get)
    for sign, tag in _sides(both):
        pr = [[P(sign * x, u, v) for x, u, v in ring] for ring in rings]
        made.append(Part(name + tag, _skin_expr(pr), colour, group))
    return made


def loft(name, rings, colour, group, both=False):
    return skin(name, rings, lambda band, side: colour, group, both=both, split=False)


def union(name, objects):
    return objects[0]                       # Forma keeps parts separate (one closed solid per readable form)


def oct_u(u, v_top, v_bot, half, cham, cx=0):
    c = cham
    return [(cx - half + c, u, v_top), (cx + half - c, u, v_top), (cx + half, u, v_top + c),
            (cx + half, u, v_bot - c), (cx + half - c, u, v_bot), (cx - half + c, u, v_bot),
            (cx - half, u, v_bot - c), (cx - half, u, v_top + c)]


def oct_v(v, cx, cu, hx, hu, cham=.38):
    a, b = hx * cham, hu * cham
    return [(cx - hx + a, cu - hu, v), (cx + hx - a, cu - hu, v), (cx + hx, cu - hu + b, v),
            (cx + hx, cu + hu - b, v), (cx + hx - a, cu + hu, v), (cx - hx + a, cu + hu, v),
            (cx - hx, cu + hu - b, v), (cx - hx, cu - hu + b, v)]


def _frame(axis, normal):
    side = _cross(axis, normal)
    if _len(side) < 1e-6:
        side = _cross(axis, (0, 1, 0))
    if _len(side) < 1e-6:
        side = _cross(axis, (1, 0, 0))
    side = _norm(side)
    return side, _norm(_cross(side, axis))


def _broad(root, normal, sign):
    if normal is not None:
        return (sign * normal[0], normal[1], normal[2])
    outward = abs(root[0]) > .25
    return (root[0] if outward else 0, 0, 0 if outward else 1)


def _lock_hull(centres, widths, tip, broad, width, thick):
    """the kit's four-sided lock: rings of the ridged profile along the centres, then the tip"""
    w, h = width * PX / 2, thick * PX / 2
    pts = [tip]
    for (c, axis), k in zip(centres, widths):
        side, n = _frame(axis, broad)
        for sx, ny in PROFILE:
            pts.append(_add(c, _add(_mul(side, sx * w * k), _mul(n, ny * h * k))))
    return _hull_expr(pts)


def shard(name, base, tip, width, thick, colour, group, normal=None, both=False, belly=.32):
    made = []
    for sign, tag in _sides(both):
        b = P(sign * base[0], base[1], base[2])
        t = P(sign * tip[0], tip[1], tip[2])
        axis = _norm(_sub(t, b))
        centres = [(b, axis), (_lerp(b, t, belly), axis)]
        made.append(Part(name + tag, _lock_hull(centres, (.55, 1.0), t, _broad(b, normal, sign), width, thick),
                         colour, group))
    return made


def leaf(name, root, tip, width, colour, group, normal=None, both=False, thick=.13, widest=.45):
    """the kit's plain leaf: a closed diamond of four triangles"""
    made = []
    for sign, tag in _sides(both):
        a = P(sign * root[0], root[1], root[2])
        b = P(sign * tip[0], tip[1], tip[2])
        axis = _sub(b, a)
        length = _len(axis)
        side, out = _frame(_norm(axis), _broad(a, normal, sign))
        middle = _sub(_lerp(a, b, widest), _mul(out, length * thick))
        half = _mul(side, width * PX / 2)
        expr = _hull_expr([a, b, _add(middle, half), _sub(middle, half)])
        made.append(Part(name + tag, expr, colour, group))
    return made


# saw-toothed edge: (share of the length, share of the half width); each notch points toward the tip
EDGES = {1: ((.40, 1.0), (.46, .66), (.72, .66)),
         2: ((.12, .52), (.42, 1.0), (.47, .68), (.70, .78), (.74, .46))}
RIB, KEEL, FALL, ARCH = (.17, .13), .15, .05, .07


def leaf3(name, root, tip, width, tones, group, core=None, normal=None, both=False, teeth=1, droop=0.0, lift=.08):
    """Forma's version of the notched, three-tone leaf of spirit_common.leaf (root/tip in kit pixels).

    Two skin wedges share a raised midrib: one per half, tones[0] and tones[1], each with a saw-toothed edge.
    tones[2] (the underside) has no part of its own: Forma keeps one colour per solid. Costs about 36 triangles.
    """
    made = []
    for sign, tag in _sides(both):
        a, b = P(sign * root[0], root[1], root[2]), P(sign * tip[0], tip[1], tip[2])
        axis = _sub(b, a)
        length = _len(axis)
        if normal:
            face = (sign * normal[0], normal[1], normal[2])
        elif core is not None:
            face = _sub(_lerp(a, b, .5), P(sign * core[0], core[1], core[2]))
        else:
            face = (0, 0, 1)
        face = _sub(face, _mul(axis, _dot(face, axis) / length ** 2))
        if _len(face) < 1e-4:
            face = _sub((0, 0, 1), _mul(axis, axis[2] / length ** 2))
        face = _norm(face)
        side = _norm(_cross(axis, face))
        wide = width * PX

        def spine(t, a=a, axis=axis, face=face, length=length):
            bow = ARCH * math.sin(math.pi * t) + lift * max(0, (t - .55) / .45) ** 2
            p = _add(_add(a, _mul(axis, t)), _mul(face, length * bow))
            return (p[0], p[1], p[2] - droop * length * math.sin(math.pi * t))

        def rib_up(t, wide=wide):
            return wide * (RIB[0] if t < .5 else RIB[1]) * min(1.0, t / .3) * min(1.0, (1 - t) / .34)

        for k, colour in ((1, tones[0]), (-1, tones[1])):
            rings = [[spine(0)]]
            for t, share in EDGES[teeth]:
                c = spine(t)
                rings.append([_add(c, _mul(face, rib_up(t))),
                              _sub(_add(c, _mul(side, k * share * wide / 2)), _mul(face, wide * FALL)),
                              _sub(c, _mul(face, wide * KEEL))])
            rings.append([spine(1)])
            made.append(Part(f'{name}{tag} {"a" if k > 0 else "b"}', _skin_expr(rings), colour, group))
    return made


def tube(name, path, colour, group, sides=6, both=False):
    made = []
    for sign, tag in _sides(both):
        pts = [P(sign * p[0], p[1], p[2]) for p, _ in path]
        rings = []
        for i, (c, (_, r)) in enumerate(zip(pts, path)):
            axis = _norm(_sub(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)]))
            s, n = _frame(axis, (1, 0, 0))
            rings.append([_add(c, _mul(_add(_mul(s, math.cos(a)), _mul(n, math.sin(a))), r * PX))
                          for a in (math.tau * (k + .5) / sides for k in range(sides))])
        made.append(Part(name + tag, _skin_expr(rings), colour, group))
    return made


def plate(name, outline, offset, colour, group, both=False, bevel=.18, chamfer=True):
    made = []
    for sign, tag in _sides(both):
        base = [P(sign * x, u, v) for x, u, v in outline]
        step = _sub(P(sign * offset[0], offset[1], offset[2]), P(0, 0, 0))
        if abs(offset[0]) > 1:
            step = (sign * offset[0] * _SPACE['sx'] * PX, step[1], step[2])
        centre = _mul(tuple(sum(p[i] for p in base) for i in range(3)), 1 / len(base))
        rings = [base]
        if chamfer:
            rings.append([_add(p, _mul(step, .6)) for p in base])
        rings.append([_add(_lerp(p, centre, bevel), step) for p in base])
        made.append(Part(name + tag, _skin_expr(rings), colour, group))
    return made


def rail(name, path, half_h, half_t, colour, group, both=False, closed=False):
    """chunky square-section strip; Forma gets one hull per segment so sharp bends cannot fold the solid"""
    made = []
    for sign, tag in _sides(both):
        pts = [P(sign * x, u, v) for x, u, v in path]
        n = len(pts)
        loops, carried = [], None
        for i, c in enumerate(pts):
            before = pts[i - 1] if closed or i else c
            after = pts[(i + 1) % n] if closed or i < n - 1 else c
            tangent = _norm(_add(_norm(_sub(c, before)), _norm(_sub(after, c))))
            up = (0, 0, 1) if abs(tangent[2]) < .85 else (0, 1, 0)
            up = _norm(_sub(up, _mul(tangent, _dot(tangent, up))))
            if carried is not None:
                expected = _norm(_sub(carried, _mul(tangent, _dot(tangent, carried))))
                if _len(expected) > .5 and _dot(up, expected) < .7:
                    up = expected if _dot(up, expected) > -.2 else _mul(up, -1)
            carried = up
            side = _norm(_cross(tangent, up))
            loops.append([_add(c, _mul(_add(_mul(up, a * half_h), _mul(side, b * half_t)), PX))
                          for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))])
        count = n if closed else n - 1
        for i in range(count):
            nxt = loops[(i + 1) % n]
            made.append(Part(f'{name}{tag} {i}', _hull_expr(loops[i] + nxt), colour, group))
    return made


def gem(name, x, u, v, half_x, half_v, depth, colour, group, both=False):
    return hull(name, [(x, u, v - half_v), (x + half_x, u, v), (x, u, v + half_v), (x - half_x, u, v),
                       (x, u - depth, v), (x, u + depth, v)], colour, group, both=both)


def cut(obj, pts, colour='void'):
    """boolean pocket: Forma subtracts the hull of pts from the part (inner walls keep the part's colour)"""
    target = obj[0] if isinstance(obj, (list, tuple)) else obj
    target.cuts.append(_hull_expr([P(x, u, v) for x, u, v in pts]))


def flow(name, base, tip, width, thick, colour, group, normal=None, both=False, droop=.22, lift=.05,
         flick=.2, rings=3):
    """fur lock: here a plain shard bent by the droop (one hull); Forma keeps it convex"""
    bx, bu, bv = base
    tx, tu, tv = tip
    reach = math.hypot(tu - bu, tx - bx)
    mid = ((bx + tx) / 2, (bu + tu) / 2, (bv + tv) / 2 + droop * reach * .5 - lift * reach)
    made = []
    for sign, tag in _sides(both):
        pts = [P(sign * bx, bu, bv), P(sign * mid[0], mid[1], mid[2]), P(sign * tx, tu, tv)]
        centres = [(pts[0], _norm(_sub(pts[1], pts[0]))), (pts[1], _norm(_sub(pts[2], pts[0])))]
        made.append(Part(name + tag, _lock_hull(centres, (.7, 1.0), pts[2], _broad(pts[0], normal, sign), width,
                                               thick), colour, group))
    return made


# Blender-only steps: nothing to do for Forma (it removes hidden faces itself and takes studs later)
def facet(obj, depth=.13, min_area=.045): return None
def cull_hidden(objects): return 0
def clean_up(flat=2.0): return None
def stud_uvs(): return None
def on_surface(*args, **kwargs): raise NotImplementedError('on_surface needs Blender geometry')


# ---------------------------------------------------------------- Forma JS + runner
HEADER = """// Generated by tools/forma_kit.py from {script}. Self-contained: paste into ONE forma_code call, or run headless.
// Frame: Forma world, Z up, creature faces -Y. {n} parts. Do not edit; edit the Python script and rebuild.
await forma.reset();
const PARTS = [
"""
FOOTER = """];
const errs = [];
for (const [n, e] of PARTS) { try { await forma.eval(`${n} = ${e}`); } catch (x) { errs.push(n + ': ' + String(x.message).slice(0, 120)); } }
return { parts: PARTS.length, errs, tris: String(await forma.inspect('tris')).split('\\n').slice(0, 3).join(' | '), creature: String(await forma.inspect('creature')).includes('skin(') };
"""


def to_js(script='script'):
    lines = [f'  [{n!r}, {e!r}],'.replace("'", '"') for n, e in ((p.name, p.expr()) for p in PARTS)]
    return HEADER.format(script=os.path.basename(script), n=len(PARTS)) + '\n'.join(lines) + '\n' + FOOTER


RUNNER = r"""// generated by tools/forma_kit.py: runs the build file in a headless forma-mcp and exports the renders
import { spawn } from "node:child_process"; import readline from "node:readline"; import vm from "node:vm"; import fs from "node:fs"; import path from "node:path";
const [BIN, BUILD, OUT, CLOSE = ""] = process.argv.slice(2);
const child = spawn(BIN, [], { cwd: path.dirname(BIN), windowsHide: true, stdio: ["pipe", "pipe", "pipe"] });
child.stderr.on("data", () => {});
let id = 1; const pending = new Map();
readline.createInterface({ input: child.stdout }).on("line", (l) => { let m; try { m = JSON.parse(l); } catch { return; } const p = pending.get(m.id); if (!p) return; pending.delete(m.id); m.error ? p.rej(new Error(m.error.message)) : p.res(m.result); });
const rpc = (method, params) => new Promise((res, rej) => { const i = id++; pending.set(i, { res, rej }); child.stdin.write(JSON.stringify({ jsonrpc: "2.0", id: i, method, params }) + "\n"); });
await rpc("initialize", { protocolVersion: "2024-11-05", capabilities: {}, clientInfo: { name: "forma_kit", version: "0" } });
child.stdin.write(JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }) + "\n");
const call = async (tool, args) => { const r = await rpc("tools/call", { name: tool, arguments: args }); const t = (r?.content || []).map(c => c.text ?? "").join("\n"); if (r?.isError) throw new Error(t); return t; };
const api = { eval: (c) => call("eval", { code: String(c), strict: true }), inspect: (t) => call("inspect", t ? { topic: String(t) } : {}), tx: (a) => call("tx", { action: a }), export: (f, o = {}) => call("export", { ...o, path: path.resolve(String(f)) }), reset: () => call("tx", { action: "reset" }) };
const ctx = vm.createContext({ forma: api, console, JSON, Promise, Math });
try {
  const r = await vm.runInContext(`(async () => {\n${fs.readFileSync(BUILD, "utf8")}\n})()`, ctx, { timeout: 60000 });
  console.log(JSON.stringify(r, null, 1));
  if (OUT !== "-") {
    fs.writeFileSync(path.join(OUT, "tris.txt"), await api.inspect("tris"));   // full per-part triangle report (S4 trim)
    console.log(await api.export(path.join(OUT, "render.png"), { size: 1000, views: ["front", "side", "3q", "back"] }));
    for (const v of ["front", "side"]) {
      try { console.log(await api.export(path.join(OUT, "closeup_" + v + ".png"), { size: 1000, views: [v], parts: ["head_*"] })); }
      catch (e) { console.log("close-up " + v + " skipped (no head_ parts): " + e.message); }
    }
    console.log(await api.export(path.join(OUT, "model.glb"), { scene: true }));   // named parts, colours, studs
    for (const pre of CLOSE.split(",").filter(Boolean)) {   // --closeup PREFIX: Forma's own fast renderer, 4 views
      try { console.log(await api.export(path.join(OUT, "closeup_" + pre.replace(/_$/, "") + ".png"), { size: 1000, views: ["front", "side", "3q", "back"], parts: [pre + "*"] })); }
      catch (e) { console.log("close-up " + pre + " failed: " + e.message); }
    }
  }
} catch (e) { console.log("FAILED: " + e.message); process.exitCode = 1; }
child.kill(); process.exit(process.exitCode || 0);
"""


def _clean_env():
    """explicit environment for the node child: only what it needs, nothing inherited by accident"""
    keep = ('SystemRoot', 'windir', 'TEMP', 'TMP', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA', 'PATH', 'ComSpec')
    return {k: os.environ[k] for k in keep if k in os.environ}


def run_closeups(): return ','.join(sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == '--closeup')


def run(script, out=None, render=True):
    script = os.path.abspath(script)
    out = os.path.abspath(out or os.path.dirname(script))
    stem = os.path.splitext(os.path.basename(script))[0]
    me = sys.modules[__name__]                            # when run as a script this is `__main__`
    sys.modules['kit'] = sys.modules['forma_kit'] = me    # `import kit` / `import forma_kit` land here
    sys.path.insert(0, os.path.dirname(script))
    del PARTS[:]
    _USED.clear()
    runpy.run_path(script, run_name='__main__')
    js_path = os.path.join(out, stem + '.forma.js')
    with open(js_path, 'w', encoding='utf-8') as fh:
        fh.write(to_js(script))
    print(f'{len(PARTS)} parts -> {js_path}')
    if not render:
        return
    runner = os.path.join(out, '_forma_run.mjs')
    with open(runner, 'w', encoding='utf-8') as fh:
        fh.write(RUNNER)
    done = subprocess.run([NODE, runner, FORMA_BIN, js_path, out, run_closeups()], capture_output=True, text=True,
                          timeout=RUN_TIMEOUT, env=_clean_env())
    print(done.stdout.strip())
    if done.returncode:
        print(done.stderr.strip())
        sys.exit(done.returncode)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args:
        sys.exit(__doc__)
    where = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else None
    if where in args:
        args.remove(where)
    args = [a for a in args if a not in run_closeups().split(',')]   # --closeup values are not scripts
    run(args[0], where, '--no-render' not in sys.argv)
