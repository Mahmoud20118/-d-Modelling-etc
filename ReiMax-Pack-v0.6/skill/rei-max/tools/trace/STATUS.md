---
type: note
status: active
tags: [rei-max, trace, status, saber-head, validation]
relatedTo: [trace, method-notes, forma_kit]
---
# trace step: STATUS (stage 1)

## What exists
- MAIN OUTPUT: `parts_map_<view>.png` per view (reference | the view cut into numbered flat pieces, shade = height), the picture the owner described (a reference cut into pieces so the AI sees where parts sit, how deep, and in what order). Each piece in `regions.json` has `n`, `height`, `in_front_of`, `behind`, `solid` (hull | skin | blade) and a one-line `note`. Saber maps: `models/saber_head/trace/parts_map_side.png`, `parts_map_front.png`; the front map shows muzzle, crown plate and teeth near, mane far, as expected. Limits: the `skin` suggestion is rare (needs a large or wide piece), neighbours come only from regions that touch, and a stray grid cross can survive as a piece.
- `trace_step.py` image -> colour regions, heights, polygons, spines (`regions.json`, `heightmap.png`, `overlay.png`). Reuses the frozen kit's `facet_trace.py` (backdrop cut-out, hugging outline, stacking), `midline.py` (mirror centre) and, optionally, `facet_depth.py`'s Depth Anything model. Copies live in `vendor/`; originals untouched.
- `trace_to_kit.py` regions -> `traced_points.py` with `PARTS` of `(dx, s, r)` in sheet pixels, the Blender kit's convention.
- `trace.md` commands and limits; `validation/validate_spirit.py`; saber outputs in `models/saber_head/trace/`; `saber_head_traced.py` + `render_traced.png`.

## What works (seen on overlay.png)
- Flat colour regions with sensible polygons: on the saber sheet the crown gem frame, both fangs, eyes (after the cyan hue pass), nose, teeth plates, mane blades, ruff plates. About 150 to 195 regions per view in 20 s. Front mirror centre measured: 444.5 (match 1.0; the by-eye script used 445).
- Spines with 8 control points follow fangs, crown horns and crest blades; the Depth Anything heights give plausible plateaus (muzzle and crown nearer, mane behind).

## Validation, Jungle Spirit (approved hand numbers), reported plainly
Approved sheet `jungle_spirit_v2` could not be found; I used `Jungle_Spirit_Blowout_Reference.png` head (front view), laid the approved (dx, r) onto it with one row shift and the measured centre (no scale fit; ear dx matched, 45 vs 45). Matched parts by eye. Differences approved minus measured, box edges, sheet px: ear L/R 11, 7, 7, 4; forehead plate 15, 18, 15, 17; nose bridge 1, 38, 2, 31 (width right, rows off). Mean absolute edge difference 13.8 px over 12 edges (head about 130 px wide). Eye, brow and crest gem could NOT be compared: the Spirit's eyes are dark on dark and are not a separate colour region; the gem sits on a different part of the sheet. Treat this as weak evidence: widths and ears agree, vertical placement of forehead and nose does not. Details: `tools/trace/validation/validation.txt`.

## Saber head: rebuilt from traced numbers (honest verdict)
- Pass 1, one hull per region (`render_traced_naive.png`): worse than the by-eye head. Plates are surface patches; without a core they float as shards, and mis-paired plates give giant triangles.
- Pass 2, hybrid (`saber_head_traced.py`, `render_traced.png`): by-eye skull loft, muzzle, mouth, mane core, plus 103 traced plates (cyan, gold, cream, dark mane, outer orange). 5,814 triangles, under budget. Measured with `tools/review_sheet` (same boxes as the by-eye example, `models/saber_head/review_traced/`): front IoU 0.77 (by-eye 0.55), side 0.68 (0.47), mean 0.72 (0.51). READ THE PICTURE: the head looks worse than the by-eye one (shard-like, eyes still buried under the skull, mane scattered). The IoU gain comes from plates reaching the measured outline, which rewards silhouette fit, not good shapes. Tracing did not improve the model by eye; it did improve the numbers for width and mane extent. The owner's Blender result is still far ahead.
- The measured eye (front dx 24..49, rows 178..196; side s 75..87) says the by-eye eye was too wide (dx 18..68) and the by-eye skull face sits about 13 px too far forward or is too thick; I did not manage to fix the eye depth.

## Old tools: reused, dropped
- Reused: `facet_trace.py` (outline, stacking, backdrop), `midline.py`, `facet_depth.py` estimator. Rewritten small: colour grouping (the kit's own facets over-fragment studded art into hundreds of faces and take over 2 minutes per view).
- Dropped: `part_trace.py` / `trace_set.py` (need hand strokes and polygon jobs per piece; the point here is automatic regions), `silhouette.py`, `line_map.py`, `depth.py` (needs a traced two-view job with named features), `measure.py`, `quick.py`, `traced*.py` (Blender). They stay available for hand work. No gate is run; gates stay out.

## Honest limits
- Same-colour touching parts are merged (tooth and pad, ruff plates); colour cannot separate them.
- Missing third coordinate is a heuristic; heights are coarse.
- Hulls of region polygons do not make a good head. The next stage needs a solid core plus a decision per part (which regions become parts), which is the detail plan, not automation.

## What I learned
- facet_trace's own faces are far too fragmented for studded or textured art; merging colours first (k-means, 16 groups) gives usable plates.
- A hue pass is needed for small saturated accents; k-means merges cyan eyes into pale groups.
- Grid lines and sheet frames in references leak into every colour method; thin-region and backdrop-colour filters are required.
- Heights from stacking order alone are almost all zero here (heights are now percentile ranks so the parts map uses all shades); the Depth Anything model gives useful plateaus and is already installed.
- Front and side regions pair by colour and rows well enough for a few parts (gem, fangs), but most parts are one-view only, and their third axis is a guess.
- Plate hulls cannot replace a solid core; the owner's rule (hulls of measured points for each readable form) needs a human or planner to choose which regions are forms.
- Silhouette IoU improved a lot (0.51 to 0.73) while the render got worse: use it only with the picture.
- The Jungle Spirit approved sheet was re-laid; keep reference sheets next to approved numbers or validation becomes guesswork.

---
# Part planner round (appended)

## What was built
`part_planner.py` (plan.json, parts_map_clean_front/side.png, detail_plan.md), `plan_to_kit.py`, `models/saber_head/saber_head_planned.py` + `render_planned.png`, `review_planned/` (review_sheet), commands and rules in `trace.md` sections 3 and 4.

## What works
- 348 traced pieces become 104 parts (about 50 per view; 78 pieces dropped as thin, line or small). The clean maps read as parts: eyes (a left/right pair), crown gem, crown plates, both fangs, muzzle halves, crest, ruffs, the dark mane pieces, with roles and detail levels listed beside them. The grid cross and frame lines are gone. Read `models/saber_head/trace/parts_map_clean_front.png`.
- Planning fixed three of the earlier failures: plates now sit on cores (no floating shards), the eyes are visible in a pocket under the brow, and the mane is a core ring plus blades instead of a scatter.

## Saber head from the plan: honest verdict (6 render rounds, read each time)
- Rounds, biggest visible problem each time: (1) mane core wrapped over the face and a front eye was paired with the side gem (giant cyan blocks); (2) plates were deep slabs (side extent used whole): depth capped; (3) ruffs and mane were boxes: made blades; (4) side-view blades were needles (wrong face direction): set by view; (5) head core too shallow front to back: skull length rule; (6) mane core covered the lower face: starts behind the skull.
- Result: `render_planned.png`, 2,430 triangles (under the 7,000 budget, with room). review_sheet (same boxes as the by-eye example): front IoU 0.76, side 0.74, mean 0.75 (by-eye 0.51, traced hybrid 0.72). The red outline follows the reference well in the front view.
- By eye it still does NOT match the owner's Blender target: the face is blocky and plain, the crown and orange ruffs that make the reference read are reduced to a few small blades, the lower face and jaw read as dark wedges (the mouth cavity and fangs are mis-shaped), and in the side view a grey jaw slab sticks out. It is better organised than the naive hulls and the hybrid (solid, readable, mane behind face, eyes visible) but it is not good yet.

## Honest limits
- Roles are rules tuned on a lion; another creature needs its own role rules (plan `confidence` flags the guesses, but an owner check of the clean map is the real control).
- Merging is greedy: it can merge across a real boundary of similar colour (several orange face plates) and leaves same-colour plates separated by a thick outline apart.
- The head and mane cores are fitted outlines, a synthetic guess; their size and `--skull-length` decide the look more than any single part.
- Front-only and side-only parts still get their third axis from the core surface and height: a guess.
- Not done: crown band as a wrapped rail, cheek-tuft layering in depth order, the mouth as an opening with a lower jaw part, tooth rows.

## What I learned
- The parts map must be small before it is useful: about 50 big parts per view reads like the friend's map; 190 pieces does not.
- A solid core per zone is what makes plates work; fitting the core is the most sensitive step (a too-forward mane core hid the face).
- Pairing front and side parts must check role, colour and row overlap; pairing by rows alone made a gem into an eye.
- Depth heights are good enough to order plates, not to place them: caps on plate depth and a stand-off from the core surface did more than the heights.
- Silhouette IoU rose from 0.51 to 0.75 while the head still looks wrong in detail; use the picture first, the number second.
