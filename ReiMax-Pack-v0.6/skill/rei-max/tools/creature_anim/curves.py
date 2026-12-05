"""Creature animation curves (Rei Animation rules; generalised from models/ash_phoenix_v2/anim/clips.py).
Pure math, no bpy. A Clip holds channels of (time s, value) keys evaluated with monotone cubic (PCHIP) curves:
holds stay still, nothing overshoots between keys. Idles start and end on the shared rest pose with zero speed, so
they chain in any order. A walk is periodic and carries a Gait for the feet.

Channel names: '<joint>_rx|ry|rz' (degrees, local, about world axes at rest: X right, Y back, Z up) and
'<joint>_tx|ty|tz' (world units). A chain driver '<chain>_rx|ry|rz' is replayed down the chain with a lag per segment."""
import math

FPS = 30


def pchip(keys: list, t: float) -> float:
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
    return ((2 * s ** 3 - 3 * s ** 2 + 1) * vs[i] + (s ** 3 - 2 * s ** 2 + s) * h * m[i]
            + (-2 * s ** 3 + 3 * s ** 2) * vs[i + 1] + (s ** 3 - s ** 2) * h * m[i + 1])


def wave(amp: float, cycles: int, duration: float, phase: float = 0.0, steps: int = 8) -> list:
    """keys for a smooth periodic wave that is zero with zero speed at both ends of an idle (windowed)"""
    keys = []
    for i in range(cycles * steps + 1):
        t = i * duration / (cycles * steps)
        env = math.sin(math.pi * t / duration) ** 2
        keys.append((t, amp * env * math.sin(2 * math.pi * cycles * t / duration + phase)))
    return keys


class Gait:
    """in-place walk: each foot is planted for DUTY of the cycle and slides back under the body, then swings
    forward on a Hermite curve that leaves and lands at ground speed (no pop at lift-off or touchdown)"""

    def __init__(self, stride: float, lift: float, duty: float, phases: dict, curl: float = 0.0, body=None):
        self.stride, self.lift, self.duty, self.phases, self.curl, self.body = stride, lift, duty, phases, curl, body

    def foot(self, leg: str, cycle_phase: float) -> tuple:
        """(forward offset y, lift z, curl deg) for one leg; phase 0 = touchdown"""
        p = (cycle_phase + self.phases[leg]) % 1.0
        s, d = self.stride, self.duty
        if p < d:
            return (-s / 2 + s * p / d, 0.0, 0.0)
        u = (p - d) / (1 - d)
        m = s * (1 - d) / d
        y = ((2 * u ** 3 - 3 * u ** 2 + 1) * s / 2 + (u ** 3 - 2 * u ** 2 + u) * m
             - (-2 * u ** 3 + 3 * u ** 2) * s / 2 + (u ** 3 - u ** 2) * m)
        up = math.sin(math.pi * u) ** 2
        return (y, self.lift * up, self.curl * up)


class Clip:
    def __init__(self, name: str, duration: float, channels: dict = None, gait: Gait = None):
        self.name, self.duration, self.channels, self.gait = name, duration, channels or {}, gait

    def frames(self) -> int:
        return round(self.duration * FPS)

    def ch(self, name: str, t: float) -> float:
        if self.gait is not None:
            return self.gait.body(t % self.duration / self.duration).get(name, 0.0) if self.gait.body else 0.0
        keys = self.channels.get(name)
        return pchip(keys, t) if keys else 0.0
