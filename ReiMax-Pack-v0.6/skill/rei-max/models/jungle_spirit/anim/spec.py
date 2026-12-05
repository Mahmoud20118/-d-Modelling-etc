"""Jungle Spirit animation spec for tools/creature_anim/engine.py (Rei Animation creature rules, 2026-12-04).
A big-cat body with elk antlers, so it moves like an elk / big cat: lateral-sequence walk (hind then fore on the same
side) with the head dipping as each forefoot lands, shoulders countering the hips, tail swaying with lag; alert idles
with slow looks and tail swishes; grazing (head down to sniff, then up alert); an elk-style antler toss with a
forepaw stamp. Legs are one-piece parts: they swing from the shoulder / hip and slide a little to keep paws planted."""
import math
import re

from curves import Clip, Gait, wave

SRC = 'out/jungle_spirit.glb'
FRONT = ('armour_front_', 'armour_forearm', 'armour_upper_arm')
HIND = ('armour_hind_', 'armour_thigh_bark', 'armour_cannon', 'armour_shin_gem')
CHEST = ('mane_', 'body_chest', 'armour_chest', 'armour_shoulder_plate')


def side(c) -> str:
    return 'R' if c.x > 0 else 'L'


def tail_pivot(k: int):
    if k == 0:
        return lambda g: g.end('tail_core', (0, -.6, .8), .1)
    return lambda g: (g.centre(f'tail_leaf_0_{k - 1}') + g.centre(f'tail_leaf_0_{k}')) / 2


def leg_end(fh: str, s: str, up: bool):
    name = f'leg_{"front" if fh == "F" else "hind"}_{s}'
    return lambda g: g.end(name, (0, 0, 1 if up else -1))


JOINTS = [('root', None, (0, 1.2, 3.9)), ('chest', 'root', (0, -.6, 4.0)), ('neck', 'chest', (0, -2.2, 4.9)),
          ('head', 'neck', (0, -2.9, 6.3))]
JOINTS += [(f'leg_{fh}{s}', 'chest' if fh == 'F' else 'root', leg_end(fh, s, True)) for fh in 'FH' for s in 'RL']
JOINTS += [(f'paw_{fh}{s}', f'leg_{fh}{s}', leg_end(fh, s, False)) for fh in 'FH' for s in 'RL']
JOINTS += [(f'tail_{k}', 'root' if k == 0 else f'tail_{k - 1}', tail_pivot(k)) for k in range(5)]


def assign(name: str, c) -> str:
    if name.startswith(('head_', 'antler_')):
        return 'head'
    if name == 'body_neck':
        return 'neck'
    m = re.match(r'tail_leaf_\d+_(\d)', name)
    if m:
        return f'tail_{m.group(1)}'
    if name.startswith('tail_'):
        return 'tail_0'
    for prefix, joint in (('paw_front', 'paw_F'), ('paw_hind', 'paw_H'), ('leg_front', 'leg_F'), ('leg_hind', 'leg_H')):
        if name.startswith(prefix):
            return joint + side(c)
    if name.startswith(FRONT):
        return 'leg_F' + side(c)
    if name.startswith(HIND):
        return 'leg_H' + side(c)
    if name.startswith('armour_leg_'):
        return ('leg_F' if c.y < 0 else 'leg_H') + side(c)
    if name.startswith(CHEST):
        return 'chest'
    return 'root'


LEGS = {f'{fh}{s}': {'upper': f'leg_{fh}{s}', 'foot': f'paw_{fh}{s}'} for fh in 'FH' for s in 'RL'}
CHAINS = {'tail': {'joints': [f'tail_{k}' for k in range(5)], 'lag': .09, 'drivers': ('tail_rx', None, 'tail_rz'),
                   'gain': 1.15}}

# ---------------------------------------------------------------- idle (4 s): breathe, alert looks, tail swish
IDLE = Clip('idle', 4.0, {
    'chest_tz': [(0, 0), (1.0, .04), (2.0, 0), (3.0, .04), (4.0, 0)],
    'chest_rx': [(0, 0), (1.0, -1.2), (2.0, 0), (3.0, -1.2), (4.0, 0)],
    'head_rz': [(0, 0), (.6, 0), (1.0, 14), (1.9, 15), (2.3, -6), (2.9, -6), (3.2, 0), (4.0, 0)],
    'neck_rx': [(0, 0), (.6, 0), (1.0, -5), (1.9, -5), (2.3, 0), (4.0, 0)],              # lifts to listen
    'tail_rz': wave(9, 2, 3.4) + [(4.0, 0)],
})

# ---------------------------------------------------------------- idle_graze (5 s): head down to sniff, up alert
GRAZE = Clip('idle_graze', 5.0, {
    'neck_rx': [(0, 0), (.4, 0), (1.3, 36), (2.6, 35), (3.1, 33), (3.35, -6), (4.1, -4), (4.6, 0), (5.0, 0)],
    'head_rx': [(0, 0), (.6, 0), (1.4, 30), (1.8, 36), (2.1, 30), (2.4, 36), (2.7, 31), (3.35, 0), (5.0, 0)],  # sniffs
    'head_rz': [(0, 0), (1.5, 0), (1.9, 8), (2.4, -6), (2.8, 0), (3.4, 0), (3.7, 16), (4.2, 15), (4.6, 0), (5.0, 0)],
    'chest_tz': [(0, 0), (.4, 0), (1.3, -.14), (3.1, -.13), (3.5, 0), (5.0, 0)],
    'chest_rx': [(0, 0), (.4, 0), (1.3, 5), (3.1, 5), (3.5, 0), (5.0, 0)],
    'tail_rz': [(0, 0), (1.5, 0), (2.0, 6), (2.6, -5), (3.4, 10), (3.9, -8), (4.4, 0), (5.0, 0)],
})

# ---------------------------------------------------------------- idle_antler_toss (3.6 s): stamp and toss
TOSS = Clip('idle_antler_toss', 3.6, {
    'FR_fz': [(0, 0), (.3, 0), (.65, .55), (.8, .55), (.95, 0), (3.6, 0)],                # paw up, then a hard stamp
    'FR_fy': [(0, 0), (.3, 0), (.65, -.2), (.95, -.15), (1.3, 0), (3.6, 0)],
    'FR_curl': [(0, 0), (.3, 0), (.65, 25), (.9, 0), (3.6, 0)],
    'chest_tz': [(0, 0), (.85, 0), (.97, -.08), (1.2, 0), (3.6, 0)],
    'neck_rx': [(0, 0), (1.0, 0), (1.25, -12), (2.5, -10), (2.9, 0), (3.6, 0)],           # head up for the toss
    'head_ry': [(0, 0), (1.25, 0), (1.42, 20), (1.6, -18), (1.78, 16), (1.96, -12), (2.14, 6), (2.35, 0), (3.6, 0)],
    'head_rz': [(0, 0), (1.25, 0), (1.42, 8), (1.6, -8), (1.78, 6), (2.0, 0), (3.6, 0)],
    'tail_rz': [(0, 0), (1.3, 0), (1.5, 14), (1.75, -12), (2.0, 8), (2.4, 0), (3.6, 0)],
    'tail_rx': [(0, 0), (1.3, 0), (1.5, -10), (2.4, 0), (3.6, 0)],
})


# ---------------------------------------------------------------- walk (1.3 s loop)
def walk_body(p: float) -> dict:
    two = 2 * math.pi
    return {
        'root_tz': -.05 - .05 * math.cos(2 * two * p),
        'root_tx': .07 * math.sin(two * p),
        'root_rz': 3.0 * math.cos(two * p),
        'chest_rz': -5.0 * math.cos(two * (p - .1)),          # shoulders counter the hips
        'chest_ry': 2.0 * math.sin(two * (p - .25)),
        'neck_rx': 4.0 * math.cos(2 * two * (p - .25)),       # head dips as each forefoot lands (FL .25, FR .75)
        'head_rz': 3.0 * math.cos(two * (p - .1)),
        'tail_rz': 8.0 * math.sin(two * p + .6),
        'tail_rx': 3.0 * math.cos(2 * two * p),
    }


WALK = Clip('walk', 1.3, gait=Gait(stride=1.5, lift=.45, duty=.65, curl=18, body=walk_body,
                                    phases={'HL': 0.0, 'FL': -.25, 'HR': -.5, 'FR': -.75}))
CLIPS = [IDLE, GRAZE, TOSS, WALK]
CHECK_AT = {'idle': (1.5, 2.6), 'idle_graze': (1.8, 3.7), 'idle_antler_toss': (.7, 1.42, 1.6, 1.96),
            'walk': (0, .33, .65, .98)}
CAMS = {'q': ((-.42, -.82, .38), 1.4), 'side': ((1, -.05, .12), 1.35)}
VIEWS = {'walk': ('q', 'side'), 'idle_graze': ('q', 'side')}
