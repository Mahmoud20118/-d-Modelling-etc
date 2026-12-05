"""Assemble the tiger, save .blend + .glb, and render review views.

blender -b --factory-startup --python build.py -- [view names...]     (no names = every view)
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armour  # noqa: E402
import body  # noqa: E402
import head  # noqa: E402
import kit  # noqa: E402
import legs  # noqa: E402
import mane  # noqa: E402

OUT = os.path.abspath(os.environ.get('CREATURE_OUT') or os.path.join(HERE, 'out'))
REN = os.path.join(OUT, 'renders')
GRAY_VIEWS = ('front', 'left', 'three_quarter', 'head_front', 'head_side', 'head_quarter')

# name: (camera direction from target, target (x,u,v), ortho scale or None, (lens, distance), resolution)
VIEWS = {
    'front': ((0, -1, 0), (5, 700, 495), 11.1, None, (940, 1110)),
    'left': ((1, 0, 0), (0, 696, 495), 14.8, None, (1480, 1110)),
    'back': ((0, 1, 0), (0, 700, 495), 11.1, None, (940, 1110)),
    'right': ((-1, 0, 0), (0, 696, 495), 14.8, None, (1480, 1110)),
    'top': ((0, -.001, 1), (0, 700, 475), 13.4, None, (760, 1040)),
    'underside': ((0, -.001, -1), (0, 700, 475), 13.4, None, (760, 1040)),
    'three_quarter': ((.68, -.70, .21), (0, 690, 495), None, (85, 40), (1200, 1270)),
    'back_quarter': ((.62, .74, .26), (0, 720, 495), None, (85, 40), (1200, 1270)),
    'head_front': ((0, -1, .02), (0, 190, 215), 5.2, None, (1000, 1000)),
    'head_side': ((1, 0, .02), (0, 268, 215), 5.6, None, (1000, 1000)),
    'head_quarter': ((.62, -.76, .12), (0, 205, 235), None, (105, 19), (1100, 1250)),
}


def lights():
    scene = bpy.context.scene
    for name, energy, rot, angle in (('key', 2.6, (48, 0, 32), 18), ('fill', 1.0, (68, 0, -62), 50),
                                     ('rim', 1.3, (52, 0, 158), 30), ('under', .35, (160, 0, 0), 60)):
        light = bpy.data.lights.new(name, 'SUN')
        light.energy, light.angle = energy, math.radians(angle)
        ob = bpy.data.objects.new(name, light)
        ob.rotation_euler = [math.radians(a) for a in rot]
        scene.collection.objects.link(ob)
    scene.world = bpy.data.worlds.new('studio')
    if bpy.app.version < (5, 0, 0):          # always on, and deprecated, from Blender 5.0
        scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (.62, .65, .72, 1)
    bg.inputs['Strength'].default_value = .75


def render(names, suffix=''):
    scene = bpy.context.scene
    engines = bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys()
    scene.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in engines else 'BLENDER_EEVEE_NEXT'
    scene.view_settings.view_transform = 'Standard'
    scene.render.film_transparent = True
    for attr in ('use_gtao', 'use_raytracing'):
        if hasattr(scene.eevee, attr):
            setattr(scene.eevee, attr, True)
    cam = bpy.data.objects.new('review camera', bpy.data.cameras.new('review camera'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    for name in names:
        direction, target, ortho, perspective, res = VIEWS[name]
        d = Vector(direction).normalized()
        cam.data.type = 'ORTHO' if ortho else 'PERSP'
        if ortho:
            cam.data.ortho_scale, dist = ortho, 60
        else:
            cam.data.lens, dist = perspective
        cam.location = kit.P(*target) + d * dist
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        scene.render.resolution_x, scene.render.resolution_y = res
        scene.render.filepath = os.path.join(REN, name + suffix + '.png')
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)


def gray_pass(names):
    clay = bpy.data.materials.new('review clay')
    if bpy.app.version < (5, 0, 0):
        clay.use_nodes = True
    bsdf = clay.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (.42, .44, .48, 1)
    bsdf.inputs['Roughness'].default_value = .65
    layer = bpy.context.view_layer
    layer.material_override = clay
    render(names, '_gray')
    layer.material_override = None
    bpy.data.materials.remove(clay)


def stats():
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    tris, open_parts = {}, []
    for o in meshes:
        group = o.users_collection[0].name
        tris[group] = tris.get(group, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
        use = {}
        for p in o.data.polygons:
            for key in p.edge_keys:
                use[key] = use.get(key, 0) + 1
        if any(n != 2 for n in use.values()):
            open_parts.append(o.name)
    lowest = min((o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices)
    total = sum(tris.values())
    return {'parts': len(meshes), 'triangles': total, 'within_limit': total <= TRIANGLE_LIMIT,
            'triangles_by_group': tris, 'non_manifold_parts': open_parts, 'lowest_point': round(lowest, 4)}


HEAD_SPACE = dict(sx=.9, su=.9, sv=.9, du=-67, dv=-132)      # smaller head, carried high
COLLAR_SPACE = dict(su=1.04, sv=1.04, du=62, dv=6)           # the collar sits snug on the chest
SHOULDER_SPACE = dict(sx=.9, push=26)                        # plates sit outside the thick legs
HIP_SPACE = dict(sx=.9, push=30)
BANNER_SPACE = dict(sx=.9, push=-30)
TRIANGLE_LIMIT = 11000
BIG_HEAD_FACES = ('skull chassis', 'nose bridge wedge', 'cheek block', 'muzzle block', 'long lower jaw',
                  'jowl plate')


def assemble():
    """head and mane share one transform; torso, legs and tail melt into a single seamless skin"""
    kit.space(**HEAD_SPACE)
    head.build()
    mane.build()
    for ob in list(bpy.data.collections['01 head'].objects):
        if ob.name.startswith(BIG_HEAD_FACES):
            kit.facet(ob, depth=.07, min_area=.12)
    kit.space(**COLLAR_SPACE)
    armour.collar()
    kit.space()
    skins = body.build() + legs.build()
    kit.union('torso core', skins)
    armour.saddle()
    armour.leg_cuffs()
    kit.space(**SHOULDER_SPACE)
    armour.shoulders()
    kit.space(**HIP_SPACE)
    armour.hips()
    kit.space(**BANNER_SPACE)
    armour.cloth()
    kit.space()


def clean_up():
    cutters = bpy.data.collections.get('cutters')
    if cutters:
        bpy.data.collections.remove(cutters)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    names = argv or list(VIEWS)
    unknown = [n for n in names if n not in VIEWS]
    if unknown:                          # fail before the slow build, not after it with nothing saved
        sys.exit('unknown views %s; choose from %s' % (unknown, ', '.join(VIEWS)))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(REN, exist_ok=True)
    assemble()
    clean_up()
    solid = stats()                      # every part is checked as a closed solid before trimming
    saved = kit.cull_hidden([o for o in bpy.context.scene.objects if o.type == 'MESH'])
    kit.stud_uvs()
    lights()
    info = stats()
    info.update(non_manifold_parts=solid['non_manifold_parts'], hidden_triangles_removed=saved)
    with open(os.path.join(OUT, 'mesh_report.json'), 'w') as f:
        json.dump(info, f, indent=2)
    print('MESH', json.dumps(info))
    render(names)
    gray_pass([n for n in names if n in GRAY_VIEWS])
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            image.pack()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'Saber_Tiger_LowPoly.blend'))
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'Saber_Tiger_LowPoly.glb'), export_format='GLB',
                              export_lights=False, export_cameras=False)
    print('BUILD_OK')


main()
