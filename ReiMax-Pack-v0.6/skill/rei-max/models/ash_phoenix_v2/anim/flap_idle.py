"""Ash Phoenix v2: first animation (owner 2026-12-04: 'just animate this model right now, in Blender').
Rigid groups of the S4 GLB turn about joints placed in sheet coordinates; feet stay planted.
Run headless (no window, does not touch an open Blender session):
  blender.exe -b --factory-startup -P models/ash_phoenix_v2/anim/flap_idle.py -- <skill root>
Writes out/anim/: phoenix_flap_idle.glb (animated), phoenix_flap_idle.blend, frames/*.png (3/4 view)."""
import json
import math
import os
import re
import struct
import sys

import bpy

ROOT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else os.getcwd()
MODEL = os.path.join(ROOT, 'models', 'ash_phoenix_v2')
SRC = os.path.join(MODEL, 'out', 's4', 'model.glb')
OUT = os.path.join(MODEL, 'out', 'anim')

FPS = 24
CLIP_NAME = "flap_idle"
FRAMES = 48                     # 2 s loop, frame 1 == frame 49
WING_PIVOT = (90, 560, 230)     # shoulder joint (sheet dx, s, r), from build/common.py
NECK_PIVOT = (0, 500, 222)      # head turns about the top of the neck
TAIL_PIVOT = (0, 630, 450)      # streamer roots
WING_SPREAD = 34                # degrees the folded wing swings out and up at each beat
WING_LIFT = 10                  # degrees the back of the wing rises with the beat (+X tips the back up)
HEAD_TURN = 12                  # look left and right
HEAD_NOD = 6                    # small nod on each beat
TAIL_SWAY = 9
RENDER_SIZE = 480
BACKGROUND = (.78, .8, .84)
STATIC_WING = ('wings_wing_root',)   # the shoulder root bridges body and wing: stays on the body


def world(dx: float, s: float, r: float) -> tuple:
    """sheet pixels -> Blender world (same as Forma: Z up, nose toward -Y)"""
    return (dx * .02, (s - 600) * .02, (667 - r) * .02)


def centre_x(obj) -> float:
    vs = obj.data.vertices
    return sum((obj.matrix_world @ v.co).x for v in vs) / max(1, len(vs))


def group_of(obj) -> str:
    n = obj.name
    if n.startswith('head_'):
        return 'head'
    if n.startswith('tail_'):
        return 'tail'
    if n.startswith(('wings_', 'feathers_')) and not n.startswith(STATIC_WING):
        return 'wing_R' if centre_x(obj) > 0 else 'wing_L'
    return 'body'


def joint(name: str, loc: tuple):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = .4
    e.location = loc
    e.rotation_mode = 'XYZ'
    bpy.context.scene.collection.objects.link(e)
    return e


def parent_keep(obj, parent) -> None:
    mw = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_parent_inverse = parent.matrix_world.inverted()
    obj.matrix_world = mw


def beat(f: int) -> float:
    """0 at rest, 1 at full spread; two beats per loop"""
    t = (f - 1) / FRAMES * 2 % 1
    return math.sin(math.pi * t) ** 2


def key_all(joints: dict) -> None:
    for f in range(1, FRAMES + 2):
        b, t = beat(f), (f - 1) / FRAMES * 2 * math.pi
        for side, sign in (('R', 1), ('L', -1)):
            w = joints['wing_' + side]
            w.rotation_euler = (math.radians(WING_LIFT * b), math.radians(-sign * WING_SPREAD * b), 0)
            w.keyframe_insert('rotation_euler', frame=f)
        h = joints['head']
        h.rotation_euler = (math.radians(HEAD_NOD * b), 0, math.radians(HEAD_TURN * math.sin(t / 2)))
        h.keyframe_insert('rotation_euler', frame=f)
        tl = joints['tail']
        tl.rotation_euler = (math.radians(3 * math.sin(t)), 0, math.radians(TAIL_SWAY * math.sin(t / 2 + 1.2)))
        tl.keyframe_insert('rotation_euler', frame=f)


def setup_render(scene) -> None:
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.render.resolution_x = scene.render.resolution_y = RENDER_SIZE
    scene.render.image_settings.file_format = 'PNG'
    for mat in bpy.data.materials:   # Workbench reads diffuse_color; Forma names materials rgb_<r>_<g>_<b>
        m = re.match(r'rgb_([0-9.]+)_([0-9.]+)_([0-9.]+?)(\.\d{3})?$', mat.name)
        if m:
            mat.diffuse_color = (*(float(v) ** 2.2 for v in m.groups()[:3]), 1)   # sRGB name -> linear
    scene.world = scene.world or bpy.data.worlds.new('World')
    scene.world.color = BACKGROUND
    scene.display.shading.background_type = 'WORLD'
    cam_data = bpy.data.cameras.new('cam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 14
    cam = bpy.data.objects.new('cam', cam_data)
    scene.collection.objects.link(cam)
    target = (0, .3, 5.9)
    cam.location = (-8, -20, 11)
    d = [t - c for t, c in zip(target, cam.location)]
    cam.rotation_euler = (math.atan2(math.hypot(d[0], d[1]), -d[2]), 0, math.atan2(d[1], d[0]) - math.pi / 2)
    scene.camera = cam


def merge_clips(path: str, name: str) -> None:
    """Blender writes one clip per animated joint; viewers play one clip at a time, so join them into one."""
    with open(path, 'rb') as fh:
        data = fh.read()
    size = struct.unpack('<I', data[12:16])[0]
    gltf = json.loads(data[20:20 + size])
    clips = gltf.get('animations', [])
    if len(clips) < 2:
        return
    merged = {'name': name, 'channels': [], 'samplers': []}
    for clip in clips:
        base = len(merged['samplers'])
        merged['samplers'] += clip['samplers']
        merged['channels'] += [dict(c, sampler=c['sampler'] + base) for c in clip['channels']]
    gltf['animations'] = [merged]
    text = json.dumps(gltf, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    rest = data[20 + size:]
    with open(path, 'wb') as fh:
        fh.write(data[:8] + struct.pack('<I', 12 + 8 + len(text) + len(rest)))
        fh.write(struct.pack('<I', len(text)) + b'JSON' + text + rest)
    print('merged', len(clips), 'clips into', name)


def main() -> None:
    os.makedirs(os.path.join(OUT, 'frames'), exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    scene = bpy.context.scene
    scene.render.fps, scene.frame_start, scene.frame_end = FPS, 1, FRAMES
    parts = [o for o in scene.objects if o.type == 'MESH']
    joints = {'head': joint('joint_head', world(*NECK_PIVOT)), 'tail': joint('joint_tail', world(*TAIL_PIVOT)),
              'wing_R': joint('joint_wing_R', world(*WING_PIVOT)),
              'wing_L': joint('joint_wing_L', world(-WING_PIVOT[0], *WING_PIVOT[1:]))}
    bpy.context.view_layer.update()      # joints' world matrices must be current before parts attach
    counts = {}
    for o in parts:
        g = group_of(o)
        counts[g] = counts.get(g, 0) + 1
        if g != 'body':
            parent_keep(o, joints[g])
    print('groups', counts)
    key_all(joints)
    setup_render(scene)
    glb = os.path.join(OUT, 'phoenix_flap_idle.glb')
    bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', export_animations=True, export_frame_range=True)
    merge_clips(glb, CLIP_NAME)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'phoenix_flap_idle.blend'))
    frames = [int(a) for a in os.environ.get('PHOENIX_FRAMES', '').split(',') if a] or range(1, FRAMES + 1)
    for f in frames:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(OUT, 'frames', f'f{f:03d}.png')
        bpy.ops.render.render(write_still=True)
    print('done', len(list(frames)), 'frames')


main()
