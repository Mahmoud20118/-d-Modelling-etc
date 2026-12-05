---
type: doc
status: active
tags: [rei-max, armour, plates, traced-armour, stone-lizard, method]
relatedTo: [traced_armour.py, ../trace/trace.md, ../../rules.md, ../../models/stone_lizard/build/plates.py]
---

# Traced plate armour (owner's choice, 2026-12-04)

For any creature the sheet draws as **plates or armour** (stone, metal, plated scales). The owner compared three
armour builds on the Stone Lizard and chose this one ("this one was better, make the armor like this"):

| Tried | Verdict |
|---|---|
| A few big hand-placed armour blocks on a rounded body | "change shape more" (twice) |
| An even grid of bevelled bricks (LEGO rows) | rejected: reads as a wall of bricks, not the sheet |
| **The sheet's own traced plates seated on a dark core** | **chosen** |

Worked example: `models/stone_lizard/build/plates.py` (pictures `models/stone_lizard/out/s2/render.png`).

## Steps

1. **Trace the plates** at S1: `python tools\trace\facet_parts.py SHEET --view side=.. --view front=.. --view back=.. --out models\X\trace`
   (edge-based facets with depth levels, `facets.json`; see `tools/trace/trace.md` section 5). Check the
   `trace3_<view>.png` maps: one facet per drawn plate, no plate swallowing the chest, gaps under curled tails open.
2. **Build a dark core** (S2): torso masses and leg columns in the darkest stone tone, about the average plate lift
   narrower than the sheet (Stone Lizard: torso -16, legs -12 sheet px) so the armoured outline lands on the sheet.
   It shows only in the seams. End the torso over the hind leg and grow the tail out of it.
3. **Give the core's surface to the tool** as small functions in the creature's `plates.py`:
   `side_dx(s, r, cs, cr)` (half-width at a side-view point; the plate centre picks body or leg),
   `front_face` / `rear_face(dx, r, cx, cr)` (side column of the face the front or back view sees, or None),
   `top_point(s, deg, out)` (for coverage bands where no view looks square-on, like the top of the back).
   Return `ta.ZONE` where another part covers the surface on purpose (head, spine chain, tail, open leg gaps).
   Give the front and back faces a rounded shape (Stone Lizard `chest_face`), never one flat plane.
4. **Call the tool** (`tools/armour/traced_armour.py`): `side_plates` (mirrored), `view_plates` for front (-1) and
   back (+1), `band_plates` for the top of the back. Keep the head, spine, eyes, claws and tail spike as their own
   hand-built parts: the tool skips saturated (orange) and pale (claw) facets on purpose.
5. **Read the report** each build prints (`armour side: 66 built, skipped 7 NO SURFACE, ...`): every NO SURFACE
   plate is a hole unless you name why. Then **check** every Forma view and the review sheet: no bare core between plates beyond the thin seams, plates
   seated (none floating), the silhouette width within about 10% of the sheet (see "Limits").

## Settings (constants at the top of traced_armour.py)

| Name | Value | Does |
|---|---|---|
| `SEAM` | .03 | each plate shrinks toward its centre: hairline seams. Owner (2026-12-04): gaps "so thin you can barely see" them; .12 read as wide dark cracks |
| `LIFT0`, `LIFT_PER` | 3, 2.2 | sheet px a plate stands off the core: base + per traced depth level (0-7) |
| `SINK` | 6 | sheet px the inner face goes into the core (seated, never floating) |
| `CAP` | .14 | share of the outer face pulled in: chiselled plate edge; bigger values read as extra gap width |
| `MIN_SHARE` | .0022 | slivers smaller than this share of the view are skipped |
| `TONES` | <40 dark, <68 mid, else light | plate tone from the sheet's brightness (3 value steps) |

## Limits (seen on the Stone Lizard)

- The lift adds width: front and back came out about 13% wider than the sheet (review sheet width ratio 1.13). If
  the owner wants the sheet width, lower `LIFT_PER` or narrow the core by the average lift; do not trim plates away.
- Plate polygons are hulled, so a strongly concave traced facet becomes convex; split such facets at S1.
- The tool has no view from above; the top of the back uses `band_plates` (a staggered row pattern), which is the
  only part not traced from the sheet.

## Seating detail on the armour (S3)

`side_surface(facets, side_dx, s, r)` and `view_surface(facets, to_dx_r, face_s, facing, dx, r, lift_k)` return the
armour's OUTER face at a point (the plate drawn there, its core surface plus its lift), or None where no plate is
built. Use them to seat bolts, studs or gems on the plates so nothing floats or sinks whatever a plate's lift; never
seat detail on the core numbers. Worked example: `models/stone_lizard/build/bolts.py` (bolts measured per view: the
front and back views draw their own bolts, not only the side bolts seen edge-on).

## Trimming for the 7,000 budget (S4)

| Name | Value | Does |
|---|---|---|
| `CORNERS` | 5 | a plate outline keeps at most this many corners (0 = keep all, the S2/S3 look) |
| `SMALL_SHARE`, `SMALL_CORNERS` | .028, 4 | smaller plates keep 4 corners |
| `GROW_PAD`, `GROW_REACH`, `MAX_GROW` | 3, .2, .25 | a corner is removed by extending its neighbour edges (the plate GROWS, so seams never open); the new corner must stay within 3 px of the plate's box and .2 of its size, and the plate may grow at most 25%, or the corner stays (unguarded, this made spikes below the feet) |
| `LAYERS` | 2 | 2 = seated base + chiselled top (S4); 3 = base, wall, top (S2/S3) |

Stone Lizard: plates went from about 12,200 to about 3,700 triangles with no visible change in the review sheet.
Never trim coverage plates (bands) to save budget: check the top view first (dropping the lower band bared the back).
