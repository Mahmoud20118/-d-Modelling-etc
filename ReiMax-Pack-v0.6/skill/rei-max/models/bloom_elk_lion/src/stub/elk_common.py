import math, json
CALLS=[]
ROW=329
BODY,HEAD,LEGS,TAIL,MANE,ANTLER,MISC,LEAVES=('body','head','leg','tail','mane','antler','glyph','moss')
class _K:
    @staticmethod
    def facet(*a,**k): pass
kit=_K()
def hull(name,pts,colour,group,both=False):
    CALLS.append(dict(k='hull',name=name,pts=[list(p) for p in pts],c=colour,g=group,both=both)); return [name]
def block(name,pts,colour,group):
    CALLS.append(dict(k='block',name=name,pts=[list(p) for p in pts],c=colour,g=group)); return name
def tube(name,path,colour,group,sides=6,both=False):
    CALLS.append(dict(k='tube',name=name,path=[[list(p),r] for p,r in path],c=colour,g=group,sides=sides)); return [name]
def loft(name,rings,colour,group,both=False):
    CALLS.append(dict(k='loft',name=name,rings=[[list(p) for p in r] for r in rings],c=colour,g=group)); return [name]
def leaf_at(*a,**k): pass
def trunk_ring(u, top, bottom, hw, cx=0.0):
    h = bottom - top
    half = [(.52, 0), (1.0, .28), (.94, .66), (.46, 1.0)]
    right = [(cx + hw * a, u, top + h * b) for a, b in half]
    left = [(cx - hw * a, u, top + h * b) for a, b in reversed(half)]
    return right + left
def oval_ring(u, top, bottom, hw, n=10, cx=0.0):
    yc, hh = (top + bottom) / 2, (bottom - top) / 2
    return [(cx + hw * math.sin(2 * math.pi * (k + .5) / n), u, yc - hh * math.cos(2 * math.pi * (k + .5) / n)) for k in range(n)]
def limb_ring(row, cu, rx, ru, cx, n=8):
    return [(cx + rx * math.sin(2 * math.pi * (k + .5) / n) * (1.0 if k % 2 else .9),
             cu - ru * math.cos(2 * math.pi * (k + .5) / n) * (1.0 if k % 2 else .9), row) for k in range(n)]
