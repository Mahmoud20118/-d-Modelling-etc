"""Saber-tooth lion HEAD rebuilt with TRACED numbers (tools/trace), kit style, rendered through tools/forma_kit.py:

  python -I tools\\forma_kit.py models\\saber_head\\saber_head_traced.py --out models\\saber_head\\traced_render

HYBRID, on purpose. A first pass that made one hull per traced plate (render_traced_naive.png) fell apart: plates
are surface patches, so without a solid core they float as shards. So the solid core stays the by-eye one from
saber_head.py (plain skull loft, muzzle, mouth, jaw, mane core; its brow/temple/cheek plates are dropped), and everything the trace measures cleanly
is rebuilt from trace/traced_points.py, (dx, s, r) in the reference sheet's pixels:
  - eyes and crown gem: the cyan regions, front and side outlines joined (pockets cut from the measured eyes)
  - crown frame and band: the gold regions
  - teeth, fangs and cheek tufts: cream regions;  mane, ruffs and crest: black, charcoal and outer orange plates
Heights from trace_step.py only decide how far forward or sideways a plate sits; nothing is extruded from them.
"""
import sys
from pathlib import Path

try:
    import bpy  # noqa: F401  (present only inside Blender)
    import kit
except ImportError:
    import forma_kit as kit

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / 'trace')]
import saber_head as base  # noqa: E402  (the by-eye core)
import traced_points  # noqa: E402

G = base.G
MANE = base.MANE
at = base.at
MIN_POINTS = 4
SKIPPED = []
FRONT_HALF = 110.0                 # sheet px: no traced plate reaches further sideways than the front view shows
MAX_PLATE = (95.0, 130.0, 150.0)           # a traced plate wider than this in s or dx is a mis-pairing, not a plate
MAX_PLATES = 105                   # keeps the head near the 7,000-triangle budget: the biggest plates first
EYE_FORWARD = 16.0                 # sheet px: eye plates reach out to the skull's face (the by-eye skull is thicker)
S_RANGE = (18.0, 232.0)            # side-view columns of the head and mane


def colour_of(name: str) -> str:
    return name.replace(' ', '-').split('-')[1]


def dedupe(points: list) -> list:
    seen, out = set(), []
    for dx, s, r in points:
        key = (round(dx), round(s), round(r))
        if key not in seen:
            seen.add(key)
            out.append((dx, min(max(s, S_RANGE[0]), S_RANGE[1]), r))
    return out


def np_span(points: list, axis: int) -> float:
    values = [p[axis] for p in points]
    return max(values) - min(values)


def size_of(part: dict) -> float:
    return np_span(part['points'], 1) * np_span(part['points'], 2)


def centre_of(part: dict) -> tuple:
    n = len(part['points'])
    return tuple(sum(p[i] for p in part['points']) / n for i in range(3))


def use(name: str, part: dict) -> str:
    """which group of the head a traced plate belongs to ('' = leave it to the by-eye core)"""
    kind = colour_of(name)
    dx, s, r = centre_of(part)
    if kind in ('cyan', 'gold'):
        return G
    if kind in ('cream', 'grey', 'tan'):
        return G if part['view'] != 'side' or s < 100 else ''
    if kind in ('black', 'charcoal'):
        return MANE
    if kind in ('orange', 'brown'):
        return MANE if (abs(dx) > 70 or s > 112 or r < 128) else G
    return ''


def build_plate(name: str, part: dict, group: str) -> None:
    pts = dedupe(part['points'])
    if len(pts) < MIN_POINTS:
        return
    if np_span(pts, 1) > MAX_PLATE[0] or np_span(pts, 0) > MAX_PLATE[1] or np_span(pts, 2) > MAX_PLATE[2]:
        SKIPPED.append(f'{name}: too big for a plate')
        return
    forward = EYE_FORWARD if colour_of(name) == 'cyan' and part['view'] == 'front+side' else 0.0
    pts = [(max(min(x, FRONT_HALF), -FRONT_HALF), s - forward if s == min(p[1] for p in pts) else s, r)
           for x, s, r in pts]
    base.GROUP[0] = group
    colour = part['colour']
    try:
        if part['mirror'] == 'mass':
            pts = pts + [(-x, s, r) for x, s, r in pts if x]
            kit.hull(name, [at(*p) for p in pts], colour, group)
        else:
            kit.hull(name, [at(*p) for p in pts], colour, group, both=True)
    except ValueError as error:                          # points on one line after clamping: skip, say so
        SKIPPED.append(f'{name}: {error}')


def build_eyes(skull: object) -> None:
    """pockets cut from the measured eyes (cyan, front outline x side extent), eyes seated in them"""
    for name, part in traced_points.PARTS.items():
        if colour_of(name) != 'cyan' or not name.startswith('front-cyan') or part['view'] != 'front+side' \
                or abs(centre_of(part)[0]) < 15:
            continue
        pocket = [at(x * 1.12, s - 3, r) for x, s, r in dedupe(part['points'])]
        if part['mirror'] == 'pair':
            kit.cut(skull, pocket)
            kit.cut(skull, [(-x, u, v) for x, u, v in pocket])


def build() -> None:
    kit.COLOURS.update(base.HEAD_COLOURS)
    skull = base.loft('skull', [(50, 140, 192, 34), (66, 128, 212, 60), (84, 119, 230, 74), (106, 111, 243, 86),
                                (130, 106, 248, 90), (152, 106, 248, 88), (172, 111, 242, 80), (188, 122, 230, 66),
                                (200, 140, 214, 46)], 'orange', tw=.38, bw=.5, shoulder=.9)   # by-eye stations, plain skull
    base.build_muzzle()
    base.build_mouth()
    build_eyes(skull)
    kit.hull('mane core', [at(*p) for p in (
        (-80, 118, 150), (80, 118, 150), (88, 150, 200), (76, 175, 262), (-76, 175, 262), (-88, 150, 200),
        (0, 140, 120), (0, 190, 150), (0, 200, 250), (-60, 190, 200), (60, 190, 200))], 'black', MANE)
    count = 0
    chosen = [(n, p) for n, p in traced_points.PARTS.items() if use(n, p)]
    chosen = sorted(sorted(chosen, key=lambda kv: -size_of(kv[1]))[:MAX_PLATES], key=lambda kv: kv[1]['height'])
    for name, part in chosen:
        group = use(name, part)
        if group:
            build_plate(name.replace('-', ' '), part, group)
            count += 1
    print(f'traced plates built: {count - len(SKIPPED)} of {len(traced_points.PARTS)} traced regions; skipped {len(SKIPPED)} degenerate')


if __name__ == '__main__':
    build()
