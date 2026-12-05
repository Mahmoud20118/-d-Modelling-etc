import bpy, bmesh, math, sys, json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root=Path.cwd()
work=root/"work"/"full_tiger"/"final"
out=root/"outputs"/"Tiger_Full_Body"
source=root/"outputs"/"Tiger_Bust_Wider_Jaw"
mode=sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "geometry"
# Reuse the mesh construction operations that made this head.
builder=root/"work"/"build_bust.py"
builder_text=builder.read_text(encoding="utf-8-sig")
first=builder_text.index("def clean(data):")
last=builder_text.index('head_loft("Faceted cranium"')
exec(compile(builder_text[first:last],str(builder),"exec"))

def group(name):
    col=bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col

def material(name,rgb,rough=.61):
    mat=bpy.data.materials.new(name)
    rgb=tuple(c/12.92 if c<.04045 else ((c+.055)/1.055)**2.4 for c in rgb)+(1,)
    mat.diffuse_color=rgb
    mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value=rgb
    bsdf.inputs["Roughness"].default_value=rough
    return mat

TAU=2*math.pi
def signpow(v,p):
    return math.copysign(abs(v)**p,v)

def face_loft(name,col,rings,mats,band):
    n=len(rings[0])
    faces=[tuple(reversed(range(n)))]
    slots=[0]
    for row in range(len(rings)-1):
        for j in range(n):
            a=n*row+j
            b=n*row+(j+1)%n
            slot=band(row,j)
            if isinstance(slot,tuple):
                faces.extend([(a,b,b+n),(a,b+n,a+n)])
                slots.extend(slot)
                continue
            if (row+2*j)%4==0:
                faces.extend([(a,b,b+n),(a,b+n,a+n)])
                slots.extend([slot,slot if slot in (2,3) else (1 if (row+j)%5==0 else slot)])
            else:
                faces.append((a,b,b+n,a+n))
                slots.append(slot)
    faces.append(tuple(range(n*(len(rings)-1),n*len(rings))))
    slots.append(0)
    return mesh(name,col,[v for ring in rings for v in ring],faces,mats,slots)

def closed_grid(name,col,outer,inner,mats,slot):
    height=len(outer)
    width=len(outer[0])
    offset=height*width
    faces=[]
    slots=[]
    for row in range(height-1):
        for j in range(width-1):
            a=row*width+j
            b=a+1
            c=b+width
            d=a+width
            faces.extend([(a,b,c),(a,c,d),(a+offset,d+offset,c+offset,b+offset)])
            slots.extend(slot(row,j))
    perimeter=list(range(width))+[r*width+width-1 for r in range(1,height)]+ \
        list(range(offset-2,offset-width-1,-1))+[r*width for r in range(height-2,0,-1)]
    for a,b in zip(perimeter,perimeter[1:]+perimeter[:1]):
        faces.append((a,a+offset,b+offset,b))
        slots.append(0)
    return mesh(name,col,[p for layer in (outer,inner) for row in layer for p in row],faces,mats,slots)

def skin(ring,theta,y_offset=0,outset=0):
    y,width,z,upper,lower=ring
    up=math.sin(theta)
    return ((width+outset)*signpow(math.cos(theta),.82),
            y+y_offset,z+((upper if up>=0 else lower)+outset)*signpow(up,.94))

TORSO=[
    (1.08,.55,2.57,.66,.70),(1.51,.93,2.69,1.00,.91),(1.93,1.19,2.81,1.25,1.00),
    (2.34,1.24,2.78,1.24,1.00),(2.68,1.15,2.84,1.17,.98),(3.00,1.00,2.85,1.07,.86),
    (3.30,.93,2.89,.98,.73),(3.59,.87,2.92,.94,.64),(3.86,.84,2.91,.92,.59),
    (4.17,.86,2.90,.89,.61),(4.43,.92,2.88,.87,.63),(4.72,1.00,2.86,.87,.70),
    (4.99,1.08,2.81,.88,.77),(5.24,1.13,2.77,.89,.79),(5.52,1.12,2.71,.90,.81),
    (5.77,1.03,2.67,.87,.75),(6.01,.90,2.62,.78,.66),(6.20,.69,2.59,.64,.55),
    (6.32,.38,2.55,.37,.39)]

def torso_rib(y):
    for lower,upper in zip(TORSO,TORSO[1:]):
        if lower[0]<=y<=upper[0]:
            t=(y-lower[0])/(upper[0]-lower[0])
            return tuple(a+(b-a)*t for a,b in zip(lower,upper))
    raise ValueError(y)

def block_ring(cx,y,z,rx,ry):
    # Octagonal section with wide front and side planes.
    return [(cx+rx*x,y+ry*t,z) for x,t in [(-.71,-1),(.71,-1),(1,-.69),(1,.69),
                                          (.71,1),(-.71,1),(-1,.69),(-1,-.69)]]

def normal_rings(sections,count=8):
    rings=[]
    for i,(center,wide,tall) in enumerate(sections):
        point=Vector(center)
        tangent=(Vector(sections[min(i+1,len(sections)-1)][0])-Vector(sections[max(i-1,0)][0])).normalized()
        across=Vector((1,0,0))
        across=(across-tangent*across.dot(tangent)).normalized()
        cross=tangent.cross(across)
        rings.append([tuple(point+wide*math.cos(j*TAU/count)*across+tall*math.sin(j*TAU/count)*cross)
                      for j in range(count)])
    return rings

def plate(name,col,outline,center,direction,mats):
    # The outer rail remains thick enough to cast a shadow across the inset plate.
    outward=Vector(direction)
    points=[Vector(v) for v in outline]
    center=Vector(center)
    rings=[[tuple(center+(p-center)*scale+outward*depth) for p in points]
           for scale,depth in [(1,-.138),(1.035,-.03),(.96,.028),(.79,.058)]]
    rim=loft(name+" • cast rim",col,rings,mats[:3],(0,1,2,0))
    inset_points=[tuple(center+(p-center)*.743+outward*.104) for p in points]
    n=len(points)
    inset=mesh(name+" • inset shell",col,
        inset_points+[tuple(center+outward*.164)]+[tuple(Vector(p)-outward*.103) for p in inset_points],
        [(j,(j+1)%n,n) for j in range(n)]+[(j,n+1+j,n+1+(j+1)%n,(j+1)%n) for j in range(n)]+[tuple(range(n+1,n+1+n))],
        mats[3:],[0 if j%5 else 1 for j in range(n)]+[0]*(n+1))
    return rim,inset

def stone(name,col,center,w,h,gold,gem,dark,bright):
    x,y,z=center
    outline=[(x,z+h),(x+w,z),(x,z-h),(x-w,z)]
    panel(name+" • setting",col,outline,lambda px,pz:y,.19,[gold,bright])
    rim=[(x,y-.049,z+h*.83),(x+w*.73,y-.051,z),(x,y-.049,z-h*.80),(x-w*.73,y-.051,z)]
    return mesh(name,col,rim+[(x,y-.175,z+.024),(x,y+.026,z)],
         [(i,(i+1)%4,4) for i in range(4)]+[((i+1)%4,i,5) for i in range(4)],
         [gem,dark,bright],[2,0,1,0,0,0,0,0])

def fabric_palette():
    red=material("Burgundy • folded battle cloth",(.48,.12,.16),.81)
    redshade=material("Burgundy • interior fabric",(.30,.066,.09),.87)
    wine=material("Burgundy • breast tabard",(.40,.087,.13),.84)
    img=bpy.data.images.new("Painted ivory claw marks",176,176,alpha=False)
    img.colorspace_settings.name="Non-Color"
    strokes=[(.32,.53,.105,.052,-.19),(.47,.54,.127,.057,-.21),(.60,.56,.109,.042,-.20)]
    pixels=[]
    for j in range(176):
        v=j/175
        for i in range(176):
            u=i/175
            amount=0
            for center,height,length,width,lean in strokes:
                t=(v-height)/length
                radius=width*.5*(1-min(1,abs(t))**1.8)
                distance=abs(u-(center+lean*t*.48))
                if abs(t)<1:
                    amount=max(amount,max(0,min(1,(radius-distance)*146)))
            pixels.extend((amount,amount,amount,1))
    img.pixels.foreach_set(pixels)
    img.pack()
    nodes=red.node_tree.nodes
    links=red.node_tree.links
    uv=nodes.new("ShaderNodeUVMap")
    uv.uv_map="Cloth design"
    stamp=nodes.new("ShaderNodeTexImage")
    stamp.image=img
    mix=nodes.new("ShaderNodeMixRGB")
    mix.inputs[1].default_value=red.diffuse_color
    mix.inputs[2].default_value=(.72,.62,.49,1)
    links.new(uv.outputs[0],stamp.inputs["Vector"])
    links.new(stamp.outputs["Color"],mix.inputs[0])
    links.new(mix.outputs[0],nodes.get("Principled BSDF").inputs["Base Color"])
    return red,redshade,wine

def build_body():
    anatomy=group("07  Torso, shoulders and legs")
    feet=group("08  Paws and ankle armor")
    body_armor=group("09  Pauldrons and dorsal armor")
    chest=group("10  Chest ruff and collar")
    cloth=group("11  Folded burgundy cloth")
    tail=group("12  Tail and layered tuft")
    mats=bpy.data.materials
    orange=mats["Tangerine • stamped shell"]
    sun=mats["Orange • crest facets"]
    rust=mats["Deep orange • overlap facets"]
    dark=mats["Charcoal • stamped mane"]
    ash=mats["Charcoal • raised facets"]
    black=mats["Black • mask and stripes"]
    black_edge=mats["Black • mask chamfers"]
    gold=mats["Gold • crown and armor"]
    bright=mats["Bright gold • crest ridges"]
    bronze=mats["Bronze • seams and hardware"]
    blue=mats["Armor • midnight blue"]
    blue_hi=mats["Armor • inset facets"]
    cream=mats["Warm ivory • whisker pads and ruff"]
    tan=mats["Warm ivory • lower planes"]
    tooth=mats["Cream • teeth"]
    gem=mats["Turquoise • crystal"]
    gem_dark=mats["Turquoise • crystal facets"]
    gem_hi=mats["Mint • crystal facet"]
    red,redshade,wine=fabric_palette()

    torso_rings=[]
    for i,rib in enumerate(TORSO):
        ring=[]
        for j in range(12):
            theta=(j+.2)*TAU/12
            wave=0 if i in (0,len(TORSO)-1) else .076*math.sin(2*theta+i*.68)+.038*math.sin(5*theta+i)
            ring.append(skin(rib,theta,wave))
        torso_rings.append(ring)
    def body_stripe(i,j):
        side=(j+1)%6
        if (i in (3,7,11,14) and side!=5) or (i in (4,8,12) and side in (1,2)) or (i==16 and side in (0,1,2)):
            return 2
        return 1 if (i+2*j)%6==0 else 3 if (i+j)%7==2 else 0
    body=face_loft("Continuous chest waist and rump",anatomy,torso_rings,[orange,sun,dark,rust],body_stripe)

    fore=[
        (.90,1.98,3.49,.43,.53),(.99,1.99,3.20,.58,.63),(1.054,1.99,2.87,.62,.67),
        (1.107,1.99,2.52,.58,.58),(1.113,1.97,2.27,.52,.53),(1.117,1.90,2.05,.48,.48),
        (1.12,1.91,1.79,.45,.47),(1.13,1.87,1.52,.40,.43),(1.14,1.79,1.26,.386,.40),
        (1.14,1.73,.99,.372,.373),(1.14,1.68,.72,.366,.352),(1.14,1.65,.43,.378,.35),
        (1.14,1.62,.23,.399,.37)]
    hind=[
        (.78,5.29,3.39,.40,.54),(.86,5.37,3.17,.55,.70),(.91,5.46,2.87,.66,.81),
        (.99,5.45,2.57,.60,.77),(1.02,5.31,2.29,.56,.69),(1.04,5.12,2.05,.51,.61),
        (1.06,5.10,1.78,.46,.51),(1.07,5.29,1.51,.40,.44),(1.07,5.44,1.25,.392,.39),
        (1.069,5.48,1.05,.353,.355),(1.06,5.39,.82,.352,.369),
        (1.05,5.30,.55,.363,.368),(1.05,5.22,.24,.383,.367)]
    for sign,side in ((1,"Left"),(-1,"Right")):
        for label,profile in (("fore",fore),("hind",hind)):
            cuff_x=sign*(1.14 if label=="fore" else 1.063)
            cuff_y=1.74 if label=="fore" else 5.39
            inp=[]
            for i,(x,y,z,rx,ry) in enumerate(profile):
                ring=block_ring(sign*x,y,z,rx,ry)
                wiggle=0 if i in (0,len(profile)-1) else .105 if label=="fore" else .126
                ring=[(a,b,c+wiggle*math.sin(j*1.41+i*.54)) for j,(a,b,c) in enumerate(ring)]
                inp.append(ring)
            stripe_cells={
                2:(7,0),3:(0,1),4:(1,2),5:(2,3,4),
                6:(7,0),7:(7,0,1),8:(0,1,2),9:(2,3,4),10:(3,4,5),
            }
            broken_tips={(2,1),(3,2),(4,3),(5,1),(6,1),(7,2),(8,3),(9,1),
                         (2,6),(4,6),(5,6),(9,6),(10,6)}
            def leg_stripe(i,j):
                item=j if sign==1 else (-j)%8
                orange_slot=1 if (i+j)%7==1 else 3 if (2*i+j)%9==0 else 0
                if item in stripe_cells.get(i,()):
                    return 2
                if (i,item) in broken_tips:
                    pair=(2,orange_slot) if (i+item)%2 else (orange_slot,2)
                    return pair if sign==1 else pair[::-1]
                return orange_slot
            leg=face_loft(side+" "+label+"leg",anatomy,inp,[orange,sun,dark,rust],leg_stripe)
            cuff=lambda z,rx,ry: block_ring(cuff_x,cuff_y+.12*(z-.90),z,rx,ry)
            loft(side+" "+label+" • leather ankle guard",feet,
                 [cuff(.65,.39,.39),cuff(.74,.442,.432),cuff(1.12,.454,.451),cuff(1.22,.414,.423)],
                 [black,black_edge],(0,1,0,0))
            for zl,label_band in ((.68,"lower"),(1.14,"upper")):
                loft(side+" "+label+" • "+label_band+" gold band",feet,
                     [cuff(zl-.038,.444,.437),cuff(zl+.003,.487,.466),
                      cuff(zl+.124,.469,.468),cuff(zl+.148,.420,.438)],
                     [gold,bronze,bright],(0,2,0,1))
            for j,offset in enumerate((-.27,0,.27),1):
                x=cuff_x+offset
                y=cuff_y-.451
                panel(side+" "+label+f" • ankle rivet {j}",feet,
                      [(x,.988),(x+.068,.929),(x,.869),(x-.068,.929)],
                      lambda a,b:y,.062,[bright,bronze],.76)
            x=cuff_x if label=="fore" else 1.05*sign
            y=1.44 if label=="fore" else 5.04
            heel=loft(side+" "+label+" • paw and heel",feet,
                      [block_ring(x,y,0,.519,.523),block_ring(x,y,.081,.55,.529),
                       block_ring(x,y+.024,.279,.471,.478),block_ring(x,y+.16,.422,.385,.374)],
                      [cream,tan,tooth],(0,1,0,0,2,0,0,1))
            for j,offset in enumerate((-.389,-.132,.132,.389),1):
                toe_y=y-.444-(.056 if j in (2,3) else 0)
                toe_x=x+offset
                toe_w=.117 if j in (2,3) else .122
                loft(side+" "+label+f" • toe {j}",feet,
                     [[(a,b,max(0,(b-toe_y+.282)*.052)) for a,b,_ in block_ring(toe_x,toe_y-.029,0,toe_w,.253)],
                      block_ring(toe_x,toe_y,.059,toe_w+.009,.285),
                      block_ring(toe_x,toe_y+.061,.236,toe_w+.007,.264),
                      block_ring(toe_x,toe_y+.119,.297,toe_w*.84,.203)],
                     [cream,tan,tooth],(0,1,0,0,0,1,0,0))

        def shoulder(y,z):
            x=1.13+.54*(3.78-z)+.087*math.sin((y-1.37)*1.83)
            return (sign*x,y,z)
        outline=[shoulder(y,z) for y,z in [(1.44,3.13),(1.7,3.51),(2.11,3.76),
                    (2.55,3.68),(2.90,3.48),(3.09,3.11),(2.82,2.83),(2.35,2.69),
                    (1.91,2.71),(1.58,2.87)]]
        pauldron=plate(side+" • side pauldron",body_armor,outline,shoulder(2.25,3.19),
                       (sign,0,.12),[gold,bright,bronze,blue,blue_hi])
        for i,(y,z) in enumerate(((1.91,2.93),(2.55,3.01),(2.49,3.51)),1):
            x,_,_=shoulder(y,z)
            base=(x,y,z)
            pointed(side+f" • pauldron stud {i}",body_armor,base,
                    (x+sign*.095,y,z),(x+sign*.197,y+.034,z+.024),.19,.17,[gold,bright,bronze],(0,0,1))
        pointed(side+" • rear pauldron barb",body_armor,shoulder(2.54,3.59),shoulder(2.75,3.74),
                (sign*1.24,3.04,3.98),.31,.31,[gold,bright,bronze],(1,0,0))

        # Three descending sternum locks close the transition from the bust to the chest.
        for i,(base,mid,tip,width,depth) in enumerate([
            ((.36,1.27,2.76),(.54,1.14,2.38),(.67,1.45,1.63),.46,.46),
            ((.56,1.56,2.55),(.72,1.37,2.22),(.87,1.61,1.72),.40,.43),
            ((.20,1.16,2.68),(.31,1.06,2.29),(.35,1.26,1.57),.39,.38)],1):
            mirror=lambda p:(sign*p[0],p[1],p[2])
            pointed(side+f" • chest ruff {i}",chest,mirror(base),mirror(mid),mirror(tip),
                    width,depth,[dark,ash])
        rails=[
            ((sign*.14,1.006,1.90),.11,.095),((sign*.38,1.035,2.01),.13,.105),
            ((sign*.68,1.14,2.22),.115,.090),((sign*.92,1.28,2.43),.105,.089),
            ((sign*1.16,1.54,2.64),.093,.086)]
        face_loft(side+" • sculpted collar rail",chest,normal_rings(rails,6),[gold,bright,bronze,rust],
                  lambda i,j:(0,1,0,2,0,1)[j])
        pointed(side+" • ivory lower chest facet",chest,(sign*.22,1.20,2.09),
                (sign*.29,1.09,1.80),(sign*.33,1.24,1.35),.30,.26,[cream,tan])

    pointed("Central sternum ruff",chest,(0,1.13,2.55),(0,1.04,2.06),(0,1.21,1.36),.60,.57,[dark,ash])
    stone("Turquoise chest stone",chest,(0,.880,1.867),.217,.327,gold,gem,gem_dark,gem_hi)
    # A single pointed front tabard. Its fold stays behind the chest stone.
    flap=[
        [(-.39,1.325,1.98),(-.15,1.205,1.99),(.05,1.175,2.00),(.26,1.292,1.97),(.38,1.365,1.91)],
        [(-.34,1.365,1.56),(-.16,1.235,1.51),(.045,1.149,1.49),(.24,1.284,1.55),(.34,1.410,1.53)],
        [(-.24,1.365,.94),(-.14,1.227,.81),(-.025,1.139,.56),(.14,1.249,.87),(.26,1.382,1.03)]
    ]
    closed_grid("Pointed front tabard",cloth,flap,[[(x,y+.081,z) for x,y,z in row] for row in flap],
                [wine,redshade],lambda r,j:(0,0,1))

    # Extend the rear mane over the upper seam of the new torso.
    pointed("Nape • central overlapping lock",chest,(0,2.56,4.49),(0,3.16,4.405),(0,3.72,3.982),
            .59,.43,[dark,ash],(1,0,0))
    for sign,side in ((1,"Left"),(-1,"Right")):
        pointed(side+" • inner nape lock",chest,(sign*.22,2.64,4.455),(sign*.43,3.18,4.37),
                (sign*.60,3.74,3.84),.49,.40,[dark,ash],(1,0,0))
        pointed(side+" • outer nape lock",chest,(sign*.48,2.73,4.37),(sign*.61,3.06,4.22),
                (sign*.81,3.57,3.67),.43,.41,[dark,ash],(1,0,0))

    # Armor is a curved open-bottom shell with a physical inner surface.
    shell_y=[3.08,3.43,3.82,4.21,4.64,5.10,5.53,5.88,6.11]
    shell_theta=[.52,.73,.99,1.27,1.57,1.86,2.15,2.41,2.62]
    saddle=[[skin(torso_rib(y),a,outset=.126) for a in shell_theta] for y in shell_y]
    lining=[[skin(torso_rib(y),a,outset=-.072) for a in shell_theta] for y in shell_y]
    closed_grid("Continuous fitted slate saddle",body_armor,saddle,lining,[blue,blue_hi,black_edge],
                lambda r,j:(1 if (r+2*j)%7==2 else 0,0,2))
    for sign,side in ((1,"Left"),(-1,"Right")):
        rails=[]
        for i,y in enumerate(shell_y):
            x,_,z=skin(torso_rib(y),.54,outset=.130)
            rails.append(((sign*x,y,z),.098 if i in (0,8) else .124,.092))
        face_loft(side+" • dorsal gold edge rail",body_armor,normal_rings(rails,6),[gold,bright,bronze,rust],
                  lambda i,j:(0,1,0,2,0,1)[j])
        for j,y in enumerate((3.50,4.13,4.88,5.62),1):
            x,_,z=skin(torso_rib(y),.56,outset=.153)
            pointed(side+f" • saddle fastener {j}",body_armor,(sign*x,y,z-.035),
                    (sign*(x+.035),y,z+.06),(sign*(x+.090),y+.047,z+.178),
                    .17,.15,[gold,bronze,bright],(0,1,0))
        # Side cloth falls from the saddle over the raised waist, between the legs.
        cloth_y=[3.25,3.43,3.64,3.84,4.05,4.25,4.44,4.60]
        cloth_bottom=[2.11,1.58,1.25,1.58,1.20,1.48,1.73,1.93]
        cloth_x=[1.155,1.28,1.205,1.306,1.213,1.265,1.24,1.268]
        fractions=[0,.14,.40,.69,1]
        drape=[]
        for v in fractions:
            line=[]
            for j,y in enumerate(cloth_y):
                x_top,_,z_top=skin(torso_rib(y),.57,outset=.150)
                bow=.083*math.sin(math.pi*v)
                xx=x_top*(1-v)+cloth_x[j]*v+bow
                yy=y+v*(.044+.088*math.sin(j*.63)-.143*(j/(len(cloth_y)-1))**2)
                zz=z_top*(1-v)+cloth_bottom[j]*v
                line.append((sign*xx,yy,zz))
            drape.append(line)
        side_drape=closed_grid(side+" • folded side banner",cloth,drape,
            [[(x-sign*.065,y+.014,z) for x,y,z in row] for row in drape],
            [red,redshade],lambda r,j:(0,0,1))
        design=side_drape.data.uv_layers.new(name="Cloth design")
        n=len(cloth_y)
        count=len(fractions)*n
        for poly in side_drape.data.polygons:
            for loop in poly.loop_indices:
                vertex=side_drape.data.loops[loop].vertex_index%count
                j=vertex%n
                row=vertex//n
                u=j/(n-1)
                design.data[loop].uv=(u if sign==1 else 1-u,fractions[row])
        for j,y in enumerate((3.38,4.49),1):
            x,_,z=skin(torso_rib(y),.555,outset=.152)
            pointed(side+f" • banner clasp {j}",body_armor,(sign*x,y,z-.095),
                    (sign*(x+.028),y,z+.006),(sign*(x+.081),y,z+.109),.17,.134,[bronze,gold,bright],(0,1,0))
    for i,y in enumerate((3.94,4.64,5.27,5.88),1):
        _,_,z=skin(torso_rib(y),math.pi/2,outset=.11)
        length=.45 if i<4 else .37
        pointed(f"Swept dorsal gold spike {i}",body_armor,(0,y-.13,z-.071),
                (0,y+.08,z+.179),(0,y+length,z+.48-(i-1)*.056),
                .42-(i-1)*.045,.29-(i-1)*.022,[gold,bright,bronze],(1,0,0))

    tail_sections=[
        ((0,5.94,3.13),.345,.326),((0,6.25,3.095),.303,.295),((0,6.55,2.94),.255,.251),
        ((.012,6.74,2.71),.211,.217),((.021,6.87,2.46),.187,.193),((.035,6.98,2.20),.170,.174),
        ((.043,7.04,1.98),.171,.168),((.051,7.11,1.75),.158,.147),((.051,7.17,1.48),.148,.147),
        ((.018,7.24,1.23),.145,.139),((-.018,7.36,1.05),.149,.142),((-.034,7.51,.984),.139,.129)]
    spine=face_loft("Descending banded tail",tail,normal_rings(tail_sections),[orange,sun,dark,rust],
                    lambda r,j:2 if r in (2,5,8,10) else 3 if j in (2,3) else 0)
    pointed("Tail tuft • central mass",tail,(-.028,7.33,1.08),(-.043,7.55,1.15),(-.026,7.69,.54),
            .51,.61,[rust,orange,dark],(1,0,0))
    pointed("Tail tuft • upper orange blade",tail,(-.046,7.49,1.06),(-.006,7.60,1.40),(.022,7.62,1.70),
            .38,.43,[orange,sun,rust],(1,0,0))
    for sign,side in ((1,"Left"),(-1,"Right")):
        pointed(side+" • tail tuft facet",tail,(sign*.10,7.51,1.025),(sign*.19,7.64,1.16),
                (sign*.19,7.82,1.35),.26,.30,[rust,orange,dark],(1,0,0))
    return [anatomy,feet,body_armor,chest,cloth,tail]

def audit(groups,pose):
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    built=[o for g in groups for o in g.objects if o.type=="MESH"]
    objects=[o for o in scene.objects if o.type=="MESH"]
    def make_tree(o):
        return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],
                                    [tuple(p.vertices) for p in o.data.polygons])
    trees={o.name:make_tree(o) for o in objects}
    def contact(a,b):
        return len(trees[a].overlap(trees[b]))
    def bottom(o):
        return min((o.matrix_world@v.co).z for v in o.data.vertices)
    result={"pose":pose,"triangles":0,"new_parts":len(built),"geometry_issues":[],"limbs":{},
            "tail_root":contact("Descending banded tail","Continuous chest waist and rump"),
            "saddle_seat":contact("Continuous fitted slate saddle","Continuous chest waist and rump")}
    for obj in built:
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        defects=[sum(not e.is_manifold for e in bm.edges),sum(f.calc_area()<1e-8 for f in bm.faces)]
        if any(defects) or bm.calc_volume(signed=True)<=0:
            result["geometry_issues"].append((obj.name,defects))
        bm.free()
    for obj in objects:
        obj.data.calc_loop_triangles()
        result["triangles"]+=len(obj.data.loop_triangles)
    for side in ("Left","Right"):
        result["limbs"][side]={}
        for limb in ("fore","hind"):
            name=side+" "+limb
            heel=name+" • paw and heel"
            leg=name+"leg"
            result["limbs"][side][limb]={
                "thigh_torso":contact(leg,"Continuous chest waist and rump"),
                "leg_paw":contact(leg,heel),
                "soles_z":[round(bottom(bpy.data.objects[heel]),4)]+[round(bottom(bpy.data.objects[name+f" • toe {i}"]),4) for i in range(1,5)],
                "toe_root": [contact(heel,name+f" • toe {i}") for i in range(1,5)],
                "cuff_seat":contact(leg,name+" • leather ankle guard"),
            }
        result["limbs"][side]["wearables"]={
            "side_armor_seat":contact(side+" foreleg",side+" • side pauldron • cast rim"),
            "side_armor_overlap":contact(side+" • stepped gold pauldron",side+" • side pauldron • cast rim"),
            "cloth_saddle":contact(side+" • folded side banner","Continuous fitted slate saddle"),
            "cloth_thigh":contact(side+" • folded side banner",side+" hindleg"),
            "cloth_foreleg":contact(side+" • folded side banner",side+" foreleg"),
        }
    coordinates={o.name:[o.matrix_world@v.co for v in o.data.vertices] for o in objects}
    bounds={name:[(min(v[i] for v in points),max(v[i] for v in points)) for i in range(3)]
            for name,points in coordinates.items()}
    def nearby(a,b):
        return all(l<=r+.075 and s<=h+.075 for (l,h),(s,r) in zip(bounds[a],bounds[b]))
    isolation=[]
    for o in built:
        name=o.name
        neighbors=[a.name for a in objects if a!=o and nearby(name,a.name)]
        if any(contact(name,b) for b in neighbors):
            continue
        center=sum(coordinates[name],Vector())/len(coordinates[name])
        tests=[trees[b].find_nearest(center) for b in neighbors]
        if any(hit and (center-hit).dot(normal)<-.002 for hit,normal,_,_ in tests):
            continue
        gap=min((trees[b].find_nearest(p)[3] for b in neighbors for p in coordinates[name]),default=999)
        isolation.append((name,round(gap,4)))
    result["isolated_new_parts"]=isolation
    result["minimum_z"]=round(min(map(bottom,objects)),5)
    (work/f"audit_{pose}.json").write_text(json.dumps(result,indent=2))
    print("BODY_AUDIT "+json.dumps(result),flush=True)
    assert not result["geometry_issues"] and result["tail_root"] and result["saddle_seat"],result
    assert result["minimum_z"]>=0,result
    for side in result["limbs"].values():
        for limb in ("fore","hind"):
            leg=side[limb]
            assert leg["thigh_torso"] and leg["leg_paw"] and leg["cuff_seat"] and all(leg["toe_root"]),leg
            assert all(z==0 for z in leg["soles_z"]),leg
        fit=side["wearables"]
        assert fit["side_armor_seat"] and fit["cloth_saddle"],fit
        assert not fit["cloth_thigh"] and not fit["cloth_foreleg"],fit

def frame_camera(name,direction,offset=(0,3.50,2.99)):
    scene=bpy.context.scene
    data=bpy.data.cameras.new(name)
    data.type="ORTHO"
    cam=bpy.data.objects.new(name,data)
    scene.collection.objects.link(cam)
    target=Vector(offset)
    cam.location=target+Vector(direction).normalized()*18
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    return cam

def setup_scene(pose):
    scene=bpy.context.scene
    camera_specs=[
        ("Full • Front",(0,-1,0)),("Full • Left profile",(1,0,0)),
        ("Full • Three-quarter",(1,-1.73,.26)),("Full • Rear three-quarter",(-.76,1,.17)),
        ("Full • Rear",(0,1,0)),("Full • Underside",(0,-.025,-1))]
    cams={name:frame_camera(name,direction) for name,direction in camera_specs}
    scene.render.resolution_x=1020
    scene.render.resolution_y=900
    scene.render.resolution_percentage=100
    ratio=scene.render.resolution_x/scene.render.resolution_y
    bpy.context.view_layer.update()
    body_vertices=[o.matrix_world@v.co for o in scene.objects if o.type=="MESH" for v in o.data.vertices]
    for cam in cams.values():
        inv=cam.matrix_world.inverted()
        p=[inv@v for v in body_vertices]
        x0,x1=(f(v.x for v in p) for f in (min,max))
        y0,y1=(f(v.y for v in p) for f in (min,max))
        cam.location+=cam.matrix_world.to_quaternion()@Vector(((x0+x1)/2,(y0+y1)/2,0))
        cam.data.ortho_scale=max(x1-x0,(y1-y0)*ratio)*1.13
    lights=[
        ("Large warm key",(-5.0,-5.5,10.0),920,6.0),
        ("Cool fill",(5.8,1.1,7.8),735,6.4),
        ("Crest and shoulder rim",(1.8,8.9,8.6),1200,5.2),
        ("Low face and armor fill",(-2.7,-3.5,2.5),146,4.9),
    ]
    for name,at,power,size in lights:
        light=bpy.data.objects[name]
        light.location=at
        light.rotation_euler=(Vector((0,3.02,2.80))-light.location).to_track_quat('-Z','Y').to_euler()
        light.data.energy=power
        light.data.size=size
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                view=area.spaces.active
                view.region_3d.view_location=(0,3.29,2.94)
                view.region_3d.view_distance=11.3
                view.region_3d.view_rotation=cams["Full • Three-quarter"].rotation_euler.to_quaternion()
                view.region_3d.view_perspective="ORTHO"
                view.shading.color_type="MATERIAL"
    scene.camera=cams["Full • Three-quarter"]
    scene.render.filepath=f"//Tiger_Full_{pose}.png"
    scene["Reference"]="Screenshot 2026-11-24 195704.png governs body, with the widened custom head from this chat."
    scene["Scope"]="Full editable tiger. All paws planted. Static "+pose.lower()+" pose."
    scene["Build"]="Original body created in this file and assembled around the existing custom bust."
    scene.name="Armored saber-tooth • "+pose

def build(pose):
    bpy.ops.wm.open_mainfile(filepath=str(source/f"Tiger_Bust_{pose}.blend"))
    groups=build_body()
    audit(groups,pose)
    setup_scene(pose)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/f"Tiger_Full_{pose}.blend"))

def render(pose,look,views):
    bpy.ops.wm.open_mainfile(filepath=str(out/f"Tiger_Full_{pose}.blend"))
    scene=bpy.context.scene
    scene.render.film_transparent=True
    if look=="Clay":
        clay=material("Neutral clay review",(.68,.69,.71))
        bpy.context.view_layer.material_override=clay
        scene.render.resolution_percentage=65
        scene.cycles.samples=11
    else:
        scene.render.resolution_percentage=100
        scene.cycles.samples=16
    for view in views:
        scene.camera=bpy.data.objects["Full • "+view]
        scene.render.filepath=str(work/f"{pose}_{look}_{view}.png")
        bpy.ops.render.render(write_still=True)

if mode=="geometry":
    build("Roar")
    render("Roar","Clay",["Front","Left profile","Three-quarter","Rear three-quarter"])
elif mode=="buildonly":
    build("Roar")
elif mode=="finish":
    build("Closed")
    render("Roar","Color",["Three-quarter","Front","Left profile","Rear three-quarter"])
    render("Closed","Color",["Front","Three-quarter"])
    render("Roar","Clay",["Underside"])
elif mode=="solefix":
    build("Roar")
    build("Closed")
    render("Roar","Clay",["Underside"])
    render("Roar","Color",["Three-quarter"])
elif mode=="finalset":
    build("Roar")
    build("Closed")
    render("Roar","Color",["Left profile","Three-quarter","Front","Rear three-quarter"])
    render("Closed","Color",["Front","Three-quarter"])
    render("Roar","Clay",["Front","Left profile","Three-quarter","Rear three-quarter","Underside"])
else:
    raise ValueError(mode)




