"""Jungle Spirit, rebuilt from the reference sheet. The creature faces -Y with Z up."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
# the kit: two folders up while this example sits inside it, else the installed kit (once copied to a project)
KIT = next((p for p in (Path(__file__).resolve().parents[2],
                        Path.home() / '.claude' / 'skills' / 'rei' / 'toolkits' / 'faceted-creature-kit')
            if (p / 'kit.py').is_file()), None)
if KIT is None:
    raise SystemExit('faceted-creature-kit not found: copy this folder inside the kit or install the Rei skill')
sys.path[:0] = [str(Path(__file__).resolve().parent), str(KIT)]

import kit  # noqa: E402
import spirit_antlers  # noqa: E402
import spirit_armour  # noqa: E402
import spirit_body  # noqa: E402
import spirit_common  # noqa: E402
import spirit_foliage  # noqa: E402
import spirit_head  # noqa: E402
import spirit_mane  # noqa: E402


def build() -> None:
    spirit_common.setup()
    spirit_body.build()
    spirit_head.build()
    spirit_antlers.build()
    spirit_mane.build()
    spirit_foliage.build()
    spirit_armour.build()
    kit.clean_up()
    kit.stud_uvs()
