---
type: note
status: active
tags: [rei-max, ash-phoenix, forma]
relatedTo: [rei-max]
---

# Ash Phoenix in Forma: status (2026-12-03)

Stage: S2-S4 port built, **not reviewed by the owner**. Not a pixel match. Note: the owner's earlier verdict on the Blender-era Ash Phoenix is not recorded in these files; treat it as unresolved.

## Built
Five scripts, run in order, one per `forma_code` call (`01` resets the scene; each is 12 to 14 KB and carries its own helper block):
`build_01_body.js`, `build_02_head.js`, `build_03_legs.js`, `build_04_wings.js`, `build_05_tail.js`. Optional `render.js` writes the pictures.

| script | parts | adds (cumulative tris, Forma total) |
|---|---|---|
| 01 body | 181 | 2,238 (neck, chest, waist, hips masses; gold chest plate + rim + stud; 174 chevron body feathers) |
| 02 head | 96 | 3,102 (skull, forehead plate, brow, eye, socket pad, cere, hooked beak, 3-spike crest, 73 ruff feathers and cheek tufts) |
| 03 legs | 146 | 5,302 (two ridged shins, 4 gold bands with lips, foot, 3 toes + claws, heel, 120 thigh feathers) |
| 04 wings | 108 | 6,690 (core, 4 rows of 30 blade feathers a side plus 16 ribs, pauldron, trim, front plate, studs) |
| 05 tail | 23 | 6,956 (5 streamers, each ribbon cut into 4 colour bands, plus spear tips) |

**554 parts, 0 build errors, 6,956 triangles total, about 5,980 after Forma's hidden-face estimate.** Budget 7,000: OK (the legs are the heaviest block, about 2,200).
Pictures: `render.png` (front, side, 3q, back), `render_head.png` (head close-up, 4 views). Reference sheet copy: `sheet.png` (original: `Documents\Creatures\Ash Phoenix\ref\sheet.png`).

## Source of truth used
`Documents\Creatures\Ash Phoenix\model.py` (the entry point) and the modules it imports: `ap_common.py` (colours, mapping, helpers), `ap_body.py`, `ap_head.py`, `ap_legs.py`, `ap_wings.py` (the retry-2 `ROWS` feather rows, not the older single-pivot fan that is still in the file as `LAYERS`/`PIVOT`, unused by `build()`), `ap_tail.py`. Chosen because `model.py` was last edited 18:00 on 29 Nov, matches the newest `.blend` (18:23) and imports exactly these. Ignored: `_backup`, `_r1_modules`, `_r2_modules`, `model_r1/r2/wave1.py`, `traced_cover.py`/`ap_cover.py` (see gaps). All numbers are the original sheet pixels `(dx, s, r)`, ground row 668, copied as-is; mapped to world by one function `W`: x = dx*0.01, y = (s-700)*0.01, z = (668-r)*0.01.

## How it was checked
Ran in `run_headless.mjs` (own `forma-mcp.exe`, same binary as the tool; `forma.inspect('creature')` through the tool lists hull, skin, leaf). **The scripts were not pasted through the real `forma_code` tool** (about 13 KB each, same size class as Hydra's, which pasted fine). Looked at `render.png` and `render_head.png` by eye beside `sheet.png`. No pixel comparison, no owner review.

## How it compares to the sheet (by eye) and real mismatches
Reads as the same bird: dark hooked-beak head with yellow angry eyes and 3-spike orange crest, dark chest with orange V bands and a gold diamond plate, layered orange/yellow wing feathers over a gold pauldron, feathered thighs, ridged dark shins with two gold bands, gold-clawed feet, five streamers down the back.
Mismatches I can see:
1. **Pauldrons are plain faceted slabs** (one convex hull plus studs). The sheet has a curved, wrapped shoulder guard that drops down the front of the wing. From the side the slab reads long and flat.
2. **Wing feather tips end about 45 px (sheet pixels) higher than the sheet's front view** (about row 470 against about 520) and the feathers are thin pointed blades; the sheet's wing is a fuller, broader layered mass, especially in the upper coverts. Side tips reach about s 850 against about 820 on the sheet.
3. **Head ruff is thin and spiky in the side view.** The sheet's nape and cheek feathers are broad layered plates; mine show as thin dark slivers with the skull showing between (the Blender build used the same numbers). Cheek tufts are thin.
4. **Red pair of tail streamers shows beside the feet in the front view**; on the sheet only the centre streamer shows between the legs. Source numbers (pair at dx +-96) were kept.
5. **Neck and upper chest carry more orange than the sheet's front view**: the orange chevron rows climb up the sides (`rise()`); the sheet keeps the neck dark apart from the chin V.
6. **The traced covering plates were not ported** (`traced_cover.py`, fed by `pieces.json`: up to about 2,300 triangles of side, 1,300 front and 1,100 back plates in the Blender build). Without them the chest and back are covered only by the chevron rows; I saw no bare core in front, side, 3q or back, but the sheet's flank has more, smaller plates.
7. Beak is a smooth gold solid as the reference shows, but it is shorter and less deep than the sheet's close-up. The hook is a separate small hull.
8. One flat colour per part: no light/dark bands inside a skin. Flat studs not applied (`studs()` exists, optional). Eyes are bright yellow, no glow.
9. Rows below 452 on the body and the whole belly fringe are skipped (the body surface table ends at row 452), so the underside between the thighs shows the plain dark mass.

## What I learned
- **The Blender numbers carried over without retyping.** The helpers (`hullS`, `skinS`, ring `octagon`, `shardS`, `leafS`, `bladeS`) took the Python tables as-is, 554 parts and 0 errors on the first run; the render was recognisable at once. Reusing source pixel tables is the fast path.
- **Blender ray casts (BVH) have no Forma equivalent, so feathers rooted on a body need an implicit surface.** I replaced them with `g(p) < 1` functions for the octagon-ring masses (union by min) plus ray marching inward and a finite-difference normal. It is about 20 lines (`rowsSolid`, `surf`, `lay` in `src/_helpers.js`) and reproduces the shingle rows; copy it for any creature whose covering is rooted on a ring-skin body.
- **Feather solids as small hulls are cheap**: `leaf` (4 points) is 4 triangles, a shingle hull (8 points) about 10 to 14, a wing blade (8 points) about 12. 550 parts fit in 6,956 triangles because covering is built from hulls, not Forma's native `leaf` (about 18 each).
- **Ring skins are where the triangles go**: the 11-ring 8-sided shins cost about 170 triangles each and the thigh shingles 120 hulls, so legs were 2,200 of 6,956. Shorten the ring count first when trimming.
- **A colour per length band needs one solid per band.** The tail ribbon's three Blender shades became four short skins sharing rings (no gap, flat colour each); the same trick works for any gradient.
- **Check which Blender function the old numbers sit in.** `ap_wings.py` still contains an unused old fan (`LAYERS`) next to the used `ROWS`; porting the wrong one would have been wrong silently. `build()` is the truth, not the file.
- **The headless runner is the practical way to iterate** big scripts (no pasting 13 KB through the tool); keep sources in `src/` with one shared helper file and an `assemble.mjs`, as Hydra does. Paste test through the real tool is still a separate step.
- **Mismatches the old model already had were ported with it**: pauldron slab, thin ruff, pair streamers. The owner chose to reuse the numbers, so a faithful port reproduces them; fixing them needs a new trace of the sheet (pauldron curve, ruff plates), which is the open S1 gap from lessons.md item 15.
- Rule candidate for the skill: when the Blender source has a traced covering module (`traced_cover`), decide up front whether to port it; here it was skipped for budget, and the model was still under 7,000.

## Rebuild
Edit `src/*.js`, run `node assemble.mjs`, then `node run_headless.mjs build_01_body.js build_02_head.js build_03_legs.js build_04_wings.js build_05_tail.js render.js` (paths in `run_headless.mjs` and `render.js` are hard-coded to this machine).
