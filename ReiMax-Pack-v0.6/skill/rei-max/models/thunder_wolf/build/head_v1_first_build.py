"""Thunder Wolf head, S2 grey shape. Numbers from the sheet (front view centre x 189.5, side view nose at s 0, sheet rows):
 skull behind the brow, a long muzzle with a black nose, jaw, two cream fangs, angry brow ridges over cyan eyes, two tall ears
 (dark outside, white inside). About 20 solids; the fur (cheek and chin tufts, ruff) is S3."""
from common import at, box, kit, ring_h

G = '01 head'

# skull rings (row, half dx, s front, s back)
SKULL = [(104, 34, 60, 128), (124, 46, 54, 132), (150, 52, 50, 134), (176, 50, 50, 132), (196, 40, 56, 124)]
MUZZLE = [(168, 14, 6, 70), (180, 22, 2, 70), (196, 24, 6, 70), (210, 20, 14, 70)]
JAW = [(206, 18, 10, 70), (218, 20, 12, 76), (228, 16, 22, 66)]
NOSE = dict(dx0=0, dx1=13, s0=0, s1=16, r0=172, r1=190)
FANG = dict(dx0=12, dx1=17, s0=18, s1=24, r0=204, r1=232)
BROW = dict(dx0=6, dx1=52, s0=34, s1=62, r0=136, r1=150)
EYE = dict(dx0=20, dx1=36, s0=36, s1=48, r0=152, r1=166)
MOUTH = dict(dx0=0, dx1=22, s0=6, s1=42, r0=204, r1=207)
# ear (dx, s, row): base on the skull, tip up and a little out; the white inner plate sits on the front face
EAR_OUT = [(20, 98, 114), (70, 98, 114), (20, 128, 114), (70, 128, 114), (47, 108, 59), (47, 118, 59)]
EAR_IN = [(26, 92, 112), (62, 92, 112), (26, 98, 112), (62, 98, 112), (46, 100, 68), (46, 104, 68)]
FACE_BEVEL = .4


def rings(name: str, table: list, colour: str, p: float = .7) -> None:
    pts = [q for row, dx, s0, s1 in table for q in ring_h(row, dx, s0, s1, p, 10)]
    kit.hull(name, pts, colour, G)


def build() -> None:
    rings('skull', SKULL, 'wolf_mid')
    rings('muzzle', MUZZLE, 'fur_white')
    rings('jaw', JAW, 'fur_white')
    box('nose', **NOSE, colour='nose', group=G, both=True, bevel=.5)
    box('fang', **FANG, colour='fang', group=G, both=True, bevel=.4)
    box('brow', **BROW, colour='wolf_dark', group=G, both=True, bevel=FACE_BEVEL)
    box('eye', **EYE, colour='cyan', group=G, both=True, bevel=.3)
    box('mouth', **MOUTH, colour='claw', group=G, both=True, bevel=.2)
    kit.hull('ear', [at(*p) for p in EAR_OUT], 'wolf_dark', G, both=True)
    kit.hull('ear_in', [at(*p) for p in EAR_IN], 'fur_white', G, both=True)
