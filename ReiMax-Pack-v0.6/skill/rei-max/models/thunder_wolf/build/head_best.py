"""Thunder Wolf head, S2 v2: about 25 separate toned solids, built back to front (anatomy.md, rules.md 4b, N-7 to N-9).
Numbers measured from the sheet (build/measure_s1.py + colour blobs): front view centre x 189.5 -> dx; side view s = x - 382
(nose tip s 0); sheet rows. Eyes: front dx 24-36, rows 154-169; side s 54-68. Nose tip rows 173-194.
Order: skull, forehead plate, slim nose bridge, eye sockets (frame) + deep eyes with pupils, slanted brows with a shadow strip,
cheek blocks + ridges, muzzle with two stepped pads, nose, thin mouth line, long slim jaw + chin plate, rooted fangs, ears with
seated inner ears. Fur (cheek and chin tufts, ruff) is S3."""
from common import at, box, kit, ring_h

G = '01 head'


def hull(name: str, pts: list, colour: str, both: bool = False) -> None:
    kit.hull(name, [at(*p) for p in pts], colour, G, both=both)


def rings(name: str, table: list, colour: str, p: float = .7, n: int = 10) -> None:
    kit.hull(name, [q for row, dx, s0, s1 in table for q in ring_h(row, dx, s0, s1, p, n)], colour, G)


# 1 skull (row, half dx, s front, s back): cranium behind the face, top row 104
SKULL = [(104, 36, 70, 128), (120, 52, 60, 136), (146, 58, 58, 140), (176, 56, 60, 136), (198, 44, 66, 126)]
# 2 forehead plate (dx, s, row): a diamond between the brows, rising to the crown
FOREHEAD = [(0, 54, 140), (16, 58, 128), (0, 62, 104), (0, 76, 112), (16, 74, 128), (0, 70, 140)]
# 3 slim nose bridge (N-8): narrow ridge from the brow down to the nose
BRIDGE = [(0, 14, 166), (8, 16, 168), (8, 50, 150), (0, 52, 146), (0, 24, 176), (8, 26, 176), (8, 56, 160), (0, 56, 158)]
# 4 eye socket frame (dx0, dx1, s0, s1, r0, r1): top = brow shadow strip, bottom, inner, outer; the eye sits 4 px deeper
SOCKET = [(16, 44, 50, 66, 147, 153), (16, 44, 52, 66, 168, 173), (14, 22, 50, 66, 150, 171), (36, 46, 52, 68, 150, 171)]
EYE = dict(dx0=22, dx1=36, s0=55, s1=66, r0=153, r1=168)
PUPIL = dict(dx0=27, dx1=31, s0=54, s1=57, r0=156, r1=166)
# 5 brows: slanted (inner end low, outer end high = angry), above the socket, never across the eye
BROW = [(8, 46, 146), (8, 46, 151), (48, 52, 133), (48, 52, 139), (8, 60, 146), (8, 60, 151), (48, 66, 133), (48, 66, 139)]
# 6 cheek block + cheek ridge (white in the sheet)
# cheek: one wedge hull whose outer face peaks at a ridge (row 188), so no thin ridge part pokes out
CHEEK = [(26, 52, 168), (50, 58, 166), (60, 64, 188), (54, 62, 210), (28, 56, 212),
         (22, 100, 168), (46, 100, 166), (56, 98, 188), (50, 98, 210), (24, 100, 212)]
# 7 muzzle (upper): white block from the nose back to the cheeks, top sloping up to the bridge; two stepped pads under the nose
MUZZLE = [(0, 4, 168), (18, 8, 172), (24, 12, 200), (0, 6, 204), (0, 58, 150), (26, 58, 158), (28, 62, 204), (0, 62, 206)]
PAD = dict(dx0=3, dx1=22, s0=6, s1=32, r0=190, r1=205)
NOSE = [(170, 10, 2, 16), (176, 14, 0, 16), (186, 14, 0, 16), (192, 9, 4, 16)]   # one rounded hull on the centre line (row, half dx, s0, s1)
MOUTH = dict(dx0=0, dx1=27, s0=8, s1=52, r0=204, r1=207)
# 8 long slim tapered jaw closed under the muzzle, reaching almost to the nose; chin plate under its front
JAW = [(0, 10, 207), (12, 12, 207), (8, 16, 220), (0, 14, 222), (0, 78, 207), (20, 78, 207), (16, 74, 222), (0, 72, 224)]
CHIN = dict(dx0=0, dx1=11, s0=14, s1=36, r0=214, r1=229)
FANG = dict(dx0=14, dx1=19, s0=20, s1=26, r0=196, r1=226)     # rooted inside the muzzle from row 196
# 9 ears (dx, s, row): front view tips at dx 45 row 61, bases dx 13-76 row 110; inner ear seated on the front face
# bases sunk 14-18 rows into the skull (owner 2026-12-05 'the ears are floating': the old base at row 112 reached dx 76 where the skull top is ~44)
EAR_OUT = [(16, 94, 130), (58, 94, 130), (16, 128, 130), (58, 128, 130), (24, 100, 112), (56, 100, 112), (24, 124, 112), (56, 124, 112),
           (46, 104, 58), (46, 116, 58)]
EAR_IN = [(28, 91, 116), (52, 91, 116), (28, 95, 116), (52, 95, 116), (46, 99, 66), (46, 102, 66)]   # just in front of the ear's slanted front face


def build() -> None:
    rings('skull', SKULL, 'wolf_mid')
    hull('forehead', FOREHEAD, 'wolf_light', both=True)
    hull('bridge', BRIDGE, 'wolf_light', both=True)
    for i, (x0, x1, s0, s1, r0, r1) in enumerate(SOCKET):
        box(f'socket{i}', x0, x1, s0, s1, r0, r1, 'wolf_dark', G, both=True, bevel=.25)
    box('eye', **EYE, colour='cyan', group=G, both=True, bevel=.3)
    box('pupil', **PUPIL, colour='nose', group=G, both=True, bevel=.2)
    hull('brow', BROW, 'wolf_dark', both=True)
    hull('cheek', CHEEK, 'fur_white', both=True)
    hull('muzzle', MUZZLE, 'fur_white', both=True)
    box('pad', **PAD, colour='wolf_light', group=G, both=True, bevel=.45)
    rings('nose', NOSE, 'nose', p=.6)
    box('mouth', **MOUTH, colour='claw', group=G, both=True, bevel=.2)
    hull('jaw', JAW, 'fur_white', both=True)
    box('chin', **CHIN, colour='wolf_light', group=G, both=True, bevel=.4)
    box('fang', **FANG, colour='fang', group=G, both=True, bevel=.4)
    hull('ear', EAR_OUT, 'wolf_dark', both=True)
    hull('ear_in', EAR_IN, 'fur_white', both=True)
