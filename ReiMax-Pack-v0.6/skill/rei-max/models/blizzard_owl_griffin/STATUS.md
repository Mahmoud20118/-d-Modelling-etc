---
type: note
status: active
tags: [rei-max, blizzard-owl-griffin, forma-port, status]
relatedTo: [rei-max, gorilla-king, hydra, jungle-spirit]
---
# Blizzard Owl-Griffin (Forma rebuild), 2026-12-03

**Stage:** gray-shape and covering together, rebuilt in Forma from the Blender-era numbers. Not owner-reviewed, no verdict. Not pixel-compared with the sheet; compared by eye only.

## Source treated as final, and why
`%USERPROFILE%\Documents\Creatures\Blizzard Owl-Griffin\dragon_method\model\` (`owl_body.py`, `owl_legs.py`, `owl_head.py`, `owl_cover.py`, `owl_wings.py`, `owl_tail.py`, `owl_common.py`), dated 30 Nov 03:18, the newest set. The older `ow_*.py` and `model_r1.py` files in the parent folder (29 Nov) are the kit method, which `OWL_HANDOFF.md` marks rejected, so they were not used. Numbers come from `dragon_method/stage1/points_*.py` (traced sheet polygons). `dragon_method/out/final/` held only a gray Blender render, which looked rough (smooth balls, sparse tufts), so I treated the old model as a number source, not a quality target. Reference sheet: `reference_sheet.png` (copy of `Creatures/.../ref/sheet.png`, 2172 x 724: front, side, back, 3/4, head).

## Run order (each one `forma_code` call; `assemble.sh` rebuilds them from `src/`)
1. `build_01_body.js` (resets the scene): torso masses, haunch/shoulder balls, neck core, throat, tail stem, 8 leg segments, 4 paws with toes and claws. 55 parts.
2. `build_02_head.js`: cranium, 18-segment ruff ring, disc plates, cheeks, ridge, beak, deep eyes, 6 crests, 5 crown tufts. 51 parts, all `head_*`.
3. `build_03_cover.js`: bib lobes (4 V rows), neck ruff (4 rows), nape crest, back mantle shingles, scapulars, belly and haunch tufts, rooted by ray hits on the body rings. About 115 parts.
4. `build_04_wings.js`: per wing base plate, upper arm + forearm, 22 feather blades on each of two faces (secondary, primary, greater, marginal, lesser coverts). 94 parts.
5. `build_05_tail_fur.js`: tail tuft core + 21 blades, 12 leg fur locks. 34 parts.
6. `build_06_body_fur.js` (NEW, not in the Blender source): shingle rows on haunches (side and back), flanks, legs. About 100 parts.

Each file carries the helper block (`src/helpers.js`) and, for 01, 03, 06, the body ring data (`src/body_defs.js`). I ran them with `models/hydra/run_headless.mjs` (spawns the same `forma-mcp.exe`) rather than pasting each into the `forma_code` tool; `forma.inspect('creature')` through the tool confirmed the new build (hull, skin, leaf, studs, tris). Largest paste is 18 KB.

## Result
449 parts, 0 errors, **7,592 triangles total, about 6,638 after hidden-face removal** (`inspect('tris')`), budget 7,000. About 360 free. Images: `render.png` (front, side, 3q, back), `head.png` (front, side, 3q of `head_*`).

## How it compares with the sheet (by eye)
What reads right: owl face with ice-blue crests, cyan eyes sitting deep in a dark socket, hooked blue beak; blue V bib of lobes; raised wings with white covert stacks over blue and ice primaries; big-cat digitigrade legs with domed paws and dark claws; tail with blue/white tuft; creature faces -Y, stands square.

Real mismatches:
- **Wings are the weakest part.** The sheet wing is a broad, smooth white arm-band arch with large blade-like coverts and a solid fan of long blue primaries. Mine has a thin tube arm band and thin, gappy covert blades; white wing outer faces render grey-dark from the front and 3/4. The wing surface is a generated twist from three trace tables, so inner faces can poke through each other.
- **Head is blockier than the sheet.** The sheet disc is a round, soft white bowl with a smooth ruff; mine reads as many small plates and an 18-piece ring, and the lower face shows dark gaps in the 3/4 view. Beak and crests look close.
- **Neck ruff and bib are sparser and chunkier than the sheet.** The sheet shingles overlap into a dense collar; mine are thick diamond lobes with gaps (some body still shows between them at the chest top, and under the lowest bib row between the front legs).
- **Fur is flatter than the sheet** on legs and flanks: thin tiles on smooth cores; the legs read thinner and more zigzag than the sheet's thick fur trousers. Haunches from behind are tiled but still smooth in the lower half.
- Tail stem is short and straight; the sheet tail curls and the tuft hangs lower and wider.
- Flat colour only, no stud texture; blues follow the sheet palette but were not colour-compared.
- Hidden-face removal is the tool's estimate only ("touching faces are not counted").

## What I learned
- **Old numbers port cleanly; the old look does not.** The traced coordinates dropped straight into Forma and gave the right proportions at once, but the Blender result they came from was already a rough gray model with bare smooth cores. Porting reproduces its faults, so a port needs a "bare core" pass of its own (the new `06_body_fur`).
- **Ray hits are needed for coverings and cheap to write.** Blender's `surface_tree` + `hit` became about 12 lines of JS (Moeller-Trumbore on ring quads). Gotcha: the hit surface needs **end caps**, otherwise rays through an open ring end hit the inside of the far wall and lobes land inside the body (centre bib lobes vanished until I added cap fans).
- **Part names must be valid identifiers and unique.** Forma parts are assigned as variables; `+30` and `-30` both become `_30`. Use a signed-number helper (`p30`, `m30`) and prefixes (`head_`, `wing_`, `feather_`) so `parts:['head_*']` works.
- **Skin can self-intersect.** The wing base plate (a skin through 8-point rings over a traced outline) failed with "self-intersecting surface" until rings narrower than 40 units were skipped; narrow top rings flip front/back order. Guard ring spans before building a skin, or fall back to one hull per strip.
- **Budget is dominated by what is hidden.** Torso and leg skins were 2,100 of 6,600 triangles yet mostly covered; switching legs and haunches from 10 to 8 sides saved about 250. Plan the fur budget first, then thin the cores.
- **No Forma fs, so large scripts need a runner.** `forma_code` has no `require` or file access; pasting 70 KB each iteration is costly. `models/hydra/run_headless.mjs` runs script files in order in one scene and is the practical dev loop; keep sources in `src/` with an `assemble.sh` and paste only the final file.
- **Where I could not match the sheet:** feather overlap quality. Native `hull` blades are convex plates with no side notches or curved spine, so the layered look needs many more pieces than the budget allows; the wing coverts are the first place that shows.
- **Rule worth adding to the skill:** after the build, render front, side, back and look for bare core specifically at chest top, belly, haunch back and leg fronts, then add rows there before polishing anything else.
