"""Folded wings and shoulder guards (gray masses; S3 lays the feather blades over them).
Front view: wing x 32-150 (dx 53-171; the guard and inner feathers overlap the chest edge at x 135-150), from row 205 to the lowest tips at row 515.
Side view: covert mass s 530-760 r 200-420, flight-feather fan to tips (860, 330), (855, 370), (815, 440).
Shoulder guard: an L of gold plate, top run s 590-725 r 172-215, front drop s 515-600 r 190-335."""
from common import at, kit, pair, posed, wing_pose

G = '08 wings'
COVERINGS = True           # model.py sets this from its own flag before building
WING_CORE_DX = 128         # outer face of the inner wing core under the feather rows (rows start at dx 141)
CORE_TIP_PULL = .25        # share by which the core's far points move toward the wing root
# leading-edge bone (owner, griffin reference): the wing's top edge arches up from the shoulder like a bent wrist,
# peaks behind the guard, then runs down to the primary tips. Joints (dx, s, r) before the wing pose; half thickness.
BONE = [(104, 600, 214), (130, 690, 200), (128, 762, 250), (120, 800, 312)]
BONE_R = 12
# shoulder root (owner 2026-12-04: 'it isn't properly connected'): one mass from the body's shoulder to the wing's
# inner side. Body points stay put; wing points go through the wing pose, so the root follows any angle.
ROOT_BODY = [(56, 520, 262), (62, 560, 250), (66, 610, 262), (66, 580, 320)]
ROOT_WING = [(80, 548, 250), (100, 560, 226), (110, 620, 218), (90, 600, 320)]


def clamp(pts: list, out) -> list:
    """keep a core inside dx `out` (None = unchanged)"""
    return pts if out is None else [(min(x, out), s, r) for x, s, r in pts]


def bone(name: str, a: tuple, b: tuple, rad: float) -> None:
    """one faceted bone segment: a triangle section at each joint (ridge on top), hulled; 8 tris, ends overlap"""
    pts = []
    for x, s, r in (a, b):
        pts += [(x + rad, s, r + rad * .5), (x - rad, s, r + rad * .5), (x, s, r - rad)]
    pair(name, pts, 'orange', G)


def build() -> None:
    with posed(wing_pose):           # common.wing_pose: the whole folded wing leans out and sweeps up as one piece
        build_unposed()
    root = ROOT_BODY + [wing_pose(*p) for p in ROOT_WING]
    kit.hull('wing root', [at(*p) for p in root], 'plume', G, both=True)


def build_unposed() -> None:
    # front and back views put the shoulder top near row 205 and the lowest tips near row 515; the side view puts
    # the guard at row 175 and shows those low tips as the orange pieces over the thigh. Two views to one: rows
    # follow front and back, the side profile keeps its columns.
    # S3: with COVERINGS on, these are inner cores (outer face at dx WING_CORE_DX) and the feather rows in
    # wing_feathers.py form the visible wing and its tips; with COVERINGS off they are the S2 gray masses.
    out = WING_CORE_DX if COVERINGS else None
    pair('wing coverts', clamp([(72, 548, 262), (100, 560, 226), (124, 610, 214), (130, 700, 212), (128, 760, 252),
                                (100, 760, 300), (84, 650, 410), (74, 560, 400), (150, 600, 310), (148, 680, 270),
                                (104, 540, 330)], out), 'orange', G)
    flights = [(92, 700, 240), (112, 780, 262), (110, 862, 330), (104, 856, 372), (100, 816, 442),
               (100, 700, 452), (122, 662, 500), (150, 636, 512), (166, 616, 480), (150, 640, 400), (140, 760, 300)]
    if COVERINGS:                    # pull the core's tips in so the feather tips draw the outline
        flights = [(x, s - (s - 640) * CORE_TIP_PULL, r - (r - 330) * CORE_TIP_PULL) for x, s, r in flights]
    pair('wing flights', clamp(flights, out), 'orange_light', G)
    pair('guard top', [(64, 592, 204), (112, 596, 190), (136, 640, 186), (136, 724, 190), (126, 726, 210),
                       (84, 720, 220), (66, 640, 224), (100, 690, 182)], 'gold', G)
    pair('guard front', [(64, 520, 300), (76, 512, 336), (120, 528, 330), (140, 560, 266), (138, 604, 200),
                         (80, 598, 206), (66, 560, 244), (110, 540, 290)], 'gold', G)
    for i in range(len(BONE) - 1):
        bone(f'wing bone {i}', BONE[i], BONE[i + 1], BONE_R)
    # guard trim strip removed 2026-12-04 (budget for the shoulder root); S4 can paint it on the guard front instead
