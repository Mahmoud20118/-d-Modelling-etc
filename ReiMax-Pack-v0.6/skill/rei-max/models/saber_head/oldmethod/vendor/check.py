"""Check gate for a faceted creature build. Run from this folder:

blender -b --factory-startup --python check.py -- <empty scratch folder>

Reports loose parts, fang clipping, whether hidden-surface removal changed the picture, and (when the
exported GLB exists) its part count, triangle count and textures. Exits 1 on loose parts, fang clipping, a missing
GLB, or a GLB whose part or triangle count differs from mesh_report.json.
"""
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT_PART = 'torso core'                     # every other part must touch something that leads here
FANG = 'saber fang'                          # name stem of the two big teeth
GUM_ROW = 412                                # fang points below this row (head coordinates) must be free
MOUTH_PARTS = ('muzzle', 'nose', 'jaw', 'philtrum', 'chin plate')
VIEWS = ['front', 'left', 'back', 'top', 'underside', 'three_quarter', 'back_quarter', 'head_quarter']


def load_build():
    source = open(os.path.join(HERE, 'build.py'), encoding='utf8').read().replace('\nmain()\n', '\n')
    names = {'__file__': os.path.join(HERE, 'build.py')}
    exec(compile(source, 'build.py', 'exec'), names)
    return names


def inside(point, tree):
    hits, origin, ray = 0, point.copy(), Vector((0.5773, 0.5775, 0.5772))
    for _ in range(80):
        hit = tree.ray_cast(origin, ray)[0]
        if hit is None:
            break
        hits += 1
        origin = hit + ray * 1e-4
    return hits % 2 == 1


def attachment_and_fangs(meshes, head):
    trees, boxes = [], []
    for o in meshes:
        co = [o.matrix_world @ v.co for v in o.data.vertices]
        trees.append(BVHTree.FromPolygons(co, [list(p.vertices) for p in o.data.polygons], epsilon=0.006))
        boxes.append(([min(c[i] for c in co) - .01 for i in range(3)],
                      [max(c[i] for c in co) + .01 for i in range(3)], co))
    count = len(meshes)
    near = [set() for _ in range(count)]
    for i in range(count):
        for j in range(i + 1, count):
            if any(boxes[i][0][k] > boxes[j][1][k] or boxes[j][0][k] > boxes[i][1][k] for k in range(3)):
                continue
            if trees[i].overlap(trees[j]) or inside(boxes[i][2][0], trees[j]) or inside(boxes[j][2][0], trees[i]):
                near[i].add(j)
                near[j].add(i)
    start = next(i for i, o in enumerate(meshes) if o.name == ROOT_PART)
    seen, stack = {start}, [start]
    while stack:
        for j in near[stack.pop()]:
            if j not in seen:
                seen.add(j)
                stack.append(j)
    loose = sorted(meshes[i].name for i in range(count) if i not in seen)
    print('CHECK parts', count, 'loose', len(loose), loose)
    failures = ['loose parts: %s' % loose] if loose else []

    by_name = {o.name: i for i, o in enumerate(meshes)}
    solids = [i for i, o in enumerate(meshes)
              if any(w in o.name for w in MOUTH_PARTS) and 'wedge' not in o.name]
    root_z = (995 - (995 + (GUM_ROW - 995) * head['sv'] + head['dv'])) * .01
    for side in (' R', ' L'):
        if FANG + side not in by_name:
            print('CHECK fang%s not found, skipped' % side)
            continue
        points = [c for c in boxes[by_name[FANG + side]][2] if c.z < root_z]
        bad = {}
        for c in points:
            for i in solids:
                if inside(c, trees[i]):
                    bad[meshes[i].name] = bad.get(meshes[i].name, 0) + 1
        print('CHECK fang%s %d points below gum, inside other parts: %s' % (side, len(points), bad))
        if bad:
            failures.append('fang%s clips %s' % (side, bad))
    return failures


def pixels(path):
    image = bpy.data.images.load(path)
    w, h = image.size
    data = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(data)
    bpy.data.images.remove(image)
    return data.reshape(h, w, 4)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if not argv:
        sys.exit('usage: blender -b --factory-startup --python check.py -- <empty scratch folder>')
    scratch = os.path.abspath(argv[0])
    names = load_build()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    names['assemble']()
    names['clean_up']()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    failures = attachment_and_fangs(meshes, names['HEAD_SPACE'])

    kit = names['kit']
    kit.stud_uvs()
    names['lights']()
    for stage in ('before', 'after'):
        if stage == 'after':
            kit.cull_hidden(meshes)
            kit.stud_uvs()
        names['REN'] = os.path.join(scratch, 'cull_' + stage)
        names['render'](VIEWS)
    for view in VIEWS:
        a, b = (pixels(os.path.join(scratch, 'cull_' + s, view + '.png')) for s in ('before', 'after'))
        changed = (np.abs(a - b).max(axis=2) > 40 / 255).sum()
        gaps = ((a[..., 3] > 200 / 255) & (b[..., 3] < 60 / 255)).sum()
        print('CHECK trim %-14s changed pixels %5d  see-through %4d' % (view, changed, gaps))
    print('CHECK note: zoom into any see-through pixels; one-pixel edge softness is expected')

    glb = os.path.join(names['OUT'], 'Saber_Tiger_LowPoly.glb')
    if not os.path.exists(glb):
        print('CHECK glb missing, run build.py first:', glb)
        sys.exit('CHECK FAILED: ' + '; '.join(failures + ['glb missing']))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    imported = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    plain = sorted({m.name for o in imported for m in o.data.materials
                    if m and not (m.node_tree and any(n.type == 'TEX_IMAGE' and n.image for n in m.node_tree.nodes))})
    triangles = sum(len(p.vertices) - 2 for o in imported for p in o.data.polygons)
    print('CHECK glb parts', len(imported), 'triangles', triangles, 'untextured', plain)
    report = os.path.join(names['OUT'], 'mesh_report.json')
    if os.path.exists(report):
        with open(report, encoding='utf8') as f:
            built = json.load(f)
        if (built['parts'], built['triangles']) != (len(imported), triangles):
            failures.append('glb has %d parts, %d triangles; build reported %d, %d'
                            % (len(imported), triangles, built['parts'], built['triangles']))
    if failures:
        sys.exit('CHECK FAILED: ' + '; '.join(failures))
    print('CHECK OK')


main()
