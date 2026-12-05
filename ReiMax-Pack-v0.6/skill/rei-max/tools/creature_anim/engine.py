"""Creature animation engine for Blender, headless (Rei Animation creature rules; generalised from the Ash Phoenix v2
rig). Run:
  blender.exe -b --factory-startup -P tools/creature_anim/engine.py -- <skill root> <model folder> check|full [clip ...]
The model folder holds anim/spec.py (joints, part assignment, legs, chains, clips). Writes <model>/out/anim/.

Rig: every joint is a flat empty whose matrix is its DELTA from rest; parts parent to it with an identity inverse.
Deltas compose in Python: D[j] = D[parent] @ T(pivot + t) @ R @ T(-pivot). Legs override with IK: a one-piece limb
aims at the foot target and slides along its length (hidden in the body, as R6 limbs translate); a two-piece limb
solves a 2-bone IK whose bend side comes from the rest pose. Feet keep a world orientation, so planted feet stay flat."""
import importlib.util
import json
import math
import os
import re
import struct
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import curves as C  # noqa: E402

SEAM_TOL = .001           # world units: loop seam and idle rest offset must stay under this
FLOOR_TOL = -.01         # lowest foot / hand point may not go lower (free hands sank .46 on the first chest beat)
MAX_SLIDE = .45           # world units a one-piece limb may slide into or out of the body
SIZE = 480
BACKGROUND = (.78, .8, .84)


def eul(x: float, y: float, z: float) -> Quaternion:
    return Euler((math.radians(x), math.radians(y), math.radians(z)), 'XYZ').to_quaternion()


def T(v) -> Matrix:
    return Matrix.Translation(Vector(v))


class Geo:
    """geometry helpers the spec uses to find pivots on the imported model"""

    def __init__(self, objs: dict):
        self.objs = objs

    def verts(self, name: str) -> list:
        o = self.objs[name]
        return [o.matrix_world @ v.co for v in o.data.vertices]

    def centre(self, name: str) -> Vector:
        vs = self.verts(name)
        return sum(vs, Vector()) / len(vs)

    def end(self, name: str, direction, share: float = .15) -> Vector:
        """average of the vertices furthest along a direction (the top of a leg: (0, 0, 1))"""
        d = Vector(direction).normalized()
        vs = sorted(self.verts(name), key=lambda v: -v.dot(d))
        k = max(1, int(len(vs) * share))
        return sum(vs[:k], Vector()) / k

    def nearest_mid(self, a: str, b: str) -> Vector:
        best = min(((p - q).length, tuple(p), tuple(q)) for p in self.verts(a) for q in self.verts(b))
        return (Vector(best[1]) + Vector(best[2])) / 2


def split(obj, point: Vector, normal: Vector, new_name: str):
    """cut a one-piece limb into two closed parts at a plane (an elbow for a straight arm): the original keeps the
    side behind the normal, the new object the side in front; both cut faces are capped. Animation-time only."""
    inv = obj.matrix_world.inverted()
    co, no = inv @ point, (inv.to_3x3() @ normal).normalized()
    other = obj.copy()
    other.data = obj.data.copy()
    other.name = new_name
    bpy.context.scene.collection.objects.link(other)
    for o, keep_front in ((obj, False), (other, True)):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, clear_inner=keep_front,
                               clear_outer=not keep_front)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
        bm.to_mesh(o.data)
        bm.free()
    return other


def load_spec(model_dir: str):
    path = os.path.join(model_dir, 'anim', 'spec.py')
    s = importlib.util.spec_from_file_location('spec', path)
    mod = importlib.util.module_from_spec(s)
    s.loader.exec_module(mod)
    return mod


class Rig:
    def __init__(self, scene, spec):
        self.spec, self.scene = spec, scene
        self.objs = {o.name: o for o in scene.objects if o.type == 'MESH'}
        geo = Geo(self.objs)
        for name, new_name, where in getattr(spec, 'SPLITS', []):        # elbows for one-piece arms
            point, normal = where(geo)
            split(self.objs[name], Vector(point), Vector(normal), new_name)
        self.objs = {o.name: o for o in scene.objects if o.type == 'MESH'}
        geo = Geo(self.objs)
        self.parent, self.pivot, self.order = {}, {}, []
        for name, parent, piv in spec.JOINTS:
            self.parent[name] = parent
            self.pivot[name] = Vector(piv(geo) if callable(piv) else piv)
            self.order.append(name)
        self.members = {}
        for n in self.objs:
            j = spec.assign(n, geo.centre(n))
            if j not in self.pivot:
                raise SystemExit(f'{n}: joint {j!r} is not in JOINTS')
            self.members[n] = j
        self.chain_of = {}
        for chain, c in getattr(spec, 'CHAINS', {}).items():
            for i, j in enumerate(c['joints']):
                self.chain_of[j] = (chain, i)
        self.legs = getattr(spec, 'LEGS', {})
        for leg in self.legs.values():
            up, lo, ft = leg['upper'], leg.get('lower'), leg['foot']
            leg['hip'], leg['ankle'] = self.pivot[up], self.pivot[ft]
            if leg.get('elbow'):                                          # reach mode: 2-bone IK with a pole
                h, e, a = leg['hip'], self.pivot[leg['elbow']], leg['ankle']
                leg['reach'] = {'knee': e, 'l1': (e - h).length, 'l2': (a - e).length,
                                'bend': Vector(leg['pole']).normalized(), 'lower': leg['elbow']}
            if lo:
                leg['knee'] = self.pivot[lo]
                a, k, h = leg['ankle'], leg['knee'], leg['hip']
                u = (a - h).normalized()
                leg['bend'] = ((k - h) - u * (k - h).dot(u)).normalized()
                leg['l1'], leg['l2'] = (k - h).length, (a - k).length
        self.joints = {}

    def build(self) -> dict:
        for j in self.order:
            e = bpy.data.objects.new(f'joint_{j}', None)
            e.empty_display_size = .3
            e.rotation_mode = 'QUATERNION'
            self.scene.collection.objects.link(e)
            self.joints[j] = e
        bpy.context.view_layer.update()
        for n, j in self.members.items():
            o = self.objs[n]
            mw = o.matrix_world.copy()
            o.parent = self.joints[j]
            o.matrix_parent_inverse = Matrix.Identity(4)
            o.matrix_world = mw
        counts = {}
        for j in self.members.values():
            counts[j] = counts.get(j, 0) + 1
        return counts

    # ------------------------------------------------------------------ pose
    def local(self, clip, j: str, t: float) -> Matrix:
        c = lambda n, tt=t: clip.ch(n, tt)  # noqa: E731
        rot = eul(c(j + '_rx'), c(j + '_ry'), c(j + '_rz'))
        if j in self.chain_of:
            chain, i = self.chain_of[j]
            spec = self.spec.CHAINS[chain]
            lag, drivers, gain = spec['lag'], spec['drivers'], spec.get('gain', 1.0)
            now = [c(d, t - i * lag) * gain ** i if d else 0.0 for d in drivers]
            before = [c(d, t - (i - 1) * lag) * gain ** (i - 1) if d else 0.0 for d in drivers] if i else [0, 0, 0]
            rot = eul(*(a - b for a, b in zip(now, before))) @ rot
        tr = Vector((c(j + '_tx'), c(j + '_ty'), c(j + '_tz')))
        p = self.pivot[j]
        return T(p + tr) @ rot.to_matrix().to_4x4() @ T(-p)

    def pose(self, clip, t: float) -> dict:
        D = {}
        free = getattr(clip, 'free', set())
        ik = {}
        for name, leg in self.legs.items():
            if name in free:
                continue
            if clip.gait is not None:
                dy, lift, curl = clip.gait.foot(name, t / clip.duration)
            else:                                       # idles may lift a planted foot (a stamp, a paw raise)
                dy, lift, curl = clip.ch(name + '_fy', t), clip.ch(name + '_fz', t), clip.ch(name + '_curl', t)
            ik[leg['upper']] = (name, leg, leg['ankle'] + Vector((0, dy, lift)), eul(curl, 0, 0))
        skip = set()
        for j in self.order:
            if j in skip:
                continue
            parent = D[self.parent[j]] if self.parent[j] else Matrix.Identity(4)
            if j in ik:
                name, leg, target, foot_r = ik[j]
                hand = eul(clip.ch(leg['foot'] + '_rx', t), clip.ch(leg['foot'] + '_ry', t), clip.ch(leg['foot'] + '_rz', t))
                w = clip.ch(name + '_reach', t) if 'reach' in leg else 0.0
                if w > 1e-4:                         # reach a point given in the reach parent's rest space
                    goal = D[leg['reach_parent']] @ Vector((clip.ch(name + '_px', t), clip.ch(name + '_py', t),
                                                            clip.ch(name + '_pz', t)))
                    face = None
                    if 'face' in leg:                # turn the strike face of the hand toward a direction
                        face = (Vector(leg['face']), D[leg['reach_parent']].to_quaternion() @ Vector(leg['face_to']))
                    shift = D[leg['reach_parent']].to_quaternion() @ Vector((clip.ch(name + '_sx', t), clip.ch(
                        name + '_sy', t), clip.ch(name + '_sz', t))) * w      # the shoulder slides (R6-style)
                    self._ik(D, parent, dict(leg, **leg['reach']), target.lerp(goal, w), hand, w, face, shift)
                    skip.update({leg['upper'], leg['elbow'], leg['foot']})
                else:
                    self._ik(D, parent, leg, target, hand @ foot_r)
                    skip.update({leg['upper'], leg.get('lower'), leg['foot']} - {None})
                continue
            D[j] = parent @ self.local(clip, j, t)
        return D

    def _ik(self, D, parent: Matrix, leg: dict, target: Vector, foot_r: Quaternion, follow: float = 0.0,
            face=None, shift=None) -> None:
        """follow > 0 (reach mode): the hand turns with the forearm (a wrist), blended in by the reach weight"""
        rp = parent.to_quaternion()
        hip0, ank0 = leg['hip'], leg['ankle']
        hip = parent @ hip0 + (shift if shift is not None else Vector())
        if 'knee' not in leg:                          # one-piece limb: aim and slide
            d0 = ank0 - hip0
            dn = target - hip
            r = (rp @ d0).rotation_difference(dn) @ rp
            slide = max(-MAX_SLIDE, min(MAX_SLIDE, dn.length - d0.length))
            top = hip + dn.normalized() * slide
            D[leg['upper']] = T(top) @ r.to_matrix().to_4x4() @ T(-hip0)
            end = D[leg['upper']] @ ank0
        else:                                          # two-piece limb: 2-bone IK, bend side from the rest pose
            knee0, l1, l2 = leg['knee'], leg['l1'], leg['l2']
            d = target - hip
            dist = min(d.length, (l1 + l2) * .999)
            u = d.normalized()
            w = rp @ leg['bend']
            w = (w - u * w.dot(u)).normalized()
            a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
            knee = hip + u * a + w * math.sqrt(max(0.0, l1 * l1 - a * a))
            end = hip + u * dist
            r1 = (rp @ (knee0 - hip0)).rotation_difference(knee - hip) @ rp
            D[leg['upper']] = T(hip) @ r1.to_matrix().to_4x4() @ T(-hip0)
            r2 = (r1 @ (ank0 - knee0)).rotation_difference(end - knee) @ r1
            D[leg['lower']] = T(knee) @ r2.to_matrix().to_4x4() @ T(-knee0)
            if follow > 0:
                hand_r = r2
                if face is not None:                   # twist about the forearm so the strike face points at face_to
                    axis = (end - knee).normalized()
                    now, want = r2 @ (foot_r @ face[0]), face[1]
                    a = (now - axis * now.dot(axis)).normalized()
                    b = (want - axis * want.dot(axis)).normalized()
                    ang = math.atan2(axis.dot(a.cross(b)), a.dot(b))
                    hand_r = Quaternion(axis, ang) @ r2
                foot_r = Quaternion().slerp(hand_r, min(1.0, follow)) @ foot_r
        D[leg['foot']] = T(end) @ foot_r.to_matrix().to_4x4() @ T(-ank0)

    def key(self, D: dict, frame: int, prev: dict) -> None:
        for j, m in D.items():
            loc, q, _ = m.decompose()
            if j in prev and prev[j].dot(q) < 0:
                q.negate()
            prev[j] = q
            e = self.joints[j]
            e.location, e.rotation_quaternion = loc, q
            e.keyframe_insert('location', frame=frame)
            e.keyframe_insert('rotation_quaternion', frame=frame)

    def clear(self) -> None:
        for e in self.joints.values():
            e.animation_data_clear()
            e.location, e.rotation_quaternion = Vector(), Quaternion()


# ---------------------------------------------------------------------- checks, render, export
def seam(rig: Rig, clip) -> str:
    dt = 1 / C.FPS

    def pts(t):
        D = rig.pose(clip, t)
        return {j: D[j] @ rig.pivot[j] for j in D}, D
    a, ma = pts(0)
    b, mb = pts(clip.duration)
    a2, _ = pts(dt)
    b2, _ = pts(clip.duration - dt)
    gap = max((a[j] - b[j]).length for j in a)
    rot = max(math.degrees(ma[j].to_quaternion().rotation_difference(mb[j].to_quaternion()).angle) for j in a)
    v0 = max((a2[j] - a[j]).length / dt for j in a)
    v1 = max((b[j] - b2[j]).length / dt for j in a)
    rest = 0.0 if clip.gait else max((a[j] - rig.pivot[j]).length for j in a)
    bad = gap > SEAM_TOL or rest > SEAM_TOL      # owner 2026-12-04: loops must join without a pop
    return (f'{clip.name}: {"FAIL " if bad else ""}seam gap {gap:.4f} u, {rot:.2f} deg; speed start {v0:.3f}, end '
            f'{v1:.3f} u/s; start offset from rest {rest:.4f} u')


def floor(rig: Rig, frames: list) -> float:
    feet = {leg['foot'] for leg in rig.legs.values()}
    objs = [rig.objs[n] for n, j in rig.members.items() if j in feet]
    low = 1e9
    for f in frames:
        bpy.context.scene.frame_set(f)
        for o in objs:
            mw = o.matrix_world
            low = min(low, min((mw @ v.co).z for v in o.data.vertices))
    return low


def setup_render(scene, rig: Rig) -> dict:
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.image_settings.file_format = 'PNG'
    for mat in bpy.data.materials:   # Forma names materials rgb_<r>_<g>_<b>; Workbench reads diffuse_color
        m = re.match(r'rgb_([0-9.]+)_([0-9.]+)_([0-9.]+?)(\.\d{3})?$', mat.name)
        if m:
            mat.diffuse_color = (*(float(v) ** 2.2 for v in m.groups()[:3]), 1)
    scene.world = scene.world or bpy.data.worlds.new('World')
    scene.world.color = BACKGROUND
    scene.display.shading.background_type = 'WORLD'
    vs = [o.matrix_world @ v.co for o in rig.objs.values() for v in o.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    centre, span = (lo + hi) / 2, max((hi - lo).x, (hi - lo).y, (hi - lo).z)
    views = getattr(rig.spec, 'CAMS', {'q': ((-.42, -.82, .38), 1.25), 'side': ((1, -.05, .12), 1.2)})
    cams = {}
    for name, (direction, scale) in views.items():
        data = bpy.data.cameras.new(name)
        data.type, data.ortho_scale = 'ORTHO', span * scale
        cam = bpy.data.objects.new('cam_' + name, data)
        scene.collection.objects.link(cam)
        cam.location = centre + Vector(direction).normalized() * span * 3
        cam.rotation_euler = (centre - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cams[name] = cam
    return cams


def render(scene, cam, folder: str, frames: list) -> None:
    os.makedirs(folder, exist_ok=True)
    scene.camera = cam
    for f in frames:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(folder, f'f{f:03d}.png')
        bpy.ops.render.render(write_still=True)


def merge_clips(path: str, name: str) -> None:
    """Blender writes one clip per animated joint; join them into one named clip"""
    with open(path, 'rb') as fh:
        data = fh.read()
    size = struct.unpack('<I', data[12:16])[0]
    gltf = json.loads(data[20:20 + size])
    merged = {'name': name, 'channels': [], 'samplers': []}
    for clip in gltf.get('animations', []):
        base = len(merged['samplers'])
        merged['samplers'] += clip['samplers']
        merged['channels'] += [dict(c, sampler=c['sampler'] + base) for c in clip['channels']]
    gltf['animations'] = [merged]
    text = json.dumps(gltf, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    rest = data[20 + size:]
    with open(path, 'wb') as fh:
        fh.write(data[:8] + struct.pack('<I', 20 + len(text) + len(rest)))
        fh.write(struct.pack('<I', len(text)) + b'JSON' + text + rest)


def main() -> None:
    args = sys.argv[sys.argv.index('--') + 1:]
    root, model, mode, only = args[0], args[1], args[2] if len(args) > 2 else 'check', set(args[3:])
    model_dir = os.path.join(root, 'models', model)
    spec = load_spec(model_dir)
    out = os.path.join(model_dir, 'out', 'anim')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(model_dir, spec.SRC))
    scene = bpy.context.scene
    scene.render.fps = C.FPS
    rig = Rig(scene, spec)
    print('groups', rig.build())
    cams = setup_render(scene, rig)
    os.makedirs(os.path.join(out, 'clips'), exist_ok=True)
    for clip in spec.CLIPS:
        if only and clip.name not in only:
            continue
        rig.clear()
        prev, n = {}, clip.frames()
        for f in range(n + 1):
            rig.key(rig.pose(clip, f / C.FPS), f + 1, prev)
        scene.frame_start, scene.frame_end = 1, n + 1
        print(seam(rig, clip))
        if mode == 'check':
            frames = [round(t * C.FPS) + 1 for t in spec.CHECK_AT[clip.name]]
            low = floor(rig, frames)
            print(f'{clip.name}: {"FAIL " if low < FLOOR_TOL else ""}lowest foot point {low:.3f}')
            for cname, cam in cams.items():
                render(scene, cam, os.path.join(out, 'check', clip.name, cname), frames)
            continue
        low = floor(rig, list(range(1, n + 2, 3)))
        print(f'{clip.name}: {"FAIL " if low < FLOOR_TOL else ""}lowest foot point {low:.3f}')
        glb = os.path.join(out, 'clips', clip.name + '.glb')
        bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', export_animations=True, export_frame_range=True)
        merge_clips(glb, clip.name)
        for cname in getattr(spec, 'VIEWS', {}).get(clip.name, ('q',)):
            render(scene, cams[cname], os.path.join(out, clip.name, cname), list(range(1, n + 1)))
    rig.clear()
    print('done', mode)


if __name__ == '__main__':
    main()
