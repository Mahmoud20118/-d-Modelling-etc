import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector


WORK = Path(__file__).resolve().parent
OUT = WORK.parent / "outputs" / "Jungle_Spirit"
MODE = sys.argv[-1] if "--" in sys.argv else "final"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.world = bpy.data.worlds.new("Studio world")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.27, .30, .34, 1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = .45

PALETTE = {
    "Heartwood": ("503120", "wood"), "Shade bark": ("382419", "wood"),
    "Bark": ("754623", "wood"), "Copper bark": ("9b6234", "wood"),
    "Cut wood": ("be925e", "wood"), "Oak rim": ("aa713d", "wood"),
    "Face tan": ("b98b5d", "wood"), "Face gold": ("cbaa7b", "wood"),
    "Paw horn": ("c4ab89", "wood"), "Horn shadow": ("8c705b", "wood"),
    "Crevice": ("251a16", None), "Socket": ("14201a", None),
    "Forest shadow": ("173628", "leaf"), "Deep teal": ("1c5440", "leaf"),
    "Fern": ("31712e", "leaf"), "Sap green": ("548e28", "leaf"),
    "Olive": ("728b20", "leaf"), "Leaf green": ("7eac2a", "leaf"),
    "New leaf": ("a8ce3b", "leaf"), "Leaf light": ("c1da4d", "leaf"),
    "Vine dark": ("3b611a", "leaf"), "Vine": ("719622", "leaf"),
    "Vine tip": ("8dac2b", "leaf"), "Warm edge": ("bf9031", "wood"),
    "Rune": ("94dc38", .22), "Rune shadow": ("437516", None),
    "Eye": ("a8fb36", .78), "Jewel shade": ("35b91c", .23),
    "Jewel green": ("72f029", .56), "Jewel light": ("ccff6e", .85),
    "Mint shade": ("1cb377", .23), "Mint": ("49f69e", .60),
    "Mint light": ("9affb0", .70),
}
materials = {}
for name, (hexcolor, surface) in PALETTE.items():
    srgb = np.array([int(hexcolor[i:i+2], 16) / 255 for i in (0, 2, 4)])
    linear = np.where(srgb <= .04045, srgb / 12.92, ((srgb + .055) / 1.055) ** 2.4)
    material = bpy.data.materials.new(name)
    materials[name] = material
    material.diffuse_color = (*linear, 1)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*linear, 1)
    shader.inputs["Roughness"].default_value = .79
    shader.inputs["Specular IOR Level"].default_value = .26
    if isinstance(surface, float):
        shader.inputs["Roughness"].default_value = .43
        shader.inputs["Emission Color"].default_value = (*linear, 1)
        shader.inputs["Emission Strength"].default_value = surface
    if isinstance(surface, str) and MODE != "gray":
        y, x = np.indices((64, 64))
        u, v = x % 16, y % 16
        cells = np.random.default_rng(182 if surface == "wood" else 359).uniform(-.08, .08, (4, 4))
        amount = 1 + cells[y // 16, x // 16]
        amount -= .075 * ((u == 0) | (v == 0))
        amount += .055 * ((u == 1) | (v == 1))
        amount -= .043 * ((u == 15) | (v == 15))
        amount += .022 * np.sin(x * 2.3 + y * 1.4)
        pixels = np.ones((64, 64, 4), dtype=np.float32)
        pixels[:, :, :3] = np.clip(amount[:, :, None] * srgb, 0, 1)
        tex = nodes.new("ShaderNodeTexImage")
        tex.label = "Fine square grain"
        tex.interpolation = "Closest"
        tex.image = bpy.data.images.new(name + " • tile", 64, 64, alpha=False)
        tex.image.pixels.foreach_set(pixels.ravel())
        tex.image.pack()
        material.node_tree.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    material["surface"] = str(surface)

model = bpy.data.collections.new("JUNGLE SPIRIT")
scene.collection.children.link(model)
studio = bpy.data.collections.new("Review cameras and lighting")
scene.collection.children.link(studio)
groups = {}
for title in ("Body", "Paws", "Head", "Crown", "Foliage", "Bark armor", "Vines", "Crystals"):
    groups[title] = bpy.data.collections.new(title)
    model.children.link(groups[title])


def mesh(name, verts, faces, colors, group, pattern=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    obj = bpy.data.objects.new(name, data)
    groups[group].objects.link(obj)
    for color in colors:
        data.materials.append(materials[color])
    for poly in data.polygons:
        poly.material_index = pattern[poly.index] if pattern is not None else poly.index % len(colors)
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    assert all(len(edge.link_faces) == 2 for edge in bm.edges), name
    bm.to_mesh(data)
    bm.free()
    data.update()
    uv = data.uv_layers.new(name="Grain")
    for poly in data.polygons:
        drop = max(range(3), key=lambda axis: abs(poly.normal[axis]))
        a, b = [(1, 2), (0, 2), (0, 1)][drop]
        for li in poly.loop_indices:
            p = data.vertices[data.loops[li].vertex_index].co
            uv.data[li].uv = (p[a] * 1.65, p[b] * 1.65)
    center = sum((vert.co for vert in data.vertices), Vector()) / len(data.vertices)
    for vert in data.vertices:
        vert.co -= center
    obj.location = center
    return obj


def loft(name, rings, colors, group, split=False):
    count = len(rings[0])
    faces = [tuple(reversed(range(count)))]
    shade = [0]
    for ri in range(len(rings) - 1):
        for k in range(count):
            a = ri * count + k
            b = ri * count + (k + 1) % count
            c, d = b + count, a + count
            color = (k + (ri // 2)) % len(colors)
            if split and (ri + k) % 3 == 1:
                faces += [(a, b, d), (b, c, d)]
                shade += [color, (color + 1) % len(colors)]
            else:
                faces.append((a, b, c, d))
                shade.append(color)
    faces.append(tuple(range((len(rings) - 1)*count, len(rings)*count)))
    shade.append(0)
    return mesh(name, [p for ring in rings for p in ring], faces, colors, group, shade)


OCTAGON = [(-.58, -1), (.60, -1), (1, -.58), (1, .54),
           (.60, 1), (-.65, 1), (-1, .53), (-1, -.62)]


def vertical(name, specs, colors, group="Body", split=False):
    return loft(name, [[(x+u*rx, y+v*ry, z) for u, v in OCTAGON]
                       for z, x, y, rx, ry in specs], colors, group, split)


def profile(name, specs, colors, group="Body", split=False):
    return loft(name, [[(u*rx, y, (high+low)/2 + v*(high-low)/2) for u, v in OCTAGON]
                       for y, low, high, rx in specs], colors, group, split)


def tube(name, points, colors, group, sides=6, normal=(0, 1, 0), phase=.3):
    centers = [Vector(p[:3]) for p in points]
    rings = []
    for k, p in enumerate(centers):
        tangent = (centers[min(k+1,len(points)-1)] - centers[max(k-1,0)]).normalized()
        cross = tangent.cross(Vector(normal))
        if cross.length < .06:
            cross = tangent.cross(Vector((1, 0, 0)))
        r = cross.normalized()
        s = tangent.cross(r)
        radius = points[k][3]
        rings.append([p+radius*(r*math.cos(theta)+s*math.sin(theta))
                      for theta in (phase+j*math.tau/sides for j in range(sides))])
    return loft(name, rings, colors, group)


def relief(name, outline, normal, depth, colors, group, bevel=.13, rise=.32, center=None):
    perimeter = [Vector(p) for p in outline]
    n = Vector(normal).normalized()
    center = Vector(center) if center is not None else sum(perimeter, Vector()) / len(perimeter)
    upper = [p.lerp(center, bevel)+depth*n*rise for p in perimeter]
    return loft(name, [[p-depth*n*(1-rise) for p in perimeter], perimeter, upper], colors, group)


def gem(name, center, normal, width, height, depth, colors):
    c, n = Vector(center), Vector(normal).normalized()
    x = Vector((0, 0, 1)).cross(n).normalized()
    z = n.cross(x).normalized()
    silhouette = [(-.06, 1), (.69, .56), (.92, .1), (.73, -.49),
                  (.03, -1), (-.75, -.45), (-.96, .12), (-.65, .63)]
    ring = [c+x*width*u+z*height*v for u, v in silhouette]
    table = [p.lerp(c, .48)+n*depth for p in ring]
    return loft(name, [[p-n*depth*.35 for p in ring], ring, table], colors, "Crystals")


def leaf(name, root, tip, width, normal, colors, fold=.12, sweep=.0):
    start, end, normal = Vector(root), Vector(tip), Vector(normal).normalized()
    axis = end-start
    cross = axis.normalized().cross(normal).normalized()
    face = cross.cross(axis).normalized()
    p, q, r = (start + axis*t + face*width*f + cross*width*sweep*t
               for t, f in ((.32, .27), (.56, .23), (.78, .09)))
    thickness = width*fold
    pts = [start, p+cross*width*.51, q+cross*width*.40, r+cross*width*.22, end,
           r-cross*width*.25, q-cross*width*.46, p-cross*width*.47,
           p+face*thickness, q+face*thickness*.83, start+axis*.46-face*thickness*.40]
    faces = [(0,1,8),(1,2,8),(2,3,9),(2,9,8),(3,4,9),
             (4,5,9),(5,6,9),(6,7,8),(6,8,9),(7,0,8)]
    faces += [(i,(i+1)%8,10) for i in range(8)]
    return mesh(name, pts, faces, colors, "Foliage",
                [1,1,1,2,1,0,0,0,2,0] + [2]*8)


def mirrored(points, sign):
    return [(p[0]*sign, *p[1:]) for p in points]


core = ("Heartwood", "Bark", "Bark", "Copper bark", "Heartwood", "Shade bark")
profile("Sloping trunk and ribcage", [
    (-1.71, 2.80, 5.30, .68), (-1.27, 2.52, 5.27, 1.34),
    (-.64, 2.66, 5.02, 1.37), (.14, 2.79, 4.83, 1.23),
    (.83, 2.80, 4.73, 1.14), (1.61, 2.70, 4.64, 1.30),
    (2.30, 2.63, 4.53, 1.34), (2.95, 2.75, 4.36, 1.08),
    (3.22, 3.06, 4.24, .62)], core, split=True)
vertical("Forward neck", [
    (3.00, 0, -1.27, .59, .53), (3.69, 0, -1.40, .99, .71),
    (4.63, 0, -1.52, 1.14, .91), (5.51, 0, -1.70, 1.01, .76),
    (6.19, 0, -1.92, .66, .57), (6.75, 0, -1.97, .53, .47),
    (6.98, 0, -1.85, .34, .39)], core, split=True)
for sign, side in ((1, "Left"), (-1, "Right")):
    for end, rows, paw_y in (
        ("Fore", [(0.23,1.31,-1.34,.36,.40),(.63,1.32,-1.23,.39,.48),
                  (1.15,1.34,-1.14,.42,.50),(1.70,1.41,-1.05,.49,.50),
                  (2.25,1.40,-1.00,.49,.46),(2.91,1.32,-.97,.61,.62),
                  (3.47,1.21,-1.02,.71,.72),(4.07,1.04,-.95,.68,.79),
                  (4.32,.92,-.83,.53,.59)], -1.61),
        ("Hind", [(.25,1.30,3.00,.35,.47),(.68,1.28,2.98,.38,.48),
                  (1.17,1.24,3.11,.42,.45),(1.66,1.24,3.08,.45,.48),
                  (2.15,1.24,2.83,.47,.47),(2.57,1.25,2.56,.55,.60),
                  (3.06,1.17,2.35,.63,.68),(3.68,1.05,2.38,.61,.70),
                  (4.03,.96,2.48,.48,.61)], 2.64)):
        vertical(side+" "+end+" rooted leg", [(z,x*sign,y,a,b) for z,x,y,a,b in rows],
                 core, split=True)
        x = sign*(1.31 if end == "Fore" else 1.30)
        vertical(side+" "+end+" paw", [
            (0,x,paw_y+.085,.68,.71),(.24,x,paw_y+.085,.70,.73),
            (.46,x,paw_y+.17,.57,.64),(.59,x,paw_y+.30,.40,.47)],
            ("Heartwood","Bark","Bark","Copper bark","Heartwood"), "Paws")
        for j, u in enumerate((-.50,-.175,.17,.495)):
            y = paw_y-.48 + (.12 if j in (0,3) else 0)
            dx = x+sign*u
            width = .145 if j in (0,3) else .158
            vertical(f"{side} {end} toe {j+1}", [
                (0,dx,y,width,.275),(.19,dx,y-.012,width+.013,.279),
                (.37,dx,y+.061,width,.233),(.49,dx,y+.158,width*.81,.192)],
                ("Horn shadow","Paw horn","Face gold","Horn shadow","Heartwood"), "Paws")
            if MODE != "gray":
                vertical(f"{side} {end} toe {j+1} dark nail", [
                    (.003,dx,y-.246,width*.56,.061),(.16,dx,y-.252,width*.60,.061),
                    (.269,dx,y-.225,width*.46,.068),(.32,dx,y-.163,width*.31,.060)],
                    ("Crevice","Horn shadow","Crevice"), "Paws")

# The cheeks and bridge meet above a narrow chin; the dark socket wells remain between them.
profile("Tapered skull", [(-2.62,5.78,6.47,.29),(-2.46,5.77,6.80,.48),
                         (-2.21,5.87,6.96,.58),(-1.82,6.00,6.99,.60),
                         (-1.45,6.09,6.84,.45)], ("Bark","Heartwood","Copper bark","Copper bark"), "Head")
profile("Projecting muzzle bridge", [(-2.94,6.04,6.27,.235),(-2.83,6.02,6.39,.29),
        (-2.51,6.03,6.53,.299),(-2.30,6.12,6.73,.323),(-2.05,6.32,6.91,.285)],
        ("Face tan","Copper bark","Face tan","Face gold","Bark"), "Head", True)
profile("Closed lower jaw", [(-2.85,5.87,6.03,.18),(-2.73,5.78,6.073,.29),
        (-2.48,5.76,6.11,.34),(-2.17,5.93,6.24,.43),(-1.95,6.06,6.34,.40)],
        ("Bark","Heartwood","Face tan","Copper bark","Bark"), "Head")
profile("Nose cap", [(-2.98,6.054,6.19,.16),(-2.94,6.024,6.21,.205),(-2.89,6.035,6.213,.21)],
        ("Crevice","Bark","Heartwood"), "Head")
for sign, side in ((1,"Left"),(-1,"Right")):
    n = (.56*sign,-.83,.10)
    relief(side+" socket bed", mirrored([(.235,-2.682,6.36),(.29,-2.606,6.66),(.62,-2.367,6.78),
              (.666,-2.278,6.62),(.586,-2.354,6.398),(.37,-2.53,6.276)],sign),n,.25,("Socket",),"Head",.14)
    relief(side+" green eye", mirrored([(.263,-2.685,6.464),(.438,-2.549,6.502),(.622,-2.370,6.666),
              (.566,-2.444,6.502),(.401,-2.573,6.414),(.299,-2.660,6.424)],sign),
              n,.055,("Eye","Rune"),"Head",.10)
    relief(side+" swept brow", mirrored([(.20,-2.625,6.50),(.252,-2.49,6.78),(.54,-2.33,6.95),
              (.80,-2.08,6.99),(.67,-2.27,6.718),(.447,-2.56,6.53)],sign),n,.24,
              ("Heartwood","Bark","Face tan","Copper bark"),"Head",.12)
    relief(side+" cheek to jaw", mirrored([(.25,-2.64,6.21),(.416,-2.48,6.35),(.61,-2.24,6.55),
              (.73,-2.055,6.54),(.618,-2.107,6.29),(.42,-2.344,6.04),(.28,-2.54,5.95)],sign),
              n,.24,("Copper bark","Face tan","Bark","Cut wood"),"Head",.13)
    ear=[(.43,-1.956,6.68),(.77,-1.77,6.964),(1.27,-1.51,7.05),
         (.99,-1.46,6.83),(.68,-1.61,6.59)]
    relief(side+" pointed ear",mirrored(ear,sign),(.20*sign,-.89,.43),.23,
              ("Copper bark","Face tan","Face gold","Bark"),"Head",.12)
    inside=[(.61,-1.96,6.75),(.82,-1.827,6.91),(1.13,-1.61,6.992),(.88,-1.68,6.84),(.69,-1.79,6.685)]
    relief(side+" recessed ear plane",mirrored(inside,sign),(.20*sign,-.89,.43),.065,
              ("Heartwood","Bark"),"Head",.08)

antler_colors = ("Heartwood","Copper bark","Bark","Oak rim","Bark","Copper bark")
for sign, side in ((1,"Left"),(-1,"Right")):
    boughs = (
        ("main sweep",[(.31,-1.89,6.86,.23),(.53,-1.62,7.19,.31),(.92,-1.26,7.54,.305),
                       (1.34,-.71,7.60,.29),(1.75,-.40,7.59,.265),(2.21,.18,7.46,.24),
                       (2.51,.87,7.64,.208),(2.63,1.43,7.91,.165),(2.59,1.66,8.13,.155)]),
        ("crown fork",[(1.47,-.66,7.54,.257),(1.65,-.36,7.88,.235),(1.60,-.23,8.36,.22),
                        (1.43,-.32,8.65,.168),(1.29,-.51,8.87,.096)]),
        ("crown tine",[(1.60,-.29,8.23,.17),(1.73,-.14,8.47,.143),(1.78,-.02,8.66,.104)]),
        ("middle tine",[(.83,-1.35,7.40,.23),(1.00,-1.18,7.69,.174),(1.06,-1.06,7.94,.13),
                        (.93,-1.19,8.12,.10),(.81,-1.39,8.15,.073)]),
        ("outer fork",[(2.21,.22,7.49,.177),(2.15,.51,7.84,.171),(2.30,.60,8.21,.167),
                       (2.29,.48,8.50,.141),(2.20,.34,8.68,.093)]),
        ("outer tine",[(2.23,.57,8.22,.151),(2.38,.74,8.39,.116),(2.39,.92,8.61,.09)]),
        ("profile prong",[(2.17,.22,7.50,.18),(2.24,.50,7.63,.15),(2.30,.82,7.89,.14),
                           (2.26,1.12,8.02,.09)]),
        ("inner upper spur",[(1.40,-.37,7.66,.188),(1.30,-.17,7.90,.156),(1.26,.11,8.06,.10)]),
    )
    for branch, points in boughs:
        tube(side+" antler "+branch, mirrored(points,sign), antler_colors,"Crown")


views = {
    "Front": ((0,-16,4.48),(0,-.10,4.48),9.75,560,560),
    "Profile": ((18,.02,4.48),(0,.02,4.48),9.75,560,560),
    "Back": ((0,16,4.48),(0,-.10,4.48),9.75,560,560),
    "Three_Quarter": ((11,-18,6.2),(0,.12,4.50),9.65,720,740),
    "Head": ((2.3,-14,7.60),(0,-1.28,6.25),5.88,640,650),
    "Underside": ((-8,-8,-10),(0,.03,4.3),9.7,560,560),
    "Top": ((0,.02,20),(0,.02,4.48),9.2,560,560),
    "Feet": ((-7,-10,2.25),(0,.22,.76),6.8,640,330),
}


def set_view(name):
    p, target, scale, width, height = views[name]
    camera.location = p
    camera.rotation_euler = (Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.ortho_scale = scale
    scene.render.resolution_x = width
    scene.render.resolution_y = height


cam_data = bpy.data.cameras.new("Orthographic asset camera")
camera = bpy.data.objects.new("Orthographic asset camera", cam_data)
studio.objects.link(camera)
cam_data.type = "ORTHO"
scene.camera = camera
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = -.05


def render(folder, names):
    folder.mkdir(exist_ok=True, parents=True)
    for name in names:
        set_view(name)
        scene.render.filepath = str(folder / (name+".png"))
        bpy.ops.render.render(write_still=True)


if MODE == "gray":
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "SINGLE"
    scene.display.shading.single_color = (.52,.55,.58)
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    render(WORK/"gray", ("Front","Profile","Back","Three_Quarter","Head","Underside"))
    sys.exit(0)


DARK = ("Fern","Deep teal","Forest shadow")
TEAL = ("Deep teal","Fern","Forest shadow")
MID = ("Leaf green","Sap green","Fern")
BRIGHT = ("Leaf light","New leaf","Olive")
LIME = ("New leaf","Leaf green","Sap green")

for sign, side in ((1,"Left"),(-1,"Right")):
    # Each row starts inside the previous row or the neck; the dark layers fill the underside.
    collar = [
        ((.29,-1.80,6.60),(1.52,-1.00,6.59),.54,DARK),
        ((.41,-1.62,6.41),(1.78,-.57,6.22),.56,MID),
        ((.50,-1.45,6.17),(1.94,-.29,5.75),.62,LIME),
        ((.56,-1.27,5.93),(2.06,-.02,5.26),.60,DARK),
        ((.61,-1.04,5.63),(1.90,.18,4.93),.55,TEAL),
        ((.52,-.86,5.28),(1.66,.23,4.51),.48,DARK),
        ((.52,-1.89,6.55),(1.50,-2.00,6.34),.45,MID),
        ((.57,-1.97,6.34),(1.73,-2.08,5.87),.49,DARK),
        ((.64,-1.99,6.16),(1.99,-2.07,5.39),.58,TEAL),
        ((.75,-1.91,6.00),(1.95,-2.22,5.18),.54,LIME),
        ((.69,-1.89,5.67),(1.80,-2.27,4.82),.49,DARK),
        ((.56,-2.02,5.48),(1.45,-2.41,4.40),.47,TEAL),
        ((.33,-2.19,5.72),(1.25,-2.55,4.57),.56,MID),
        ((.30,-2.29,5.90),(1.02,-2.73,4.81),.56,BRIGHT),
        ((.69,-1.03,6.13),(1.39,.56,5.92),.57,MID),
        ((.55,-.87,5.85),(1.31,1.00,5.51),.58,DARK),
        ((.53,-.75,5.51),(1.10,1.08,5.08),.48,TEAL),
        ((.62,-1.62,6.44),(1.13,-.60,5.49),.56,LIME),
        ((.79,-1.63,6.08),(1.36,-.49,4.97),.62,MID),
        ((.76,-1.73,5.76),(1.49,-.53,4.73),.67,TEAL),
        ((.66,-1.95,5.64),(1.52,-1.16,4.52),.60,DARK),
        ((.71,-2.04,5.68),(1.47,-1.57,4.49),.60,MID),
        ((.49,-2.31,5.60),(1.13,-2.45,4.43),.46,LIME),
        ((.62,-2.10,5.83),(1.57,-2.11,5.01),.60,BRIGHT),
    ]
    for i,(root,tip,width,colors) in enumerate(collar):
        normal=(sign*.53,-.64,.52) if i in range(6,14) or i>=20 else (sign*.88,.22,.35)
        a,b=mirrored((root,tip),sign)
        leaf(f"{side} collar blade {i+1:02}",a,b,width,normal,colors,sweep=sign*(.18 if i%2 else -.10))
    for i,(root,tip,width,colors) in enumerate([
        ((.27,-2.89,5.92),(.56,-2.45,5.17),.45,DARK),
        ((.49,-2.21,5.20),(.94,-2.39,4.22),.35,TEAL),
        ((.28,-2.22,5.17),(.63,-2.46,4.30),.45,LIME),
        ((.36,-1.96,3.63),(.49,-2.04,2.37),.40,TEAL),
        ((.29,-2.00,3.39),(.22,-2.10,2.24),.34,DARK),
        ((.26,-2.04,3.48),(.35,-2.20,2.57),.34,MID),
        ((.57,-2.30,6.50),(.91,-2.38,6.04),.23,MID),
        ((.63,-2.09,6.36),(.71,-2.32,5.96),.15,LIME),
    ]):
        a,b=mirrored((root,tip),sign)
        leaf(f"{side} face and breast blade {i+1:02}",a,b,width,(sign*.2,-1,.23),colors)

    mantle = [
        ((.19,-1.46,6.68),(1.25,-.22,6.59),.50,LIME),
        ((.28,-1.08,6.47),(1.67,.50,6.14),.61,BRIGHT),
        ((.29,-.71,6.17),(1.86,1.07,5.58),.63,MID),
        ((.41,-.26,5.79),(1.88,1.51,5.13),.62,DARK),
        ((.35,.14,5.39),(1.58,1.77,4.79),.52,TEAL),
        ((.19,1.11,4.65),(1.26,2.91,5.15),.47,MID),
        ((.34,1.78,4.61),(1.30,3.89,5.27),.49,LIME),
        ((.48,2.32,4.61),(1.55,4.27,5.02),.58,BRIGHT),
        ((.70,2.46,4.49),(1.65,4.79,4.50),.63,MID),
        ((.85,2.70,4.37),(1.66,5.13,3.88),.65,LIME),
        ((.98,2.95,4.02),(1.55,5.40,3.22),.63,MID),
        ((1.02,3.14,3.70),(1.46,5.30,2.60),.60,DARK),
        ((.81,3.44,3.55),(1.27,5.21,1.94),.56,TEAL),
        ((.75,3.68,3.09),(1.16,5.16,1.31),.53,MID),
        ((.59,3.61,2.82),(.80,5.07,.82),.49,DARK),
        ((.43,3.64,2.51),(.60,4.81,.52),.41,TEAL),
        ((.35,3.30,3.87),(1.35,4.28,3.04),.63,LIME),
        ((.36,3.56,3.52),(1.08,4.64,2.47),.53,BRIGHT),
        ((.30,3.75,3.10),(.85,4.84,1.86),.55,MID),
        ((.18,3.86,2.54),(.64,4.95,1.20),.48,DARK),
        ((.15,.31,5.92),(.91,1.27,4.96),.53,LIME),
        ((.10,.71,5.49),(.77,2.12,4.56),.56,TEAL),
        ((.33,1.27,4.78),(1.13,2.94,4.33),.51,DARK),
        ((.28,2.64,4.57),(1.21,3.91,3.49),.59,MID),
        ((.35,3.14,4.35),(1.06,3.98,3.37),.53,BRIGHT),
        ((.88,3.43,3.48),(1.55,4.11,2.51),.55,MID),
        ((.65,3.60,3.10),(1.04,4.58,2.10),.44,DARK),
    ]
    for i,(root,tip,width,colors) in enumerate(mantle):
        a,b=mirrored((root,tip),sign)
        normal=(sign*.63,.21,.77) if i<11 else (sign*.51,.85,.32)
        leaf(f"{side} back mantle blade {i+1:02}",a,b,width,normal,colors,sweep=sign*.15)

for i,(root,tip,width,normal,colors) in enumerate([
    ((0,-2.55,6.04),(0,-2.55,5.45),.48,(0,-1,.10),("Socket","Forest shadow","Crevice")),
    ((0,-2.14,5.8),(0,-2.57,4.32),.69,(0,-1,.14),DARK),
    ((0,-2.34,5.63),(0,-2.73,4.18),.66,(0,-1,.25),BRIGHT),
    ((0,-1.99,3.14),(0,-2.18,1.93),.48,(0,-1,.10),MID),
    ((0,-1.94,6.75),(0,-1.69,7.76),.34,(0,-1,.68),LIME),
    ((-.22,-1.78,6.88),(-.16,-1.52,7.62),.29,(0,-1,.61),MID),
    ((.22,-1.78,6.88),(.17,-1.52,7.61),.27,(0,-1,.61),MID),
    ((0,-.97,6.93),(0,.58,6.17),.65,(0,.65,.71),BRIGHT),
    ((0,-.14,6.63),(0,1.19,5.62),.72,(0,.67,.73),LIME),
    ((0,.46,6.09),(0,1.82,5.11),.72,(0,.66,.69),BRIGHT),
    ((0,1.02,5.65),(0,2.76,4.63),.70,(0,.61,.78),MID),
    ((0,2.17,4.66),(0,3.89,4.82),.60,(0,.45,.88),LIME),
    ((0,2.93,4.48),(0,4.35,3.73),.74,(0,.69,.62),BRIGHT),
    ((0,3.64,3.98),(0,4.68,3.28),.73,(0,.91,.48),LIME),
    ((0,3.98,3.43),(0,4.95,2.64),.76,(0,.95,.48),MID),
    ((0,4.21,2.98),(0,5.02,1.76),.65,(0,.93,.37),BRIGHT),
    ((0,4.40,2.35),(0,5.07,1.14),.60,(0,.94,.25),MID),
    ((0,4.63,1.87),(0,5.09,.59),.46,(0,.96,.21),TEAL),
    ((0,4.79,1.35),(0,5.04,.20),.35,(0,.97,.25),DARK),
]):
    leaf(f"Centerline blade {i+1:02}",root,tip,width,normal,colors)


def rail(name, coords, colors, group="Bark armor", sides=5, normal=(0,1,0)):
    return tube(name,coords,colors,group,sides,normal)


def collar_band(name, x, y, rx, ry, z, slant, thickness, colors, group):
    count = 8
    points = [(x+rx*math.cos(a),y+ry*math.sin(a),z+slant*math.cos(a))
              for a in (i*math.tau/count for i in range(count))]
    shape = [(0,-1),(.80,-.65),(1,-.39),(1,.39),(.80,.65),(0,1)]
    rings = []
    for rad, h in shape:
        rings.append([(p+(p-x)*rad*thickness/rx,q+(q-y)*rad*thickness/ry,r+h*thickness*.62)
                      for p,q,r in points])
    verts = [v for row in rings for v in row]
    faces = []
    for i in range(len(rings)):
        j = (i+1)%len(rings)
        for k in range(count):
            l=(k+1)%count
            faces.append((i*count+k,i*count+l,j*count+l,j*count+k))
    return mesh(name,verts,faces,colors,group)


vine = ("Vine dark","Vine","Vine tip","Vine")
wood = ("Bark","Oak rim","Copper bark","Cut wood","Copper bark")

for sign, side in ((1,"Left"),(-1,"Right")):
    n=(sign,0,0)
    for end, yz, x, spiral in (
        ("Shoulder",[(-1.82,3.45),(-1.66,4.25),(-1.20,4.72),(-.56,4.93),
                     (-.19,4.64),(-.18,3.95),(-.67,3.78),(-1.05,3.32),(-1.49,3.13)],1.74,
                    [(-1.54,3.42),(-1.49,3.91),(-1.12,4.07),(-.89,4.34),(-.65,4.18),
                     (-.69,3.96),(-.88,3.85),(-.995,3.98),(-.85,4.12)]),
        ("Hip",[(1.95,2.98),(1.77,3.44),(1.92,3.81),(2.56,4.14),(2.92,4.02),
               (3.11,3.75),(3.12,3.25),(2.79,2.91),(2.47,2.64),(2.15,2.71)],1.58,
               [(2.42,2.83),(2.36,3.05),(2.57,3.18),(2.72,3.39),(2.59,3.57),
                (2.37,3.45),(2.41,3.26),(2.59,3.22),(2.61,3.40)])):
        cy=sum(y for y,z in yz)/len(yz); cz=sum(z for y,z in yz)/len(yz)
        def skin(y,z):
            return (sign*(x+.21-.34*abs(y-cy)-.18*abs(z-cz)),y,z)
        relief(side+" "+end+" fitted shell",[skin(y,z) for y,z in yz],n,.43,
               ("Heartwood","Copper bark","Heartwood","Bark"),"Bark armor",.14)
        border=[(*skin(y,z),.101 if end=="Shoulder" else .084) for y,z in yz]
        for k in range(len(border)):
            a=border[k]
            b=border[(k+1)%len(border)]
            rail(f"{side} {end} frame edge {k+1}",[a,b],wood,normal=n)
        spiral_coords=[(sx+sign*.145,y,z,.046) for sx,y,z in (skin(y,z) for y,z in spiral)]
        rail(side+" "+end+" luminous spiral",spiral_coords,("Rune","Rune","Rune shadow"),
             sides=5,normal=n)
        cy,cz=yz[3]
        for j in range(2):
            px,py,pz=skin(cy-.12-j*.13,cz-.13-j*.12)
            relief(f"{side} {end} inset pin {j+1}",[(px+sign*.07,py-.06,pz),(px+sign*.07,py,pz+.08),
                   (px+sign*.07,py+.06,pz),(px+sign*.07,py,pz-.08)],n,.09,("Warm edge","Oak rim"),"Bark armor")
    # Branches seat against the front of the shoulders and cup the chest ornament.
    rib=[(.18,-2.185,2.97,.09),(.45,-2.28,3.20,.15),(.77,-2.29,3.49,.18),
         (.87,-2.19,3.81,.15),(1.17,-2.07,3.98,.15),(1.43,-1.81,4.22,.15),
         (1.49,-1.52,4.59,.128)]
    rail(side+" carved chest guard",mirrored(rib,sign),wood)
    prongs=[(.52,-2.22,3.39,.12),(.54,-2.37,3.64,.13),(.63,-2.36,3.96,.13),(.76,-2.25,4.18,.081)]
    rail(side+" chest guard fork",mirrored(prongs,sign),wood)
    mantle_hook=[(1.64,-1.29,4.55,.15),(1.79,-1.50,4.29,.14),(1.67,-1.69,4.00,.14),
                 (1.55,-1.73,3.53,.119),(1.42,-1.64,3.31,.087)]
    rail(side+" shoulder rim in front",mirrored(mantle_hook,sign),wood)
    rail(side+" shoulder front rune",mirrored([(1.68,-1.74,4.06,.036),(1.53,-1.88,3.85,.041),
         (1.56,-1.84,3.69,.040),(1.68,-1.72,3.84,.038),(1.70,-1.68,4.03,.035)],sign),
         ("Rune","Rune shadow","Rune"),sides=4,normal=(0,-1,0))
    rail(side+" breastplate moss seam",mirrored([(.17,-2.260,3.13,.043),(.39,-2.364,3.33,.06),
         (.58,-2.384,3.55,.07),(.67,-2.35,3.78,.049)],sign),vine,"Vines")
    gem(side+" shoulder clasp", (sign*1.52,.45,4.66),(sign*.87,-.15,.45),.143,.215,.11,
        ("Mint shade","Mint","Mint light","Jewel shade"))
    rail(side+" shoulder clasp seat",mirrored([(1.30,.12,4.63,.13),(1.45,.35,4.81,.177),
        (1.52,.49,4.65,.22),(1.40,.58,4.40,.12)],sign),wood)

    for end,x,y,z in (("Fore",1.32,-1.20,1.05),("Hind",1.30,2.98,1.08)):
        collar_band(side+" "+end+" dark low cuff",sign*x,y,.38,.457,z-.28,sign*-.10,.13,wood,"Bark armor")
        collar_band(side+" "+end+" moss binding",sign*x,y,.424,.493,z-.18,sign*.04,.095,vine,"Vines")
        collar_band(side+" "+end+" root wrap",sign*x,y+.14,.482,.477,z+.45,sign*.25,.14,wood,"Bark armor")
        collar_band(side+" "+end+" live vine wrap",sign*(x+.04),y+.10,.462,.48,z+.64,sign*.34,.104,vine,"Vines")
        x *= sign
        plate_y=y-.49 if end=="Fore" else y+.46
        ns=(0,-1,0) if end=="Fore" else (0,1,0)
        relief(side+" "+end+" split greave",[(x-.22,plate_y,z+.17),(x-.27,plate_y,z+.60),
            (x-.142,plate_y,z+.83),(x+.15,plate_y,z+.82),(x+.24,plate_y,z+.58),(x+.21,plate_y,z+.17)],
            ns,.24,("Bark","Copper bark","Heartwood","Oak rim"),"Bark armor",.16)
        ry=plate_y+ns[1]*.09
        rune=[(x-.12,ry,z+.46,.032),(x,ry,z+.67,.035),(x+.118,ry,z+.46,.035),
              (x,ry,z+.26,.038),(x-.12,ry,z+.46,.030)]
        rail(side+" "+end+" greave diamond",rune,("Rune","Jewel shade","Rune"),sides=4)
        px=x+sign*.51
        a=(px-sign*.17,y+.03,z+.86); b=(px+sign*.31,y-.14,z+.49)
        leaf(side+" "+end+" cuff sprout",a,b,.31,(sign*.62,-.46,.6),LIME)
        rail(side+" "+end+" hanging cuff tendril",[(px,y+.11,z+.77,.047),
             (px+sign*.12,y+.12,z+.53,.053),(px+sign*.10,y+.10,z+.18,.044),
             (px+sign*.13,y+.12,z+.04,.033)],vine,"Vines")
        if end=="Fore":
            gem(side+" foreleg root crystal",(x+sign*.51,y-.015,z+.80),(sign*.71,-.55,.43),
                .105,.154,.09,("Mint shade","Mint light","Mint","Jewel shade"))
            rail(side+" foreleg slanted root",mirrored([(1.87,-1.09,2.53,.11),(1.76,-1.45,2.21,.144),
                 (1.55,-1.70,1.96,.165),(1.24,-1.80,1.68,.134),(1.03,-1.61,1.52,.116)],
                 sign),wood,normal=(0,-1,0))
            rail(side+" foreleg diagonal vine",mirrored([(1.84,-1.04,2.39,.098),(1.75,-1.48,2.09,.112),
                 (1.60,-1.77,1.91,.122),(1.27,-1.80,1.60,.108),(1.05,-1.69,1.43,.086)],
                 sign),vine,"Vines",normal=(0,-1,0))

    rail(side+" harness loop",mirrored([(1.23,-.49,4.63,.072),(1.57,-.23,4.36,.077),
        (1.69,-.08,3.85,.079),(1.56,.26,3.52,.08),(1.48,.69,3.53,.081),
        (1.55,1.02,3.90,.074),(1.37,.93,4.42,.070),(1.11,.70,4.72,.063)],sign),vine,"Vines")
    for j,(y,z,h) in enumerate(((.17,3.64,2.04),(.87,3.75,1.91),(1.27,3.84,2.45),(-.51,3.58,1.16))):
        x=1.43 if j!=3 else 1.64
        rail(f"{side} body tendril {j+1}",mirrored([(x-.16,y,z+.52,.050),(x,y,z,.054),
             (x+.06,y+.13,(z+h)/2,.044),(x+.023,y+.16,h+.27,.041),
             (x+.044,y+.12,h+.21,.065),(x+.033,y+.11,h+.095,.048),
             (x+.012,y+.14,h,.029)],sign),vine,"Vines",sides=5)
    for j,y in enumerate((.34,1.04,1.75)):
        rail(f"{side} spine bark tie {j+1}",mirrored([(.11,y,4.82,.112),(.62,y+.07,4.84,.135),
             (1.14,y+.06,4.54,.124),(1.33,y,4.35,.089)],sign),wood)
    for j,(x,y,z,bottom) in enumerate(((1.02,-1.08,7.66,7.17),(1.73,-.34,7.93,7.06),
            (2.06,.24,7.70,6.49),(2.41,.76,7.81,6.22),(2.62,1.31,7.99,7.04))):
        rail(f"{side} antler drop {j+1}",mirrored([(x-.04,y+.12,z+.10,.050),
            (x+.05,y,z+.11,.048),(x+.12,y-.16,z-.15,.051),
            (x+.12,y-.22,(z+bottom)/2,.049),(x+.093,y-.20,bottom,.036)],sign),vine,"Vines")
    rail(side+" antler vine swag",mirrored([(1.65,-.53,7.74,.057),(1.75,-.31,7.30,.065),
         (1.99,.08,7.13,.071),(2.26,.44,7.14,.069),(2.47,.77,7.24,.058),
         (2.66,1.20,7.74,.056)],sign),vine,"Vines")
    rail(side+" fork ivy strip",mirrored([(1.53,-.39,7.78,.044),(1.62,-.40,8.07,.060),
         (1.65,-.33,8.34,.064),(1.49,-.47,8.68,.050)],sign),vine,"Vines")
    jewel=(sign*1.24,-.56,8.00)
    rail(side+" antler jewel seat",mirrored([(1.11,-.69,7.62,.13),(1.22,-.62,7.69,.165),
         (1.31,-.60,7.78,.105)],sign),("Vine dark","Bark","Vine"),"Crown")
    gem(side+" antler crystal",jewel,(sign*.20,-.94,.25),.158,.353,.20,
        ("Mint shade","Mint light","Mint","Jewel green"))


def medallion(name,x,y,z,w,h,body,surround,jewel,outward=(0,-1,.05)):
    loop=[(x,y,z+h),(x+w*.66,y,z+h*.53),(x+w,y,z),(x+w*.62,y,z-h*.52),
          (x,y,z-h),(x-w*.63,y,z-h*.52),(x-w,y,z),(x-w*.63,y,z+h*.53)]
    n=Vector(outward).normalized()
    relief(name+" wooden housing",loop,outward,.34,body,"Bark armor",.18)
    band=[tuple(Vector(p)+n*.105)+(w*.109,) for p in loop]
    rail(name+" inset border",band+band[:1],surround,normal=outward)
    gem(name+" crystal",(x,y+n.y*.15,z+n.z*.15),outward,w*.72,h*.78,w*.25,jewel)


medallion("Forehead",0,-2.32,6.91,.282,.405,
          ("Bark","Heartwood"),("Vine dark","Warm edge","Vine","Warm edge"),
          ("Jewel shade","Jewel light","Jewel green"),(0,-.92,.39))
medallion("Sternum",0,-2.28,3.64,.465,.67,
          ("Heartwood","Bark"),("Vine dark","Warm edge","Vine","Oak rim"),
          ("Jewel shade","Jewel green","Jewel light"))
rail("Point under sternum",[(.34,-2.29,3.30,.083),(0,-2.32,2.84,.14),(-.34,-2.29,3.30,.083)],
     ("Oak rim","Warm edge","Copper bark"),normal=(0,1,0))


def area(name, position, target, watts, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.shape, data.size, data.color = watts, "DISK", size, color
    obj = bpy.data.objects.new(name, data)
    studio.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


area("Large key",(-5.5,-8,12),(0,0,4),1550,8,(1,.91,.79))
area("Front bounce",(6,-6,6),(0,0,4),880,7,(.83,.93,1))
area("Back softbox",(2,7,11),(0,0,4),1900,8,(.86,1,.85))
area("Overhead",(-5,3,14),(0,0,4),680,7,(1,.96,.86))
scene.render.engine = "CYCLES" if MODE == "cycles" else "BLENDER_EEVEE"
scene.cycles.samples = 20
scene.cycles.use_denoising = True
if hasattr(scene, "eevee"):
    scene.eevee.taa_render_samples = 32
set_view("Three_Quarter")

objects = list(model.all_objects)
assert len(objects) > 100 and all(o.type == "MESH" for o in objects)
for obj in objects:
    obj.data.calc_loop_triangles()
bpy.context.view_layer.update()
positions = [o.matrix_world @ v.co for o in objects for v in o.data.vertices]
floor = min(p.z for p in positions)
height = max(p.z for p in positions)
assert abs(floor)<.01 and 8.75<height<9.15, (floor,height)
assert all(abs(min((obj.matrix_world @ v.co).z for v in obj.data.vertices)) < .008
           for obj in groups["Paws"].objects if obj.name.endswith("paw"))
print("ASSET",len(objects),"meshes",sum(len(o.data.loop_triangles) for o in objects),"triangles",
      "extent:",[(round(min(p[i] for p in positions),3),round(max(p[i] for p in positions),3)) for i in range(3)])

if MODE in ("final","cycles"):
    OUT.mkdir(parents=True,exist_ok=True)
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = groups["Body"].objects["Sloping trunk and ribcage"]
    bpy.ops.export_scene.gltf(filepath=str(OUT/"Jungle_Spirit.glb"),export_format="GLB",
                             use_selection=True,export_apply=True)
    bpy.ops.object.select_all(action="DESELECT")
    for screen in bpy.data.screens:
        for pane in screen.areas:
            if pane.type == "VIEW_3D":
                pane.spaces.active.shading.type = "SOLID"
                pane.spaces.active.shading.color_type = "MATERIAL"
                pane.spaces.active.overlay.show_overlays = False
                pane.spaces.active.region_3d.view_rotation = camera.rotation_euler.to_quaternion()
                pane.spaces.active.region_3d.view_distance = 15
                pane.spaces.active.region_3d.view_location = (0,.12,4.50)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"Jungle_Spirit.blend"))
else:
    render(WORK/"color", ("Front","Profile","Back","Three_Quarter","Head","Feet"))
