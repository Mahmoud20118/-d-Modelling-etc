import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector


ROOT = Path(__file__).resolve().parent
TAU = math.tau


def linear(hex_color):
    rgb = [int(hex_color[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c < .04045 else ((c+.055)/1.055)**2.4 for c in rgb)


def material(name, color, relief=0, rough=.75, metal=0, glow=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*linear(color), 1)
    mat.use_nodes = True
    node = mat.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = mat.diffuse_color
    node.inputs["Roughness"].default_value = rough
    node.inputs["Metallic"].default_value = metal
    if glow:
        node.inputs["Emission Color"].default_value = mat.diffuse_color
        node.inputs["Emission Strength"].default_value = glow
    if relief:
        texture = mat.node_tree.nodes.new("ShaderNodeTexImage")
        texture.image = bpy.data.images["Square stud relief"]
        normal = mat.node_tree.nodes.new("ShaderNodeNormalMap")
        normal.uv_map = "Studs"
        normal.inputs["Strength"].default_value = relief
        mat.node_tree.links.new(texture.outputs["Color"], normal.inputs["Color"])
        mat.node_tree.links.new(normal.outputs["Normal"], node.inputs["Normal"])
    return mat


def collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def solid(col, name, vertices, faces, mats, tones=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    for mat in mats:
        mesh.materials.append(mat)
    if tones:
        for face, index in zip(mesh.polygons, tones):
            face.material_index = index
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges), name
    assert all(f.calc_area() > 1e-7 for f in bm.faces), name
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    uv = mesh.uv_layers.new(name="Studs")
    for face in mesh.polygons:
        major = max(range(3), key=lambda i: abs(face.normal[i]))
        axes = [(1, 2), (0, 2), (0, 1)][major]
        for li in face.loop_indices:
            p = mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv = (p[axes[0]]/.139, p[axes[1]]/.139)
    ob = bpy.data.objects.new(name, mesh)
    col.objects.link(ob)
    return ob


def loft(col, name, rings, mats, seed=0, closed=False, triangulate=False, reverse_n=0):
    n = len(rings[0])
    faces, tones = [], []
    rng = random.Random(seed)
    for j in range(len(rings) if closed else len(rings)-1):
        h = (j+1) % len(rings)
        for i in range(n):
            k = (i+1) % n
            a,b,c,d = j*n+i,j*n+k,h*n+k,h*n+i
            pair = [0, 0, 0, 0, 1, 1, 2] if len(mats) == 3 else list(range(len(mats)))
            if closed and len(mats) == 3:
                # The inner wall is gold in shadow, the beveled rails catch the light.
                tone = 2 if j >= len(rings)-2 else 1 if j in (0, 2, 5, 6) else 0
            else:
                tone = rng.choice(pair)
            if triangulate and rng.random() < .52:
                faces.extend(((a,b,c),(a,c,d)))
                tones.extend((tone, rng.choice(pair)))
            else:
                faces.append((a,b,c,d))
                tones.append(tone)
    if not closed:
        faces.extend((tuple(reversed(range(n))), tuple(range((len(rings)-1)*n,len(rings)*n))))
        tones.extend((reverse_n, reverse_n))
    return solid(col, name, [v for ring in rings for v in ring], faces, mats, tones)


def mass(col, name, sections, mats, seed, sides=10, phase=None):
    phase = math.pi/sides if phase is None else phase
    rng = random.Random(seed)
    factors = [rng.uniform(.955, 1.045) for _ in range(sides)]
    rings = []
    for x,y,z,rx,ry in sections:
        rings.append([(x + rx*math.cos(a)*f, y + ry*math.sin(a)*f, z)
                      for i,f in enumerate(factors) for a in [i*TAU/sides+phase]])
    return loft(col, name, rings, mats, seed, triangulate=True)


def panel(col, name, outline, y_back, mats, bevel=.10, seed=0):
    """Outline points are x, y, z, with y drawing the front surface relief."""
    center = sum((Vector(p) for p in outline), Vector()) / len(outline)
    rings = [[(x,y_back,z) for x,y,z in outline], outline,
             [(x+(center.x-x)*bevel,y-.045,z+(center.z-z)*bevel) for x,y,z in outline]]
    return loft(col, name, rings, mats, seed)


def wedge(col, name, root, tip, width, thickness, mats, seed, ridge=(0,-1,0)):
    root, tip = Vector(root), Vector(tip)
    direction = (tip-root).normalized()
    normal = Vector(ridge)
    cross = direction.cross(normal).normalized()
    normal = cross.cross(direction).normalized()
    rings = []
    for t,w,d,h in [(0,.66,.62,0),(.32,1,1,.03),(.73,.66,.70,.04),(.935,.21,.29,.012),(1,.04,.06,0)]:
        p = root.lerp(tip,t)+normal*h
        rings.append([p+cross*width*w*.5, p+normal*thickness*d*.66,
                      p-cross*width*w*.5, p-normal*thickness*d*.34])
    return loft(col, name, rings, mats, seed, triangulate=True)


def accessory_ring(col, name, center, frame, profile, mats, sides, points=None):
    rings = []
    for radius_x,radius_y,h,crest in profile:
        rings.append([Vector(center)+frame@Vector((radius_x*math.cos(a),
                       radius_y*math.sin(a), h+(points[i]*crest if points else 0)))
                      for i in range(sides) for a in [TAU*i/sides+math.pi/sides]])
    return loft(col, name, rings, mats, closed=True)


def build():
    scene = bpy.context.scene
    relief = bpy.data.images.load(str(ROOT/"Stud Relief.png"))
    relief.name = "Square stud relief"
    relief.colorspace_settings.name = "Non-Color"
    relief.pack()
    black = [material("Coat · "+name, hue, .26) for name,hue in
             [("Midnight", "131422"),("Slate", "222432"),("Shadow", "0F101C")]]
    fur = [material("Hair · "+name, hue, .20) for name,hue in
           [("Black", "181A29"),("Ridge", "262837"),("Underlayer", "10111F")]]
    skin = [material("Skin · "+name, hue, .51) for name,hue in
            [("Warm ivory", "D9BDA9"),("Lit edge", "E3CBBB"),("Crease", "BE9F90")]]
    pale, bright, tan = skin
    gold = [material("Gold · "+name, hue, .54, .46, .16) for name,hue in
            [("Band", "F1BD05"),("Rolled rim", "FFDC20"),("Recess", "BC8105")]]
    mouth = material("Mouth · deep burgundy", "510C15")
    gum = material("Mouth · red lip", "981A25")
    tongue = material("Mouth · tongue", "B92C40", 0, .53)
    rim = material("Eyes and nostrils · socket shadow", "50312C", 0, .9)
    red = material("Eyes · ember", "F82E35", 0, .49, glow=.54)
    pupil = material("Eyes · bright facets", "FF5A5B", 0, .40, glow=.65)
    teeth = material("Teeth · ivory", "F1E0D8", 0, .57)
    nail = material("Nail · warm gray", "9D8490", .19)
    body, arms, head, feet, hardware, fx = [
        collection(n) for n in ("01  Torso and coat", "02  Arms and shoulder locks", "03  Face and head",
                                "04  Hands and feet", "05  Gold crown and cuffs", "06  Optional sleep effect")]

    mass(body,"Torso · haunch to shoulder girdle",[
        (0,.58,1.38,.64,.62),(0,.65,1.78,1.08,.92),(0,.47,2.36,1.28,1.16),
        (0,.21,3.10,1.53,1.37),(0,.12,3.83,1.76,1.43),(0,.14,4.42,1.79,1.30),
        (0,.27,4.75,1.56,1.08),(0,.42,4.96,1.10,.76),(0,.42,5.01,.65,.57)],black,19,12)
    mass(body,"Neck · broad rooted collar",[(0,-.39,3.77,1.12,.94),(0,-.49,4.19,1.16,1.01),
        (0,-.51,4.65,1.20,.99),(0,-.47,5.05,.98,.76),(0,-.41,5.22,.70,.58)],black,11)
    # The chest is a continuous ragged insert with welded pectoral planes.
    chest_outline=[(-.04,-1.52,4.53),(.56,-1.49,4.47),(.85,-1.42,4.56),
        (1.04,-1.32,4.22),(1.19,-1.26,4.10),(1.19,-1.17,3.91),(1.35,-1.13,3.77),
        (1.36,-1.13,3.48),(1.48,-1.10,3.20),(1.18,-1.10,3.11),(1.21,-1.03,2.98),
        (.98,-1.07,2.89),(1.02,-.96,2.74),(.80,-1.03,2.79),(.83,-.96,2.48),
        (.44,-1.02,2.36),(.08,-1.02,2.10),(-.21,-1.01,2.30),(-.66,-.99,2.42),
        (-.73,-1.01,2.72),(-.98,-1.08,2.62),(-1.05,-1.10,2.93),(-1.29,-1.15,3.02),
        (-1.25,-1.13,3.22),(-1.46,-1.14,3.34),(-1.34,-1.14,3.66),(-1.19,-1.25,3.92),
        (-1.06,-1.34,4.22),(-.92,-1.44,4.36),(-.67,-1.49,4.48)]
    chest_rings=[[(x,-.72,z) for x,y,z in chest_outline], chest_outline, []]
    for x,_,z in chest_outline:
        inset_x, inset_z = x*.60, 3.42+(z-3.42)*.57
        depth = -1.47 - .14*(1-min(1,abs(inset_x-.40)/.66))
        if inset_x < 0:
            depth = -1.47 - .14*(1-min(1,abs(inset_x+.43)/.66))
        chest_rings[2].append((inset_x,depth,inset_z))
    bib=loft(body,"Chest · serrated cream bib",chest_rings,[pale,pale,bright],20)
    bib.data.polygons[-1].material_index=0

    for s,label in [(-1,"R"),(1,"L")]:
        # The upper arm bulges high and swings into a blunt, forward wrist.
        mass(arms,"Arm "+label+" · shoulder to wrist",[
            (s*2.08,-1.38,1.33,.75,.72),(s*2.13,-1.17,1.73,.84,.79),
            (s*2.24,-.88,2.12,.84,.88),(s*2.28,-.63,2.59,.84,.97),
            (s*2.21,-.34,3.03,.94,1.04),(s*2.10,-.20,3.55,1.09,1.13),
            (s*2.02,-.17,4.11,1.10,1.09),(s*1.91,-.11,4.53,1.03,.93),
            (s*1.70,-.02,4.82,.87,.74),(s*1.58,.00,4.94,.58,.53)],black,5+(s+1)*8)
        mass(feet,"Fist "+label+" · grounded palm",[
            (s*2.14,-1.42,.07,.74,.60),(s*2.16,-1.43,.32,.90,.73),
            (s*2.16,-1.42,.75,.92,.79),(s*2.13,-1.42,1.08,.92,.77),
            (s*2.13,-1.36,1.42,.78,.72),(s*2.10,-1.31,1.62,.68,.65)],black,31+s)
        for j in range(4):
            x=s*(1.57+j*.34)
            y=-1.78+(.04 if j in (0,3) else -.04)
            h=(.49,.45,.39,.33)[j]
            mass(feet,f"Fist {label} · knuckle {j+1}",[(x,y+.03,0,.173,.29),(x,y-.01,.10,.21,.35),
                (x,y-.035,h*.58,.22,.34),(x,y,h,.16,.29),(x,y+.10,h+.064,.11,.17)],
                [pale,bright,pale],48+j,8)
            lock_end=(x+s*.07,y-.31,max(.17,h-.15)+(.11 if j==0 else 0))
            wedge(feet,f"Fist {label} · coat edge {j+1}",(x-s*.04,y-.03,.83),lock_end,.53,.31,fur,15+j)
        mass(body,"Hind leg "+label+" · folded haunch",[
            (s*1.16,.18,.24,.50,.63),(s*1.17,.26,.62,.59,.73),(s*1.16,.46,1.05,.66,.73),
            (s*1.02,.64,1.49,.78,.84),(s*.88,.57,1.96,.79,.84),
            (s*.71,.45,2.42,.69,.68),(s*.53,.45,2.62,.49,.53)],black,61+s)
        mass(feet,"Foot "+label+" · planted sole",[
            (s*1.13,-.23,0,.57,.76),(s*1.13,-.25,.15,.63,.79),
            (s*1.17,-.18,.43,.59,.72),(s*1.17,-.06,.65,.49,.63)],black,94+s)
        for j in range(4):
            x=s*(.69+j*.258)
            y=-.83+.055*j
            mass(feet,f"Foot {label} · toe {j+1}",[(x,y,0,.145,.237),(x,y-.04,.11,.174,.29),
                (x,y-.052,.33,.167,.26),(x,y+.02,.48-j*.026,.114,.195)],
                [pale,bright,pale],74+j,8)
            if j < 2:
                lip=[(x-.086,y-.283,.112),(x+.087,y-.283,.111),(x+.094,y-.294,.291),
                     (x+.061,y-.267,.350-j*.014),(x-.070,y-.264,.350-j*.014),(x-.092,y-.290,.287)]
                panel(feet,f"Foot {label} · nail {j+1}",lip,y-.20,[nail],.12)
        locks=[
            ((1.14,-.61,4.64),(2.78,-.78,4.93),.69,.29),
            ((1.29,-.67,4.53),(3.02,-.85,4.71),.73,.34),
            ((1.48,-.60,4.38),(3.16,-.68,4.42),.74,.36),
            ((1.72,-.43,4.69),(2.79,.19,4.94),.68,.32),
            ((1.73,-.96,4.45),(2.08,-1.21,3.99),.71,.34),
            ((2.10,-.83,4.47),(2.53,-1.09,3.97),.78,.40),
            ((2.36,-.61,4.43),(3.00,-.84,3.98),.70,.34),
            ((2.45,-.09,4.39),(3.10,.00,3.87),.81,.42),
            ((2.13,.46,4.55),(2.97,.91,4.13),.71,.35),
            ((1.52,.78,4.63),(2.47,1.16,4.13),.73,.43),
            ((1.19,.94,4.39),(1.97,1.44,3.94),.78,.37),
        ]
        for i,(a,b,w,d) in enumerate(locks):
            ridge=(s*.26,-1 if i<8 else 1,.48)
            wedge(arms,f"Shoulder {label} · swept lock {i+1:02}",(a[0]*s,a[1],a[2]),
                  (b[0]*s,b[1],b[2]-.036*s),w,d,fur,17+i*13,ridge)
        for i in range(3):
            z=4.00-.54*i
            x=1.15-.065*i
            wedge(body,f"Bib edge {label} · lock {i+1}",(s*(x+.28),-.78,z+.31),
                  (s*(x-.16),-1.23,z-.21),.54,.31,fur,51+i,(s*.27,-1,.05))
        frame=Matrix.Rotation(math.radians(s*13),3,'Y')@Matrix.Rotation(math.radians(-12),3,'X')
        profile=[(.865,.738,-.40,0),(.959,.837,-.37,0),(.968,.847,-.287,0),
            (.920,.813,-.244,0),(.958,.855,.205,0),(.984,.883,.254,0),
            (.983,.887,.333,0),(.905,.812,.392,0),(.764,.665,.337,0),(.710,.626,-.36,0)]
        accessory_ring(hardware,"Cuff "+label+" · rolled gold bracelet",(s*2.15,-1.18,1.67),frame,profile,gold,12)

    mass(head,"Cranium · black forehead and temples",[
        (0,-1.12,3.64,.63,.53),(0,-1.12,3.93,.82,.65),(0,-1.15,4.36,.98,.75),
        (-.03,-1.12,4.79,1.07,.86),(-.07,-1.03,5.23,1.09,.85),
        (-.08,-.93,5.57,.89,.77),(-.08,-.85,5.82,.63,.62),(-.09,-.80,5.91,.42,.40)],black,8,12)
    for s,label in [(-1,"R"),(1,"L")]:
        wedge(head,"Temple "+label+" · large coat lock",(s*.83,-1.29,5.27),
              (s*.99,-1.60,4.05),.60,.36,fur,33+s)
        wedge(head,"Temple "+label+" · underlayer",(s*.77,-1.32,4.84),
              (s*.76,-1.64,3.91),.40,.28,fur,42+s)
        ear_x=s*1.00
        ear_loop=[(ear_x+s*x,-1.20+y,5.33+z) for x,y,z in [
            (-.11,.01,-.24),(.11,.01,-.24),(.24,.017,-.10),(.24,.04,.14),(.07,.06,.24),
            (-.12,.03,.20),(-.22,.005,.035)]]
        ear_well=[(ear_x+(x-ear_x)*.51,y+.095,5.33+(z-5.33)*.53) for x,y,z in ear_loop]
        ear_bevel=[(ear_x+(x-ear_x)*.82,y-.047,5.33+(z-5.33)*.81) for x,y,z in ear_loop]
        ear=loft(head,"Ear "+label+" · recessed pinna",[[(x,y+.23,z) for x,y,z in ear_loop],
                 ear_loop,ear_bevel,ear_well],[pale,bright,tan],13+s)
        ear.data.polygons[-1].material_index=2

    face_boundary=[(-.94,-1.75,4.93),(-.60,-1.89,4.97),(-.24,-1.97,4.85),
        (.03,-2.00,4.79),(.43,-1.94,4.94),(.84,-1.74,4.98),(.94,-1.72,4.68),
        (.85,-1.79,4.49),(.97,-1.72,4.35),(.85,-1.81,4.20),(.98,-1.77,3.99),
        (.96,-1.77,3.79),(.81,-1.86,3.58),(.53,-1.91,3.47),(.05,-1.97,3.43),
        (-.45,-1.92,3.48),(-.80,-1.85,3.57),(-.98,-1.76,3.83),(-.90,-1.81,4.10),
        (-.78,-1.86,4.31),(-.92,-1.77,4.45),(-.96,-1.74,4.68)]
    # Use the same ordering on a cut-in mouth loop so the face and its lip are continuous.
    aperture_xz=[(-.37,4.09),(-.30,4.20),(-.16,4.24),(.04,4.25),(.22,4.22),
        (.39,4.16),(.50,4.07),(.56,3.99),(.57,3.92),(.56,3.85),(.49,3.75),
        (.41,3.67),(.28,3.63),(.16,3.61),(.03,3.61),(-.14,3.64),(-.29,3.70),
        (-.40,3.78),(-.44,3.87),(-.44,3.96),(-.43,4.01),(-.41,4.05)]
    aperture=[(x,-2.11-.12*(1-abs(x)/.64)-.056*(z<3.77),z) for x,z in aperture_xz]
    cheek_rim=[(x*.43+ax*.57,ay+.031,z*.40+az*.60)
               for (x,y,z),(ax,ay,az) in zip(face_boundary,aperture)]
    face=loft(head,"Face · cream planes and recessed mouth",[
        [(x,y+.45,z) for x,y,z in face_boundary],face_boundary,cheek_rim,aperture,
        [(x*.91,y+.085,3.93+(z-3.93)*.95) for x,y,z in aperture],
        [(x*.82,y+.39,3.93+(z-3.93)*.83) for x,y,z in aperture]
    ],[pale,bright,tan,gum,mouth],9)
    n=len(face_boundary)
    for f in face.data.polygons:
        row=f.index//n
        f.material_index=4 if row >= 4 and f.index != len(face.data.polygons)-2 else 3 if row==3 else 0

    for s,label in [(-1,"R"),(1,"L")]:
        eye_shape=[(.16,-2.015,4.64),(.24,-2.052,4.60),(.42,-2.034,4.58),
            (.65,-1.975,4.65),(.80,-1.914,4.80),(.74,-1.916,4.94),(.45,-1.996,4.82),(.24,-2.033,4.71)]
        outline=[(s*x,y,z) for x,y,z in eye_shape]
        panel(head,"Eye "+label+" · recessed charcoal lid",outline,-1.77,[rim],.10)
        eye=[(s*(.48+(x-.48)*.84),y-.031,4.74+(z-4.74)*.78) for x,y,z in eye_shape]
        panel(head,"Eye "+label+" · red inset",eye,-1.87,[red],.09)
        iris=[(s*x,y,z) for x,y,z in [(.40,-2.090,4.691),(.54,-2.063,4.672),(.67,-2.020,4.74),
               (.64,-2.015,4.822),(.55,-2.052,4.800),(.46,-2.077,4.764)]]
        panel(head,"Eye "+label+" · bright iris plane",iris,-1.91,[pupil],.12)
        brow=[(s*x,y,z) for x,y,z in [
            (.015,-2.121,4.71),(.28,-2.120,4.77),(.56,-2.028,4.86),(.86,-1.916,4.98),
            (.95,-1.837,5.08),(.82,-1.854,5.20),(.60,-1.926,5.11),(.28,-2.034,5.00),(.01,-2.083,4.90)]]
        panel(head,"Brow "+label+" · projecting bone ridge",brow,-1.60,[pale,bright,tan],.15,2+s)
        cheek=[(s*x,y,z) for x,y,z in [
            (.22,-2.074,4.54),(.49,-2.029,4.50),(.68,-1.958,4.55),(.83,-1.832,4.65),
            (.90,-1.805,4.54),(.83,-1.913,4.42),(.61,-2.042,4.38),(.34,-2.149,4.42)]]
        panel(head,"Cheek "+label+" · supporting plane",cheek,-1.65,[pale,pale,tan],.16,4)
        nostril=[(s*x,y,z) for x,y,z in [
            (.070,-2.361,4.340),(.13,-2.363,4.310),(.27,-2.344,4.312),(.326,-2.303,4.346),
            (.25,-2.335,4.391),(.13,-2.357,4.382)]]
        panel(head,"Nostril "+label+" · dark undercut",nostril,-2.09,[rim],.13)
        x=s*.32
        mass(head,"Fang "+label+" · upper canine",[
            (x*.86,-2.206,3.940,.030,.031),(x*.93,-2.194,4.008,.065,.055),
            (x,-2.176,4.151,.104,.080),(x,-2.156,4.215,.089,.062)],[teeth],43,6)
        mass(head,"Fang "+label+" · lower canine",[
            (x,-2.203,3.600,.094,.072),(x,-2.209,3.706,.105,.076),
            (x*.94,-2.203,3.822,.060,.051),(x*.88,-2.191,3.879,.023,.025)],[teeth],45,6)
    nose=[(-.39,-2.193,4.34),(-.27,-2.251,4.43),(-.075,-2.264,4.465),(.128,-2.274,4.464),
          (.316,-2.234,4.416),(.377,-2.192,4.35),(.30,-2.219,4.277),(.02,-2.251,4.286),(-.28,-2.221,4.28)]
    panel(head,"Nose · broad muzzle bridge",nose,-1.92,[pale,pale,tan],.17,1)
    panel(head,"Jaw · seated ivory chin",[
        (-.68,-1.99,3.62),(-.37,-2.25,3.65),(-.12,-2.32,3.60),(.18,-2.32,3.59),
        (.44,-2.22,3.66),(.64,-2.02,3.65),(.58,-2.01,3.44),(.29,-2.18,3.37),
        (-.15,-2.21,3.35),(-.53,-2.04,3.42)],-1.59,[pale,pale,tan],.16,19)
    for j in range(4):
        x=(j-1.5)*.115+.01
        mass(head,f"Jaw · lower incisor {j+1}",[(x,-2.232,3.568,.061,.064),(x,-2.246,3.681,.061,.057),
             (x,-2.246,3.736+(.019 if j in (1,2) else 0),.044,.042)],[teeth],96+j,6)
    panel(head,"Mouth · tongue",[(x,y,z) for x,y,z in [
        (-.18,-1.943,3.66),(-.229,-1.957,3.77),(-.13,-2.026,3.827),(.073,-2.040,3.855),
        (.19,-2.018,3.815),(.24,-1.97,3.73),(.16,-1.955,3.66)]],-1.78,[tongue],.23)

    crown_frame=Matrix.Rotation(math.radians(-10),3,'Y')@Matrix.Rotation(math.radians(48),3,'X')
    crown_center=(-.12,-1.28,5.63)
    crown_points=[.66,.10,.13,.47,.10,.08,.53,.12,.12,.67,.09,.08,.48,.07,.10,.79,.18,.09]
    crown_profile=[(.778,.640,-.054,0),(.891,.739,.01,0),(.926,.767,.105,0),
        (.902,.751,.171,0),(.938,.779,.296,.19),(1.036,.857,.346,.98),
        (.984,.812,.352,1),(.866,.705,.292,.94),(.727,.573,.101,0),(.694,.548,-.040,0)]
    accessory_ring(hardware,"Crown · pierced ring and six pointed crests",crown_center,crown_frame,
                   crown_profile,gold,18,crown_points)
    badge_center=Vector(crown_center)+crown_frame@Vector((.004,-.744,.166))
    def badge(w,h,y):
        return [badge_center+crown_frame@Vector((x,y,z))
                for x,z in [(-w,-h),(w,-h),(w,h),(-w,h)]]
    loft(hardware,"Crown · forehead clasp",[
        badge(.219,.147,.086),badge(.238,.158,-.038),badge(.203,.119,-.084)],[gold[2],gold[0]],2)
    loft(hardware,"Crown · clasp inset",[badge(.139,.075,-.050),badge(.154,.088,-.085),
         badge(.128,.065,-.107)],[gold[1]],7)

    cyan=material("Sleep · cyan", "0CB7DF", 0, .53, glow=.20)
    light=material("Sleep · lit bevel", "82E2F5", 0, .58, glow=.21)
    blue=material("Sleep · blue bevel", "0584B2", 0, .65, glow=.13)
    ink=material("Sleep · dark outline", "082137", 0, .78)
    points=[(-.866,.539),(.185,.940),(.359,.862),(.453,.581),(.219,.122),
            (-.034,-.267),(.560,.003),(.716,-.125),(.803,-.359),(.753,-.475),
            (-.299,-.981),(-.439,-.922),(-.535,-.648),(-.518,-.509),(-.306,.087),
            (-.689,-.081),(-.790,-.015),(-.907,.278),(-.916,.420)]
    turn=Matrix.Rotation(math.radians(19),3,'Z')
    position=Vector((-.40,-2.91,3.91))
    def effect_ring(scale, depth, zscale=1):
        return [position+turn@Vector((x*scale,depth,z*scale*zscale)) for x,z in points]
    mark=loft(fx,"Sleep Z · outlined cyan symbol",[
        effect_ring(.775,.090),effect_ring(.805,.021),effect_ring(.778,-.058),
        effect_ring(.698,-.091),effect_ring(.586,-.139)
    ],[ink,blue,light,cyan],17)
    for f in mark.data.polygons:
        j=f.index//len(points)
        f.material_index=0 if j<=1 or f.index==len(mark.data.polygons)-2 else 3
        if j==2:
            f.material_index=1
        if j==3:
            f.material_index=2 if f.normal.z>=.06 else 1
    fx.hide_render=True
    fx.hide_viewport=True
    scene["Model"] = "Gorilla · original mesh built from the owner-provided screenshot"
    scene["Pose"] = "Static knuckle stance, Z-up, face toward -Y"
    scene["Sleep effect"] = "Enable collection 06 for the separate cyan Z"
    scene["Reference coverage"] = "Only front three-quarter view supplied; rear and cropped/covered features inferred."
    bpy.context.view_layer.update()


if __name__ == "__main__":
    build()
