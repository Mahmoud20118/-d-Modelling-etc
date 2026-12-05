---
type: note
status: active
tags: [rei-max, thunder-wolf, s1-trace, wolf, lightning]
relatedTo: [SKILL.md, rules.md, skull_gorilla]
---

# Thunder Wolf: STATUS

Reference: `refs/sheet.png` (untouched copy of the owner's sheet: front, side, back, 3Q, head close-up; 2000 x 667).
Owner request 2026-12-05: "now model this".

## Stage: S1 Trace (waiting for the owner's OK)

Trace output: `out/s1/parts_map_{front,side,back,head}.png` (colour regions; the shaggy fur splits into many small pieces, so
these are used for measuring only), `regions.json`, `overlay.png`.

### My readings (please correct)
- **Body plan:** a stocky four-legged wolf, side view about 1.6 x as long as tall (nose to rump, tail extra). Deep chest with a huge
  fur ruff; the head sits low and forward; back line level, slightly raised over the shoulders.
- **Legs:** all four dark charcoal (short flat fur, not tufts). Front legs nearly straight and thick; hind legs zigzag (thigh back,
  hock, foot forward). Paws round with 4 toes and dark claws (paw only a little wider than the ankle, per the hard rule).
- **Head:** broad skull, two tall pointed ears (dark outside, white inside), cyan eyes under angry brows, black nose, white muzzle,
  two small cream fangs, white cheek and chin tufts.
- **Fur coat:** layered leaf tufts in 3 blue-greys (light, mid, dark) + white. White ruff on chest and chin in big leaf tufts; grey
  shoulders and flanks; the sheet shows horizontal darker bands on the flank.
- **Tail:** long, bushy, raised then curving, grey on top and white underneath, a big lightning bolt at its tip.
- **Lightning (yellow):** three bolts standing up along the back (large, medium, small, front to back), one big bolt at the tail tip,
  and bolts on the legs: one on each front leg (front view: a pair of bolts on each forearm), one on each hind leg.

### Questions for the owner
1. The three back bolts and the tail-tip bolt: **standing plates** (stick up from the body, as the side view shows)? And the leg
   bolts **flat raised plates** on the legs? (my plan: yes to both, flat yellow, crisp zigzag)
2. Fur: use the **tuft coat** (dense leaf tufts over the whole body, big white ruff) as the default covering. OK?
3. Lower legs: **plain dark and short** as drawn (fluff only at the elbows and hocks)?
4. Tail: keep it **long and raised** as drawn (not hanging)?

### Next
After the owner's OK: S2 gray shape (torso masses, neck, four legs, paws, head about 25 solids, fur core), per anatomy.md and limbs.md.
S3 coverings (tuft coat, ruff, lightning), S4 colour and trim to 7,000 triangles.

### S1 trace passes (2026-12-05, added after the owner asked "did u do depth, tracing and part tracing")
- First pass was only `trace_step.py` without depth. Now also done: `trace_step.py --depth` (out/s1_depth), `facet_parts.py` line trace + part trace + depth (out/s1_facets: front 149, side 165, back 163, head 153 parts), and `part_planner.py --body lion` (63 parts).
- Edge-based part trace with depth reads well on this fur art; use it for outlines and depth levels when building.
- The planner has no quadruped body plan: with `lion` it mislabels the flank as "head" and the fur as "mane", legs unlabelled. Do NOT use its clean map for approval or roles. Open item: add a `wolf`/quadruped plan to `tools/trace/body_plans.py`.

## Stage: S2 Gray shape (built 2026-12-05, waiting for the owner's OK)
- Build: `python -I tools/forma_kit.py models/thunder_wolf/build/model.py --out models/thunder_wolf/out/s2 --closeup head_` -> 60 parts, errs empty, 2,184 tris. Numbers measured from the sheet by `build/measure_s1.py` (flood-fill silhouette, white fur no longer lost). Backups: `build/head_v1_first_build.py`, `build/body_v1_first_build.py`.
- Built: trunk (6 slices) + neck + curled tail core, 4 legs (front nearly straight with elbow bulge and pinched wrist, hind legs zigzag), 4-toe paws with heel pad and short claws, head (skull, muzzle, jaw, nose, fangs, brows, cyan eyes, mouth, ears with white inner plates). Picture: `out/s2/render.png`, side by side `out/s2/compare_sheet_vs_model.png`.
- Honest differences: no fur, ruff, cheek/chin tufts or lightning yet (S3), so the whole silhouette is narrower and the head looks small next to the sheet's furry one; torso is a plain barrel (no shoulder/haunch masses yet); chest is a hexagon in the front view; paws still flatter than the sheet's round pads; tail core is thin next to the bushy tail; review sheet (IoU) not run; close-up file for the head was not checked.
- **S2 redo needed (owner 2026-12-05 'did u even follow the rules'):** the first S2 broke rules 1, 2, 3, N-1, N-3, N-5, N-7 to N-10 and skipped the pre-show check; see CHANGELOG. Redo S2 after reading all of rules.md, anatomy.md, limbs.md and pre-show-check.md.

## Stage: S2 v2 (redone by the rules, 2026-12-05, Opus 5.5; waiting for the owner's OK on the head, then the body)
- Read first: all of rules.md, anatomy.md, limbs.md, pre-show-check.md. Backup of v1: `build_bak_s2_v1/`; per-step backups `build/head_v2_before_cheek_nose.py`, `build/body_v2_before_domed_toes.py`.
- Build: `python -I tools/forma_kit.py models/thunder_wolf/build/model.py --out models/thunder_wolf/out/s2v2 --closeup head_ --closeup body_toe_f` -> 85 parts, errs empty, 2,664 tris. Review sheet `out/s2v2/sheet.png`: IoU front .77, side .78, back .79 (mean .78).
- Head (about 20 solid types, 36 parts): skull, forehead diamond, slim nose bridge (N-8), socket frames with deep cyan eyes and black pupils, slanted brows, wedge cheeks (no poking ridge), white muzzle with stepped pads, one rounded black nose, thin mouth line, long slim jaw to s 10 + chin plate, rooted fangs, ears with seated inner ears. Eyes measured: front dx 24-36 rows 154-169, side s 54-68.
- Body: chest, waist, hips (3 skins of vertical slices), pec slab + blend wing, two glutes, neck, tail root inside the hips. Legs: one 6-sided ridged skin of 9 rings each, top rows = raised drumstick shoulder/thigh mass proud of the torso; front leg elbow back, carpus pinch; hind leg stifle forward, hock back, metatarsus forward. Paws: 3 big domed toes + 1 small inner toe, 1 px slits, seated dark claws, darker heel.
- Reference wins (logged per rules.md 3b): toes are dark charcoal like the sheet, not pale; the sheet draws 4 toe lumps, built as 3 big + 1 small inner (rule 2).
- Still differs: 21% narrower than the sheet (no fur, ruff or tail fluff yet: S3); paws smaller than the drawn ones (rule 2 keeps them near ankle width); muscle only pecs and glutes (no deltoid/thigh creases), torso still shows ring bands (N-10 facet planes partial); brow and socket blocks stand a little proud of the forehead in the side view.

- **Owner verdict 2026-12-05:** head APPROVED ("the head is alr"); torso REJECTED ("the torso is cooked"), reason asked (rules 4a: vague -> multiple-choice question, never guess twice).

## S2 v3: torso slimmed (owner 2026-12-05 'the torso is cooked' -> picked 'Shape: wrong proportions', 'he looks fat')
- Approved head kept as is (`build/head_best.py`). Body backups: `build/body_v2_fat.py` (before), `build/body_v3a_slim_step1.py` (first step: change barely showed in the front view, not shown).
- Changed only torso proportions: chest/waist/hips about 30% narrower with a pinched waist, belly and chest bottom raised (chest bottom row 290-296, waist 274-284), neck slimmer, pec slab and wrap and glutes scaled down, shoulder/thigh tops and legs about 8-10 px leaner.
- Build: 85 parts, errs empty, 2,664 tris. Review sheet `out/s2v3/sheet.png`: mean IoU .70 (v2 .78). Rule 4j says revert when IoU drops more than .03; NOT reverted because the owner asked for a slimmer body (owner's words outrank rules.md) and the IoU is measured against the furred outline: the S3 fur coat is expected to win it back. Before/after: `out/s2v3/before_after.png`.

- **Ears fixed (owner 2026-12-05 "the ears are floating"):** the base sat at row 112 reaching dx 76 where the skull top is ~44 wide, so half of each ear hung in the air. Base now sunk to row 130 (dx 16-58) inside the skull, tips unchanged (dx 46, row 58); inner ear moved onto the ear front face. Checked front, side, back, 3q close-ups: attached, no gap. Backup `build/head_v3_before_ears.py`.

## S2 APPROVED (owner 2026-12-05: "Yes, start S3") -> next: S3 coverings
- Approved files: `build/head_best.py`, `build/body_best.py` (= live head.py/body.py), render `out/s2v3/render.png`, review `out/s2v3/sheet.png` (IoU .70 bare core).
- S3 plan (from S1 answers): tuft coat over the whole body (rules.md 4e, Ash Phoenix v2 `covering.py` tuft method or Gorilla King zigzag sheets, seated by ray cast), big white chest/chin ruff and white cheek tufts, grey shoulder/flank/back tiers in 3 blue-greys, bushy tail (grey top, white underside), short dark fur on lower legs (fluff only at elbows/hocks). Lightning (yellow, flat, crisp zigzag): 3 standing plates along the back (large, medium, small, front to back), 1 big standing plate at the tail tip, flat raised plates on each front leg (front view: a pair) and each hind leg. No shape changes to the approved S2. Read the Lure a Pet Vault fur notes first (rules.md 4j).
- Context of the first session ran out; S3 continues in a fresh session from this file.
