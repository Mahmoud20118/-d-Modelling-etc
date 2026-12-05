"""Measure contact instead of guessing from pictures (owner correction 2026-12-04: three picture rounds missed the
gorilla's fists hitting the face; one probe found the cause). Headless Blender:
  blender.exe -b --factory-startup -P tools/creature_anim/probe.py -- <skill root> <model> <clip> <times> <partA> <partB>
<times> comma separated seconds; <partA>/<partB> are part names (or comma lists) in the model GLB. Prints, per time,
the nearest distance between the two groups, both centres and the height of A's lowest point. Use it for any gesture
that must touch something (fist on chest, paw on ground, jaw closing, wing folding against the body)."""
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402


def main() -> None:
    args = sys.argv[sys.argv.index('--') + 1:]
    root, model, clip_name, times, a_names, b_names = args[:6]
    model_dir = os.path.join(root, 'models', model)
    spec = E.load_spec(model_dir)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(model_dir, spec.SRC))
    rig = E.Rig(bpy.context.scene, spec)
    clip = next(c for c in spec.CLIPS if c.name == clip_name)

    def points(D, names):
        out = []
        for n in names.split(','):
            o = rig.objs[n]
            m = D[rig.members[n]]
            out += [m @ (o.matrix_world @ v.co) for v in o.data.vertices]
        return out

    for t in (float(x) for x in times.split(',')):
        D = rig.pose(clip, t)
        a, b = points(D, a_names), points(D, b_names)
        ca, cb = sum(a, Vector()) / len(a), sum(b, Vector()) / len(b)
        gap = min((p - q).length for p in a for q in b)
        print(f't={t:.2f}s gap {gap:.3f}  A centre {tuple(round(x, 2) for x in ca)}  B centre '
              f'{tuple(round(x, 2) for x in cb)}  A lowest z {min(p.z for p in a):.3f}')


main()
