---
type: note
status: active
tags: [rei-max, review-sheet, status]
relatedTo: [review_sheet, glb_views]
---
# review_sheet: STATUS (2026-12-03)

Built and run on three creatures; every sheet was opened and read. Not reviewed by the owner. Usage, JSON format and limits: `review_sheet.md`.

## What works
- `review_sheet.py` (about 330 lines, no ML, no gates): crop, grey drawing, reference silhouette, model mask render via `glb_views.py`, height-matched alignment, four-column rows with a red model outline, per-view metrics and plain lines, `sheet.png` + `metrics.json` + `metrics.txt`.
- `forma_export_glb.mjs`: runs Forma build scripts headlessly and exports a GLB (needed because no GLB existed for the gorilla and saber head).
- Examples in `examples/gorilla_king`, `hydra`, `saber_head`: each has `sheet.png`, `metrics.json`, `metrics.txt`, `boxes.json` (crop boxes are **my estimates** read by eye). Gorilla and saber also hold their `model.glb`; Hydra reads `models\hydra\out\Hydra.glb`.

## Results (silhouette IoU; 1.00 = identical)
| creature | views | IoU | does the red outline show the known problems? |
|---|---|---|---|
| Gorilla King | front, side, back, 3q | .98 / .98 / .97 / .88 | Partly circular, read with care: the anchor is a shaded studded 3D render, almost certainly of the Blender build this port copies, so these numbers are render against render. The outline matches almost exactly (differences are fur spikes, 1 to 2%). The 3q row still shows a clear mismatch (4.7% of the model outside, 7.7% of the reference uncovered): a sweep of 6 camera angles (az 25 to 60, el 0 to 8) gave at best 0.88 at az 40 / el 8 (the default az 35 / el 15 gave 0.85), so camera angle alone does **not** explain it; the model's arms/fur volume really differ or the reference has perspective. `boxes.json` uses az 40 / el 8. |
| Hydra | front, side, back | .79 / .71 / .57 | Yes. Wings reach lower and sweep wider than the reference (front: 30% too wide at mid height; back: model 31% wider overall, 49% of the model outside the reference); the side view shows the reference tail running further and the heads sitting differently. The colour column also shows the model's wing membrane and white head darker/greyer than the reference. |
| Saber head | front, side | .55 / .47 | Yes, with a caveat. Front: the mane at the top is 29% too wide and spikier, the lower half is missing (the reference row also shows shoulder armour; the model is a head, so about 40% "uncovered" is expected, not a defect). Side: the model's silhouette is only about half the reference's depth, i.e. a shallow, boxy-flat head against a mane that sweeps far back. That is the proportion problem, and the outline shows it at a glance. |

## Where extraction or matching fails (honest)
- Owner's own Gorilla King sheet: searched `ChatGPT_100_Creatures_Pack` (style_anchors, generated_sheets, batches), the `a9caef02...\gorilla\` Blender folder and the other scratch workspaces for gorilla images; **none found**. Only the anchor sheet was used. Two other drawn gorilla sheets exist (a silver-maned chain gorilla `style_gorilla_sheet.png`, a tribal red-marked one `Gorilla full.jpg`) but are different creatures, so no model comparison was made. As an extraction-only test, the silhouette step was run on the chain gorilla's front, side and back (flat pixel art, black outline, grey background, ground line): the outline is followed cleanly, and the ground line is taken as creature when the box includes it.
- Gorilla: a ground line touching the feet at the crop edge; moved the box up two rows. Anchor sheet is flat grey, not a light grid.
- Hydra: navy background (not light); front-view wing tip touches the back-view wing tip in the turnaround, so the back box may hold a sliver; the black head stays inside the silhouette only through its outline. Ground shadow was not taken as creature at `thr` 12.
- Saber: the sheet row is cut at the bottom and the side view at its right; head-only model vs bust. First run (height matched) was wrong and misleading (model tiny, auto-mirrored): fixed with `cut`, `match` and `scale_like`.
- Not tested: several creatures in one box, light-grid sheets with thick lines, top/under views.

## What I learned
- Reference sheets are not all "light grid": the anchor is flat grey, the Hydra sheet navy, the saber sheet a grid. Taking the background from the crop border and thresholding in Lab handled all three; the real traps are ground lines, neighbouring views and shadows touching the box.
- A faithful port compared with a render of itself gives IoU 0.97 to 0.98: that is the floor for render against render only. A hand-drawn sheet will lose more to outline thickness and drawing error, so do not read 0.9 against a drawing as bad. The number only says "look at this row".
- Matching height per view hides overall size errors, and sheets do not share one scale across views (24% spread on the gorilla, 103% on the Hydra turnaround), so the cross-view size check had to be a note, not a metric.
- Auto mirror and auto x-alignment maximise IoU, which is dangerous when the scale is wrong: the first saber side run picked a mirrored, shrunken model. Cut edges and a shared scale are needed when the sheet crops the creature.
- 3q rows are the least trustworthy: tuning `az`/`el` helped only a little on the gorilla (0.85 to 0.88), so front/side/back are the rows to lean on.
- The picture beats the sentences: the red outline reads instantly, while the band lines only give height and percentage. Blobs ("reference not covered, bottom right") are the most useful lines.
- Pure-Python rendering costs about 80 s for a 6,500-triangle model with three views; acceptable for a stage review, too slow for loops.
- Comparing like with like matters more than any metric: a head-only model against a bust, or a model without a tail, reads as "error" until the box or `cut` says otherwise.
