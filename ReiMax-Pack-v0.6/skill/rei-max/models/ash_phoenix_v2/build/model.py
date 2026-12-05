"""Ash Phoenix v2 (S4 colour and finish; GRAY_STAGE True gives the S2/S3 gray look). Run from the skill folder:
  python -I tools\\forma_kit.py models\\ash_phoenix_v2\\build\\model.py --out models\\ash_phoenix_v2\\out\\s2
Calls one builder per part family; all numbers live in those files as named constants."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import body  # noqa: E402
import head  # noqa: E402
import limbs  # noqa: E402
import plumage  # noqa: E402
import tail  # noqa: E402
import wing_feathers  # noqa: E402
import wings  # noqa: E402
from common import COLOURS, kit  # noqa: E402

GRAY_STAGE = False             # S2 and S3 show shape only; S4 sets this False for the flat colours
COVERINGS = True               # S3: feathers and studs over the approved S2 shape
STUD_PITCH = 0.2               # S4 flat stud texture (style-studs.md): world units per stud, about 2 studs per tuft


def build() -> None:
    kit.COLOURS.update(COLOURS)
    kit.STUD_PITCH = 0 if GRAY_STAGE else STUD_PITCH
    if GRAY_STAGE and hasattr(kit, 'gray_stage'):
        kit.gray_stage()
    wings.COVERINGS = COVERINGS
    body.COVERED = COVERINGS
    families = [body, head, limbs, wings, tail] + ([plumage, wing_feathers] if COVERINGS else [])
    for family in families:
        family.build()


if __name__ == '__main__':
    build()
