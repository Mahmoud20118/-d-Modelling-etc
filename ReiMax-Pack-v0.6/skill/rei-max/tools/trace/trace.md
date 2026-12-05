---
type: doc
status: active
tags: [rei-max, trace, stage-1, tool]
relatedTo: [forma_kit, method-notes]
---
# trace: reference sheet -> measured (dx, s, r) numbers

Stage 1 of Rei Max. Two commands and one folder of outputs. Always run with `python` (plain `python` has no numpy/cv2). No gate fails a run; problems print as `NOTE` lines. Look at `overlay.png` after every run.

## 1. trace_step.py: image -> regions
```powershell
python tools\trace\trace_step.py SHEET.png --view side=0,0,268,355 --view front=270,0,620,355 --out OUT
```
Boxes are `name=left,top,right,bottom` in SHEET pixels (tight round one view; keep ground lines and neighbours out). A view named `front*` or `back*` gets its mirror centre measured (`centre_x` in `regions.json`); give `--centre NAME=X` to override. One `--view` per view; no `--view` = the whole image.

| Parameter | Default | Meaning |
|---|---|---|
| `--groups` | 16 | colour groups (k-means in Lab after mean-shift flattening). More = finer regions |
| `--min-share` | 0.0008 | smallest region, share of the crop |
| `--thin-px` | 12 | regions thinner than this (working px, view enlarged to 1100 on the long side) are dropped as lines |
| `--spine` | 8 | control points on a centreline |
| `--depth ONNX` | off | optional Depth Anything V2 model (`~/rei-briefs/models/depth-anything-v2-small/model.onnx`) to set the height plateaus. Without it heights come only from stacking order and are mostly 0 |
| `--centre NAME=X` | auto | mirror line of a view |

Constants at the top of the file: `ACCENT_HUES` (cyan is pulled out by hue first, because k-means merges small cyan eyes into a pale group), `LEVELS` (8 height plateaus), `NAMES` (colour names).

Outputs in `OUT`: **`parts_map_<view>.png` (the main picture, what the AI reads before building: the reference on the left, the same view cut into numbered flat pieces on the right, a dark outline between pieces, shade = height level, light = near the viewer, dark = far; the number is the piece's `n` in `regions.json`)**, `regions.json`, `heightmap.png` (grey plateau per region, one panel per view), `overlay.png` (reference | flat regions with ids, red spine and green control points, one row per view). `regions.json` holds `views{name:{box, centre_x}}` and `regions[{id 'side-orange-03', colour_name, colour hex, polygon [[x,y]] in sheet px, area_share, layer, over[ids], height 0-7 (percentile ranks of the stacking order plus depth, so all 8 plateaus are used), n, solid ('hull' | 'skin' | 'blade', a suggestion), in_front_of / behind (touching neighbours with lower / higher height), note (the same in words), elongation, spine{points,width} for thin regions, depth}]`.

Reused from the owner's frozen kit (`vendor/`): `facet_trace.py` (backdrop cut-out, hugging polygon `outline`, `stacking` layers), `midline_lite.py` (mirror centre), `depth_estimate.py` (optional depth). Runtime on a 350 px head: about 20 s per two views (23 s with depth).

Two extra passes (added 2026-12-04 for the Ash Phoenix, where dark faceted plumage split over many colour groups and 40% of it was dropped as too-small pieces):
- **gap fill** (`fill_gaps`): creature pixels no region kept become new regions, dark (`DARK_V`) and light leftovers separately, each piece at least `--min-share`. Flagged `filled: true`. Raised dark coverage from 58% to 90% (side) and 66% to 88% (front).
- **eye finder** (`find_eyes`): small, compact (`EYE_MAX_ELONG`), bright saturated blobs whose ring is mostly dark (`EYE_RING_DARK`) become `accent: 'eye'` regions of any hue; they skip the thin filter, and the planner never drops or merges them. Blobs already held by a small region (cyan ACCENT_HUES eyes) are skipped.

## 2. trace_to_kit.py: regions -> kit tables
```powershell
python tools\trace\trace_to_kit.py OUT\regions.json [--min-area 0.0008] [--depth 40] [--front front] [--side side]
```
Writes `OUT\traced_points.py`: `CENTRE_X`, `PARTS = {id: {view, mirror, colour, height, layer, points [(dx,s,r)], spine [(dx,s,r,width)]}}`, in the Blender kit's convention: dx from the front mirror centre, s = side-view sheet column, r = sheet row. `mirror 'pair'` -> `kit.hull(name, pts, colour, group, both=True)`; `'mass'` -> mirror the right half in yourself (as `mass()` in `saber_head.py`).

Pairing: front and side regions of the same colour at the same rows become one prism (front outline x side extent, side outline x front half-width). Unpaired regions get their missing axis from HEURISTICS: front-only s = face plane + (1 - height) x `--depth`; side-only dx = front half-width x (0.3 + 0.7 x height). Heights only order depth; nothing is extruded.

Use it from a creature script as `saber_head_traced.py` does (`sys.path` insert, `import traced_points`), then render with `python -I tools\forma_kit.py script.py --out DIR`.

## Detail plan and anatomy blowout (write by hand, per creature)
Before building, write a short `detail_plan.md` next to the trace: focal parts that get detail, parts kept plain, and which parts separate where they would move (tail segments, belly rings, a brow ridge linked into the head), so each becomes its own part. `models/saber_head/trace/detail_plan.md` is the example. The tool lists thin regions with spines (horn, crest, tail) in the overlay to help spot the chains.

## Limits (read before trusting numbers)
- Same-colour touching parts are ONE region (a tooth against a cream pad, orange plates in a ruff). The colour step cannot split them; only the drawn dark outline can, and the outline is its own black region.
- Small saturated accents merge into neighbouring groups unless their hue is listed in `ACCENT_HUES` (only cyan is).
- Grid lines and sheet frames on the backdrop leak in as thin or backdrop-coloured regions; the filters catch most, not all. Cropping tight helps.
- Heights are coarse (8 plateaus, depth-model noise); front-only and side-only parts are placed by heuristics, so their third coordinate is a guess.
- A hull of a plate is only a surface patch; without a solid core the plates float. Do not build every region as a hull (see `STATUS.md`).
- The Jungle Spirit validation used a re-laid sheet that could not be found (see `validation/validate_spirit.py`).

## 3. part_planner.py: parts map -> real parts (the step before building)
```powershell
python tools\trace\part_planner.py OUT\regions.json --name "Creature"
```
Writes into the same folder: `plan.json` (parts: name, role, zone, merged `members`, outline, `height`, `mirror` {side, partner}, `other` (the same part in the other view), `solid` (core mass | hull | blade layer), `layer` (core | covering | accent), `detail` (focal | plain | skip), `confidence`; plus `cores` = fitted stations for the head and mane zones and the `dropped` pieces with reasons), `parts_map_clean_<view>.png` (reference | cleaned parts coloured by role, numbered, with a name list; **the picture the owner approves before building**) and `detail_plan.md` (focal / plain / separate parts, method-notes items 5 and 21).

Rules, every one a parameter (defaults in brackets):
- drop: thinner than `--thin` [4 sheet px], long straight or sparse slivers (grid marks, frame lines), and parts under `--min-area` [the body plan's `min_area`: lion 0.008 for a head close-up, bird 0.002 for a whole body] AFTER merging, unless small, saturated and near (eye, gem), or flagged `accent` by the trace.
- zone barrier: in plans with zones (bird), pieces of different zones never merge (the chest cannot swallow the wings).
- merge: touching pieces across a seam of `--gap` [5 px] whose Lab colour is within `--colour` [28] and heights within `--height-gap` [4], while the union stays compact (`--solidity` [0.5]) and under `--max-part` [0.3 of the view]. Dark pieces (the mane) merge more loosely (colour x1.6, any height, solidity x0.6) because depth is unreliable on dark art.
- roles come from a **body plan** in `body_plans.py`, chosen with `--body` (`lion` default, `bird`). A plan is data: named **zones** (boxes in normalised view coordinates: front `u` from the centre line and `t` down; side `a` along the body from the nose or beak and `t`), an ordered **rule list** (colour, view, zone, t/u/a/share/elong/height ranges; first match wins) and a **role table** (layer, solid, detail, map colour). `--side-faces left|right` says which way the side view looks (default left). `lion` reproduces the old head planner exactly (checked on the saber head: 104 of 104 parts identical). To add an animal, copy the closest plan, edit zones and rules, rerun, look at the clean maps. `confidence` says how sure (a part merged from more than 6 pieces drops one level).
- pairs: left/right partners in the front view by mirrored position and colour (`mirror.partner`); a front part and a side part of the same role at overlapping rows are linked (`other`).
- cores: each core zone of the body plan gets a synthetic core (stations from the side outline x front half-width, flagged `synthetic`); `bird` fits head, body, legs and wing. In `lion` a large, central, low part (`--core-share` [0.06]) is also a core, and `--skull-length` [1.1] is a GUESS for how far the skull runs behind the eyes; the mane core starts behind it.

## 4. plan_to_kit.py: plan -> kit-style script
```powershell
python tools\trace\plan_to_kit.py OUT\plan.json --out models\X\X_planned.py --title "X"
python -I tools\forma_kit.py models\X\X_planned.py --out models\X\planned_render
```
The generated script has the plan as a data table and builders: ring-skin cores (one per zone), hulls of measured points (front outline x side extent where both views have the part, depth capped at `MAX_DEPTH`; one-view parts stand off the core surface by `LIFT0 + LIFT_PER x height`), blades along the spine or the polygon's long axis for ruff, crest, mane and cheek-tuft parts, eye pockets cut in the head core, head plates that would cover an eye left out. It is a skeleton to edit by hand after the owner approves the clean parts map.

## 5. facet_parts.py: line trace + part trace + depth, for dark faceted art (added 2026-12-04, Stone Lizard)
```powershell
python tools\trace\facet_parts.py SHEET.png --view side=l,t,r,b [--view ...] --out OUT
```
Use when `trace_step.py` fragments the art (dark stone, charcoal plates: colour groups fail). Cuts parts along
EDGES, not colour: local contrast boost (CLAHE) so faint seams between dark plates show, watershed on the colour
gradient, then a batched merge (similar colour AND weak seam AND result under `MAX_SHARE`; tiny parts join their
longest-border neighbour). Depth = Depth Anything V2 median per part, ranked into 8 plateaus. About 10 s per view.
Writes `trace3_<view>.png` (reference | line trace | parts shaded by depth, numbered | depth) and `facets.json`
(per view: box, facets [n, polygon in sheet px, area_share, rgb, near 0-1, level 0-7]).
Mask: pale claws kept by brightness (`BG_BRIGHT`), claw gaps at the crop bottom closed, large enclosed backdrop
(`HOLE_MAX`, e.g. under a curled tail) left open. Limits: very dark areas with no visible seam stay one part
(Stone Lizard lower chest); claws on the crop edge keep small holes.
