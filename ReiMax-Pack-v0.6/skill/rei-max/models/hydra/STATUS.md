---
type: note
status: active
tags: [rei-max, hydra, forma]
relatedTo: [rei-max]
---

# Hydra in Forma: status (2026-12-03)

Stage: 2-4 port built, **not reviewed by the owner**.

## Done
Five-headed dragon ported from the approved Blender build to Forma in six scripts. Run in order, one `build_0N_*.js` per `forma_code` call (01 resets the scene): `01 body, 02 legs, 03 necks, 04 heads, 05 wings, 06 tail`.

- **481 parts, 0 build errors, 6,576 triangles** (Forma estimate after hidden-face removal: about 6,105). Budget 7,000: OK. The Blender build was 5,406; most of the extra comes from the thin triangle prisms (see below).
- Colours are the approved stage 4 tones, **one flat colour per part**. Wing membranes: three flat tone bands per panel (deep, middle, pale edge). No blending.
- Extents match the Blender GLB exactly (bbox -6.57..6.57 x 0..6.81 x -3.93..5.60), so the numbers were carried over faithfully.
- Reopened `out/Hydra.glb` with `glb_views.py`: 481 parts, 6,576 triangles. Pictures in `out/`: `hydra_4views.png`, `hydra_heads.png`, `hydra_wing.png`, `hydra_legs.png`.

## Source of truth used
`Hydra Dragon Model\model\` (hydra_body/heads/necks/legs/wings/details/common: the approved stage 4 sources). **Not** `model_v2\`: its `model.py` loads the later `v2_*` rebuild, and its `hydra_*.py` are the older stage 2 copy without the stage 3 details.

## Rebuild
- Paste each script. Edit `src/*.js` and `headers.json`, then `node assemble.js`; never edit `build_*.js` directly. Forma's code mode keeps no helpers between calls, so each file carries its own copy of `src/_helpers.js`.
- `run_headless.mjs` (optional): `node run_headless.mjs build_01_body.js ... build_06_tail.js render.js` runs them in order in its own `forma-mcp.exe` (hard-coded path `%USERPROFILE%\ReiMax\forma\bin\forma-mcp.exe`), so no pasting.

## How it was checked, and the limits
- All six scripts ran in `run_headless.mjs` (same binary and same vm wrapper as `forma_code`). **Only `build_06_tail.js` (with its unused helpers trimmed) was also pasted through the real `forma_code` tool**: 29 parts, 0 errors. The other five were not pasted through the tool; the largest (04 heads) is long, so paste it in a fresh call and watch for a size problem. The tool's scene also still holds two test parts `t` and `u` from my probes (harmless; 01 resets).
- Compared **by eye** against `refs\1_front.jpg`, the approved smooth and flat Blender pictures and `delivery_stage4\heads_beside_pictures.png`, with different cameras. **Not pixel-compared.** Five distinct heads, horns, fin crest, wings, zigzag legs, curled tail all read as the approved model. I did not look at the owner's screenshot `images\2.png`, `refs\3_closeups.jpg` or the exploded sheet.
- Forma's PNG preview lights the membrane's inner band much darker than the GLB render does; in the GLB view the bands look like the approved orange.

## Deviations and gaps (owner should check)
1. **Red neck is `red`, not the source's `red_dark`**: the approved renders and the reference show a bright red neck (Blender blended it). Change `src/necks.js` if you want the old tone.
2. **12 parts are not one closed solid**: 3 head fins and 9 membrane bands were rejected by Forma as one skin (self-intersecting) and are rebuilt from thin triangle prisms named `<part>_t0, _t1...` (about 900 triangles). This bends "one solid per readable form"; join per bone before rigging.
3. One colour per part drops Blender's per-face tones (belly keel, back, leg inside, neck belly).
4. Eye "glow" is only a bright colour. No studs yet (`studs()` exists, optional).
5. Tail is pre-curled as in the Blender build; no straight rest pose. Rigging and animation not touched.
6. Membrane 4 band 3 shows as a pale wedge from behind at each wing root (same shape as Blender; not examined in close-up).
7. Leg rings are level sections exactly as approved, although `anatomy.md` warns against level rings.

## For the owner to check
Front/side/back/3-quarter in `out/hydra_4views.png`; each head beside `refs\3_closeups.jpg` (jaw length, eyes deep, horns); wing proportions (`out/hydra_wing.png`); legs and toes (`out/hydra_legs.png`); whether the red neck tone is right. No owner verdict yet.

## Animation set 2026-12-04 (owner: 'animate ... the same way as the Phoenix and the way they move in real life')
Shared engine `tools/creature_anim/` (engine.py headless Blender, curves.py, finish.py) with `anim/spec.py` here.
Run: `blender.exe -b --factory-startup -P tools/creature_anim/engine.py -- <skill root> hydra check|full`, then
`python tools/creature_anim/finish.py <skill root> hydra`. Clips (30 fps): idle (five necks weave on their own timing, heads watch, quiet hisses), idle_roar (red head rears and lunges with the jaw open, the others hiss in turn, wings flare, tail lashes), idle_wing_flare (wings spread and settle, forearm lags), walk (1.6 s lizard walk with diagonal leg pairs and an S-curve spine, tail swing, necks counter).
Every idle starts and ends at the shared rest pose with zero speed (seam gap 0.0000), so they chain in any order;
the walk loops (seam gap 0.0000). Two-piece legs use 2-bone IK (bend side read from the rest pose); 5 necks x 4 segments, separate jaw hinges, 8-segment tail. Feet sit .004 above the ground (IK reach margin).
Out: `out/anim/hydra_anims.glb` (one file, all clips), `<clip>_real.gif` / `_half.gif`, `walk_side_real.gif`,
`idle_chain_real.gif`. NOT VERIFIED: Roblox import of the clips, 60 fps MP4.

## Heads v2 2026-12-04 (owner: 'each of the dragon's heads needs to move')
Every head now looks around on its own timing (spec.looks: seeded per head, quick turns with holds, tilt, glance down,
up to 32 degrees), neck sway doubled (idle 12 degrees, two cycles), and in the walk each head turns and nods on its own
rhythm. The roaring red head keeps its rear-and-lunge. Earlier version kept as `anim/spec_v1.py`.
