"""Gorilla King animation spec for tools/creature_anim/engine.py (Rei Animation creature rules, 2026-12-04).
Real gorillas: knuckle-walk in a slow lateral sequence (hind then fore on the same side), shoulders roll over each
supporting arm, head stays level; calm idles with slow head scans and heavy breathing; the chest beat rears up onto
the hind legs and drums the chest with alternating cupped hands. Arms and legs are one-piece parts here, so they swing
from the shoulder / hip and slide a little along their length to keep knuckles and feet planted."""
import math

from curves import Clip, Gait

SRC = 'out/gorilla_king.glb'
HAND = ('fist', 'finger_tip', 'knuckle', 'thumb', 'palm_pad')
ROOT_PARTS = ('body_hips', 'body_waist', 'body_belly_patch')


def side(c) -> str:
    return 'R' if c.x > 0 else 'L'


# owner 2026-12-04: 'rig the gorilla's hand so he is actually beating his chest with knuckled hands'. The arm is one
# straight piece longer than shoulder-to-chest, so it gets an ELBOW: cut at mid-length (animation time only; the model
# file is untouched), forearm + bands + fist below it. Walks still use the one-piece swing; the chest beat reaches.
def elbow_cut(s: str):
    def where(g):
        top, bottom = g.end(f'arm_{s}', (0, 0, 1)), g.end(f'arm_{s}', (0, 0, -1))
        return top + (bottom - top) * ELBOW_AT, bottom - top
    return where


def elbow(s: str):
    return lambda g: (g.end(f'arm_{s}', (0, 0, -1), .3) + g.end(f'arm_{s}_fore', (0, 0, 1), .3)) / 2


ELBOW_AT = .62          # lower than the middle: the upper arm must reach out to put the elbow beside the chest
SPLITS = [('arm_R', 'arm_R_fore', elbow_cut('R')), ('arm_L', 'arm_L_fore', elbow_cut('L'))]

JOINTS = [
    ('root', None, (0, 1.6, 3.0)),
    ('torso', 'root', (0, .9, 3.4)),
    ('head', 'torso', (0, -1.3, 5.0)),
    ('arm_R', 'torso', lambda g: g.end('arm_R', (0, 0, 1))),
    ('elbow_R', 'arm_R', elbow('R')),
    ('hand_R', 'elbow_R', lambda g: g.end('arm_R_fore', (0, 0, -1))),
    ('arm_L', 'torso', lambda g: g.end('arm_L', (0, 0, 1))),
    ('elbow_L', 'arm_L', elbow('L')),
    ('hand_L', 'elbow_L', lambda g: g.end('arm_L_fore', (0, 0, -1))),
    ('leg_R', 'root', lambda g: g.end('leg_hind_R', (0, 0, 1))),
    ('foot_R', 'leg_R', lambda g: g.end('leg_hind_R', (0, 0, -1))),
    ('leg_L', 'root', lambda g: g.end('leg_hind_L', (0, 0, 1))),
    ('foot_L', 'leg_L', lambda g: g.end('leg_hind_L', (0, 0, -1))),
]


def assign(name: str, c) -> str:
    if name.startswith(('head_', 'crown_')):
        return 'head'
    if name.endswith('_fore') or name.startswith('band_'):
        return 'elbow_' + side(c)
    if name.startswith('arm_'):
        return 'arm_' + side(c)
    if name.startswith(HAND):
        return 'hand_' + side(c)
    if name.startswith('leg_hind'):
        return 'leg_' + side(c)
    if name.startswith('foot_'):
        return 'foot_' + side(c)
    if name.startswith(ROOT_PARTS):
        return 'root'
    return 'torso'


LEGS = {'FR': {'upper': 'arm_R', 'foot': 'hand_R', 'elbow': 'elbow_R', 'pole': (1, .2, -.5), 'reach_parent': 'torso',
               'face': (0, -1, 0), 'face_to': (0, 1, 0)},
        'FL': {'upper': 'arm_L', 'foot': 'hand_L', 'elbow': 'elbow_L', 'pole': (-1, .2, -.5), 'reach_parent': 'torso',
               'face': (0, -1, 0), 'face_to': (0, 1, 0)},
        'HR': {'upper': 'leg_R', 'foot': 'foot_R'}, 'HL': {'upper': 'leg_L', 'foot': 'foot_L'}}

# ---------------------------------------------------------------- idle (4 s): heavy breathing, slow calm head scan
IDLE = Clip('idle', 4.0, {
    'torso_rx': [(0, 0), (1.0, -1.6), (2.0, 0), (3.0, -1.6), (4.0, 0)],           # chest swells (nose up)
    'torso_tz': [(0, 0), (1.0, .05), (2.0, 0), (3.0, .05), (4.0, 0)],
    'root_tx': [(0, 0), (.6, 0), (1.6, .10), (2.6, .09), (3.5, 0), (4.0, 0)],     # weight onto one arm
    'root_ry': [(0, 0), (.6, 0), (1.6, 1.5), (2.6, 1.4), (3.5, 0), (4.0, 0)],
    'head_rz': [(0, 0), (.5, 0), (1.1, 18), (1.9, 20), (2.6, -8), (3.3, -7), (3.8, 0), (4.0, 0)],   # slow scan, pauses
    'head_rx': [(0, 0), (1.9, 0), (2.6, 5), (3.3, 4), (3.8, 0), (4.0, 0)],
})

# ---------------------------------------------------------------- idle_look (3.5 s): turns shoulders and looks round
LOOK = Clip('idle_look', 3.5, {
    'head_rz': [(0, 0), (.3, 0), (.7, -34), (1.6, -36), (2.1, 10), (2.7, 12), (3.1, 0), (3.5, 0)],   # head leads
    'head_ry': [(0, 0), (.7, 0), (1.0, -6), (1.6, -5), (2.1, 0), (3.5, 0)],
    'torso_rz': [(0, 0), (.45, 0), (.95, -9), (1.6, -9), (2.25, 4), (2.7, 4), (3.2, 0), (3.5, 0)],
    'root_tx': [(0, 0), (.45, 0), (.95, -.08), (1.7, -.07), (2.3, .05), (2.8, .04), (3.2, 0), (3.5, 0)],
    'torso_rx': [(0, 0), (.9, 3), (1.6, 2), (2.3, -2), (3.2, 0), (3.5, 0)],
})

# ---------------------------------------------------------------- idle_chest_beat (4.6 s): rear up, drum, drop
# The fists REACH the chest (2-bone IK with the new elbow, elbows flared out) and hit it knuckles first, right and
# left alternating 5 times a second, a small jolt through the body on every hit. Targets are wrist positions in the
# torso's rest space; the fist turns with the forearm (a wrist) plus hand_*_r* so the knuckle face meets the chest.
HIT_Y, BACK_Y = -3.05, -4.0           # wrist at the hit / pulled back (torso rest space); elbows flared, forearms across
#                                     the chest, the fist twisted so its knuckle face ('face') turns to the chest
HITS = 8
SHIFT = (-.5, -1.7, -.3)              # right shoulder slide while reaching (torso rest space); left mirrors x
PZ = 2.1                             # wrist height (torso rest space): probe put the knuckles on mid-chest, not under the chin


def beat_keys(first: float, x: float) -> dict:
    py, px = [(0, BACK_Y), (first - .15, BACK_Y)], [(0, x), (first - .15, x)]
    for k in range(HITS):
        t = first + .2 * k
        py += [(t, HIT_Y), (t + .1, BACK_Y)]
        px += [(t, x * .8), (t + .1, x)]                  # each fist lands on its own side of the chest
    return {'py': py + [(4.6, BACK_Y)], 'px': px + [(4.6, x)]}


_R, _L = beat_keys(1.1, 1.25), beat_keys(1.2, -1.25)
_JOLT = [(0, 0), (1.0, 0)] + [(1.1 + .1 * k + d, v) for k in range(2 * HITS) for d, v in ((0, .025), (.05, 0))]
_JOLT += [(2.9, 0), (4.6, 0)]   # a small body jolt (height) on every hit
BEAT = Clip('idle_chest_beat', 4.6, {
    'torso_rx': [(0, 0), (.3, -2), (.95, -30), (2.75, -28), (3.6, 0), (4.6, 0)],       # rear up tall
    'torso_tz': [(0, 0), (.3, .02), (.95, .36), (2.75, .34), (3.6, 0), (4.6, 0)],
    'root_rx': [(0, 0), (.3, -1), (.95, -12), (2.75, -11), (3.6, 0), (4.6, 0)],
    'root_tz': _JOLT,
    'head_rx': [(0, 0), (.95, 24), (1.3, 14), (2.5, 16), (2.8, 24), (3.6, 0), (4.6, 0)],   # chin up roar
    'FR_reach': [(0, 0), (.45, 0), (1.0, 1), (2.85, 1), (3.5, 0), (4.6, 0)],
    # the fist turns with the forearm as it leaves and meets the ground: lift it a little then (corner dipped .035)
    'FR_fz': [(0, 0), (.4, 0), (.6, .12), (2.9, .12), (3.45, .06), (3.6, 0), (4.6, 0)],
    'FL_fz': [(0, 0), (.45, 0), (.65, .12), (2.95, .12), (3.5, .06), (3.65, 0), (4.6, 0)],
    'FL_reach': [(0, 0), (.5, 0), (1.05, 1), (2.9, 1), (3.55, 0), (4.6, 0)],
    'FR_py': _R['py'], 'FR_px': _R['px'], 'FR_pz': [(0, PZ), (4.6, PZ)],
    'FL_py': _L['py'], 'FL_px': _L['px'], 'FL_pz': [(0, PZ), (4.6, PZ)],
    'hand_R_rx': [(0, 0), (4.6, 0)], 'hand_L_rx': [(0, 0), (4.6, 0)],
    # the arms join the body far behind the chest, so while reaching the shoulders slide forward and in (hidden in the
    # mane, as R6 limbs translate): the arm then has room to bend, elbow out, forearm across the chest
    'FR_sx': [(0, SHIFT[0]), (4.6, SHIFT[0])], 'FR_sy': [(0, SHIFT[1]), (4.6, SHIFT[1])], 'FR_sz': [(0, SHIFT[2]), (4.6, SHIFT[2])],
    'FL_sx': [(0, -SHIFT[0]), (4.6, -SHIFT[0])], 'FL_sy': [(0, SHIFT[1]), (4.6, SHIFT[1])], 'FL_sz': [(0, SHIFT[2]), (4.6, SHIFT[2])],
})


# ---------------------------------------------------------------- walk (1.4 s loop): lateral-sequence knuckle-walk
def walk_body(p: float) -> dict:
    two = 2 * math.pi
    return {
        'root_tz': -.04 - .05 * math.cos(2 * two * p),
        'root_tx': .12 * math.sin(two * p),
        'root_ry': 2.0 * math.sin(two * p),
        'root_rz': 3.0 * math.cos(two * p),
        'torso_rz': -6.0 * math.cos(two * (p - .2)),          # shoulders roll over the supporting arm
        'torso_ry': -4.0 * math.sin(two * (p - .2)),
        'torso_tz': .04 * math.cos(2 * two * (p - .2)),
        'head_rz': 5.0 * math.cos(two * (p - .2)),            # head counters the shoulders: gaze stays forward
        'head_rx': -2.0 * math.cos(2 * two * (p - .25)),
    }


WALK = Clip('walk', 1.4, gait=Gait(stride=1.5, lift=.45, duty=.65, curl=10, body=walk_body,
                                    phases={'HL': 0.0, 'FL': -.2, 'HR': -.5, 'FR': -.7}))
CLIPS = [IDLE, LOOK, BEAT, WALK]
CHECK_AT = {'idle': (1.6, 2.6), 'idle_look': (1.2, 2.5), 'idle_chest_beat': (1.1, 1.15, 1.2, 1.25),
            'walk': (0, .35, .7, 1.05)}
CAMS = {'q': ((-.42, -.82, .38), 1.6), 'side': ((1, -.05, .12), 1.5)}
VIEWS = {'walk': ('q', 'side'), 'idle_chest_beat': ('q', 'side')}
