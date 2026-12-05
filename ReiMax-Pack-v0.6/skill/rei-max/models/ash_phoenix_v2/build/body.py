"""Torso, neck and chest plate. Stations measured from trace/grid_side.png and grid_front.png."""
from common import body_skin, limb_skin, mass, pair

G = '02 body'
COVERED = True        # S3 coat on: the band masses are hidden under it

# torso along the side view: (s, top row, belly row, half width from the front view)
TORSO = [(440, 302, 392, 50), (456, 272, 428, 70), (484, 254, 450, 80), (522, 248, 458, 82), (566, 252, 460, 76),
         (606, 266, 452, 66), (636, 296, 442, 52), (656, 336, 428, 34)]
TORSO_POINTS = 10     # 8 tried in the wing angle pass: plate inner faces then poke out and count as visible (again in the coverage pass: more bare torso)
# neck, upright: (dx centre, s centre, row, half width, half depth); the bottom ring sinks into the chest
NECK = [(0, 507, 214, 40, 36), (0, 500, 240, 50, 44), (0, 492, 272, 60, 50), (0, 486, 304, 64, 50)]
# hip block under the wing, where the thighs root
PLATE_FORWARD = 8     # S4: the plate sits ON the coat (neck tufts hid its top half); sheet front shows it whole
HIPS = [(0, 548, 400, 70, 60), (0, 556, 440, 66, 58), (0, 562, 468, 52, 44)]


def build() -> None:
    body_skin('torso', TORSO, 'plume', G, points=TORSO_POINTS)
    limb_skin('neck', NECK, 'plume', G, both=False)
    limb_skin('hips', HIPS, 'plume_dark', G, both=False)
    # gold chest plate: a diamond on the breast with a round stud, slanted back at the top like the chest
    f = PLATE_FORWARD
    mass('chest plate', [(0, 428 - f, 284), (40, 440 - f, 334), (0, 424 - f, 386), (0, 438 - f, 334), (36, 448 - f, 330),
                         (0, 436 - f, 290), (0, 434 - f, 380)], 'gold', G)
    mass('chest stud', [(0, 422 - f, 328), (10, 424 - f, 334), (0, 422 - f, 344), (8, 428 - f, 340), (0, 432 - f, 334)],
         'gold_dark', G)
    # orange V band and chin V: S3 laid them as tufts (plumage.chest orange rows, breast first row). The two shape
    # masses are seen in no view under the coat (coverage pass 2026-12-04 visibility test), so they are left out.
    if not COVERED:
        pair('chest band', [(30, 440, 360), (66, 458, 330), (74, 470, 348), (36, 442, 392), (6, 434, 402),
                            (8, 440, 390)], 'orange', G)
        pair('collar band', [(12, 456, 254), (50, 468, 268), (62, 478, 292), (42, 452, 294), (10, 448, 272)],
             'orange', G)
