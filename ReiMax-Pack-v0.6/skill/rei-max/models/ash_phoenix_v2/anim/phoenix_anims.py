"""Ash Phoenix v2 animation set (Rei Animation creature rules, 2026-12-04). Headless Blender, no window:
  blender.exe -b --factory-startup -P models/ash_phoenix_v2/anim/phoenix_anims.py -- <skill root> check|full [clip ...]
check: a few key frames per clip (3/4 + side), seam and foot checks printed. full: every frame, one GLB per clip.
Then: python models/ash_phoenix_v2/anim/finish.py (GIFs + one combined GLB)."""
import json
import math
import os
import re
import struct
import sys

import bpy
from mathutils import Euler, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clips as C  # noqa: E402
from rig import Rig  # noqa: E402

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ROOT = ARGS[0] if ARGS else os.getcwd()
MODE = ARGS[1] if len(ARGS) > 1 else 'check'
ONLY = set(ARGS[2:])
MODEL = os.path.join(ROOT, 'models', 'ash_phoenix_v2')
SRC = os.path.join(MODEL, 'out', 's4', 'model.glb')
OUT = os.path.join(MODEL, 'out', 'anim')
SIZE = 480
BACKGROUND = (.78, .8, .84)
CAMS = {'q': ((-8, -20, 11), (0, .3, 5.9), 14), 'side': ((22, -1, 6.5), (0, .6, 5.9), 15)}
CHECK_AT = {'idle': (.58, 1.38), 'idle_look': (.95, 2.2), 'idle_wing_stretch': (1.0, 1.17, 2.0, 2.8),
            'walk': (0, .25, .5, .8)}
FOOT_PARTS = ('legs_foot', 'legs_toe', 'legs_claw')


def eul(x: float, y: float, z: float) -> Quaternion:
    return Euler((math.radians(x), math.radians(y), math.radians(z)), 'XYZ').to_quaternion()


def chain_lag(clip, names: tuple, t: float, k: int, lag: float, scale: float = 1.0) -> Quaternion:
    """local rotation of segment k: the root motion replayed lag*k later, minus what the parent already turned"""
    def at(i):
        tt = t - i * lag
        return [clip.ch(n, tt) * scale if n else 0.0 for n in names]
    now = at(k)
    if k == 0:
        return eul(*now)
    before = at(k - 1)
    return eul(*(a - b for a, b in zip(now, before)))


def pose_at(rig: Rig, clip, t: float) -> dict:
    c = lambda n: clip.ch(n, t)  # noqa: E731
    p = {'root_r': eul(c('root_rx'), c('root_ry'), c('root_rz')),
         'root_t': Vector((c('root_tx'), c('root_ty'), c('root_tz'))),
         'head_r': eul(c('head_rx'), c('head_ry'), c('head_rz')), 'head_t': Vector((0, c('head_ty'), 0))}
    for tag, m in (('R', 1), ('L', -1)):
        for k in range(3):
            lagged = chain_lag(clip, ('wing_0_x', 'wing_0_y', None), t, k, C.WING_LAG)
            unfold = eul(0, 0, m * clip.ch(f'wing_{k}_z', t)) if k else Quaternion()
            if m < 0:                                       # mirror: rotations about Y and Z change sign
                lagged = Quaternion((lagged.w, lagged.x, -lagged.y, -lagged.z))
            p[f'wing_{tag}_{k}'] = lagged @ unfold
    p['tail'] = {}
    for idx, (chain, names) in enumerate(sorted(rig.chains.items())):
        scale, shift = 1 + .12 * idx, .03 * idx            # streamers differ a little, so they do not move as one
        p['tail'][chain] = [chain_lag(clip, ('tail_rx', None, 'tail_rz'), t - shift, i, C.TAIL_LAG, scale)
                            for i in range(len(names))]
    if clip.walk is not None:
        p['feet'] = {}
        for tag, off in (('R', 0.0), ('L', .5)):
            dy, lift, curl = clip.walk.foot(t / clip.duration + off)
            ank = rig.pivots[f'ankle_{tag}']
            p['feet'][tag] = (ank + Vector((0, dy, lift)), eul(curl, 0, 0))
    return p


def key_clip(rig: Rig, clip) -> int:
    rig.clear()
    prev, n = {}, clip.frames()
    for f in range(n + 1):
        rig.key(rig.pose(pose_at(rig, clip, f / C.FPS)), f + 1, prev)
    return n


def seam_report(rig: Rig, clip) -> str:
    """loop seam: pose and speed at the start and end (idles: both at rest; walk: equal)"""
    dt = 1 / C.FPS

    def at(t):
        return rig.pose(pose_at(rig, clip, t))
    a, b, a2, b2 = at(0), at(clip.duration), at(dt), at(clip.duration - dt)
    pose_gap = max((a[j][1] - b[j][1]).length for j in a)
    rot_gap = max(math.degrees(a[j][0].rotation_difference(b[j][0]).angle) for j in a)
    v0 = max((a2[j][1] - a[j][1]).length / dt for j in a)
    v1 = max((b[j][1] - b2[j][1]).length / dt for j in a)
    rest = max(a[j][1].length for j in a) if clip.walk is None else 0.0
    return (f'{clip.name}: seam pose gap {pose_gap:.4f} u, {rot_gap:.2f} deg; speed at start {v0:.3f} u/s, at end '
            f'{v1:.3f} u/s; start offset from rest {rest:.4f} u')


def foot_floor(rig: Rig, frames: list) -> float:
    low = 1e9
    feet = [o for o in rig.objs.values() if o.name.startswith(FOOT_PARTS)]
    for f in frames:
        bpy.context.scene.frame_set(f)
        for o in feet:
            mw = o.matrix_world
            low = min(low, min((mw @ v.co).z for v in o.data.vertices))
    return low


def setup_render(scene) -> dict:
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.image_settings.file_format = 'PNG'
    for mat in bpy.data.materials:   # Workbench reads diffuse_color; Forma names materials rgb_<r>_<g>_<b>
        m = re.match(r'rgb_([0-9.]+)_([0-9.]+)_([0-9.]+?)(\.\d{3})?$', mat.name)
        if m:
            mat.diffuse_color = (*(float(v) ** 2.2 for v in m.groups()[:3]), 1)
    scene.world = scene.world or bpy.data.worlds.new('World')
    scene.world.color = BACKGROUND
    scene.display.shading.background_type = 'WORLD'
    cams = {}
    for name, (loc, target, scale) in CAMS.items():
        data = bpy.data.cameras.new(name)
        data.type, data.ortho_scale = 'ORTHO', scale
        cam = bpy.data.objects.new('cam_' + name, data)
        scene.collection.objects.link(cam)
        cam.location = loc
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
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
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    scene = bpy.context.scene
    scene.render.fps = C.FPS
    rig = Rig(scene)
    print('groups', rig.build())
    print('pivots', {k: tuple(round(x, 2) for x in v) for k, v in rig.pivots.items() if 'tail' not in k})
    cams = setup_render(scene)
    os.makedirs(os.path.join(OUT, 'clips'), exist_ok=True)
    for clip in C.CLIPS:
        if ONLY and clip.name not in ONLY:
            continue
        n = key_clip(rig, clip)
        scene.frame_start, scene.frame_end = 1, n + 1
        print(seam_report(rig, clip))
        if MODE == 'check':
            frames = [round(t * C.FPS) + 1 for t in CHECK_AT[clip.name]]
            print(f'{clip.name}: lowest foot point {foot_floor(rig, frames):.3f} (ground 0)')
            for cname, cam in cams.items():
                render(scene, cam, os.path.join(OUT, 'check', clip.name, cname), frames)
            continue
        print(f'{clip.name}: lowest foot point {foot_floor(rig, list(range(1, n + 2, 3))):.3f} (ground 0)')
        glb = os.path.join(OUT, 'clips', clip.name + '.glb')
        bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', export_animations=True, export_frame_range=True)
        merge_clips(glb, clip.name)
        views = ('q', 'side') if clip.walk is not None or clip.name == 'idle_wing_stretch' else ('q',)
        for cname in views:
            render(scene, cams[cname], os.path.join(OUT, clip.name, cname), list(range(1, n + 1)))
    rig.clear()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'phoenix_anims.blend'))
    print('done', MODE)


if __name__ == '__main__':
    main()
