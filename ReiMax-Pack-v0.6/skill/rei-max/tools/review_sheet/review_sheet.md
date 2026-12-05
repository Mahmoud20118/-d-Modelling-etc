---
type: note
status: active
tags: [rei-max, review-sheet, silhouette, tool]
relatedTo: [glb_views, rei-max]
---
# review_sheet: reference-vs-model review image

One row per view, four columns: **drawing** (grey line art of the reference), **model** (flat-colour render from the same camera and scale), **colour ref**, **model outline** (the drawing with the model's silhouette as a thin red line). Red labels name the columns on the first row; each row shows its view name and silhouette IoU. Where the red line leaves the drawing's black outline, the model is too wide, narrow, tall or short. The sheet is a helper: the owner's eyes decide.

## Run
```powershell
python %USERPROFILE%\.claude\skills\rei-max\tools\review_sheet\review_sheet.py boxes.json [--out DIR]
```
Plain `python` has no numpy/cv2/PIL. Output (default: the folder of `boxes.json`): `sheet.png`, `metrics.json`, `metrics.txt`. A 3-view creature of about 6,500 triangles takes about 80 s (the renderer from `tools\glb_views.py` is pure Python, called twice per view: a flat white mask and the coloured render).

Get a GLB from Forma scripts (runs them in order in one scene, then `forma.export(.., {scene:true})`):
```powershell
& "C:\Program Files\nodejs\node.exe" tools\review_sheet\forma_export_glb.mjs out\model.glb models\X\build.js models\X\build_body.js
```
(`FORMA_BIN` overrides the forma-mcp.exe path.) The GLB is Y up, creature facing +Z (set `"front"` to `-z`, `+x`, `-x` otherwise).

## boxes.json
```json
{
  "name": "Gorilla King",
  "reference": "C:/path/sheet.png",
  "glb": "model.glb",
  "front": "+z",
  "views": {
    "front": {"box": [x0, y0, x1, y1]},
    "side":  {"box": [..], "cam": "side"},
    "q":     {"box": [..], "cam": "q", "az": 40, "el": 5}
  }
}
```
Relative paths are relative to the json; `views` is one row each, in order, key = view name; `box` is a pixel box in the sheet (x1/y1 exclusive). Any key starting with `_` (e.g. `"_note"`) is ignored. Per view (all optional except `box`):
- `cam`: front, side, back, q, top, under (default: the view name if it is one of those, else q). `az`, `el` override the camera angles (degrees; see VIEW_ANGLES in glb_views.py).
- `reference`: a different sheet image for this view (Hydra uses two).
- `flip`: `true`/`false`/`"auto"`. Auto (default for side, q, top, under) tries the model mirrored and not, keeps the better IoU. Front and back are never mirrored unless you say so.
- `thr` (default 12): Lab colour distance from the background that counts as creature. `bg`: `[r,g,b]` instead of the auto background. `open`: odd pixel size of the opening that removes grid lines.
- `match`: `height` (default) or `width`. `scale_like`: a view name above this one; reuse its px-per-model-unit (use when views share one sheet scale).
- `cut`: edges the sheet itself cropped the creature on (`bottom`, `top`, `left`, `right`): the model is clipped there, tops/bottoms are aligned instead of matching height (a cut bottom switches `match` to width).

## What it does (the rule)
1. Crop the box. Background = most common colour on the crop border. Silhouette = pixels with Lab distance > `thr`, a small opening removes grid lines (edges grown back), the largest blob is kept (plus blobs over 2% of its area that do not touch the box edge), holes under 1.5% of the silhouette are filled. The crop is reduced to at most 600 px for all measuring.
2. Render the model from the matching camera at exactly the reference's pixel scale, mask from a flat white render.
3. **Alignment rule:** scale the model so its silhouette height equals the reference silhouette's height (sheet scale varies, so size is never taken from the sheet); bottoms aligned (tops if the bottom is cut); horizontally centre, left or right edge, whichever gives the best IoU (reported as `x_align`); side/q views mirrored if that fits better.
4. Metrics per view: `iou`; `model_outside_ref_pct` and `ref_not_covered_pct` (% of reference silhouette area); `bbox_w_ratio` (model width / reference width after height matching; `bbox_h_ratio` is 1.00 by the rule unless width-matched or cut); `px_per_model_unit`. `metrics.json` also notes when the views imply different sheet scales (more than 10% spread).
5. Plain-English lines: width per row in 10 bands from top to bottom, model vs reference; runs of bands off by more than 10% become "model is 12% too narrow in the upper part (20-40% down from the top)"; sizeable uncovered or sticking-out blobs (over 1.5% of the reference) are located left/centre/right and top/middle/bottom.

## Limits (read these before trusting a number)
- The lines say *where* by height only; they do not know "head" or "chest". Look at the picture.
- Reference silhouette fails when the creature's edge colour matches the background (a black dragon on a dark navy sheet works only because of its outline), when the box includes a neighbouring view, a ground line or shadow touching the feet (keep the box off them), or when the sheet shows several creatures in one box (the largest blob wins).
- Light grid lines survive if thicker than the opening; raise `open` or `thr`.
- Camera mismatch is read as model error: the sheet's 3q is not the tool's `q` (az 35, el 15). Set `az`/`el` or judge with front, side, back.
- IoU rewards matching shapes, not surfaces: colours, fur detail and interior parts are for the eyes.
- Height matching hides overall size errors; cross-view size is only checked through `scale_like` or by comparing `px_per_model_unit`.
- Auto x-align and auto mirror pick whatever fits best; with a wrong scale they can pick odd ones. The report names what was chosen.
- Model parts the reference crop does not show (or the reverse: a head-only model against a bust) count as mismatch.

## Add a new creature
1. Make the GLB (`forma_export_glb.mjs`, or any GLB).
2. Open the reference sheet and read crop boxes by eye (pad a little; avoid neighbours, ground lines, shadows). Write `boxes.json` next to your outputs as above.
3. Run, open `sheet.png`, fix boxes/`thr`/`cut`/`az` if a silhouette is wrong (the drawing column shows what was taken as the outline), run again.


## When parts are missing from the model (2026-12-05)
The sheet matches height, so a model without its arms and fists is scaled up against a reference that still has them
(IoU .68 that meant nothing). Crop each view's `box` below the missing parts and set `"cut": ["top"]`; compare only what exists.
