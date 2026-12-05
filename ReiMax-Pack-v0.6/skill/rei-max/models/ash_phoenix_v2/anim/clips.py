"""Ash Phoenix v2 clips (Rei Animation, 2026-12-04). Pure math: no bpy.

Each clip is a duration plus channels of (time s, value) keys, evaluated with monotone cubic (PCHIP) curves so holds
stay still and nothing overshoots between keys. Idles start and end on the shared rest pose with zero speed, so a game
can chain idle -> idle_look -> idle -> idle_wing_stretch ... in any order without a pop. The walk is periodic.
Angles in degrees, distances in world units (1 sheet px = .02). Wing channels are written for the RIGHT wing
(L mirrors y and z). Tail and wing tips follow with a time lag per segment (overlap down the chain)."""
import math

FPS = 30
WING_LAG = .06        # s per wing segment (elbow, wrist trail the shoulder)
TAIL_LAG = .07        # s per tail segment


def pchip(keys: list, t: float) -> float:
    """monotone cubic through (t, v) keys; flat at both ends and at every local extreme"""
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    ts, vs = [k[0] for k in keys], [k[1] for k in keys]
    n = len(keys)
    d = [(vs[i + 1] - vs[i]) / (ts[i + 1] - ts[i]) for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * (ts[i + 1] - ts[i]) + (ts[i] - ts[i - 1]), (ts[i + 1] - ts[i]) + 2 * (ts[i] - ts[i - 1])
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    i = max(j for j in range(n - 1) if ts[j] <= t)
    h = ts[i + 1] - ts[i]
    s = (t - ts[i]) / h
    h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
    return h00 * vs[i] + h10 * h * m[i] + h01 * vs[i + 1] + h11 * h * m[i + 1]


class Clip:
    def __init__(self, name: str, duration: float, channels: dict, periodic: bool = False, walk=None):
        self.name, self.duration, self.channels, self.periodic, self.walk = name, duration, channels, periodic, walk

    def frames(self) -> int:
        return round(self.duration * FPS)

    def ch(self, name: str, t: float) -> float:
        if self.walk is not None:
            return self.walk.body(t % self.duration / self.duration).get(name, 0.0)
        keys = self.channels.get(name)
        if not keys:
            return 0.0
        if self.periodic:
            t %= self.duration
        return pchip(keys, t)


def breath(period: float, amp: float, duration: float) -> list:
    """breathing keys: zero with zero speed at every whole period"""
    n = round(duration / period)
    return [(i * period / 2, amp * (i % 2)) for i in range(2 * n + 1)]


# ------------------------------------------------------------------ idle (3 s): breathe, quick bird head snaps
IDLE = Clip('idle', 3.0, {
    'root_tz': breath(1.5, .035, 3.0),
    'root_rx': breath(1.5, -1.2, 3.0),                     # chest lifts on the in-breath
    'wing_0_y': [(0, 0), (.75, -1.5), (1.5, 0), (2.15, -1.5), (2.8, 0), (3.0, 0)],   # ends early: tips lag .12 s
    # birds turn the head in quick snaps with still holds between (4-frame snaps)
    'head_rz': [(0, 0), (.45, 0), (.58, 16), (1.25, 17), (1.38, -9), (2.2, -8), (2.34, 0), (3.0, 0)],
    'head_ry': [(0, 0), (1.25, 0), (1.38, 9), (2.2, 8), (2.34, 0), (3.0, 0)],     # curious tilt
    'head_rx': [(0, 0), (.45, 0), (.58, -3), (1.25, -3), (1.38, 4), (2.2, 3), (2.34, 0), (3.0, 0)],
    'tail_rz': [(0, 0), (.4, 0), (1.1, 5), (1.85, -4), (2.45, 0), (3.0, 0)],   # done .5 s early: the lagged tips settle
})

# ------------------------------------------------------------------ idle_look (3.5 s): look round, shift weight
LOOK = Clip('idle_look', 3.5, {
    # the head leads the body by about 5 frames
    'head_rz': [(0, 0), (.2, 0), (.36, 30), (.95, 32), (1.08, 22), (1.4, 22), (1.56, -30), (2.05, -31), (2.18, -12),
                (2.75, -10), (2.92, 0), (3.5, 0)],
    'head_ry': [(0, 0), (.95, 0), (1.08, 13), (1.4, 12), (1.56, 0), (3.5, 0)],
    'head_rx': [(0, 0), (2.05, 0), (2.18, 18), (2.75, 16), (2.92, 0), (3.5, 0)],     # glance down
    'root_rz': [(0, 0), (.35, 0), (.8, 7), (1.6, 6), (2.15, -6), (2.7, -5), (3.15, 0), (3.5, 0)],
    'root_tx': [(0, 0), (.35, 0), (.85, .10), (1.6, .09), (2.2, -.10), (2.7, -.09), (3.15, 0), (3.5, 0)],
    'root_ry': [(0, 0), (.35, 0), (.85, 1.5), (1.6, 1.4), (2.2, -1.5), (2.7, -1.4), (3.15, 0), (3.5, 0)],
    'root_tz': [(0, 0), (.35, 0), (.6, -.02), (1.0, 0), (1.9, -.02), (2.3, 0), (3.5, 0)],
    'tail_rz': [(0, 0), (.45, 0), (.95, -6), (1.7, -5), (2.25, 6), (2.6, 5), (2.95, 0), (3.5, 0)],
    'wing_0_y': [(0, 0), (.5, 0), (.9, -2), (2.0, 1), (2.6, 0), (3.5, 0)],
})

# ------------------------------------------------------------------ idle_wing_stretch (4 s): two real wing beats
# shoulder abduction 'wing_0_y' (negative = out/up for the right wing): quick powered downstroke (5 frames), slower
# recovery (10 frames); elbow and wrist follow with WING_LAG, so the tips trail up on the downstroke and down on the
# recovery. 'wing_1_z'/'wing_2_z' unfold the elbow and wrist (negative = outward for the right wing).
STRETCH = Clip('idle_wing_stretch', 4.0, {
    'root_tz': [(0, 0), (.15, 0), (.4, -.07), (.75, .02), (1.0, .01), (1.17, .06), (1.5, .01), (1.67, .06), (2.0, .02),
                (2.5, .02), (3.1, -.02), (3.45, 0), (4.0, 0)],
    'root_rx': [(0, 0), (.4, 2), (.8, -3), (2.5, -3), (3.2, 0), (4.0, 0)],
    'wing_0_y': [(0, 0), (.4, 3), (.85, -30), (1.0, -32), (1.17, -8), (1.5, -32), (1.67, -8), (2.0, -30), (2.45, -28),
                 (3.15, 0), (4.0, 0)],
    'wing_0_x': [(0, 0), (.4, 0), (.85, 10), (2.45, 9), (3.15, 0), (4.0, 0)],         # back end rises with the lift
    'wing_1_z': [(0, 0), (.5, 0), (.95, -14), (2.45, -12), (3.0, 0), (4.0, 0)],
    'wing_2_z': [(0, 0), (.6, 0), (1.05, -18), (2.5, -15), (3.1, 0), (4.0, 0)],
    'head_rx': [(0, 0), (.4, -2), (.8, 3), (2.5, 3), (3.2, 0), (4.0, 0)],              # head stays level
    'head_rz': [(0, 0), (2.45, 0), (2.6, -10), (3.2, -9), (3.35, 0), (4.0, 0)],
    'tail_rx': [(0, 0), (.4, 0), (.9, -8), (1.2, -4), (1.55, -9), (1.85, -4), (2.5, -6), (3.3, 0), (4.0, 0)],  # fans up
})


# ------------------------------------------------------------------ walk (1.0 s loop, two steps)
class Walk:
    STRIDE = 1.2          # world units of foot travel per stance
    LIFT = .5             # foot lift at mid-swing
    DUTY = .6             # share of the cycle a foot is planted
    TOE_CURL = 12         # toes curl down in the air (degrees)
    CROUCH = -.22         # body lower while walking, so the knees bend
    BOB, SWAY, ROLL, YAW, LEAN = .07, .12, 2.5, 4.0, 3.0
    HEAD_BOB = .10        # head holds still in the world, then thrusts forward

    @staticmethod
    def foot(phase: float) -> tuple:
        """(forward offset y, lift z, toe curl deg) for one foot; phase 0 = touchdown"""
        w = Walk
        phase %= 1.0
        if phase < w.DUTY:                                    # planted: slides back under the moving body
            return (-w.STRIDE / 2 + w.STRIDE * phase / w.DUTY, 0.0, 0.0)
        # swing: Hermite curve that leaves and lands moving back at the planted (ground) speed, so the foot does not
        # pop at lift-off or touchdown; lift and toe curl start and end with zero speed (sin squared)
        u = (phase - w.DUTY) / (1 - w.DUTY)
        m = w.STRIDE * (1 - w.DUTY) / w.DUTY
        h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
        y = h00 * w.STRIDE / 2 + h10 * m - h01 * w.STRIDE / 2 + h11 * m
        up = math.sin(math.pi * u) ** 2
        return (y, w.LIFT * up, w.TOE_CURL * up)

    @staticmethod
    def body(phase: float) -> dict:
        w, two = Walk, 2 * math.pi
        half = (phase * 2) % 1.0                               # head bob repeats each step
        hold = .7
        if half < hold:
            head_y = -w.HEAD_BOB + 2 * w.HEAD_BOB * half / hold
        else:
            u = (half - hold) / (1 - hold)
            head_y = w.HEAD_BOB - 2 * w.HEAD_BOB * u * u * (3 - 2 * u)
        return {
            'root_tz': w.CROUCH - w.BOB * math.cos(2 * two * phase),     # low at touchdown, high at mid-stance
            'root_tx': w.SWAY * math.sin(two * phase),                     # over the planted foot
            'root_ry': w.ROLL * math.sin(two * phase),
            'root_rz': w.YAW * math.cos(two * phase),
            'root_rx': w.LEAN,
            'head_rx': -w.LEAN + 3 * max(0.0, math.sin(two * 2 * (phase - .35))),
            'head_ty': head_y,
            'head_rz': -w.YAW * math.cos(two * phase) * .8,                # gaze stays forward
            'wing_0_y': -2.5 * math.cos(2 * two * (phase - .08)),
            'tail_rz': -5 * math.sin(two * phase - .5),
            'tail_rx': 3 * math.cos(2 * two * phase - 1.0),
        }


WALK = Clip('walk', 1.0, {}, periodic=True, walk=Walk)
CLIPS = [IDLE, LOOK, STRETCH, WALK]
