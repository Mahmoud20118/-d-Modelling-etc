"""Stage 2 rebuild: the approved gray shape, made ready to move.

1. The tail is laid out straight (its rest pose); every segment keeps its curled length.
2. Parts are sorted into rigid groups, one per joint. Hidden faces are removed only between parts
   of the same group, so no surface that shows when a joint turns is ever deleted.
3. Each group rides a test bone. Necks, heads, jaws, legs and tail are bent to show the joint
   ends stay closed. Wings are left at rest: their membranes become bending skin at rigging.

Run: blender -b --factory-startup --python model/stage2_joints.py -- <output folder>
"""
import json
import math
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
KIT = Path(r'%USERPROFILE%\.claude\skills\rei-test\toolkits\faceted-creature-kit')
sys.path[:0] = [str(HERE), str(KIT)]

import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import kit  # noqa: E402
import model  # noqa: E402
import studio_blender as sb  # noqa: E402
import hydra_body  # noqa: E402
import hydra_common as c  # noqa: E402
import hydra_heads  # noqa: E402
import hydra_legs  # noqa: E402
import hydra_necks  # noqa: E402
import hydra_wings  # noqa: E402

# straight rest tail directions as (forward, height), read off the side pictures
STRAIGHT = ((-39, -6), (-86, -40), (-85, -39), (-86, -33), (-85, -26), (-80, -8), (-72, 7), (-66, 36))
LEG_PARTS = ('upper', 'lower', 'foot', 'toes')
VIEWS = {'front': (0, 4), 'side': (90, 4), 'q_front': (40, 14), 'q_back': (220, 16)}
DEG = math.radians


def straight_tail() -> list:
    joints = [Vector(hydra_body.TAIL[0][0])]
    for (a, _), (b, _), (d, h) in zip(hydra_body.TAIL, hydra_body.TAIL[1:], STRAIGHT):
        joints.append(joints[-1] + Vector((0, d, h)).normalized() * (Vector(b) - Vector(a)).length)
    return joints


def frame(a: Vector, b: Vector) -> Matrix:
    along = (b - a).normalized()
    side = Vector((along.y, -along.x, 0)).normalized()
    up = side.cross(along).normalized()
    if up.z < 0:
        up, side = -up, -side
    return Matrix([c.world(*v) - c.world(0, 0, 0) for v in (along, side, up)]).transposed() * (1 / kit.PX)


def lay_tail_straight(parts: list) -> None:
    curled = [Vector(joint) for joint, _ in hydra_body.TAIL]
    flat = straight_tail()
    for ob in parts:
        match = re.match(r'tail (\d+)', ob.name)
        if not match:
            continue
        i = int(match[1]) - 1
        back = (frame(curled[i], curled[i + 1]) @ frame(flat[i], flat[i + 1]).transposed()).transposed()
        move = Matrix.Translation(c.world(*flat[i])) @ back.to_4x4() @ Matrix.Translation(-c.world(*curled[i]))
        ob.data.transform(move)


def group_of(name: str) -> str:
    """the rigid group (test bone) a part rides on; None for wing membranes"""
    words = name.split()
    first = words[0]
    if first == 'body':
        return words[1]
    if first == 'chest':
        return 'chest'
    if first == 'back':
        d = hydra_body.BACK_SPIKES[int(words[2]) - 1][0]
        return 'chest' if d > 155 else 'belly' if d > 55 else 'hips'
    if first == 'tail':
        return f'tail_{words[1]}'
    if first.startswith('leg_'):
        return f'{first}_{words[1]}'
    if first.startswith('foot_'):
        return first.replace('foot_', 'leg_') + ('_toes' if words[1] == 'toe' else '_foot')
    if first.startswith('neck_'):
        return f'{first}_{words[1]}'
    if first.startswith(('head_', 'eye_')):
        return 'head_' + first.split('_')[1]
    if first.startswith('jaw_'):
        return first
    if first.startswith('wing_'):
        if words[1] == 'membrane':
            return None
        named = {'upper': 'upperarm', 'forearm': 'forearm'}
        if words[1] in named:
            return f'{first}_{named[words[1]]}'
        if words[1] == 'finger':
            return f'{first}_finger{words[2]}_{words[3]}'
        return f'{first}_hand'
    raise ValueError(f'no group is named for the part {name!r}')


def leg_bones() -> list:
    bones = []
    for kind in ('front', 'hind'):
        joints = hydra_legs.JOINTS[kind]
        x, d, h = joints['toes']
        chain = [joints[k] for k in ('upper', 'lower', 'paw', 'toes')] + [(x, d + 55, h - 8)]
        for side, tag in ((1, 'R'), (-1, 'L')):
            parent = 'chest' if kind == 'front' else 'hips'
            for number, part in enumerate(LEG_PARTS):
                name = f'leg_{kind}_{tag}_{part}'
                head, end = (hydra_wings.side_of(chain[k], side) for k in (number, number + 1))
                bones.append((name, parent, head, end))
                parent = name
    return bones


def neck_bones() -> list:
    bones = []
    for colour, (rows, _, _) in hydra_necks.PATHS.items():
        head = hydra_heads.HEADS[colour][0]
        points = [row[0] for row in rows] + [head.at(0, -40, -8)]
        parent = 'chest'
        for i in range(len(points) - 1):
            name = f'neck_{colour}_{i + 1}'
            bones.append((name, parent, points[i], points[i + 1]))
            parent = name
        bones.append((f'head_{colour}', parent, head.joint(), head.at(0, 60, 0)))
        bones.append((f'jaw_{colour}', f'head_{colour}', head.jaw_joint(), head.at(0, 75, -30)))
    return bones


def wing_bones() -> list:
    w, bones = hydra_wings, []
    for side, tag in ((1, 'R'), (-1, 'L')):
        pre = f'wing_{tag}'
        x, d, h = w.WRIST
        arm = [(f'{pre}_upperarm', 'chest', w.SHOULDER, w.ELBOW),
               (f'{pre}_forearm', f'{pre}_upperarm', w.ELBOW, w.WRIST),
               (f'{pre}_hand', f'{pre}_forearm', w.WRIST, (x - 40, d + 55, h + 40))]
        for number, joints in enumerate(w.FINGERS, 1):
            path = [w.WRIST] + joints
            parent = f'{pre}_hand'
            for part, (a, b) in enumerate(zip(path, path[1:])):
                name = f'{pre}_finger{number}_{"abc"[part]}'
                arm.append((name, parent, a, b))
                parent = name
        bones += [(n, p, w.side_of(a, side), w.side_of(b, side)) for n, p, a, b in arm]
    return bones


def test_bones() -> list:
    """(name, parent, head, tail) in picture units, parents before children"""
    bones = [('root', None, (0, 0, 0), (0, 0, 60)), ('hips', 'root', (0, 40, 228), (0, -20, 222)),
             ('belly', 'hips', (0, 65, 230), (0, 170, 235)), ('chest', 'belly', (0, 170, 235), (0, 300, 250))]
    tail = straight_tail()
    for i in range(len(tail) - 1):
        bones.append((f'tail_{i + 1}', f'tail_{i}' if i else 'hips', tuple(tail[i]), tuple(tail[i + 1])))
    return bones + leg_bones() + neck_bones() + wing_bones()


def make_rig(bones: list) -> object:
    data = bpy.data.armatures.new('Hydra_Test_Bones')
    rig = bpy.data.objects.new('Hydra_Test_Rig', data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for name, parent, head, end in bones:
        bone = data.edit_bones.new(name)
        bone.head, bone.tail = c.world(*head), c.world(*end)
        if parent:
            bone.parent = data.edit_bones[parent]
        steep = abs((bone.tail - bone.head).normalized().z) > .8
        bone.align_roll(Vector((0, -1, 0)) if steep else Vector((0, 0, 1)))
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.hide_render = True
    return rig


def attach(parts: list, owner: dict, rig: object) -> None:
    """each rigid part follows its bone exactly; membranes stay with the chest for this test"""
    bpy.context.view_layer.update()
    for ob in parts:
        keep = ob.matrix_world.copy()
        ob.parent = rig
        ob.parent_type, ob.parent_bone = 'BONE', owner[ob.name] or 'chest'
        bpy.context.view_layer.update()
        ob.matrix_world = keep


def bend(rig: object, angles: dict) -> None:
    for pose_bone in rig.pose.bones:
        pose_bone.rotation_mode = 'XYZ'
        pose_bone.rotation_euler = angles.get(pose_bone.name, (0, 0, 0))
    bpy.context.view_layer.update()


def test_pose() -> dict:
    """every joint bent at once: necks sway, jaws open, legs step, tail curls, wing bones flex"""
    angles = {}
    for n, colour in enumerate(hydra_necks.PATHS):
        for i in range(1, 5):
            angles[f'neck_{colour}_{i}'] = (DEG(10), 0, DEG(6 * (-1) ** n))
        angles[f'head_{colour}'] = (DEG(-15), 0, 0)
        angles[f'jaw_{colour}'] = (DEG(28), 0, 0)
    for kind, sign in (('front', 1), ('hind', -1)):
        for tag, step in (('R', 1), ('L', -1)):
            angles[f'leg_{kind}_{tag}_upper'] = (DEG(22 * step * sign), 0, 0)
            angles[f'leg_{kind}_{tag}_lower'] = (DEG(-30 * sign), 0, 0)
            angles[f'leg_{kind}_{tag}_foot'] = (DEG(20 * sign), 0, 0)
            angles[f'leg_{kind}_{tag}_toes'] = (DEG(-20), 0, 0)
    for i in range(1, len(STRAIGHT) + 1):
        angles[f'tail_{i}'] = (0, 0, DEG(10))         # sideways: bending down sinks the tip in the floor
    # wing bones stay still: bent alone they swing out of the unbent skin. Tested at rigging.
    return angles


def trim_within_groups(parts: list, owner: dict) -> int:
    groups = {}
    for ob in parts:
        if owner[ob.name]:
            groups.setdefault(owner[ob.name], []).append(ob)
    for group in groups.values():           # only parts that move together may hide each other
        kit.cull_hidden(group)
    return len(groups)


def main() -> None:
    out = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    model.build()
    parts = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    for ob in parts:
        ob.data.transform(ob.matrix_basis)
        ob.matrix_basis.identity()
    lay_tail_straight(parts)
    owner = {ob.name: group_of(ob.name) for ob in parts}
    before = sum(len(p.data.polygons) for p in parts)
    group_count = trim_within_groups(parts, owner)
    parts = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    sb.triangulate(parts)
    bones = test_bones()
    missing = sorted({g for g in owner.values() if g} - {b[0] for b in bones})
    if missing:
        raise ValueError(f'parts ask for bones that do not exist: {missing}')
    rig = make_rig(bones)
    attach(parts, owner, rig)

    sb.prepare_scene()
    sb.use_gray(cull=True)                  # a trimmed hole would show through, not hide
    # saved before any picture: renders made earlier in this run came out empty
    bpy.ops.wm.save_as_mainfile(filepath=str(out / 'Hydra_Stage2_Jointed.blend'))
    spots = sb.cloud(parts)
    sb.shoot(spots, spots, VIEWS, out / 'rest', 900, 'rest_')
    bend(rig, test_pose())
    bent = sb.cloud(parts)
    sb.shoot(bent, bent, VIEWS, out / 'bent', 900, 'bent_')
    bend(rig, {})
    numbers = {'parts': len(parts), 'rigid_groups': group_count, 'test_bones': len(bones),
               'membrane_parts': sum(1 for g in owner.values() if g is None),
               'triangles_before_trim': before, 'triangles': sb.triangles(parts),
               'bones_without_parts': sorted({b[0] for b in bones} - set(owner.values()))}
    (out / 'numbers.json').write_text(json.dumps(numbers, indent=1))
    print('NUMBERS', json.dumps(numbers))


main()
