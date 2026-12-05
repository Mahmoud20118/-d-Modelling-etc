"""Ash Phoenix v2 rigid rig for Blender (Rei Animation creature rules, 2026-12-04).

Every joint is a flat (unparented) empty whose matrix is the joint's DELTA from rest: parts parented to it with an
identity parent-inverse stay put at rest. Rig.pose() composes the hierarchy in Python (root -> legs / wings / head /
tail chains), so the GLB gets one node per joint and the curves stay simple. Joints in sheet pixels (dx, s, r) of
refs/sheet.png, from build/limbs.py, build/common.py and the wing-bone geometry."""
import math
import re

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT_PIVOT = (0, 566, 420)      # hip centre: body bob, sway and turn
HIP = (40, 566, 400)            # thigh top (limbs.THIGH[0])
KNEE = (40, 596, 508)           # thigh bottom / shin top (limbs.THIGH[-1], SHIN[0])
ANKLE = (40, 578, 628)          # shin bottom inside the lower cuff (limbs.SHIN[-1])
NECK = (0, 500, 222)            # head turns about the top of the neck
SHOULDER = (90, 560, 230)       # common.WING_PIVOT
BRIDGE = ('plumage_rootin', 'plumage_rootback', 'plumage_rootfront', 'wings_wing_root')   # body-to-wing: stay on body
SHIN_PARTS = ('legs_shin', 'legs_band')
FOOT_PARTS = ('legs_foot', 'legs_toe', 'legs_claw')


def world(dx: float, s: float, r: float) -> Vector:
    """sheet pixels -> Blender world (as Forma: Z up, nose toward -Y)"""
    return Vector((dx * .02, (s - 600) * .02, (667 - r) * .02))


def side(p, sign: int) -> Vector:
    return world(sign * p[0], p[1], p[2])


def verts(obj) -> list:
    return [obj.matrix_world @ v.co for v in obj.data.vertices]


def centre(obj) -> Vector:
    vs = verts(obj)
    return sum(vs, Vector()) / max(1, len(vs))


def nearest_mid(a, b) -> Vector:
    """midpoint of the closest vertex pair of two objects: the joint between two touching segments"""
    best = min(((p - q).length, tuple(p), tuple(q)) for p in verts(a) for q in verts(b))
    return (Vector(best[1]) + Vector(best[2])) / 2


class Rig:
    def __init__(self, scene):
        self.scene = scene
        self.joints, self.pivots, self.members = {}, {}, {}
        objs = {o.name: o for o in scene.objects if o.type == 'MESH'}
        self.objs = objs
        for s, tag in ((1, 'R'), (-1, 'L')):
            self.pivots.update({f'hip_{tag}': side(HIP, s), f'knee_{tag}': side(KNEE, s),
                                f'ankle_{tag}': side(ANKLE, s), f'shoulder_{tag}': side(SHOULDER, s)})
            b0, b1, b2 = (objs[f'wings_wing_bone_{k}_{tag}'] for k in range(3))
            self.pivots[f'elbow_{tag}'] = nearest_mid(b0, b1)
            self.pivots[f'wrist_{tag}'] = nearest_mid(b1, b2)
        self.pivots['root'], self.pivots['head'] = world(*ROOT_PIVOT), world(*NECK)
        self.chains = self._tail_chains(objs)
        for name, obj in objs.items():
            self._assign(name, obj)
        self.rest_leg = {t: ((self.pivots[f'knee_{t}'] - self.pivots[f'hip_{t}']).length,
                             (self.pivots[f'ankle_{t}'] - self.pivots[f'knee_{t}']).length) for t in 'RL'}

    # ---------------------------------------------------------------- part groups
    def _tail_chains(self, objs) -> dict:
        chains = {}
        for name in objs:
            m = re.match(r'tail_(\w+?)_(?:streamer_(?:([LR])_)?(\d+)|tip(?:_([LR]))?)$', name)
            if not m:
                continue
            colour, s1, k, s2 = m.groups()
            key = colour + ('_' + (s1 or s2) if (s1 or s2) else '')
            chains.setdefault(key, []).append((int(k) if k is not None else 99, name))
        out = {}
        for key, segs in chains.items():
            names = [n for _, n in sorted(segs)]
            out[key] = names
            for i, n in enumerate(names):
                j = f'tail_{key}_{i}'
                if i == 0:
                    front = sorted(verts(objs[n]), key=lambda v: v.y)[:4]
                    self.pivots[j] = sum(front, Vector()) / len(front)
                else:
                    self.pivots[j] = nearest_mid(objs[names[i - 1]], objs[n])
                self.members[n] = j
        return out

    def _wing_segment(self, obj, tag: str) -> str:
        y = centre(obj).y
        if y < self.pivots[f'elbow_{tag}'].y:
            return f'wing_{tag}_0'
        return f'wing_{tag}_1' if y < self.pivots[f'wrist_{tag}'].y else f'wing_{tag}_2'

    def _assign(self, name: str, obj) -> None:
        if name in self.members:
            return
        tag = 'R' if centre(obj).x > 0 else 'L'
        if name.startswith('head_'):
            j = 'head'
        elif name.startswith(BRIDGE):
            j = 'root'
        elif name.startswith(('wings_', 'feathers_')):
            j = self._wing_segment(obj, tag)
        elif name.startswith(('legs_thigh', 'plumage_thigh')):
            j = f'thigh_{tag}'
        elif name.startswith(SHIN_PARTS):
            j = f'shin_{tag}'
        elif name.startswith(FOOT_PARTS):
            j = f'foot_{tag}'
        else:
            j = 'root'
        self.members[name] = j

    def build(self) -> dict:
        for j in sorted(set(self.members.values())):
            e = bpy.data.objects.new(f'joint_{j}', None)
            e.empty_display_size = .3
            e.rotation_mode = 'QUATERNION'
            self.scene.collection.objects.link(e)
            self.joints[j] = e
        bpy.context.view_layer.update()
        for name, j in self.members.items():
            o = self.objs[name]
            mw = o.matrix_world.copy()
            o.parent = self.joints[j]
            o.matrix_parent_inverse = Matrix.Identity(4)
            o.matrix_world = mw
        counts = {}
        for j in self.members.values():
            counts[j] = counts.get(j, 0) + 1
        return counts

    # ---------------------------------------------------------------- pose
    def pose(self, p: dict) -> dict:
        """p: root_t (Vector, world), root_r (Quaternion), head_r, head_t (body frame), wing_<tag>_<k> (local quats),
        feet {tag: (ankle world Vector, foot world Quaternion)}, tail_r, tail {chain: [local quats]}.
        Returns joint name -> (rotation, translation) deltas from rest."""
        out = {}
        rr, rt = p.get('root_r', Quaternion()), p.get('root_t', Vector())
        root_p = self.pivots['root']

        def body(v):   # a rest point carried by the root
            return rr @ (v - root_p) + root_p + rt

        def carried(j, v):   # a rest point carried by joint j's delta
            rot, t = out[j]
            return rot @ v + t
        out['root'] = (rr, body(root_p) - rr @ root_p)
        hr = rr @ p.get('head_r', Quaternion())
        piv = self.pivots['head']
        out['head'] = (hr, body(piv) + rr @ p.get('head_t', Vector()) - hr @ piv)
        for tag in 'RL':
            rot = rr
            for k, name in enumerate(('shoulder', 'elbow', 'wrist')):
                rot = rot @ p.get(f'wing_{tag}_{k}', Quaternion())
                piv = self.pivots[f'{name}_{tag}']
                new = body(piv) if k == 0 else carried(f'wing_{tag}_{k - 1}', piv)
                out[f'wing_{tag}_{k}'] = (rot, new - rot @ piv)
            self._leg(out, tag, rr, body, p.get('feet', {}).get(tag))
        tail = p.get('tail', {})
        for chain, names in self.chains.items():
            rot, prev = rr @ p.get('tail_r', Quaternion()), None
            for i in range(len(names)):
                j = f'tail_{chain}_{i}'
                locs = tail.get(chain)
                rot = rot @ (locs[i] if locs else Quaternion())
                piv = self.pivots[j]
                new = body(piv) if prev is None else carried(prev, piv)
                out[j] = (rot, new - rot @ piv)
                prev = j
        return out

    def _leg(self, out, tag, rr, body, foot) -> None:
        hip0, knee0, ank0 = (self.pivots[f'{n}_{tag}'] for n in ('hip', 'knee', 'ankle'))
        target, foot_r = foot if foot else (ank0.copy(), Quaternion())
        hip = body(hip0)
        l1, l2 = self.rest_leg[tag]
        d = target - hip
        dist = min(d.length, (l1 + l2) * .999)
        u = d.normalized()
        back = rr @ Vector((0, 1, 0))
        w = (back - u * back.dot(u)).normalized()           # the knee (hock) bends backward
        a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
        h = math.sqrt(max(0.0, l1 * l1 - a * a))
        knee = hip + u * a + w * h
        ankle = hip + u * dist
        r_th = (rr @ (knee0 - hip0)).rotation_difference(knee - hip) @ rr
        out[f'thigh_{tag}'] = (r_th, hip - r_th @ hip0)
        r_sh = (r_th @ (ank0 - knee0)).rotation_difference(ankle - knee) @ r_th
        out[f'shin_{tag}'] = (r_sh, knee - r_sh @ knee0)
        out[f'foot_{tag}'] = (foot_r, ankle - foot_r @ ank0)

    def key(self, deltas: dict, frame: int, prev: dict) -> None:
        for j, (rot, t) in deltas.items():
            e = self.joints.get(j)
            if e is None:
                continue
            q = rot.copy()
            if j in prev and prev[j].dot(q) < 0:
                q.negate()                                   # quaternion continuity (no flip between frames)
            prev[j] = q
            e.rotation_quaternion, e.location = q, t
            e.keyframe_insert('rotation_quaternion', frame=frame)
            e.keyframe_insert('location', frame=frame)

    def clear(self) -> None:
        for e in self.joints.values():
            e.animation_data_clear()
            e.rotation_quaternion, e.location = Quaternion(), Vector()
