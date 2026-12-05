"""Skull Gorilla body by SMOOTH UNION of muscle ellipsoids (research 2026-12-04: how pro artists sculpt muscle):
block out the primary masses, add each muscle as its own ellipsoid oriented along its fibres, smooth-union them
(Blender metaballs = smooth-min), keep creases by leaving small gaps between neighbours, then Decimate (planar, then
collapse) to a faceted low-poly mesh. Run: blender -b --factory-startup -P build/sdf_body.py -- <outdir> [target_tris]
Coordinates: sheet px (dx, s, row) -> world x=dx*PX, y=(s-S0)*PX, z=(GROUND-row)*PX (same frame as Forma, faces -Y)."""
import math
import sys

import bpy
from mathutils import Euler, Vector

import os
OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1])
GLB_IN = os.path.abspath(sys.argv[sys.argv.index('--') + 3]) if len(sys.argv) > sys.argv.index('--') + 3 else None
TARGET = int(sys.argv[sys.argv.index('--') + 2]) if len(sys.argv) > sys.argv.index('--') + 2 else 3600
PX, S0, GROUND = 0.02, 590, 509
RES, THRESH = 0.07, 0.6
# (name, dx, s, row, rx, rs, rr, rotX, rotY, rotZ in degrees, stiffness, mirror)  radii are half-sizes in sheet px
M = [
    # primary masses: rib cage barrel, belly, pelvis, neck hump
    ('ribs', 0, 598, 298, 98, 104, 100, 0, 0, 0, 2.0, False),
    ('belly', 0, 548, 382, 54, 46, 44, 0, 0, 0, 2.0, False),
    ('pelvis', 0, 690, 392, 68, 52, 46, 0, 0, 0, 2.0, False),
    ('neck', 0, 488, 262, 40, 36, 40, 0, 0, 0, 2.0, False),
    ('neck2', 0, 466, 268, 34, 30, 40, 0, 0, 0, 2.0, False),
    ('trap_hump', 0, 600, 222, 78, 58, 42, 0, 0, 0, 2.0, False),
    # chest: pecs fan from the sternum toward the armpit, hard shelf underneath
    ('pec', 48, 500, 318, 52, 26, 34, 0, 0, -18, 1.8, True),
    ('serratus', 76, 528, 352, 12, 18, 30, 0, 0, 25, 1.4, True),
    # abs: 2 columns x 3 blocks, wider than tall, lower rows narrower, small gaps = creases
    ('ab1', 23, 492, 358, 23, 17, 9.5, 0, 0, 0, 2.4, True),
    ('ab2', 22, 496, 379, 22, 17, 9.5, 0, 0, 0, 2.4, True),
    ('ab3', 18, 506, 399, 17, 14, 8, 0, 0, 0, 2.2, True),
    ('oblique', 60, 534, 372, 14, 22, 38, 0, 0, 24, 1.5, True),
    ('lat', 84, 640, 300, 26, 62, 72, 0, 0, 0, 2.0, True),
    # shoulders and the arm stump (forearms removed for now)
    ('deltoid', 128, 584, 262, 44, 44, 44, 0, 0, 0, 2.0, True),
    ('biceps', 150, 556, 300, 28, 30, 50, 0, 0, 0, 1.8, True),
    ('triceps', 156, 604, 296, 30, 32, 52, 0, 0, 0, 1.8, True),
    ('upper_arm', 168, 584, 238, 32, 36, 46, 0, 0, 0, 1.8, True),
    ('elbow', 172, 586, 210, 30, 32, 24, 0, 0, 0, 1.8, True),
    # big front legs
    ('f_thigh', 127, 520, 362, 56, 62, 50, 0, 0, 0, 2.0, True),
    ('f_quad', 127, 482, 386, 44, 30, 46, 0, 0, 0, 1.6, True),
    ('f_knee', 126, 484, 416, 48, 36, 28, 0, 0, 0, 1.8, True),
    ('f_shin', 126, 505, 440, 52, 44, 40, 0, 0, 0, 1.8, True),
    ('f_calf', 124, 540, 440, 32, 26, 34, 0, 0, 0, 1.5, True),
    ('f_ankle', 124, 506, 472, 52, 46, 20, 0, 0, 0, 1.8, True),
    # smaller hind legs
    ('h_haunch', 52, 690, 392, 44, 56, 52, 0, 0, 0, 2.0, True),
    ('h_thigh', 50, 704, 424, 36, 42, 36, 0, 0, 0, 1.8, True),
    ('h_shin', 48, 676, 456, 32, 30, 32, 0, 0, 0, 1.8, True),
    ('h_ankle', 48, 668, 486, 32, 28, 18, 0, 0, 0, 1.8, True),
]


def clear() -> None:
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()


def world(dx, s, row):
    return Vector((dx * PX, (s - S0) * PX, (GROUND - row) * PX))


def calibrate() -> float:
    """half extent (world units) of a unit ellipsoid element at RES/THRESH, so radii can be given in real sizes"""
    mb = bpy.data.metaballs.new('cal'); mb.resolution = RES; mb.threshold = THRESH
    e = mb.elements.new(); e.type = 'ELLIPSOID'; e.radius = 1.0; e.size_x = e.size_y = e.size_z = 1.0; e.stiffness = 2.0
    ob = bpy.data.objects.new('cal', mb); bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    h = max(abs(v.co.x) for v in me.vertices)
    bpy.data.objects.remove(ob)
    return h


def build_balls(h1: float):
    mb = bpy.data.metaballs.new('body'); mb.resolution = RES; mb.render_resolution = RES; mb.threshold = THRESH
    ob = bpy.data.objects.new('body', mb); bpy.context.collection.objects.link(ob)
    for name, dx, s, row, rx, rs, rr, ax, ay, az, stiff, mirror in M:
        for sign in ((1, -1) if mirror else (1,)):
            e = mb.elements.new(); e.type = 'ELLIPSOID'
            big = max(rx, rs, rr)
            e.radius = big * PX / h1
            e.size_x, e.size_y, e.size_z = rx / big, rs / big, rr / big
            e.stiffness = stiff
            e.co = world(sign * dx, s, row)
            e.rotation = Euler((math.radians(ax), math.radians(ay), math.radians(az * sign)), 'XYZ').to_quaternion()
    return ob


def main() -> None:
    clear()
    h1 = calibrate()
    ob = build_balls(h1)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    res = bpy.data.objects.new('gorilla_body', mesh); bpy.context.collection.objects.link(res)
    bpy.data.objects.remove(ob)
    bpy.context.view_layer.objects.active = res; res.select_set(True)
    print('metaball mesh tris:', sum(len(p.vertices) - 2 for p in mesh.polygons))
    d1 = res.modifiers.new('planar', 'DECIMATE'); d1.decimate_type = 'DISSOLVE'; d1.angle_limit = math.radians(18)
    bpy.ops.object.modifier_apply(modifier='planar')
    tri = lambda: sum(len(p.vertices) - 2 for p in res.data.polygons)
    print('after planar:', tri())
    d2 = res.modifiers.new('collapse', 'DECIMATE'); d2.decimate_type = 'COLLAPSE'
    d2.ratio = min(1.0, TARGET / max(1, tri())); d2.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier='collapse')
    print('after collapse:', tri())
    for p in res.data.polygons:
        p.use_smooth = False
    mat = bpy.data.materials.new('slate'); mat.diffuse_color = (0.36, 0.46, 0.56, 1); res.data.materials.append(mat)
    if GLB_IN:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=GLB_IN)
        for o in [o for o in bpy.data.objects if o not in before]:
            keep = (o.name.startswith('head_') and 'fur_core' not in o.name and 'throat' not in o.name) or 'heel' in o.name or '_toe' in o.name
            if o.type != 'MESH' or not keep:
                bpy.data.objects.remove(o)
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/combined.glb', export_format='GLB', use_selection=False)
    bpy.ops.wm.obj_export(filepath=f'{OUT}/body.obj', export_selected_objects=True)
    # review renders: four ortho views, Workbench studio light so facets read
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'
    sc.render.resolution_x = sc.render.resolution_y = 700; sc.render.film_transparent = False
    sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.93, 0.93, 0.95)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(cam)
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 9.2; sc.camera = cam
    ctr = Vector((0, -0.1, 3.4))
    views = {'front': (0, -30, 0), 'side': (30, 0, 0), 'back': (0, 30, 0), 'q': (-18, -22, 12)}
    for name, off in views.items():
        cam.location = ctr + Vector(off) if name != 'front' and name != 'back' else Vector((0, off[1], ctr.z))
        if name == 'side':
            cam.location = Vector((30, ctr.y, ctr.z))
        direction = (ctr - cam.location) if name in ('q',) else (Vector((0, ctr.y, ctr.z)) - cam.location if name in ('side', 'front', 'back') else ctr - cam.location)
        if name == 'front':
            direction = Vector((0, 1, 0))
        elif name == 'back':
            direction = Vector((0, -1, 0))
        elif name == 'side':
            direction = Vector((-1, 0, 0))
        cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f'{OUT}/view_{name}.png'
        bpy.ops.render.render(write_still=True)


main()
