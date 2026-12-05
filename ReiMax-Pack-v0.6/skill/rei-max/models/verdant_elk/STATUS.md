---
type: doc
status: active
tags: [rei-max, verdant-elk, forma, status]
relatedTo: [SKILL.md, lessons.md, jungle_spirit]
---

# Verdant Elk (Forma) STATUS

Stage reached: **S2 gray shape + first covering pass, NOT owner-reviewed.** Date 2026-12-03. Not claimed to match the sheet pixel for pixel; real mismatches are listed below.

## What is built

Run in order, each as ONE `forma_code` call (01 resets the scene, the rest append): `build_01_body.js`, `build_02_head.js`, `build_03_antlers.js`, `build_04_mane.js`, `build_05_covering.js`. Every file has a header with sources, result, known gaps. Frame: x = dx*0.02, y = (s-580)*0.02, z = (615-r)*0.02, Z up, faces -Y.

| Script | Parts | Tris (added) | Content |
|---|---|---|---|
| 01 body | 25 | 1,084 | 3 trunk masses (ring skin), belly band, neck core, 4 six-sided zigzag legs (near + far traced separately), 8 cuffs, 8 split hoof toes |
| 02 head | 24 | 362 | skull with cut eye pockets, forehead plate, brow + shadow, eye, cheek block + tan wedge, muzzle block + pad, nose, mouth line, slim jaw, chin plate, ear + inner ear, antler burr |
| 03 antlers | 28 | 968 | 4 tapered 6-sided tubes per side (beam, brow tine, outer tine, mid tine), 2 clusters of 5 leaves per side |
| 04 mane | 75 | 2,262 | 10 side petals per side, 4 front rows, 4 flared neck blades per side, 12 back-of-neck shingles, 3 shoulder ruffs per side, chest bib, 3-piece glyph |
| 05 covering | 63 | 2,018 | 13 flank plates per side, dorsal shingles, rump shingles, tail tuft |

**Totals (`forma.inspect('tris')`): 213 parts, 6,692 triangles, about 910 hidden, about 5,782 visible after hidden-face removal. Budget 7,000: OK, about 1,200 spare.** One flat colour per part, flat shading, no studs applied yet.

Files here: `render.png` (front, side, 3q, back), `render_head.png` (head + antlers close-up), `compare_side_front.png` (sheet beside render, side and front), `sheet.webp` (the reference sheet used, copied), `sheet_grid.py` (the grid-overlay helper I measured with).

## Which source numbers I trusted, and why

- **Trusted:** `elk_tables.py` legs, hooves (measured by script from hand-traced part polygons; leg rows match the sheet's leg widths and zigzag), `elk_antlers.py` BRANCHES (beam, brow tine, outer tine paths agree with the front and side sheet views), `lines_job.json` mane petal polygons (root, tip, width), and the TRUNK table for overall size.
- **Not trusted, replaced by my own reading of the sheet (gridded 5 to 6x crops, estimates +-3 px):** the whole head (`elk_head.py`: side-outline extrusions, eyes 64% to 100% hidden), the neck table (row 320 was only 27 px deep), the leg rows that were under 30 px deep, the trunk belly line (flat at row 428, the sheet tucks up toward the hind), the rump end (a 3 px tall ring).
- **Dropped:** models A to H (depth-map and skeleton based, `rei\out\*`, `HANDOFF.md`). Their failure was the method, not the numbers.

## How it compares with the reference sheet (by eye, honest)

Reads as a maned, antlered elk in all four views; antlers and the overall proportions (length to height about 0.66) match well. Real mismatches:

1. **Mane is the biggest gap.** The sheet has a huge layered shield of pointed blades from head to chest (about +-95 px wide at row 300, front view); mine is thin and spiky, about +-60 to 75, and many blades read as strips because they are edge-on from the front.
2. **Head is rough:** muzzle is a plain wedge (sheet: stepped, tapered, with a bright tan lip pad), the mouth line is a thin bar, the ear is a flat plate (sheet: thick dark rim, folded inner), head looks a little small against the sheet's big maned head. Eyes are visible in front and side (not hidden) but small.
3. **Torso covering** is a rough approximation: 13 plates per side placed by eye (+-10 px), plain one-tone blades. The sheet's flank pattern is denser and its large tan swooshes are different in shape. Far-side plates are mirrored copies.
4. **Shoulders and chest** are narrower than the sheet (no separate shoulder or haunch masses); front view shows a narrow barrel with ruffs.
5. **Back view covering is thin:** 2 rump rows and 15 dorsal shingles; the sheet has a full cascade of feather plates down the neck back and rump. No bare core is visible, but it is not the sheet's pattern.
6. **Legs** are thick even columns with tan cuffs; the sheet has sharper V-shaped cuffs and thinner cannons. Far legs are plain.
7. Leaf clusters are smaller than the sheet's (about 50 vs 59 px across). Belly band is nearly black (sheet: dark brown). Cuff and plate tones are guessed.
8. Forma's preview is perspective, not orthographic, so side-by-side judging is approximate.

## What I learned

- **The Blender failures were method failures, not number failures.** Hand-traced polygons gave good leg, antler and mane numbers. What failed was everything derived automatically (depth-map slabs, morphological skeletons, side-outline extrusions) and the head built from outlines. Rule: measure part by part from the sheet, and never extrude a silhouette.
- **Measuring the sheet myself was fast and enough.** Four gridded crops (20 px grid, 2x to 6x) gave head, neck, torso and antler points to about +-3 px in minutes, much quicker than reading 59 scripts. Make a gridded-crop helper (`sheet_grid.py` here) a stage-1 tool for every new sheet. This partly answers lesson 15 (no tracing step in Forma).
- **The elk's torso is a covering problem, not a ring problem.** A ring torso alone looks like a loaf. The sheet's body is long tan and brown blades. Build the plates (rooted on the surface) before judging the torso; this is what the Blender builds never did and the likely reason for "torso still bad".
- **Rooting blades on the body surface worked.** A `surf(s,row)` lookup (body half-width at a column and row, from the ring table) put every mane and plate blade on the neck, chest or flank instead of floating. Worth moving into `tools/forma_helpers.js` as a shared helper.
- **Leaf facing decides what you see.** A blade facing forward shows its width in the front view and is a thin strip from the side, and the reverse. Pick the face direction per layer from the view where that layer is meant to read (front rows face forward, side petals face out, crest shingles face up and back).
- **Forma did everything needed:** `hull`, ring `skin`, `leaf`, `cut` (eye pockets from a hull), R/L pairs, 213 parts in one scene, 0 errors, builds in seconds. Missing: leaf notches and tones (still one tone per blade) and any way to remove a part by name (I re-evaluated the same name to replace one).
- **Eyes:** the Blender head hid both eyes. What worked here: cut a pocket from the skull, keep the brow shadow strip above the eye top, put the eye 2 to 5 px behind the old skull face. Check the FRONT render, not only the side.
- **Budget:** a maned, plated creature fits in 7,000 (5.8k visible) with about 213 parts; covering is about 65% of it. The mane is the next thing to grow and has about 1,200 triangles of room; trim the antler leaf clusters first if it goes over.
- **Process:** the write hook asks for facts on every new file (six denials), so state them with the first write of each file. Save a working script right after it runs: here the scene was changed by small patch calls, and the files carry the merged final text (not re-run from a clean scene; run 01 to 05 once more to confirm before relying on them).

## Next (owner decides)

Mane fullness and shape (largest gap), head refinement (muzzle steps, ear rim), shoulder and haunch masses, flank pattern from a closer trace, then colours and studs. Owner review pending; log the verdict here.
