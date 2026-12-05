"""Thunder Wolf: one script that builds the model. S2 = grey shape (head, torso, neck, legs, paws, tail core).
  python -I tools/forma_kit.py models/thunder_wolf/build/model.py --out models/thunder_wolf/out/s2 --closeup head_
"""
import body
import head

head.build()
body.build()
