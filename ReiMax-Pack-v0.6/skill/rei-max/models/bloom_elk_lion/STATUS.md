---
type: note
status: active
tags: [rei-max, bloom-elk-lion, forma]
relatedTo: [rei-max]
---

# Bloom Elk-Lion in Forma: status (2026-12-03)

Stage: gray + covering + colour in one pass (port of the old Blender build). **Not reviewed by the owner.** Golden leaf-maned lion with branch antlers, moss cuffs and a shoulder glyph.

## Built
- Run in order, one `forma_code` call each: `build_01_body.js` (resets scene), `build_02_head.js`, `build_03_mane_leaves.js`, `build_04_cover_leaves.js`. Or `node run_headless.mjs build_0*.js render.js` (copy of the Hydra runner, own `forma-mcp.exe`).
- **439 parts, 0 build errors, 6,158 triangles** (`inspect('tris')`: about 5,895 after hidden-face removal; budget 7,000, OK). Old Blender build: 469 parts, 6,898 (5,974 in the GLB).
- Parts: 3 torso masses + belly plate, mane core + bib core, 2 smooth 8-sided ridged leg skins per side pair, 4 paws with 4 claw toes each, tail stem + tuft core, 2 shoulder glyphs (6 hexagons each), head (about 25 solids incl. eyes, deep sockets, long jaw, cheeks, ears), 2 antlers (3 tubes each) with moss wraps, and **366 leaves** (201 mane/bib/tuft, 165 bark plates, moss mantle, leg cuffs, beard, antler leaves).
- Files: `render.png` (front, side, 3q, back), `render_head.png` (head front and side), `reference_sheet.png` (copy of the sheet used), `src/` (generator, see below).

## Source used
- Old project `Documents\Creatures\Bloom Elk-Lion\`. **Final = retry 1** (29 Nov 18:40): `model.py` calling `elk_body.py`, `elk_head.py`, `elk_cover.py`, `elk_ruff.py`; output `out\final\Bloom Elk-Lion.glb` (18:37). Ignored: `model_wave1.py` (wave 1), `model_r1agentB.py` (stopped retry), `_r1_modules` (same files copied), dated reviews.
- Solids (body, head, antlers, tail, glyphs) are **replayed from the old scripts' own numbers**: `src/dump_calls.py` runs `elk_body.py`/`elk_head.py` against a stub kit and records every hull/block/tube/loft with its sheet pixels. Nothing retyped.
- Leaves: the old build seated every leaf by Blender ray-casts onto the body (`elk_cover.py`). Forma has no ray casting, so `src/extract_leaves.py` reads the **final old GLB** and keeps each leaf's 8 seated points; Forma builds a `hull` of them. So leaf positions are exactly the old model's.
- Sheet pixels to world: x = x*0.02, y = (u-700)*0.02, z = (666-row)*0.02 (u = side-view column, ground row 666). Same function as the Jungle Spirit port.
- Regenerate: from `src/` run `python -I extract_leaves.py`, `python -I dump_calls.py`, `python -I gen.py` (needs the old project folder on disk).

## Changes made by eye against the sheet
1. Leaves widened x1.45 across and x1.1 along for mane leaves, x1.2 for other covers (`WIDEN_*` in `src/gen.py`): the old leaves were thin shards and the dark core showed.
2. Antler tube radii x1.35: the sheet's branches are thicker.
Nothing else was changed; proportions are the old numbers.

## How it compares to the reference sheet (by eye, not pixel-compared; different cameras)
Reads as the sheet's creature: lion body, mane dome with head in front, cream bib, brown bark legs, green cuffs at knee and ankle, big cream paws with 4 toes, hexagon glyph on the shoulder, tail with golden tuft, two forked antlers with leaf tips. Real mismatches:
- **Mane is still thinner and spikier than the sheet.** Sheet leaves are broad rounded overlapping petals in deep tiers around the face and down the back; ours are pointed shards with gaps, so the front hood around the face is shallow and the back view shows stripes of dark between rows.
- **Torso is boxy.** Three flat slabs; the sheet has rounded barrel flanks with bark plate overlaps. Flank and rump plates are sparse; the sheet's big green moss patch on the hind thigh is missing; the belly between the legs shows dark.
- **Head**: eyes deep and visible, long cream jaw and beard present, but ears are taller and pointier than the sheet's rounded ears and the brow reads flat. Side profile is acceptable, muzzle a bit blocky.
- **Antlers**: thicker now but still simpler than the sheet's curved, mossy, forked branches; moss wraps small.
- Hind legs bend less than the sheet; legs a little long and straight.
- Glyph is smaller than the sheet's framed emblem (no petal frame around it).
- Colour: one flat tone per leaf (lit tone of the old 3-tone leaf); no side shading bands.
- Not built: studs (`studs()` unused), no GLB export or reopen check done.

## What I learned
- **Replaying old scripts beats retyping.** A stub module that records `hull/block/tube/loft` calls turned the Blender scripts into exact Forma data in minutes, with zero typing errors. Make this the default porting method (generalise `src/stub` + `dump_calls.py`).
- **Ray-cast covering cannot be ported as code, but its result can be reused as data.** Forma has no ray casting, so reading the final GLB (8 seated points per leaf) and hulling them reproduced 366 leaves exactly. Rule: when a covering was seated by a ray-cast, extract it from the last good GLB.
- **An 8-point hull is the cheap leaf.** Native `leaf` costs 32 triangles in this Forma build (lessons.md says 18); the hull costs about 12. 366 native leaves would be about 11,700 triangles, so the hull is the only way to fit 7,000. Use native `leaf` only for a few hero leaves.
- **Old leaf data was too thin.** Source numbers matched the sheet's positions but not its sizes; a per-leaf anisotropic scale (width x1.45) fixed most of the bare-core look, but not the rounded broad-petal shape.
- **Forma limits met:** no file access inside `forma_code`, so data must live in the pasted script (leaf scripts are 27 to 33 KB each); `run_headless.mjs` avoids pasting by running files through its own `forma-mcp.exe`. Backslashes in an export path broke the script in the runner; use forward slashes.
- **Budget:** leaves are 366 of 439 parts and about 4,300 triangles; body, head and legs together about 1,900.
- **Old design flaws carry over.** Boxy torso, missing thigh moss and ear shape come from the old scripts; porting does not fix them. The owner judged some older models bad or unresolved, so treat this as a faithful port of an unreviewed model.
- **Checks done:** ran only through the Hydra headless runner (same binary). I did not paste the 33 KB leaf script through the real `forma_code` tool; watch for a size limit when pasting.
