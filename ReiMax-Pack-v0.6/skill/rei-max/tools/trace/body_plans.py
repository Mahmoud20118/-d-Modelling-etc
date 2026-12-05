"""Body plans for part_planner.py: the anatomy as DATA, so the planner works for more than lion heads.

A body plan has
  zones  named boxes in normalised view coordinates; a part belongs to the first zone whose box holds its centroid.
         front view: u = distance from the centre line / half width (0 centre .. 1 edge), t = 0 top .. 1 bottom
         side view:  a = along the body from the FRONT (nose or beak) 0 .. 1 back (tail tip), t as above
  rules  checked in order, first match wins. Keys (all optional, a missing key matches anything):
         role, conf, colour {names}, view 'front'|'side', zone name or {names}, and ranges (lo, hi) for
         t, u, a, share (part area / view), elong (long / short side), height (0-7)
  roles  role -> (layer, solid, detail, BGR map colour). solid 'blade?' = blade when elongated, 'spine?' = blade when
         the trace found a spine, else hull
  cores  zones that get a synthetic core fitted to their parts' outline
To add an animal: copy the closest plan, edit its zones and rules, run part_planner.py --body NAME, look at the
clean maps. Keep a plan under about 40 rules; a plan that needs more is two animals.
"""

DARK = {'black', 'charcoal'}
WARM = {'orange', 'red', 'brown', 'other'}
PALE = {'cream', 'grey', 'tan'}

# ---------------------------------------------------------------- lion: the original head planner, unchanged behaviour
LION = {
    'zones': [],                                   # the lion head plan uses only u/t ranges, no zones
    'rules': [
        {'role': 'crown gem', 'conf': 'high', 'colour': {'cyan'}, 'view': 'front', 'u': (0, .12)},
        {'role': 'crown gem', 'conf': 'high', 'colour': {'cyan'}, 'view': 'side', 't': (0, .45)},
        {'role': 'eye', 'conf': 'high', 'colour': {'cyan'}},
        {'role': 'mouth', 'conf': 'high', 'colour': {'red'}},
        {'role': 'armour', 'conf': 'medium', 'colour': {'gold'}, 't': (.78, 9)},
        {'role': 'crown', 'conf': 'medium', 'colour': {'gold'}},
        {'role': 'fang', 'conf': 'medium', 'colour': PALE, 'elong': (2.6, 99), 't': (.4, 9)},
        {'role': 'teeth', 'conf': 'low', 'colour': PALE, 'share': (0, .012), 't': (.5, 9)},
        {'role': 'muzzle', 'conf': 'low', 'colour': PALE, 'u': (0, .25)},
        {'role': 'cheek tuft', 'conf': 'low', 'colour': PALE},
        {'role': 'mouth', 'conf': 'low', 'colour': DARK, 'view': 'front', 'u': (0, .22), 't': (.55, .95)},
        {'role': 'mane core', 'conf': 'medium', 'colour': DARK, 'share': (.05, 9)},
        {'role': 'mane layer', 'conf': 'medium', 'colour': DARK},
        {'role': 'ruff', 'conf': 'low', 'colour': {'brown'}, 'u': (.42, 9)},
        {'role': 'nose', 'conf': 'low', 'colour': {'brown'}, 'share': (0, .012), 'u': (0, .2), 't': (.45, 9)},
        {'role': 'head', 'conf': 'low', 'colour': {'brown'}},
        {'role': 'crest', 'conf': 'medium', 'colour': {'orange', 'other'}, 't': (0, .3), 'u': (0, .3)},
        {'role': 'ruff', 'conf': 'medium', 'colour': {'orange', 'other'}, 'u': (.42, 9)},
        {'role': 'ruff', 'conf': 'medium', 'colour': {'orange', 'other'}, 't': (0, .2)},
        {'role': 'head', 'conf': 'medium', 'colour': {'orange', 'other'}},
        {'role': 'head', 'conf': 'low'},
    ],
    'roles': {
        'head': ('covering', 'hull', 'plain', (60, 130, 235)), 'muzzle': ('covering', 'hull', 'plain', (150, 200, 245)),
        'jaw': ('covering', 'hull', 'plain', (120, 170, 215)), 'eye': ('accent', 'hull', 'focal', (210, 230, 20)),
        'crown gem': ('accent', 'hull', 'focal', (230, 255, 120)), 'crown': ('accent', 'spine?', 'focal', (60, 200, 235)),
        'fang': ('accent', 'spine?', 'focal', (240, 240, 240)), 'teeth': ('accent', 'hull', 'focal', (215, 225, 235)),
        'cheek tuft': ('covering', 'blade?', 'plain', (175, 205, 230)), 'nose': ('accent', 'hull', 'focal', (90, 60, 140)),
        'mouth': ('accent', 'hull', 'focal', (70, 60, 215)), 'crest': ('covering', 'blade?', 'plain', (40, 110, 250)),
        'ruff': ('covering', 'blade?', 'plain', (30, 90, 200)), 'mane core': ('core', 'core mass', 'plain', (80, 70, 70)),
        'mane layer': ('covering', 'blade?', 'plain', (125, 105, 105)), 'armour': ('covering', 'hull', 'skip', (60, 160, 190)),
    },
    'core_roles': {'head', 'muzzle', 'jaw'},       # a big, low part with one of these roles becomes a core
    'cores': {'head': {'head', 'muzzle', 'jaw', 'nose', 'mouth', 'eye', 'ruff', 'cheek tuft', 'crown', 'crown gem'},
              'mane': {'mane core', 'mane layer', 'ruff'}},
    'zone_of_role': {'armour': 'armour', 'mane core': 'mane', 'mane layer': 'mane', 'ruff': 'mane', 'crest': 'mane',
                     'cheek tuft': 'mane'},        # anything else is 'head'
    'skull_split': True,                           # head core stops behind the eyes, mane core starts there (a guess)
    'min_area': .008,                              # smallest part, share of the view (a head close-up)
}

# ---------------------------------------------------------------- bird: standing two-legged bird, griffin or phoenix
# Zones measured on the Ash Phoenix sheet (side faces left, crest to toes), written as shares so they scale.
BIRD = {
    'zones': [
        {'name': 'head', 'side': {'a': (0, .30), 't': (0, .36)}, 'front': {'u': (0, .42), 't': (0, .35)}},
        {'name': 'tail', 'side': {'a': (.52, 1), 't': (.62, 1)}, 'front': {'u': (0, .14), 't': (.68, .96)}},
        {'name': 'legs', 'side': {'a': (0, .52), 't': (.62, 1)}, 'front': {'u': (0, .62), 't': (.62, 1)}},
        {'name': 'wing', 'side': {'a': (.28, 1), 't': (.18, .66)}, 'front': {'u': (.55, 1), 't': (.2, .9)}},
        {'name': 'body', 'side': {'a': (0, 1), 't': (0, 1)}, 'front': {'u': (0, 1), 't': (0, 1)}},
    ],
    'rules': [
        {'role': 'eye', 'conf': 'high', 'accent': 'eye', 'zone': 'head'},     # found by trace_step's eye finder
        {'role': 'eye', 'conf': 'high', 'colour': {'cyan', 'green'}, 'zone': 'head'},
        # head: gold and warm points on top are the crest, the remaining gold is the beak (eyes come from the trace)
        {'role': 'crest', 'conf': 'medium', 'colour': WARM | {'gold'}, 'zone': 'head', 't': (0, .21)},
        {'role': 'beak', 'conf': 'medium', 'colour': {'gold', 'tan'}, 'zone': 'head'},
        {'role': 'face plate', 'conf': 'low', 'colour': WARM, 'zone': 'head'},
        {'role': 'head core', 'conf': 'medium', 'colour': DARK, 'zone': 'head', 'share': (.03, 9)},
        {'role': 'head feather', 'conf': 'medium', 'colour': DARK, 'zone': 'head'},
        # wing: gold is the shoulder guard, warm parts are feather blades; dark parts fall through to the body rules
        # (in the side view the torso sits behind the wing box, so dark there is torso, not wing)
        {'role': 'wing armour', 'conf': 'medium', 'colour': {'gold'}, 'zone': 'wing'},
        {'role': 'wing feather', 'conf': 'medium', 'colour': WARM | {'tan'}, 'zone': 'wing'},
        # tail: everything warm is a streamer; dark is body plumage hanging into the box
        {'role': 'tail streamer', 'conf': 'medium', 'colour': WARM | {'gold'}, 'zone': 'tail'},
        # legs (zone 'legs': t from .62 down to the ground at 1; front view u up to .62 from the centre line).
        # Roles available: 'claw', 'leg band', 'leg core', 'leg feather', 'thigh feather' (see 'roles' below).
        # Measured on the Ash Phoenix: claws t > .95, gold bands t .83 and .90, warm thigh pieces t .65-.70,
        # dark shin/foot masses over .8% of the view, small dark slivers are toe gaps and feather edges.
        {'role': 'claw', 'conf': 'medium', 'colour': {'gold', 'tan', 'cream'}, 'zone': 'legs', 't': (.95, 9)},
        {'role': 'leg band', 'conf': 'medium', 'colour': {'gold', 'tan'}, 'zone': 'legs'},
        {'role': 'thigh feather', 'conf': 'medium', 'colour': WARM | DARK, 'zone': 'legs', 't': (0, .72)},
        {'role': 'leg core', 'conf': 'medium', 'colour': DARK | {'grey'}, 'zone': 'legs', 'share': (.008, 9)},
        {'role': 'leg feather', 'conf': 'low', 'zone': 'legs'},

        # body: gold is the chest plate, dark and big is the torso core, the rest is plumage
        {'role': 'chest plate', 'conf': 'medium', 'colour': {'gold'}, 'zone': 'body'},
        {'role': 'body core', 'conf': 'medium', 'colour': DARK, 'share': (.05, 9)},
        {'role': 'body feather', 'conf': 'medium', 'colour': DARK},
        {'role': 'body band', 'conf': 'medium', 'colour': WARM},
        {'role': 'body feather', 'conf': 'low'},
    ],
    'roles': {
        'eye': ('accent', 'hull', 'focal', (40, 230, 250)), 'beak': ('accent', 'hull', 'focal', (60, 200, 235)),
        'crest': ('covering', 'spine?', 'focal', (40, 110, 250)), 'face plate': ('covering', 'hull', 'focal', (60, 130, 235)),
        'head core': ('core', 'core mass', 'plain', (80, 70, 70)), 'head feather': ('covering', 'blade?', 'plain', (125, 105, 105)),
        'wing armour': ('covering', 'hull', 'focal', (60, 160, 190)), 'wing root': ('core', 'core mass', 'plain', (90, 80, 80)),
        'wing feather': ('covering', 'blade?', 'plain', (30, 120, 230)),
        'tail streamer': ('covering', 'spine?', 'focal', (30, 70, 210)),
        'claw': ('accent', 'hull', 'focal', (120, 230, 250)), 'leg band': ('accent', 'hull', 'focal', (50, 180, 220)),
        'leg core': ('core', 'core mass', 'plain', (70, 60, 60)), 'leg feather': ('covering', 'blade?', 'plain', (110, 95, 95)),
        'thigh feather': ('covering', 'blade?', 'plain', (40, 100, 220)),
        'chest plate': ('accent', 'hull', 'focal', (80, 210, 240)), 'body core': ('core', 'core mass', 'plain', (75, 65, 65)),
        'body feather': ('covering', 'blade?', 'plain', (120, 100, 100)), 'body band': ('covering', 'hull', 'plain', (30, 90, 200)),
    },
    'core_roles': set(),                          # cores come from the rules above (head core, body core, ...)
    'cores': {'head': None, 'body': None, 'legs': None, 'wing': None},   # None = every part tagged with that zone
    'zone_of_role': {},                           # zone comes from the zone boxes
    'skull_split': False,
    'min_area': .002,                             # whole-body view: a gold leg band is about .005 of it
}

PLANS = {'lion': LION, 'bird': BIRD}


def inside(value, rng) -> bool:
    return rng is None or (value is not None and rng[0] <= value <= rng[1])


def zone_of(plan: dict, view_kind: str, f: dict) -> str:
    """first zone whose box (for this view kind) holds the part's normalised centroid"""
    for z in plan['zones']:
        box = z.get(view_kind)
        if box and all(inside(f.get(k), box.get(k)) for k in ('u', 'a', 't')):
            return z['name']
    return 'body'


def classify(plan: dict, f: dict) -> tuple:
    """(role, confidence) for a part's features f: colour, view, zone, t, u, a, share, elong, height"""
    for rule in plan['rules']:
        if rule.get('colour') is not None and f['colour'] not in rule['colour']:
            continue
        if 'view' in rule and rule['view'] != f['view']:
            continue
        if 'accent' in rule and rule['accent'] != f.get('accent'):
            continue
        zone = rule.get('zone')
        if zone is not None and f['zone'] not in ({zone} if isinstance(zone, str) else zone):
            continue
        if all(inside(f.get(k), rule.get(k)) for k in ('t', 'u', 'a', 'share', 'elong', 'height')):
            return rule['role'], rule.get('conf', 'low')
    return 'unknown', 'low'
