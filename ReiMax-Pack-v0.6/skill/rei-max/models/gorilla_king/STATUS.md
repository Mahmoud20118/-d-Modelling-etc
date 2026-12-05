---
type: note
status: active
tags: [rei-max, gorilla-king, forma-port, status]
relatedTo: [rei-max, jungle-spirit]
---
# Gorilla King (Forma port), 2026-12-03

**Stage:** a faithful port of the approved Blender build (gray shape and coverings together). Not yet owner-reviewed. Verdict: none yet.

## Source used (which model is "approved")
Blender faceted-creature-kit gorilla in `AppData\Roaming\Claude\scratch-workspaces\a9caef02-...\scratch-2026-11-27-e2d160\gorilla\` (`gorilla_common/head/crown/mane/body/arms.py`, the current top-level files, not the `backup\r*` rounds). I chose it because the owner's screenshot (cream face and bib, gold crown with a tall left point, two stacked gold arm bands, pale three-toed paws, dark spiky fur) and the anchor sheet match its structure. The screenshot's fur reads more blue-black than the source's `2b2933`; I kept the source colours. `rei-generator/library/crowned_gorilla/gorilla.py` and the original `build_gorilla.py` were NOT used.

## Run order
1. Paste `build.js` into one `forma_code` call (it resets the scene): head, crown, back hump, fur tiers, flank/fan/drape locks, bib. 91 parts.
2. Paste `build_body.js` into a second call: trunk, neck, shoulders, legs, feet, arms, gold bands, fists. 45 parts.
3. Render: `forma.export(path.png,{size:1000,views:['front','side','3q','back']})`; head: `parts:['head_*','crown_*']`.
`render1.png` and `head.png` in this folder are those renders.

## Result
136 parts, 0 errors, **3,972 triangles** (about 3,625 visible after hidden-face removal), budget 7,000, so about 3,000 are free for more fur or studs. Forma build checked (`inspect('creature')` lists hull, skin, leaf).

## Looked at (by eye, not pixel-compared)
Front, side, back and the head close-up read as the approved gorilla: crown with tall point and back point, red slanted-brow eyes, cream muzzle and bib, hunched hump with layered fur, stacked gold bands, pale toes.

## Known gaps and limits
- Fur blades are flat Forma `leaf` shapes: no side notches, arch or 3 tones (Blender had them). Tiers and hump are one colour each.
- Slab parts (brow, cheek plates, bib) are convex hulls, so zigzag outline notches are filled: no gap beside the muzzle, and the bib edges are smoother than in Blender.
- Skins are one colour per part (Blender coloured each face side), so arms and legs lack the light and dark side bands.
- Only the hind-leg foot has toes; the arms end in fists with fingers (as in source). No tail (none in source).
- Back view is dark but covered by the hump, tiers and locks; it is less shaggy than the anchor sheet's back. The free budget would pay for more locks if the owner asks.
- Forma's 3q preview camera is high and not comparable to the sheet's 3q.
- No stud texture yet (`studs()` is the later step). No GLB exported.

## Owner should check
Fur density and back coverage, crown shape and which side the tall point is on, cheek and bib edges (hull-filled), eye depth, and whether the blue-black tone should replace the source's grey-black.

## Animation set 2026-12-04 (owner: 'animate ... the same way as the Phoenix and the way they move in real life')
Shared engine `tools/creature_anim/` (engine.py headless Blender, curves.py, finish.py) with `anim/spec.py` here.
Run: `blender.exe -b --factory-startup -P tools/creature_anim/engine.py -- <skill root> gorilla_king check|full`, then
`python tools/creature_anim/finish.py <skill root> gorilla_king`. Clips (30 fps): idle, idle_look, idle_chest_beat (rears up, drums with alternating cupped fists, drops back to the knuckles), walk (1.4 s lateral-sequence knuckle-walk, shoulders roll over the supporting arm).
Every idle starts and ends at the shared rest pose with zero speed (seam gap 0.0000), so they chain in any order;
the walk loops (seam gap 0.0000). Arms and legs are one-piece parts: they swing from shoulder/hip and slide up to .45 along their length to keep knuckles and feet planted. First check frames: arm swing -98 on top of the 38 degree rear-up put the fists over the head (fixed to about -40); a forward dip before the rear-up sank the free hands .46 into the ground (dip removed).
Out: `out/anim/gorilla_king_anims.glb` (one file, all clips), `<clip>_real.gif` / `_half.gif`, `walk_side_real.gif`,
`idle_chain_real.gif`. NOT VERIFIED: Roblox import of the clips, 60 fps MP4.

## Chest beat v2 2026-12-04 (owner: 'rig the gorilla's hand so he is actually beating his chest with knuckled hands')
Cause: one-piece arms (no elbow) whose top joins the body far behind the chest could not bend the fist back onto it.
Fix: `SPLITS` cuts each arm at ELBOW_AT .62 at animation time (model file untouched; caps filled) into arm + forearm
(bands and fist ride the forearm). Chest beat now REACHES (engine reach mode: 2-bone IK, pole flares the elbows out,
shoulders slide forward/in by SHIFT inside the mane, the fist twists about the forearm so its knuckle face turns to the
chest). 8 hits a side, alternating, 5 per second, small body jolt per hit. Probe at the hit: knuckles at mid-chest height
(z 5.3 vs chest centre 5.6), about .4 from the chest surface. Walk and other idles unchanged (elbow stays straight).
Earlier version kept as `anim/spec_v1.py`.
