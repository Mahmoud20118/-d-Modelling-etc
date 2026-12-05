"""The Blender half of studio.py: load a creature, render fixed views, check the meshes.

Not run by hand. studio.py starts it as:
    blender -b --factory-startup --python-exit-code 1 --python studio_blender.py -- job.json
The creature faces -Y with Z up. It is loaded from a .blend, or from a .py file that has a build() function.
Nothing is saved over the model; every file goes into the job's output folder.
"""
import importlib.util
import json
import math
import statistics
import sys
from pathlib import Path
from typing import NamedTuple

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# view name: (azimuth, elevation). Azimuth 0 looks at the face, 90 looks at the creature's left side.
CHECK_VIEWS = {'side': (90, 4), 'front': (0, 4), 'q_front': (40, 14), 'q_back': (220, 16)}
TURNAROUND = {**CHECK_VIEWS, 'back': (180, 4), 'other_side': (270, 4), 'top': (180, 89), 'underside': (180, -89)}
CLOSE_VIEWS = ('front', 'side', 'q_front')
COVER_VIEWS = {'front': (0, 4), 'side': (90, 4), 'other_side': (270, 4),        # named like the pictures
               'q_front': (40, 14), 'q_front other': (320, 14)}
IGNORED = ('floor', 'grid ')                 # presentation scenery some builds leave in their .blend
UNCOUNTED = ('CURVE', 'SURFACE', 'META', 'FONT', 'CURVES', 'POINTCLOUD', 'VOLUME', 'GREASEPENCIL')
RAYS = (Vector((.5371, .6113, .5807)).normalized(), Vector((-.7213, .2087, .6604)).normalized(),
        Vector((.1291, -.8337, -.5369)).normalized())


class Solid(NamedTuple):
    name: str
    tree: BVHTree
    low: Vector
    high: Vector
    verts: list


# ---------------------------------------------------------------- loading

def load(model: Path) -> None:
    if model.suffix.lower() == '.blend':
        bpy.ops.wm.open_mainfile(filepath=str(model))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sys.dont_write_bytecode = True       # never leave files in the creature's folder
        sys.path.insert(0, str(model.parent))
        spec = importlib.util.spec_from_file_location('studio_model', model)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        module.build()
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for ob in [o for o in bpy.context.scene.objects if o.type in ('LIGHT', 'CAMERA')]:
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.context.view_layer.update()


def renderable() -> set:
    """names of objects a render would show, leaving out hidden or excluded collections"""
    found = set()

    def walk(layer) -> None:
        if layer.exclude or layer.collection.hide_render:
            return
        found.update(o.name for o in layer.collection.objects)
        for child in layer.children:
            walk(child)

    walk(bpy.context.view_layer.layer_collection)
    return found


def show_on_screen(parts: list) -> None:
    """Blender works modifiers out from the on-screen state, so a part that renders must also be on screen"""
    for ob in parts:
        ob.hide_select = ob.hide_viewport = False
        ob.hide_set(False)
        for modifier in ob.modifiers:
            modifier.show_viewport = modifier.show_render
    bpy.context.view_layer.update()
    everywhere = bpy.context.scene.collection.objects
    for ob in [o for o in parts if not o.visible_get() and o.name not in everywhere]:
        everywhere.link(ob)                  # it sat only in a collection switched off on screen
    bpy.context.view_layer.update()


def creature() -> tuple:
    """visible mesh parts with modifiers applied (in memory only), and the visible things that are not meshes.

    Everything that is not a creature part is hidden from renders, so pictures show exactly what is counted.
    """
    shown = renderable()
    parts, uncounted = [], []
    for ob in bpy.context.scene.objects:
        if ob.name not in shown or ob.name.lower().startswith(IGNORED):
            ob.hide_render = True
        if ob.hide_render:
            continue
        if ob.type == 'MESH':
            parts.append(ob)
        elif ob.type in UNCOUNTED or ob.instance_type == 'COLLECTION':
            uncounted.append(ob.name)
            ob.hide_render = True
    show_on_screen(parts)
    graph = bpy.context.evaluated_depsgraph_get()
    applied = [(o, bpy.data.meshes.new_from_object(o.evaluated_get(graph))) for o in parts if o.modifiers]
    for ob, mesh in applied:
        ob.modifiers.clear()
        ob.data = mesh
    for ob in parts:
        if ob.data.users > 1:                # trimming one linked copy must not change the others
            ob.data = ob.data.copy()
    kept = [o for o in parts if o.data.polygons]
    if not kept:
        raise ValueError('the model has no visible mesh parts')
    bpy.context.view_layer.update()
    return kept, sorted(uncounted)


# ---------------------------------------------------------------- geometry

def points(ob) -> list:
    return [ob.matrix_world @ v.co for v in ob.data.vertices]


def cloud(objects: list) -> list:
    return [p for ob in objects for p in points(ob)]


def extent(spots: list) -> tuple:
    return (Vector([min(p[i] for p in spots) for i in range(3)]),
            Vector([max(p[i] for p in spots) for i in range(3)]))


def face_lists(ob) -> list:
    return [list(p.vertices) for p in ob.data.polygons]


def make_solid(name: str, verts: list, faces: list) -> Solid:
    low, high = extent(verts)
    return Solid(name, BVHTree.FromPolygons(verts, faces), low, high, verts)


def boxes_meet(solid: Solid, low: Vector, high: Vector, margin: float) -> bool:
    return all(solid.low[i] - margin <= high[i] and low[i] - margin <= solid.high[i] for i in range(3))


def crossings(tree, origin: Vector, ray: Vector) -> int:
    count = 0
    while count < 200:
        hit = tree.ray_cast(origin, ray)[0]
        if hit is None:
            break
        count += 1
        origin = hit + ray * 1e-4
    return count


def inside(tree, point: Vector) -> bool:
    """inside a closed solid: odd number of crossings on at least two of three rays"""
    votes = 0
    for index, ray in enumerate(RAYS):
        votes += crossings(tree, point, ray) % 2
        if votes >= 2 or votes + len(RAYS) - 1 - index < 2:
            break
    return votes >= 2


def samples(corners: list, steps: int) -> list:
    """a triangle-fan grid over one face, pulled slightly inside its edges"""
    centre = sum(corners, Vector()) / len(corners)
    found = []
    for a, b in zip(corners, corners[1:] + corners[:1]):
        for i in range(steps + 1):
            for j in range(steps + 1 - i):
                p = (a * i + b * j + centre * (steps - i - j)) / steps
                found.append(p * .98 + centre * .02)
    return found


# ---------------------------------------------------------------- mesh checks

def triangles(objects: list) -> int:
    return sum(len(p.vertices) - 2 for ob in objects for p in ob.data.polygons)


def is_closed(ob) -> bool:
    uses = {}
    for face in ob.data.polygons:
        for key in face.edge_keys:
            uses[key] = uses.get(key, 0) + 1
    return all(n == 2 for n in uses.values())


def mesh_stats(objects: list) -> dict:
    groups = {}
    for ob in objects:
        group = ob.users_collection[0].name
        groups[group] = groups.get(group, 0) + triangles([ob])
    return {'parts': len(objects), 'triangles': triangles(objects), 'triangles_by_group': groups,
            'open_parts': sorted(o.name for o in objects if not is_closed(o)),
            'lowest_point': round(extent(cloud(objects))[0].z, 4)}


def shells(ob) -> list:
    """the separate surfaces inside one part, so a floating island in a merged part is still found"""
    root = list(range(len(ob.data.vertices)))

    def find(i: int) -> int:
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i

    faces = face_lists(ob)
    for face in faces:
        first = find(face[0])
        for v in face[1:]:
            root[find(v)] = first
    grouped = {}
    for face in faces:
        grouped.setdefault(find(face[0]), []).append(face)
    verts = points(ob)
    found = []
    for group in grouped.values():
        used = sorted({v for face in group for v in face})
        index = {v: n for n, v in enumerate(used)}
        found.append(make_solid(ob.name, [verts[v] for v in used], [[index[v] for v in f] for f in group]))
    return found


def touching(a: Solid, b: Solid, margin: float) -> bool:
    """surfaces cross, one sits inside the other, or they meet within the margin"""
    if not boxes_meet(a, b.low, b.high, margin):
        return False
    if a.tree.overlap(b.tree) or inside(b.tree, a.verts[0]) or inside(a.tree, b.verts[0]):
        return True
    return (any(b.tree.find_nearest(v, margin)[0] is not None for v in a.verts)
            or any(a.tree.find_nearest(v, margin)[0] is not None for v in b.verts))


def loose_parts(objects: list) -> list:
    """parts with no chain of touching or overlapping surfaces back to the largest one"""
    low, high = extent(cloud(objects))
    margin = (high - low).length * .0004
    solids = [s for o in objects for s in shells(o)]

    def volume(i: int) -> float:
        size = solids[i].high - solids[i].low
        return size.x * size.y * size.z

    start = max(range(len(solids)), key=volume)
    waiting = set(range(len(solids))) - {start}
    stack = [start]
    while stack:
        i = stack.pop()
        found = [j for j in waiting if touching(solids[i], solids[j], margin)]
        waiting.difference_update(found)
        stack.extend(found)
    return sorted({solids[i].name for i in waiting})


# ---------------------------------------------------------------- covered features

def whole_tree(objects: list) -> tuple:
    """one search tree over every part, with the part that owns each face"""
    verts, faces, owner = [], [], []
    for ob in objects:
        base = len(verts)
        verts += points(ob)
        for face in face_lists(ob):
            faces.append([base + v for v in face])
            owner.append(ob.name)
    return BVHTree.FromPolygons(verts, faces), owner


def toward(azimuth: float, elevation: float) -> Vector:
    """the direction from the creature to a camera at this angle"""
    a, e = math.radians(azimuth), math.radians(elevation)
    return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))


def facing_area(ob, back: Vector, scene: tuple, targets: set, reach: float) -> tuple:
    """area of `ob` turned to the camera, and how much of it each non-target part is in front of"""
    tree, owner = scene
    turn = ob.matrix_world.to_3x3().inverted_safe().transposed()
    verts = points(ob)
    seen, blockers = 0.0, {}
    for face in ob.data.polygons:
        facing = (turn @ face.normal).normalized().dot(back)
        if facing < .25:
            continue
        corners = [verts[i] for i in face.vertices]
        area = sum((a - corners[0]).cross(b - corners[0]).length for a, b in zip(corners[1:], corners[2:])) / 2
        spots = samples(corners, 3)
        weight = area * facing / len(spots)
        for p in spots:
            index = tree.ray_cast(p + back * reach, -back)[2]
            if index is None:
                continue
            seen += weight
            if owner[index] not in targets:
                blockers[owner[index]] = blockers.get(owner[index], 0) + weight
    return seen, blockers


def share(seen: float, blockers: dict) -> dict:
    top = sorted(blockers, key=blockers.get, reverse=True)[:4]
    return {'covered_share': round(sum(blockers.values()) / seen, 2), 'by': top}


def covered(objects: list, stem: str) -> dict:
    """for parts whose name starts with `stem`: the share of what faces each view that something else hides.

    A part on the far side of the creature is left out of side and 3/4 views: the body rightly hides it there.
    """
    targets = [o for o in objects if o.name.lower().startswith(stem.lower())]
    if not targets:
        return {'missing': True}
    names = {o.name for o in targets}
    spots = cloud(objects)
    low, high = extent(spots)
    middle = statistics.median(p.x for p in spots)      # one stray part to the side must not move the midline
    width, reach = high.x - low.x, (high - low).length * 2
    offsets = {o.name: sum(p.x for p in points(o)) / len(o.data.vertices) - middle for o in targets}
    scene = whole_tree(objects)
    result = {'parts': sorted(names), 'views': {},
              'boxes': {o.name: [[round(c, 4) for c in corner] for corner in extent(points(o))] for o in targets}}
    for view, angle in COVER_VIEWS.items():
        back = toward(*angle)
        total, hidden_by, each = 0.0, {}, {}
        for ob in targets:
            offset = offsets[ob.name]
            if abs(back.x) > .3 and offset * back.x < 0 and abs(offset) > width * .02:
                continue
            seen, blockers = facing_area(ob, back, scene, names, reach)
            if not seen:
                continue
            each[ob.name] = share(seen, blockers)
            total += seen
            for name, area in blockers.items():
                hidden_by[name] = hidden_by.get(name, 0) + area
        if total:
            result['views'][view] = {**share(total, hidden_by), 'each': each}
    return result


# ---------------------------------------------------------------- cameras and pictures

def prepare_scene() -> None:
    """neutral render settings, so nothing saved in the model file can spoil the pictures"""
    scene = bpy.context.scene
    bpy.context.view_layer.material_override = None
    for layer in scene.view_layers:
        layer.use = layer == bpy.context.view_layer
    render = scene.render
    render.use_compositing = render.use_sequencer = render.use_border = False
    render.use_freestyle = render.use_motion_blur = render.use_multiview = False
    render.film_transparent = True
    if hasattr(render.image_settings, 'media_type'):
        render.image_settings.media_type = 'IMAGE'
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGBA'
    render.image_settings.color_depth = '8'
    render.resolution_percentage = 100
    render.pixel_aspect_x = render.pixel_aspect_y = 1
    view = scene.view_settings
    view.view_transform, view.look = 'Standard', 'None'
    view.exposure, view.gamma, view.use_curve_mapping = 0, 1, False


def use_gray(cull: bool = False) -> None:
    """Workbench clay: facets read clearly and a picture takes a fraction of a second.

    `cull` hides the backs of faces, so a hole left by trimming shows through instead of showing an inside.
    """
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    shading = scene.display.shading
    shading.light, shading.color_type = 'STUDIO', 'SINGLE'
    shading.single_color = (.55, .57, .6)
    shading.show_cavity, shading.cavity_type = True, 'BOTH'
    shading.show_xray = shading.show_shadows = shading.show_object_outline = False
    shading.show_backface_culling = cull


def use_colour() -> None:
    scene = bpy.context.scene
    names = bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys()
    scene.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in names else 'BLENDER_EEVEE_NEXT'
    scene.eevee.taa_render_samples = 16
    if bpy.data.objects.get('studio key'):
        return
    world = bpy.data.worlds.new('studio')
    world.use_nodes = True
    background = world.node_tree.nodes['Background']
    background.inputs['Color'].default_value = (.5, .5, .52, 1)
    background.inputs['Strength'].default_value = .75
    scene.world = world
    for name, energy, turn in (('studio key', 2.6, (48, 0, 35)), ('studio fill', 1.1, (65, 0, -60)),
                               ('studio rim', 1.4, (55, 0, 165))):
        light = bpy.data.lights.new(name, 'SUN')
        light.energy = energy
        ob = bpy.data.objects.new(name, light)
        ob.rotation_euler = [math.radians(a) for a in turn]
        scene.collection.objects.link(ob)


def aim(framed: list, everything: list, angle: tuple, size: int) -> None:
    """flat (orthographic) camera framed on the `framed` points, standing outside all of `everything`"""
    scene = bpy.context.scene
    camera = scene.camera
    if camera is None:
        camera = bpy.data.objects.new('studio camera', bpy.data.cameras.new('studio camera'))
        scene.collection.objects.link(camera)
        scene.camera = camera
    low, high = extent(framed)
    centre, back = (low + high) / 2, toward(*angle)
    turn = (-back).to_track_quat('-Z', 'Y')
    right, up = turn @ Vector((1, 0, 0)), turn @ Vector((0, 1, 0))
    across = [(p - centre).dot(right) for p in framed]
    upward = [(p - centre).dot(up) for p in framed]
    centre = centre + right * (max(across) + min(across)) / 2 + up * (max(upward) + min(upward)) / 2
    far_low, far_high = extent(everything)
    far = (far_high - far_low).length
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = max(max(across) - min(across), max(upward) - min(upward)) * 1.08
    camera.data.clip_start, camera.data.clip_end = far * .001, far * 6
    camera.location = centre + back * far * 2
    camera.rotation_euler = turn.to_euler()
    scene.render.resolution_x = scene.render.resolution_y = size


def shoot(framed: list, everything: list, views: dict, folder: Path, size: int, prefix: str = '') -> list:
    folder.mkdir(parents=True, exist_ok=True)
    made = []
    for name, angle in views.items():
        aim(framed, everything, angle, size)
        bpy.context.scene.render.filepath = str(folder / f'{prefix}{name}.png')
        bpy.ops.render.render(write_still=True)
        made.append(bpy.context.scene.render.filepath)
    return made


def close_ups(objects: list, wanted: dict, folder: Path, size: int) -> tuple:
    """pictures framed on the named parts, with the rest of the creature still around them"""
    made, missing = [], []
    everything = cloud(objects)
    views = {n: CHECK_VIEWS[n] for n in CLOSE_VIEWS}
    for label, stems in wanted.items():
        chosen = [o for o in objects if o.name.lower().startswith(tuple(s.lower() for s in stems))]
        if not chosen:
            missing.append(label)
            continue
        made += shoot(cloud(chosen), everything, views, folder, size, prefix=f'{label}_')
    return made, missing


# ---------------------------------------------------------------- final steps

def triangulate(objects: list) -> None:
    """done before the first comparison picture, so both pictures split every face the same way"""
    for ob in objects:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()


def buried(corners: list, lift: Vector, near: list, margin: float) -> bool:
    """is every sample just outside this face inside some other closed part"""
    low, high = extent(corners)
    local = [s for s in near if boxes_meet(s, low, high, margin)]

    def hidden(p: Vector) -> bool:
        return any(all(s.low[i] <= p[i] <= s.high[i] for i in range(3)) and inside(s.tree, p) for s in local)

    return bool(local) and all(hidden(p + lift) for p in samples(corners, 4))


def trim_part(ob, near: list, skin: float) -> int:
    world = ob.matrix_world
    turn = world.to_3x3().inverted_safe().transposed()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    dead = [f for f in bm.faces
            if buried([world @ v.co for v in f.verts], (turn @ f.normal).normalized() * skin, near, skin * 2)]
    removed = len(dead)
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(ob.data)
    bm.free()
    return removed


def trim_hidden(objects: list) -> int:
    """delete triangles covered all over by other closed parts. Returns how many were removed"""
    solids = [make_solid(o.name, points(o), face_lists(o)) for o in objects if is_closed(o)]
    low, high = extent(cloud(objects))
    skin = (high - low).length * .0004
    removed = 0
    for ob in objects:
        own_low, own_high = extent(points(ob))
        near = [s for s in solids if s.name != ob.name and boxes_meet(s, own_low, own_high, skin)]
        if near:
            removed += trim_part(ob, near, skin)
    return removed


def drop_empty(objects: list) -> list:
    kept = [o for o in objects if o.data.polygons]
    for ob in [o for o in objects if not o.data.polygons]:
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.context.view_layer.update()
    return kept


def select_only(objects: list) -> None:
    for ob in bpy.context.view_layer.objects:
        ob.select_set(False)
    for ob in objects:
        ob.select_set(True)                  # creature() already put every part on screen


def export_and_reopen(objects: list, out: Path, name: str) -> dict:
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file and Path(bpy.path.abspath(image.filepath)).is_file():
            image.pack()
    select_only(objects)
    glb = out / f'{name}.glb'
    bpy.ops.export_scene.gltf(filepath=str(glb), export_format='GLB', use_selection=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / f'{name}.blend'), copy=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    again = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    materials = {m.name: m for o in again for m in o.data.materials if m}
    plain = sorted(n for n, m in materials.items() if not (
        m.use_nodes and any(x.type == 'TEX_IMAGE' and x.image for x in m.node_tree.nodes)))
    return {'parts': len(again), 'triangles': triangles(again), 'materials': len(materials), 'untextured': plain}


def finish(objects: list, job: dict, out: Path) -> dict:
    """the once-only end steps: remove hidden surfaces, full photo set, export and reopen"""
    size, everything = job['size'], cloud(objects)
    triangulate(objects)
    use_gray(cull=True)
    pictures = shoot(everything, everything, TURNAROUND, out / 'trim_before', size)
    removed = trim_hidden(objects)
    objects = drop_empty(objects)
    pictures += shoot(everything, everything, TURNAROUND, out / 'trim_after', size)
    use_colour()
    pictures += shoot(everything, everything, TURNAROUND, out / 'views', size)
    extra, missing = close_ups(objects, job['close'], out / 'close', size)
    after = {'parts': len(objects), 'triangles': triangles(objects)}
    return {'hidden_removed': removed, 'missing_close_ups': missing, 'pictures': pictures + extra,
            'after_trim': after, 'reopened_glb': export_and_reopen(objects, out, job['name'])}


def run(job: dict) -> dict:
    out, model = Path(job['out']).resolve(), Path(job['model']).resolve()
    if job['mode'] == 'final' and model in (out / f"{job['name']}.blend", out / f"{job['name']}.glb"):
        raise ValueError('final would write over the model: choose another --name or output folder')
    load(model)
    objects, uncounted = creature()
    report = {**mesh_stats(objects), 'not_meshes': uncounted, 'loose_parts': loose_parts(objects),
              'covered': {stem: covered(objects, stem) for stem in job['keep_clear']}}
    prepare_scene()
    if job['mode'] == 'final':
        return {**report, **finish(objects, job, out)}
    if job['colour']:
        use_colour()
    else:
        use_gray()
    everything = cloud(objects)
    views = {name: TURNAROUND[name] for name in job['views']}
    pictures = shoot(everything, everything, views, out / 'views', job['size'])
    extra, missing = close_ups(objects, job['close'], out / 'close', job['size'])
    level = {name: (TURNAROUND[name][0], 0) for name in job.get('flat', [])}   # dead level, for measuring
    extra += shoot(everything, everything, level, out / 'flat', job['size'])
    return {**report, 'pictures': pictures + extra, 'missing_close_ups': missing}


def main() -> None:
    job_file = Path(sys.argv[sys.argv.index('--') + 1])
    job = json.loads(job_file.read_text(encoding='utf-8'))
    report = run(job)
    (Path(job['out']) / 'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print('STUDIO_BLENDER_OK')


if __name__ == '__main__':
    main()
