---
type: status
status: active
tags: [rei-max, stone-lizard, s1]
relatedTo: [SKILL.md, build/landmarks.py, trace/detail_plan.md]
---
# Stone Lizard: STATUS

- Stage: **S2 Gray shape round 6, waiting for owner OK** (2026-12-04, Opus 5.5). S1 approved by owner ("Yes, start step 2").
- Reference: `refs/sheet.png` (5 views: front, side facing left, back, 3/4, head close-up front). Ground row 488.
- Measurements: `build/landmarks.py` (hand outlines in sheet px from gridded crops `trace/g_*.png`; 33 side parts, 13 front parts). Line maps: `trace/line_map_side.png`, `trace/line_map_front.png`.
- Auto trace (`trace/parts_map_*.png`, `regions.json`) was run but splits the dark stone art into 130-190 fragments per view; used only as a cross-check. No quadruped body plan exists in `part_planner.py`, so it was not run.
- Owner asked (2026-12-04) for tracing, part tracing and depth: `tools/trace/facet_parts.py` (new) -> `trace/trace3_{front,side,back,q,head}.png` + `trace/facets.json` (83 / 137 / 120 / 124 / 61 parts). Reads well: head plates, eyes, teeth, 6 side spine plates, 5 back spine plates, pauldron, hip plate, tail segments, spike. Weak: lower chest (front) is one dark part.
- Last owner approval: none yet.
- Owner decision 2026-12-04: **6 orange spine plates** (follow the side view; the back view hides one).
- Defaults taken (sheet wins, owner may override): covering = layered armour plates, no tuft coat; legs straight
  and chunky as drawn; bolts are small raised cylinders.
- S2 build: `build/model.py` (calls `legs.py`, `body.py`, `head.py`; helpers `common.py`). Run:
  `python -I tools/forma_kit.py models/stone_lizard/build/model.py --out models/stone_lizard/out/s2 --closeup head_ --closeup legs_`
  88 parts, 2,185 visible triangles. Review sheet `out/s2/sheet.png`: IoU front .85, side .88, back .84.
  Backups: `build_bak_s2r1/` (first round), `build_bak_s2_show/` (shown to owner).
- S2 rounds: (1) upper front legs poked out above the shoulders -> leg tops lowered under the pauldrons;
  (2) head plates and armour were level cubes -> `slab(drop=)` slopes them like the sheet; (3) tail too thick and
  20 px too far back (full thickness used as a radius) -> thinner, tighter curl; (4) eyes stood proud -> almond eye
  in a dark socket under a lowered brow, 21 px wide; (5) claws hardly showed from the side -> longer toe caps.
- Owner round 2 (2026-12-04, "Change shape first", picked all four): rounder head and shoulders, layered crest
  plates, hide tail spike from the front, V-shaped lower chest. Done: crest = 3 middle + 2x2 side shingles (tip up
  and back), outer temple step, rounder/narrower pauldrons + lower pauldron, narrower hips, chest_v block narrowing
  downward + angled chest side plates, tail swings aside high behind the body and comes down behind the
  right-hand leg (back view's right, as the sheet's spike). Review IoU front .89, side .88, back .84;
  2,393 visible tris. Backup `build_bak_s2_round2/`. Trade-off: from the back the tail now runs down beside the
  hind leg, not down the middle as the sheet's back view draws it.
- Owner round 3 (2026-12-04, "Change shape more"; asked to point: picked "body too boxy" and "legs wrong"):
  torso = three rounded masses (`common.mass`, 12-point superellipse rings, ROUND .6: chest, darker middle, hips)
  + stepped belly plates + a flank plate each side; legs = stacked rounded blocks (`common.column`: bulging
  shoulder/thigh, pinched forearm/shin, dark ankle band, broad foot pad) + domed pale toe caps. IoU .89/.87/.84,
  3,414 visible tris. Backups `build_bak_s2_round3_before/`, `build_bak_s2_round3/`.
- Rounds 4-6 (2026-12-04): round 4 = traced sheet plates on a dark core; owner on a call: spine, back and tail
  unlike the sheet, "more blocky, more LEGO", head not connected -> round 5 brick grid + spine chain + connected head;
  owner: "this one was better, make the armor like this" (picked round 4's armour) -> round 6 = round-4 armour (now
  the shared tool tools/armour/traced_armour.py) + spine chain + connected head + hard-rule fixes (closed mouth with
  teeth, slit pupils, 3 big toes + small inner toe + dark heel). Tail ridge removed (read as stuck-on boxes); tail path
  back to round 4's (hidden from the front). 295 parts, about 10,500 visible tris. Review IoU front .82, side .88,
  back .80: front and back about 13% wider than the sheet because of the plate lift (noted in armour.md Limits).
  Backups: build_bak_s2_round4_traced/, build_bak_s2_round5_bricks/, build_bak_s2_round6_traced_final/.
- Rule notes (rules.md, reference wins / owner's words): legs stay the stacked rounded columns of the round-4 look the
  owner chose, not fused 6-sided zigzag skins; the sheet draws straight chunky legs with ankle bands.
- Known differences shown to the owner (round 1): front outline boxier than the sheet's rounded dome; the sheet's front view
  draws the head ~10% taller than the side view (followed the side view); tail spike shows between the front legs
  from the front (side view puts it there); crest plates are separate blocks; no bolts yet (S3); lower-chest V not
  modelled; legs are straight posts by the owner default.

## S2 round 7 (2026-12-04): owner "Narrow the body"
- Core narrowed under the armour: torso masses half-width -16 px (`body.ARMOUR_ALLOW`), leg blocks -12 px sideways (`legs.LEG_NARROW`). Plates, spine, head, tail unchanged.
- Review sheet: front width ratio 1.13 -> 1.036, back 1.12 -> 1.029; IoU front .82 -> .88, back .80 -> .85, side .88 (same). Mean .87.
- Backups: `build_bak_s2r7_before`, `out/_s2_round6_before_narrow`. Waiting for owner OK on S2 round 7.

### Round 7 follow-ups (same day)
- Owner: "the original non armoured body is leaking through". Causes: (1) after narrowing, edge plates found no core and were dropped; (2) the tracer had merged the chest (18% of the front view), belly and rump into giant flat facets that read as bare body; (3) the head-skip column also dropped every side plate on the front legs. Fixes: traced_armour.split() cuts any facet over 2.5% of its view into irregular plate-sized pieces; front/rear faces fall back to the leg or the widest core column, corners held within 14 px of the plate centre; head skip only when not on a leg.
- Owner: tail must grow seamlessly out of the torso (the torso had been stretched to the curl). HIPS now end at s 790 tapering into a thick tail root (half 46 at s 738); links meet at equal size and overlap .18.
- Owner: chest front was flat. Core pushed in (chest_v at s 468, dark), chest plates on a rounded barrel (plates.chest_face), front plates stand out 1.6x.
- Owner: seams "so thin you can barely see". SEAM .12 -> .03, CAP .22 -> .14 (tool-wide default).
- Now: 384 parts, ~16,800 render tris (over the S2 12k guide: the split pieces; trimmed at S4). IoU front .86, side .86, back .82; width ratio ~1.04.
- Backups: build_bak_s2r7_before (round 6), build_bak_s2r7_leakfix, tools/armour/traced_armour.py.bak_r7.
- Owner: "the mouth needs improvement" -> picked all four: sheet-like teeth, lower teeth, bigger jaw, grin with dark gap. head.py: lip raised (bottom ~302), dark MOUTH block behind the teeth, thick JAW (~22 px) as far forward as the snout with an upturned corner at s ~400; chunky pyramid teeth on the U-shaped mouth line: 5 upper each side (big corner fang), 3 lower each side + 1 centre, pointing up. Backup: build_bak_s2r7_leakfix/head_before_mouth.py.

## S3 (2026-12-04): owner OK'd S2 ("Yes, start step 3"). Stage: S3 detail, waiting for owner OK.
- Owner exception (taste "closed mouths"): owner picked "grin with a dark gap" for this model; mouth stays slightly open with interlocking teeth.
- Bolts (build/bolts.py, group 05 bolts): measured on gridded crops. Side (s, r): shoulder (531,307), (510,328); hip (643,330), (680,328). Head tops: brow (361,233), temple (432,238). Front (dx, r): outer shoulder (-106,315), (-124,346). Back: (-111,324), (-75,321); back (-88,267) skipped (no plate at the top of the back; never floating). All mirrored.
- Each bolt = dark collar ring + light chamfered octagonal head (radius 4.8, 5 px proud), seated on the plate's OUTER face read from traced_armour.side_surface / view_surface (so it follows each plate's lift). No shape changes.
- Now 428 parts, ~18,100 render tris (over the S3 ~12k guide; trimmed to 7,000 at S4). Review sheet: out/s3/sheet.png.
- Backup before S3: build_bak_s3_start.

## S4 (2026-12-04): owner OK'd S3 ("Yes, start step 4"). Stage: S4 colour and finish, waiting for owner OK.
- Colours sampled from the sheet's side view (stone pixels at the 20/50/80% brightness marks #1b1a19 / #373534 /
  #5b5a5a, orange #fca818, bone #d7cbbf), greys lifted 1/0.7 for Forma: stone_dark 272625, stone 4e4c4a,
  stone_light 828181, orange fca818. Light plates now read like the colour ref.
- Flat stud texture: model.py STUD_PITCH 0.2 -> kit.STUD_PITCH; GLB has UVs on all 434 parts, 7 materials, 1 stud image.
- Trim 14,828 -> 6,966 visible tris (7,754 total, ~788 hidden), no shape change approved earlier:
  plates: outline cut to 5 corners (4 under 2.8% share) by GROWING the plate (edges extended, never shrunk: no gaps),
  spike guard (new corner within 3 px of the plate box and 0.2 of its size); 2 layers (seated base + chiselled top);
  leg blocks 6-sided, toes and heels 6-sided, torso core rings 8; bolts 6-sided; unbevelled orange spine windows,
  caps and slit pupils (bevel too small to see); mouth block 2 rings.
  Tried and undone: dropping the lower top-of-back band (bared the back from above); unguarded corner cutting (spikes
  below the feet and out of the legs).
- Coverage after trim: Forma front/side/3q/back + reopened GLB front/side/back/q/top/under (out/s4/reopen.png).
  Top of the hips is the wide tail root (plain link). Underside: dark belly and leg undersides, no holes.
- Review sheet out/s4/sheet.png: IoU front .86, side .86, back .82; width ratio ~1.03-1.04.
- Outputs: out/s4/model.glb (final), render.png, reopen.png, sheet.png, closeup_head.png, closeup_legs.png, tris.txt.
- Backup before S4: build_bak_s4_start; tools/armour/traced_armour.py.bak_s4.

## Owner verdict on S4 (2026-12-04): "this could be better but its fine now improve rei max"
- S4 accepted with reservations. Open (owner did not name them; my honest list): tail from the back swings aside
  instead of hanging down the middle; back outline IoU .82; plates are many small pieces where the sheet draws fewer,
  bigger plates; 6-sided toes and bolts after the trim.
- Armour report at S4: side 66 built (7 NO SURFACE around the hip end and tail root, covered by the top bands and the
  tail link), front 61, back 59 (no NO SURFACE).
- Next stages (S5 animate, S6 Roblox) only when the owner asks.
