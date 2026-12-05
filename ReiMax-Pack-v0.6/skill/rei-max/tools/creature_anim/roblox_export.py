"""Export a rigged creature for Roblox (headless Blender). Owner standing rule: Roblox files go to
%USERPROFILE%\\Documents\\RoReiExport.
  blender.exe -b --factory-startup -P tools/creature_anim/roblox_export.py -- <skill root> <model folder>
Writes <name>.glb (meshes only, every part renamed '<joint>__<part>' so Studio can rebuild the rig from names alone)
and <name>_anim.json (Blender-space joint pivots and, per clip, per frame at 30 fps, each joint's world DELTA from
rest as location + quaternion). tools/creature_anim/roblox_clips.py turns the JSON into Roblox animations."""
import json
import re
import os
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT_DIR = __import__('os').path.join(__import__('os').path.expanduser('~'), 'Documents', 'RoReiExport')
PHOENIX = 'ash_phoenix_v2'
MAX_PARTS = 450         # parts per uploaded file
STUD_PITCH = 0.2        # world units per stud, the same on every creature (style-studs.md); Studio tiles one stud image


def stud_uvs(obj) -> None:
    """flat stud texture coordinates, as Forma's studs(): each face projected on its dominant axis, 1 UV unit = 1
    stud, in WORLD space so the stud size is the same on every part"""
    mw = obj.matrix_world
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = (mw.to_3x3() @ f.normal)
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            p = mw @ loop.vert.co
            u, v = (p.x, p.y) if az >= ax and az >= ay else ((p.x, p.z) if ay >= ax else (p.y, p.z))
            loop[uv].uv = (u / STUD_PITCH, v / STUD_PITCH)
    bm.to_mesh(obj.data)
    bm.free()


def engine_creature(root: str, model: str):
    import curves as C
    import engine as E
    model_dir = os.path.join(root, 'models', model)
    spec = E.load_spec(model_dir)
    bpy.ops.import_scene.gltf(filepath=os.path.join(model_dir, spec.SRC))
    rig = E.Rig(bpy.context.scene, spec)

    def frames(clip):
        for f in range(clip.frames() + 1):
            D = rig.pose(clip, f / C.FPS)
            yield {j: m.decompose()[:2] for j, m in D.items()}
    return rig.objs, rig.members, dict(rig.pivot), spec.CLIPS, frames


def phoenix(root: str):
    model_dir = os.path.join(root, 'models', PHOENIX)
    sys.path.insert(0, os.path.join(model_dir, 'anim'))
    import clips as PC
    import phoenix_anims as PA
    from rig import Rig
    bpy.ops.import_scene.gltf(filepath=os.path.join(model_dir, 'out', 's4', 'model.glb'))
    rig = Rig(bpy.context.scene)
    pv = dict(rig.pivots)
    piv = {'root': pv['root'], 'head': pv['head']}
    for s in 'RL':
        piv.update({f'wing_{s}_0': pv[f'shoulder_{s}'], f'wing_{s}_1': pv[f'elbow_{s}'], f'wing_{s}_2': pv[f'wrist_{s}'],
                    f'thigh_{s}': pv[f'hip_{s}'], f'shin_{s}': pv[f'knee_{s}'], f'foot_{s}': pv[f'ankle_{s}']})
    piv.update({k: v for k, v in pv.items() if k.startswith('tail_')})

    def frames(clip):
        for f in range(clip.frames() + 1):
            out = rig.pose(PA.pose_at(rig, clip, f / PC.FPS))
            yield {j: (t, r) for j, (r, t) in out.items()}
    return rig.objs, rig.members, piv, PC.CLIPS, frames


def main() -> None:
    args = sys.argv[sys.argv.index('--') + 1:]
    root, model = args[0], args[1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs, members, pivots, clips, frames = phoenix(root) if model == PHOENIX else engine_creature(root, model)
    os.makedirs(OUT_DIR, exist_ok=True)
    def label(name):           # '<joint>__<rrggbb>__<part>': Studio reads the joint AND the colour off the name
        o = objs[name]
        hx = 'ffffff'
        if o.active_material is not None:
            m = re.match(r'rgb_([0-9.]+)_([0-9.]+)_([0-9.]+?)(\.\d{3})?$', o.active_material.name)
            if m:                  # Forma stores sRGB values: use them as they are
                hx = '%02x%02x%02x' % tuple(round(float(v) * 255) for v in m.groups()[:3])
        return f'{members[name]}__{hx}__{name}'
    labels = {name: label(name) for name in objs}
    data = {'model': model, 'fps': 30, 'pivots': {j: list(v) for j, v in pivots.items()}, 'centres': {}, 'clips': {}}
    for name, o in objs.items():                      # rest bounding-box centres (Roblox MeshPart.Position)
        vs = [o.matrix_world @ v.co for v in o.data.vertices]
        data['centres'][labels[name]] = [(min(v[i] for v in vs) + max(v[i] for v in vs)) / 2
                                                       for i in range(3)]
    for clip in clips:
        keys = []
        for pose in frames(clip):
            keys.append({j: [round(x, 5) for x in list(loc) + list(q)] for j, (loc, q) in pose.items()})
        data['clips'][clip.name] = {'duration': clip.duration, 'loop': True, 'frames': keys}
        print('clip', clip.name, len(keys), 'frames')
    for name, o in objs.items():
        o.name = labels[name]
        for layer in list(o.data.uv_layers)[1:]:
            o.data.uv_layers.remove(layer)
        stud_uvs(o)
    # Open Cloud failed ('Unknown Error') on the 787-part phoenix while 481 parts went through: files over
    # MAX_PARTS parts are split into numbered pieces, joined again in Studio (the rig reads joints from the names)
    names = sorted(objs)
    pieces = [names[i:i + MAX_PARTS] for i in range(0, len(names), MAX_PARTS)]
    for k, piece in enumerate(pieces):
        bpy.ops.object.select_all(action='DESELECT')
        for n in piece:
            objs[n].select_set(True)
        glb = os.path.join(OUT_DIR, model + (f'_{k + 1}' if len(pieces) > 1 else '') + '.glb')
        bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_animations=False,
                                  export_image_format='NONE')   # colours + stud UVs; the stud image is applied in Studio
    with open(os.path.join(OUT_DIR, model + '_anim.json'), 'w', encoding='utf-8') as fh:
        json.dump(data, fh, separators=(',', ':'))
    print('wrote', glb, len(objs), 'parts', len(pivots), 'joints')


main()
