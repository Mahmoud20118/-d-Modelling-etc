"""Write <model>_rigdata.lua: colour palette (Forma stores sRGB values in baseColorFactor: use them as they are),
part -> colour lists and the joint pivots for the Studio rig builder. Run in Documents\RoReiExport (owner rule).
  python tools/creature_anim/roblox_rigdata.py <model>"""
import json
import struct
import sys

model = sys.argv[1]
b = open(model + '.glb', 'rb').read()
n = struct.unpack('<I', b[12:16])[0]
j = json.loads(b[20:20 + n])
pal, idx, mp = [], {}, {}
for nd in j['nodes']:
    if 'mesh' not in nd:
        continue
    mat = j['materials'][j['meshes'][nd['mesh']]['primitives'][0]['material']]
    f = mat['pbrMetallicRoughness'].get('baseColorFactor', [1, 1, 1, 1])
    hx = '%02x%02x%02x' % tuple(round(c * 255) for c in f[:3])
    if hx not in idx:
        idx[hx] = len(pal)
        pal.append(hx)
    mp.setdefault(idx[hx], []).append(nd['name'])
rig = json.load(open(model + '_rig.json'))
lua = ('local PAL={' + ','.join(f'"{h}"' for h in pal) + '}\n'
       'local COLOURS={' + ','.join(f'[{i + 1}]="' + '|'.join(v) + '"' for i, v in mp.items()) + '}\n'
       'local PIVOTS={' + ','.join(f'["{k}"]=Vector3.new({v[0]:.4f},{v[1]:.4f},{v[2]:.4f})' for k, v in rig['pivots'].items())
       + '}\nlocal ROOT=Vector3.new(%s)\n' % ','.join(str(v) for v in rig['root']))
open(model + '_rigdata.lua', 'w').write(lua)
print(len(pal), 'colours', pal, len(lua), 'chars')
