import json,struct,math,collections
b=open(r'%USERPROFILE%\Documents\Creatures\Bloom Elk-Lion\Bloom Elk-Lion.glb','rb').read()
l=struct.unpack('<I',b[12:16])[0]
j=json.loads(b[20:20+l]); off=20+l+8; bin_=b[off:]
bv=j['bufferViews'];ac=j['accessors']
def acc(i):
    a=ac[i];v=bv[a['bufferView']];o=v.get('byteOffset',0)+a.get('byteOffset',0)
    n=a['count']; 
    if a['type']=='VEC3': return [struct.unpack_from('<3f',bin_,o+k*12) for k in range(n)]
    if a['componentType']==5123: return list(struct.unpack_from('<%dH'%n,bin_,o))
    return list(struct.unpack_from('<%dI'%n,bin_,o))
def col(mi):
    return j['materials'][mi]['name']
    c=0
    def s(x): return round(255*(x/12.92 if x<=.0031308*0+0.04045 else 0) ) 
    f=lambda x:(x*12.92 if x<=.0031308 else 1.055*x**(1/2.4)-.055)
    return ''.join('%02x'%round(255*f(x)) for x in c[:3])
out=[];stat=collections.Counter()
for n in j['nodes']:
    if 'translation' in n or 'rotation' in n or 'scale' in n: stat['xf']+=1
    m=j['meshes'][n['mesh']]
    pts=set();tri=0;cols=[]
    for p in m['primitives']:
        P=acc(p['attributes']['POSITION']);idx=acc(p['indices']);tri+=len(idx)//3
        for q in idx: pts.add(tuple(round(c,4) for c in P[q]))
        cols.append((p.get('material'),len(idx)//3))
    out.append((n['name'],pts,tri,[(col(mi),t) for mi,t in cols if mi is not None]))
def B(p): # gltf -> sheet units (x px, u, row)
    x,y,z=p[0],-p[2],p[1]
    return (x/.01,y/.01+700,666-z/.01)
res=[]
for name,pts,tri,cols in out:
    stat[len(pts)]+=1
    res.append({'name':name,'n':len(pts),'tri':tri,'cols':cols,'pts':[B(p) for p in pts]})
json.dump(res,open('nodes.json','w'))
print(stat.most_common(12)); print(sum(r['tri'] for r in res))
for r in res[:6]: print(r['name'],r['n'],r['tri'],r['cols'])
