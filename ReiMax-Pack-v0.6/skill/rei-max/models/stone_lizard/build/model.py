"""Stone Lizard: the one script that builds the whole model (S4: colour, flat stud texture, trimmed to 7,000).
  python -I tools/forma_kit.py models/stone_lizard/build/model.py --out models/stone_lizard/out/s2 --closeup head_
"""
import body
import bolts
import head
import legs
import plates
from common import kit

STUD_PITCH = 0.2       # S4 flat stud texture (style-studs.md): world units per stud
kit.STUD_PITCH = STUD_PITCH

legs.build()
body.build()
head.build()
plates.build()
bolts.build()           # S3 detail
