---
type: note
status: active
tags: [rei-max, saber-head, old-method, scorecard, trace, part-trace, depth]
relatedTo: [method-notes, forma_kit, saber_head]
---
# Old-method scorecard: saber-tooth head (2026-12-04)

Method: the frozen 29-Nov kit (`oldmethod/vendor/`, originals untouched) run today on `reference.webp` (top row), hand outlines drawn by me from the gridded crops, numbers handed to `saber_head_oldmethod.py`, rendered headless in Forma, five render rounds (`oldmethod/round_1..5/`, picks copied to `models/saber_head/render_oldmethod_*.png`). No gates made mandatory. Triangles: 3,668 of 7,000.

## Verdict first
The old method gave the best **front** of any attempt so far: crown with big gem, cyan eyes sunk under a brow, open red mouth, two sabre fangs, white cheek tufts, orange ruffs, black spiked mane, gold collar. It is still **well short of the Blender bottom row**: the side view is weak (jaw is a box, skull plain, profile too short front-to-back), fur reads as needles, the fangs are shorter than the reference's. Silhouette IoU: front 0.78, side 0.61, **mean 0.70**. By the picture I rank it: **front better than (a), (b) and (c)**; side no better than (c); both below (d).

## Per tool

| Tool | Ran today? | Time | Produced | Right | Wrong / lost | Stayed manual |
|---|---|---|---|---|---|---|
| `midline.py` (tracing: centre) | yes | 21 s | front centre sheet x 444.0, match 0.97 | agrees with the by-eye 445 and the newer trace's 444.5 | nothing | nothing |
| `facet_trace.py` / `part_trace.py` automatic (no hand pieces) | yes, but unusable | side about 4.5 min; front killed after 9 min at 2.4 GB | side facets only | each facet is a real flat face | far too slow and too fragmented for studded art (the kit's own note says so) | n/a |
| `part_trace.py trace` with my hand polygons (part tracing) | yes | 5 min 0 s (run 1), 7 min 55 s (run 2, other jobs running) | `pieces.json` 323 then 373 pieces, `overlay_side/front.png`, per-piece layer/over/surface | snapped outlines landed on real edges for gem frame, crown bands and horns, brow, fangs, mouth, chin, muzzle pads, cheek tufts, ruffs | (1) a hand polygon takes every face inside it BEFORE a stroke can, so the gem and BOTH front eyes (my strokes) came out as "took no face" twice; I recovered eyes and gem from the picture by colour (HSV) instead. (2) my coarse side `mane_dark_c/d/e` polygons failed the covered-area CHECK (blobs over 9% of the body). (3) fill makes about 250 junk "pale plate / feather" pieces that nothing uses. (4) outlines are polygons of crop pixels: a build still needs a solid and a third coordinate | all 61 hand polygons, every part decision, which part is fur |
| `line_map.py --inked` | yes | 25 s front, 19 s side | `front_lines.png/json`, `side_lines.png/json`: silhouette, part, ridge, valley, material lines | silhouette outline is good (mane spikes, collar corners); ridge/valley sort is plausible | the lower picture edge is cut as a straight "silhouette"; most lines are "material" (studs), little shape information | nothing (it needs no strokes) |
| `depth.py` (side depth per named feature) | yes | 16 s | nose 0, gem .10, fang .15, brow .20, eye .28, crown .29, jaw .31, forehead .34, cheek .51, ruff .86, mane 1.0; both `in_front_of` checks passed; 24 front pieces had no side partner | the ordering is right and gave what the earlier attempts never had: eye and brow stand-off (eye about s 69, brow s 58) | feature depth is a front edge only: no thickness, no depth for unpaired pieces (all fur); anchors had to be invented (mane as "back") | feature pairing by name (11 pairs written by me) |
| `facet_depth.py` | yes | 2 min 9 s | `facet_heightmap.png`, 336 facet planes; "model and side agree at 0.95" | muzzle, crown, brow near; mane far | 0.95 is partly circular (the estimate is scaled onto the same side features it is checked on). I did not use the planes in the build: a flat-colour hull per part has no use for a tilt | nothing |
| `measure.py`, `quick.py`, `studio.py`, `traced*.py` | not run | | | | Blender-only (`traced*.py`) or need a model file (`measure`, `quick`) | |

## What the numbers did and did not do
- Used directly: eye dx 23..49 rows 178..196; gem dx +-11 rows 136..163; crown band rows 116..153 slanting back; fang dx 25..41 rows 254..316 and s 53..74; muzzle/nose/pads boxes; every fur blade's reach (dx and rows from the front pieces, s from the side pieces) and the depth ruler for eye/brow/gem placement. A source table is in the header of `saber_head_oldmethod.py`.
- Not given by any tool, so by hand: the skull and mane cores, blade directions and widths, jaw and mouth depth, tooth rows, the collar rail, the rooted back ring. Parts that are outlines in two views still need me to decide the 3D solid.

## Versus the earlier attempts (IoU on the same boxes; judged by the pictures)
| Attempt | Mean IoU | By eye |
|---|---|---|
| (a) first Forma build `render.png` | 0.51 (by-eye example) | boxes of fur, no readable crown |
| (b) by-eye kit script `saber_head.py` | 0.51 | face readable, fur thin, eyes buried |
| (c) newer trace outputs: traced hybrid 0.72, planned `render_planned.png` 0.75 | 0.72 / 0.75 | numbers good, picture blocky and plain |
| **this run** | **0.70** (front 0.78, side 0.61) | **best front; side weaker than (c)** |
| (d) owner's Blender row | not measured | far ahead: layered shard mane in perspective, long fangs, richer face |

The earlier runs bought IoU with outer plates; I judged by the render. I did not run out of triangles (3,668 of 7,000) but out of rounds: more layers fit.

## Render rounds (biggest problem, what changed)
1. Mask slabs stuck out of the skull sides, bare dark core at the back, floating gold spikes, tiny jaw. 2: rooted back ring of black blades, collar band, bigger fangs, longer side ruffs. 3: lip and jaw side walls so the open mouth is closed from the side, thinner mask. 4: wider skull at the eyes, bigger mouth, longer fangs. 5: brow ridge off the eyes, bigger gem and eyes, shorter crown horns. Still wrong at round 5: side profile (jaw a box, short head), fangs shorter than the reference, needle-thin outer blades.

## What the old method still needs
1. A step from outlines to a solid: nothing in the kit builds the third axis for fur or turns paired pieces into a hull; that was my hand work again.
2. Claim order: a bigger outline must not swallow a smaller marked part (eyes, gem); let strokes win.
3. A way to skip the fill (junk pieces) and the 5-minute facet pass: part tracing alone takes 5 to 8 minutes per head, depth under 3 minutes.
4. Depth for fur: one depth per blade (from the side piece it pairs with) rather than per named feature.

## Keep / drop
- KEEP: `midline.py` (seconds, right), `line_map.py --inked` for silhouette outlines (20 s), `depth.py` feature depth for stand-offs (16 s; it fixed the deep eye), hand part outlines snapped by `part_trace.py` for face parts, gem, crown, fangs, mouth.
- KEEP the habit that mattered most: read pieces by name, then build one solid per readable form with the source table in the script header.
- DROP or skip: automatic fill pieces, the automatic facets pass, `facet_depth.py` for this kind of build (2 min, planes unused by flat-colour hulls), and silhouette IoU as a gate (it went down against (c) while the front got better).
- The method is good for the face and crown; for the mane it is only a size guide.
