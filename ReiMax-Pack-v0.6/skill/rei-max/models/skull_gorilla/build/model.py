"""Skull Gorilla: one script that builds the model. S2 = head (approved) + body grey shape.
  python -I tools/forma_kit.py models/skull_gorilla/build/model.py --out models/skull_gorilla/out/s2 --closeup head_
"""
import body
import head
import mane
import scars
from common import kit

head.build()
head.build_core()
body.build()
mane.build()          # S3 coverings
scars.build()
