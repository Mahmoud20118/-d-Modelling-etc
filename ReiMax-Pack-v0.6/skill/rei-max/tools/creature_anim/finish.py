"""After engine.py full: GIF previews and one GLB with every clip. Run with plain python (needs Pillow):
  python tools/creature_anim/finish.py <skill root> <model folder>
Writes <model>/out/anim/: <clip>_real.gif (30 fps, 33/34 ms frames), <clip>_half.gif, <clip>_side_real.gif when a side
view was rendered, idle_chain_real.gif (every idle back to back: the variations join without a pop), <model>_anims.glb.
Generalised from models/ash_phoenix_v2/anim/finish.py."""
import json
import os
import struct

from PIL import Image

import importlib.util
import sys

ROOT, MODEL = sys.argv[1], sys.argv[2]
OUT = os.path.join(ROOT, 'models', MODEL, 'out', 'anim')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'creature_anim'))
_s = importlib.util.spec_from_file_location('spec', os.path.join(ROOT, 'models', MODEL, 'anim', 'spec.py'))
SPEC = importlib.util.module_from_spec(_s)
_s.loader.exec_module(SPEC)
CLIPS = [c.name for c in SPEC.CLIPS]
REAL = (33, 34, 33)                 # ms per frame at 30 fps (Chrome stretches 10 ms or less to 100 ms)
HALF = (67, 66, 67)


def frames(clip: str, cam: str = 'q') -> list:
    folder = os.path.join(OUT, clip, cam)
    return [Image.open(os.path.join(folder, f)).convert('RGB') for f in sorted(os.listdir(folder))]


def gif(path: str, ims: list, delays: tuple) -> None:
    ds = [delays[i % len(delays)] for i in range(len(ims))]
    pal = [im.quantize(colors=128, method=Image.Quantize.MEDIANCUT) for im in ims]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=ds, loop=0, disposal=1)
    print(f'{os.path.basename(path)}: {len(ims)} frames, {sum(ds) / 1000:.2f} s, min delay {min(ds)} ms')


def read_glb(path: str) -> tuple:
    with open(path, 'rb') as fh:
        data = fh.read()
    jlen = struct.unpack('<I', data[12:16])[0]
    gltf = json.loads(data[20:20 + jlen])
    rest = data[20 + jlen:]
    blen = struct.unpack('<I', rest[:4])[0]
    return gltf, bytearray(rest[8:8 + blen])


def combine(paths: list, out: str) -> None:
    """first GLB keeps its meshes; every other GLB adds only its animation (same node list required)"""
    base, bin_ = read_glb(paths[0])
    names = [n.get('name') for n in base['nodes']]
    for path in paths[1:]:
        g, b = read_glb(path)
        if [n.get('name') for n in g['nodes']] != names:
            raise SystemExit(f'node lists differ: {path}')
        anim = g['animations'][0]
        remap = {}
        for s in anim['samplers']:
            for key in ('input', 'output'):
                acc_i = s[key]
                if acc_i in remap:
                    continue
                acc = dict(g['accessors'][acc_i])
                view = dict(g['bufferViews'][acc['bufferView']])
                start = view.get('byteOffset', 0)
                chunk = b[start:start + view['byteLength']]
                bin_ += b'\0' * (-len(bin_) % 4)
                view['byteOffset'], view['buffer'] = len(bin_), 0
                bin_ += chunk
                base['bufferViews'].append(view)
                acc['bufferView'] = len(base['bufferViews']) - 1
                base['accessors'].append(acc)
                remap[acc_i] = len(base['accessors']) - 1
        samplers = [dict(s, input=remap[s['input']], output=remap[s['output']]) for s in anim['samplers']]
        base['animations'].append({'name': anim['name'], 'channels': anim['channels'], 'samplers': samplers})
    bin_ += b'\0' * (-len(bin_) % 4)
    base['buffers'][0]['byteLength'] = len(bin_)
    text = json.dumps(base, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    total = 12 + 8 + len(text) + 8 + len(bin_)
    with open(out, 'wb') as fh:
        fh.write(b'glTF' + struct.pack('<II', 2, total))
        fh.write(struct.pack('<I', len(text)) + b'JSON' + text)
        fh.write(struct.pack('<I', len(bin_)) + b'BIN\0' + bytes(bin_))
    print(f'{os.path.basename(out)}: clips {[a["name"] for a in base["animations"]]}, {total} bytes')


def main() -> None:
    cache = {c: frames(c) for c in CLIPS}
    for clip in SPEC.CLIPS:
        c, loops = clip.name, 3 if clip.gait else 1
        gif(os.path.join(OUT, f'{c}_real.gif'), cache[c] * loops, REAL)
        gif(os.path.join(OUT, f'{c}_half.gif'), cache[c] * loops, HALF)
        if os.path.isdir(os.path.join(OUT, c, 'side')):
            gif(os.path.join(OUT, f'{c}_side_real.gif'), frames(c, 'side') * loops, REAL)
    idles = [c.name for c in SPEC.CLIPS if not c.gait]
    chain = []
    for name in idles[1:]:
        chain += cache[idles[0]] + cache[name]
    gif(os.path.join(OUT, 'idle_chain_real.gif'), chain, REAL)
    combine([os.path.join(OUT, 'clips', c + '.glb') for c in CLIPS], os.path.join(OUT, MODEL + '_anims.glb'))


if __name__ == '__main__':
    main()
