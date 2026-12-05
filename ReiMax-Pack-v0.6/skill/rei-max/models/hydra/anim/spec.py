"""Hydra animation spec for tools/creature_anim/engine.py (Rei Animation creature rules, 2026-12-04).
Real references: monitor lizards and crocodiles walk with diagonal leg pairs while the spine bends side to side in
an S-curve and the tail swings with lag; snakes weave with motion running down the body. So: each of the five necks
is a 4-segment chain weaving on its own timing (heads never move in unison), heads look around, jaws open on their
own hinges; the roar rears one head and makes the others hiss in turn; the wing flare spreads and settles the wings
with the forearm lagging. Legs are two-piece (upper + lower) with 2-bone IK; elbow and knee bend sides come from the
rest pose."""
import math
import random
import re

from curves import Clip, Gait, wave

SRC = 'out/Hydra.glb'
HEADS = ('red', 'white', 'black', 'blue', 'green')
PHASE = {'red': 0.0, 'white': 1.3, 'black': 2.5, 'blue': 3.8, 'green': 5.0}   # each neck weaves on its own timing


def side(c) -> str:
    return 'R' if c.x > 0 else 'L'


def leg_name(fh: str, s: str, part: str) -> str:
    return f'leg_{"front" if fh == "F" else "hind"}_{s}_{part}'


def top(name: str):
    return lambda g: g.end(name, (0, 0, 1))


def bottom(name: str):
    return lambda g: g.end(name, (0, 0, -1))


def between(a: str, b: str):
    return lambda g: g.nearest_mid(a, b)


def neck_base(c: str):
    return lambda g: g.end(f'neck_{c}_1', (0, .5, -1), .1)


def jaw_hinge(c: str):
    return lambda g: g.end(f'head_{c}_jaw', g.centre(f'head_{c}_skull') - g.centre(f'head_{c}_jaw'), .1)


def shoulder(s: str):
    x = 1 if s == 'R' else -1
    return lambda g: g.end(f'wing_{s}_upper_arm', (-x, 0, -.3), .1)


JOINTS = [('root', None, (0, -.2, 2.3)), ('chest', 'root', (0, -1.4, 2.4))]
for fh in 'FH':
    for s in 'RL':
        up, lo = leg_name(fh, s, 'upper'), leg_name(fh, s, 'lower')
        JOINTS += [(f'up_{fh}{s}', 'chest' if fh == 'F' else 'root', top(up)),
                   (f'lo_{fh}{s}', f'up_{fh}{s}', between(up, lo)),
                   (f'foot_{fh}{s}', f'lo_{fh}{s}', bottom(lo))]
for c in HEADS:
    JOINTS.append((f'neck_{c}_1', 'chest', neck_base(c)))
    for k in range(2, 5):
        JOINTS.append((f'neck_{c}_{k}', f'neck_{c}_{k - 1}', between(f'neck_{c}_{k - 1}', f'neck_{c}_{k}')))
    JOINTS.append((f'head_{c}', f'neck_{c}_4', between(f'neck_{c}_4', f'head_{c}_skull')))
    JOINTS.append((f'jaw_{c}', f'head_{c}', jaw_hinge(c)))
for s in 'RL':
    JOINTS += [(f'wing_{s}', 'chest', shoulder(s)),
               (f'wingout_{s}', f'wing_{s}', between(f'wing_{s}_upper_arm', f'wing_{s}_forearm'))]
JOINTS.append(('tail_1', 'root', lambda g: g.end('tail_1', (0, -1, 0), .1)))
JOINTS += [(f'tail_{k}', f'tail_{k - 1}', between(f'tail_{k - 1}', f'tail_{k}')) for k in range(2, 9)]


def assign(name: str, c) -> str:
    m = re.match(r'(?:head|eye)_(red|white|black|blue|green)_(.*)$', name)
    if m:
        return f'jaw_{m.group(1)}' if m.group(2) == 'jaw' else f'head_{m.group(1)}'
    m = re.match(r'neck_(red|white|black|blue|green)_(\d)', name)
    if m:
        return f'neck_{m.group(1)}_{m.group(2)}'
    m = re.match(r'tail_(\d)', name)
    if m:
        return f'tail_{m.group(1)}'
    m = re.match(r'leg_(front|hind)_[LR]_(upper|lower)', name)
    if m:
        return ('up_' if m.group(2) == 'upper' else 'lo_') + ('F' if m.group(1) == 'front' else 'H') + side(c)
    m = re.match(r'foot_(front|hind)_', name)
    if m:
        return 'foot_' + ('F' if m.group(1) == 'front' else 'H') + side(c)
    if name.startswith('wing_'):
        inner = '_upper_arm' in name
        return ('wing_' if inner else 'wingout_') + side(c)
    return 'chest' if c.y < -1.4 else 'root'


LEGS = {f'{fh}{s}': {'upper': f'up_{fh}{s}', 'lower': f'lo_{fh}{s}', 'foot': f'foot_{fh}{s}'}
        for fh in 'FH' for s in 'RL'}
CHAINS = {f'neck_{c}': {'joints': [f'neck_{c}_{k}' for k in range(1, 5)], 'lag': .08,
                        'drivers': (f'neck_{c}_rx', None, f'neck_{c}_rz')} for c in HEADS}
CHAINS['tail'] = {'joints': [f'tail_{k}' for k in range(1, 9)], 'lag': .07, 'drivers': ('tail_rx', None, 'tail_rz'),
                  'gain': 1.08}
SETTLE = .55            # chains (necks lag .24 s, tail .49 s) finish their keys this early so idles end at rest


# owner 2026-12-04: 'each of the dragon's heads needs to move'. Every head looks around on its OWN timing: quick
# turns with holds (like a lizard or snake watching), a tilt, a glance down; fixed per-head seeds, so a rebuild matches.
LOOK_TURN, LOOK_TILT, LOOK_DIP = 32, 14, 16      # degrees: largest head turn, roll, nod


def looks(duration: float, c: str, scale: float = 1.0) -> dict:
    rng = random.Random(f'hydra-{c}-{duration}')
    t, keys_z, keys_y, keys_x = .15 + rng.random() * .4, [(0, 0)], [(0, 0)], [(0, 0)]
    end = duration - .35
    while t + .9 < end:
        turn = rng.uniform(.25, .45)                  # each head snaps to a new direction, then holds and drifts
        z = rng.choice((-1, 1)) * rng.uniform(.45, 1.0) * LOOK_TURN * scale
        y = rng.uniform(-1, 1) * LOOK_TILT * scale
        x = rng.uniform(-.4, 1.0) * LOOK_DIP * scale
        hold = rng.uniform(.35, .8)
        for keys, v in ((keys_z, z), (keys_y, y), (keys_x, x)):
            keys += [(t + turn, v), (t + turn + hold, v * .92)]
        t += turn + hold
    for keys in (keys_z, keys_y, keys_x):
        keys += [(min(t + .35, end), 0), (duration, 0)]
    return {f'head_{c}_rz': keys_z, f'head_{c}_ry': keys_y, f'head_{c}_rx': keys_x}


def weave(duration: float, amp: float, cycles: int, look: float = 1.0) -> dict:
    """every neck sways in its own phase and every head looks around on its own timing"""
    ch = {}
    span = duration - SETTLE
    for c in HEADS:
        ch[f'neck_{c}_rz'] = wave(amp, cycles, span, PHASE[c]) + [(duration, 0)]
        ch[f'neck_{c}_rx'] = wave(amp * .5, cycles + 1, span, PHASE[c] + 1.0) + [(duration, 0)]
        ch.update(looks(duration, c, look))
    return ch


# ---------------------------------------------------------------- idle (4.5 s): breathe, necks weave, heads watch
IDLE = Clip('idle', 4.5, {
    **weave(4.5, 12.0, 2),
    'chest_tz': [(0, 0), (1.1, .04), (2.2, 0), (3.3, .04), (4.5, 0)],
    'wing_R_ry': [(0, 0), (1.1, -2), (2.2, 0), (3.3, -2), (4.5, 0)],
    'wing_L_ry': [(0, 0), (1.1, 2), (2.2, 0), (3.3, 2), (4.5, 0)],
    'tail_rz': wave(7, 1, 4.5 - SETTLE) + [(4.5, 0)],
    'jaw_black_rx': [(0, 0), (1.6, 0), (1.8, 12), (2.3, 10), (2.5, 0), (4.5, 0)],   # a quiet hiss now and then
    'jaw_green_rx': [(0, 0), (2.8, 0), (3.0, 10), (3.4, 9), (3.6, 0), (4.5, 0)],
})

# ---------------------------------------------------------------- idle_roar (4.4 s): centre head rears and roars
ROAR = Clip('idle_roar', 4.4, {
    **weave(4.4, 8.0, 1, .7),
    'head_red_rz': [(0, 0), (4.4, 0)], 'head_red_ry': [(0, 0), (4.4, 0)],
    'neck_red_rx': [(0, 0), (.3, 0), (.9, -22), (1.15, -20), (1.35, 14), (2.4, 12), (3.2, 0), (4.4, 0)],  # rear, lunge
    'head_red_rx': [(0, 0), (.9, -14), (1.35, 8), (2.4, 6), (3.2, 0), (4.4, 0)],
    'jaw_red_rx': [(0, 0), (.9, 4), (1.3, 34), (2.4, 32), (2.75, 0), (4.4, 0)],
    'jaw_white_rx': [(0, 0), (1.45, 0), (1.65, 22), (2.3, 20), (2.55, 0), (4.4, 0)],   # the others hiss in turn
    'jaw_black_rx': [(0, 0), (1.55, 0), (1.75, 24), (2.4, 22), (2.65, 0), (4.4, 0)],
    'jaw_blue_rx': [(0, 0), (1.65, 0), (1.85, 20), (2.5, 18), (2.75, 0), (4.4, 0)],
    'jaw_green_rx': [(0, 0), (1.75, 0), (1.95, 22), (2.6, 20), (2.85, 0), (4.4, 0)],
    'chest_tz': [(0, 0), (.3, 0), (.9, -.12), (1.35, .10), (2.4, .08), (3.1, 0), (4.4, 0)],
    'chest_rx': [(0, 0), (.9, 4), (1.35, -6), (2.4, -5), (3.1, 0), (4.4, 0)],
    'wing_R_ry': [(0, 0), (.9, 0), (1.35, -14), (2.4, -12), (3.2, 0), (4.4, 0)],      # wings flare with the roar
    'wing_L_ry': [(0, 0), (.9, 0), (1.35, 14), (2.4, 12), (3.2, 0), (4.4, 0)],
    'tail_rz': [(0, 0), (.9, 0), (1.35, 14), (1.9, -10), (2.5, 6), (3.2, 0), (4.4, 0)],   # lash
})

# ---------------------------------------------------------------- idle_wing_flare (3.8 s): spread, hold, settle
FLARE = Clip('idle_wing_flare', 3.8, {
    **weave(3.8, 9.0, 1, .8),
    'wing_R_ry': [(0, 0), (.3, 4), (.9, -30), (2.0, -28), (2.9, 0), (3.8, 0)],
    'wing_L_ry': [(0, 0), (.3, -4), (.9, 30), (2.0, 28), (2.9, 0), (3.8, 0)],
    'wing_R_rx': [(0, 0), (.9, -8), (2.0, -7), (2.9, 0), (3.8, 0)],
    'wing_L_rx': [(0, 0), (.9, -8), (2.0, -7), (2.9, 0), (3.8, 0)],
    'wingout_R_ry': [(0, 0), (.45, 6), (1.05, -14), (2.15, -12), (3.0, 0), (3.8, 0)],  # forearm lags the shoulder
    'wingout_L_ry': [(0, 0), (.45, -6), (1.05, 14), (2.15, 12), (3.0, 0), (3.8, 0)],
    'chest_tz': [(0, 0), (.3, -.05), (.9, .08), (2.0, .07), (2.9, 0), (3.8, 0)],
    'tail_rx': [(0, 0), (.9, -6), (2.0, -5), (2.9, 0), (3.8, 0)],
})


# ---------------------------------------------------------------- walk (1.6 s loop): lizard walk, S-curve spine
def walk_body(p: float) -> dict:
    two = 2 * math.pi
    ch = {
        'root_tz': -.04 - .04 * math.cos(2 * two * p),
        'root_rz': 6.0 * math.cos(two * p),                   # hips and shoulders swing opposite: the S-curve
        'chest_rz': -11.0 * math.cos(two * p),
        'root_ry': 2.5 * math.sin(two * p),
        'tail_rz': 12.0 * math.cos(two * p + .5),
        'wing_R_ry': -2.0 * math.cos(2 * two * p),
        'wing_L_ry': 2.0 * math.cos(2 * two * p),
    }
    for i, c in enumerate(HEADS):            # necks counter the shoulders; each head also looks round on its own beat
        ch[f'neck_{c}_rz'] = 10.0 * math.cos(two * p - .3 - PHASE[c] * .08)
        ch[f'neck_{c}_rx'] = 4.0 * math.cos(2 * two * p + PHASE[c])
        ch[f'head_{c}_rz'] = 18.0 * math.sin(two * (1 + i % 2) * p + PHASE[c])
        ch[f'head_{c}_rx'] = 7.0 * math.sin(two * (2 - i % 2) * p + PHASE[c] * 1.7)
        ch[f'head_{c}_ry'] = 6.0 * math.sin(two * p + PHASE[c] * 2.3)
    return ch


WALK = Clip('walk', 1.6, gait=Gait(stride=1.1, lift=.4, duty=.65, curl=12, body=walk_body,
                                    phases={'HL': 0.0, 'FR': -.05, 'HR': -.5, 'FL': -.55}))
CLIPS = [IDLE, ROAR, FLARE, WALK]
CHECK_AT = {'idle': (1.2, 2.8), 'idle_roar': (.9, 1.5, 2.0), 'idle_wing_flare': (.9, 2.0), 'walk': (0, .4, .8, 1.2)}
CAMS = {'q': ((-.3, -.9, .34), .95), 'side': ((1, -.05, .12), .9)}   # the wingspan sets the frame: zoom in
VIEWS = {'walk': ('q', 'side'), 'idle_roar': ('q', 'side')}
