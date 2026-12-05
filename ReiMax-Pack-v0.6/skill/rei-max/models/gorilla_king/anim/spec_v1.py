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


JOINTS = [
    ('root', None, (0, 1.6, 3.0)),
    ('torso', 'root', (0, .9, 3.4)),
    ('head', 'torso', (0, -1.3, 5.0)),
    ('arm_R', 'torso', lambda g: g.end('arm_R', (0, 0, 1))),
    ('hand_R', 'arm_R', lambda g: g.end('arm_R', (0, 0, -1))),
    ('arm_L', 'torso', lambda g: g.end('arm_L', (0, 0, 1))),
    ('hand_L', 'arm_L', lambda g: g.end('arm_L', (0, 0, -1))),
    ('leg_R', 'root', lambda g: g.end('leg_hind_R', (0, 0, 1))),
    ('foot_R', 'leg_R', lambda g: g.end('leg_hind_R', (0, 0, -1))),
    ('leg_L', 'root', lambda g: g.end('leg_hind_L', (0, 0, 1))),
    ('foot_L', 'leg_L', lambda g: g.end('leg_hind_L', (0, 0, -1))),
]


def assign(name: str, c) -> str:
    if name.startswith(('head_', 'crown_')):
        return 'head'
    if name.startswith(('arm_', 'band_')):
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


LEGS = {'FR': {'upper': 'arm_R', 'foot': 'hand_R'}, 'FL': {'upper': 'arm_L', 'foot': 'hand_L'},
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
# arms are free (no planted knuckles); negative arm_rx swings the fist forward and up, arm_ry brings it inward.
# check frames 2026-12-04: arm_rx -98 on top of the 38 degree rear-up put the fists over the head; the chest sits
# about 45 degrees forward of the hanging arm in the torso's own frame. Beats: in (fist on chest) / out (cupped back).
_BEATS_R = [(1.25, -32), (1.37, -47), (1.49, -30), (1.61, -47), (1.73, -30), (1.85, -47), (1.97, -30),
            (2.09, -47), (2.21, -32)]
_BEATS_L = [(t + .06, v - 3) for t, v in _BEATS_R]
BEAT = Clip('idle_chest_beat', 4.6, {
    'torso_rx': [(0, 0), (.3, -2), (.95, -38), (2.4, -36), (2.75, -34), (3.6, 0), (4.6, 0)],  # rear up (no forward dip: free hands would sink)
    'torso_tz': [(0, 0), (.3, .02), (.95, .30), (2.75, .28), (3.6, 0), (4.6, 0)],
    'root_rx': [(0, 0), (.3, -1), (.95, -10), (2.75, -9), (3.6, 0), (4.6, 0)],
    'head_rx': [(0, 0), (.95, 22), (1.3, 12), (2.3, 14), (2.75, 22), (3.5, -3), (3.8, 0), (4.6, 0)],   # chin up roar
    'arm_R_rx': [(0, 0), (.3, 0), (1.0, -40)] + _BEATS_R + [(2.7, -40), (3.6, 0), (4.6, 0)],
    'arm_L_rx': [(0, 0), (.36, 0), (1.06, -40)] + _BEATS_L + [(2.76, -40), (3.6, 0), (4.6, 0)],
    'arm_R_ry': [(0, 0), (.3, 0), (1.0, 34), (2.4, 34), (3.2, 0), (4.6, 0)],
    'arm_L_ry': [(0, 0), (.36, 0), (1.06, -34), (2.46, -34), (3.26, 0), (4.6, 0)],
    'hand_R_rx': [(0, 0), (.9, -30), (2.6, -30), (3.4, 0), (4.6, 0)],                  # cup the hand inward
    'hand_L_rx': [(0, 0), (.96, -30), (2.66, -30), (3.46, 0), (4.6, 0)],
})
BEAT.free = {'FR', 'FL'}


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
CHECK_AT = {'idle': (1.6, 2.6), 'idle_look': (1.2, 2.5), 'idle_chest_beat': (.95, 1.49, 2.0, 3.3),
            'walk': (0, .35, .7, 1.05)}
CAMS = {'q': ((-.42, -.82, .38), 1.6), 'side': ((1, -.05, .12), 1.5)}
VIEWS = {'walk': ('q', 'side'), 'idle_chest_beat': ('q', 'side')}
