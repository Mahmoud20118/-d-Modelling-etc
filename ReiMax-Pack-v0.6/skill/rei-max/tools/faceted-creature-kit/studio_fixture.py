"""A tiny box creature for test_studio.py, with faults planted on purpose. Faces -Y, Z up."""
import bpy

FAULTS = True
FACES = ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))


def corners(centre, size):
    return [tuple(c + (s / 2 if n >> axis & 1 else -s / 2) for axis, (c, s) in enumerate(zip(centre, size)))
            for n in range(8)]


def part(name, verts, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def box(name, centre, size, faces=FACES):
    return part(name, corners(centre, size), faces)


def off_screen_pair():
    """switched off on screen but on in renders, and doubled by a modifier: both studs must be counted"""
    shelf = bpy.data.collections.new('off screen')
    bpy.context.scene.collection.children.link(shelf)
    stud = box('studs', (.5, -1, 3.05), (.2, .2, .2))
    shelf.objects.link(stud)
    bpy.context.scene.collection.objects.unlink(stud)
    stud.modifiers.new('other side', 'MIRROR')
    shelf.hide_viewport = True


def body():
    box('torso', (0, 0, 2), (2, 4, 2))
    box('head', (0, -2.4, 3), (1.6, 1.4, 1.6))
    box('eye R', (-.4, -3.12, 3.2), (.3, .16, .2))
    box('eye L', (.4, -3.12, 3.2), (.3, .16, .2))
    for x in (-.6, .6):
        for y in (-1.4, 1.4):
            box(f'leg {x} {y}', (x, y, .6), (.5, .5, 1.2))
    box('back plate', (0, 0, 3.1), (1, 1, .2))            # rests exactly on the torso: attached, not loose
    box('heart', (0, 0, 2), (.5, .5, .5))                 # fully inside the torso: removed in final
    peg = box('peg inside', (0, 0, 0), (.3, .3, .3))      # two parts sharing one mesh
    peg.location = (0, 1, 2)
    other = peg.copy()
    other.name = 'peg outside'
    other.location = (1.05, 1, 2)
    bpy.context.scene.collection.objects.link(other)
    off_screen_pair()
    box('floor', (0, 0, -.2), (20, 20, .2))               # scenery: ignored
    box('cutter', (6, 0, 2), (1, 1, 1)).hide_render = True


def faults():
    box('lid R', (-.4, -3.24, 3.26), (.34, .1, .14))      # lies across the top of one eye
    box('floating', (0, 3, 5), (.5, .5, .5))
    box('open box', (0, 1.2, 3.1), (.4, .4, .4), FACES[:1] + FACES[2:])
    near, far = corners((0, -.8, 3.05), (.3, .3, .3)), corners((3, 0, 3), (.3, .3, .3))
    part('merged pair', near + far, list(FACES) + [tuple(v + 8 for v in f) for f in FACES])


def build():
    body()
    if FAULTS:
        faults()
