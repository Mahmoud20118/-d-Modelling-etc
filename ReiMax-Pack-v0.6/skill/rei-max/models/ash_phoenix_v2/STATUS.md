---
type: note
status: active
tags: [rei-max, ash-phoenix-v2, forma, stage-1]
relatedTo: [rei-max, ash_phoenix, trace]
---

# Ash Phoenix v2: status

Fresh build chosen by the owner on 2026-12-04 (instead of repairing the `ash_phoenix` port).

## Current stage
S4 Colour and finish built (2026-12-04), waiting for owner review. See "S4 colour and finish" below.
(History, oldest S3 line:) S3 Coverings: wing angle pass built (see below), waiting for owner review. Earlier line: 394 parts, 4,796 triangles (about 3,664 visible), 0 build errors.
New files: `covering.py` (diamond blade + points on the S2 neck, torso and thigh surfaces, fixed seed 20261204),
`plumage.py` (neck ruff 5 rows, nape and cheek spikes, breast chevrons with the orange V row, flank and rump shingles,
two-tone thigh rows), `wing_feathers.py` (covert, secondary and primary rows fanned to the measured tips, a front-edge
column for the front view, 4 studs per guard). `wings.py` now makes inner cores (dx 128) when COVERINGS is on.
Review: `out/s3/sheet.png` (mean IoU 0.75: front 0.74, side 0.74, back 0.77), `render.png`, close-ups
`closeup_head.png`, `closeup_wing.png`, `closeup_plumage.png`, `closeup_cover.png` (back, 3q, under).

## Owner correction 2026-12-04 (S3)
Plumage must be big chunky plates wrapping the whole body, not small hanging blades. Rebuilt with covering.chunk()
brick grids (neck, torso, rump face, hips, thighs, breast): 554 parts, 7,916 triangles total (about 5,180 visible),
mean IoU 0.75 (front 0.75, side 0.74, back 0.77). Total is over the 7,700 trim mark: trim hidden core rings in S4.
Backup before the fix: build_backup_s3a/.

## Head pass 2026-12-04 (owner: head plated like the body; deep eye sockets, real eye shape, shaped beak)
Head: almond sockets cut deep (SOCKET_DEPTH 18), almond eyes with slit pupils and lower lids, upper beak in 3 sections
along the ridge plus hook, nostril cuts, tapered lower bill; skull wrapped in pointed plates flowing down
(head_down_surf) plus a cheek and jaw spike ring (head_surf). 637 parts, 9,278 tris total, about 6,234 visible.
NEXT (owner pointer): feather style reference refs/feather_style_ref_purple_phoenix.png = long narrow pointed
blades stacked in many tiers, wrapping the body and wings. Apply to body plates and wings after the head is approved.
BUDGET: visible is near 7,000; trim hidden core rings and inner plates in S4. Backup before head pass: build_backup_s3b/.

## Feather style pass 2026-12-04 (owner approved head; 'do feathers' per refs/feather_style_ref_purple_phoenix.png)
Body plates pointed (chunk reach 1.45, tip lift 11), wing rows 8/8/9 narrower blades (32-36). 649 parts, 9,392 tris
total, about 6,593 visible (407 under 7,000). Backup: build_backup_s3c/. Next: owner review, then S4 (colour, studs, trim, GLB).

## Wing pass 2026-12-04 (owner: 'the wings now')
Wing top tiled with pointed covert plates (wing_feathers.coverts, wing_surf, COVERT_GRID) replacing the thin covert
blade row; inner-thigh plates trimmed (hidden). 661 parts, 9,624 tris total, about 6,996 visible (4 under 7,000).
Open: the covert tile's front column makes a straight vertical edge at s 566 in side and 3q views; the gray
guard and core still show in the front view. Backup before: build_backup_s3c/.

## Wing angle pass 2026-12-04 (owner: griffin wings 'weren't straight, they were angled')
Griffin picture not on disk (refs/wing_angle_ref_griffin.png missing); built from the owner's description.
One shared pose in common.py (wing_pose + posed(); at() applies it) turns EVERY wing point about the shoulder
WING_PIVOT (90, 560, 230): WING_SWEEP 7 (back end rises), WING_LEAN 10 (bottom swings out), WING_SPLAY 4 (back swings
out), then WING_TUCK 10 px toward the body. wings.py and wing_feathers.py run inside it, so cores, guards, studs,
covert plates and blades move as one. New arched leading-edge bone (wings.BONE, 3 triangle-section segments) on the
wing's top edge: rises from the shoulder to a wrist peak behind the guard, then down to the primaries.
Tried first: lean 16 / splay 8 / sweep 10 read strongest but front width 1.20 and mean IoU 0.66; settled on the
gentler pose plus tuck. Budget: studs 8 -> 6 sides (STUD_SIDES). Torso rings 8 points was tried and REVERTED: the
counter treats plate faces buried in the torso as hidden, so a thinner torso RAISED visible tris.
Result: 667 parts, 9,612 tris total, about 6,985 visible (15 under 7,000), 0 errors. Mean IoU 0.71 (front 0.70,
side 0.73, back 0.70); front width ratio 1.08 (was 0.94-1.0), back 1.12. Files: out/s3/render.png,
render_before_wing_angle.png, closeup_wing.png (feathers_), closeup_wingcore.png (wings_), sheet.png.
Honest: the angle is moderate, not dramatic; the swept-up wing top now rises above the drawing's shoulder line in
front and side views (that is the asked change); the gap under the leaned wing shows the inner core from the back.
Backup before: build_backup_s3d/. NEXT: owner review of the wing angle (stronger or gentler?), then S4.

## Owner correction 2026-12-04 (wing angle): 'looks right but it isn't properly connected and the feathers look like a wall'
Angle approved. Cause: the posed wing stood off the body with open space at the shoulder, and every feather row sat at
one fixed dx, so the rows were flat planes. Fix: wings.py 'wing root' hull joins the body shoulder (ROOT_BODY, unposed)
to the wing's inner side (ROOT_WING, through wing_pose). wing_feathers.wing(): ROW_BULGE 8 (convex row), FAN_OUT 18
(tips open outward toward the back), STAGGER 4 (neighbours alternate in and out), TWIST_RANGE .15-.7 (each blade turns
more than the last). Same random-call order kept. Guard trim strip removed for budget (paint it in S4).
Result: 667 parts, 9,624 tris, about 6,995 visible (5 under), mean IoU 0.70 (front 0.69, side 0.73, back 0.69), front
width 1.10. Open: from the top view a narrow gap remains behind the root where the wing flares out.
Backup before: build_backup_s3e/. Close-ups: out/s3/closeup_joint.png (q, back, under, top), closeup_wing.png.

## Leg fix 2026-12-04 (owner: 'check the legs' against limbs.md, then 'fix the legs')
Check failed the bent-limb rule: the shin was a straight post leaning slightly BACK, no hock, cuffs tilted front-low.
Measured from trace/grid_side_leg.png: hock behind at rows 500-540 (s about 600), tarsus slants down and forward to
the ankle at s about 578, cuffs square to it (front higher). limbs.py: new SHIN stations, thigh bottom to s 594,
per-cuff side column (BANDS 5th value), BAND_TILT -10, FOOT_SHIFT -12. Heel claw removed (sheet shows a plain heel;
pays for the bend). 665 parts, 9,596 tris, about 6,995 visible (5 under). Mean IoU 0.70 (side 0.74, was 0.73).
Close-up: out/s3/closeup_legs.png (legs_ only). Backup before: build_backup_s3f/.

## Foot fix 2026-12-04 (owner: 'the feet isn't connected properly to the leg')
Cause: the foot was a low wedge and the slanted shin just landed on it, with no ankle. limbs.foot(): one ankle-to-sole
mass whose top ring matches the shin's last ring inside the lower cuff, widening to the sole (heel back, toes forward).
Toes: back-top corners replaced by one centre point inside the ankle (budget; a flat 6-point toe looked like a sliver,
rejected). 665 parts, 9,596 tris, about 6,991 visible (9 under). Backup before: build_backup_s3g/.

## Tuft coat 2026-12-04 (owner: 'make fur/feathers/scales like this', Fur tuft lab picture)
Body covering (neck ruff, flanks, rump, hips, thighs) switched from big plates to a dense tuft coat: covering.tuft
(about 8 tris) placed by covering.coat_points (spaced + gap-fill, fixed seed TUFT_SEED, hidden zone skipped).
plumage.COAT_STYLE = 'tuft' ('plate' restores the old look); TUFT_SCALE 1.0 (spacing = plate cell); tufts widened
(sb x .7) and lifted 9 px; each area starts half a cell early so left and right meet over the spine and throat;
TORSO_HIDDEN tightened to (64-104 deg, s 540-690). Head and breast keep their approved plates.
Tried: scale .8 = 7,369 visible (over), .9 with the seam fix = 7,434 (over). Result: 840 parts, 8,648 tris, about
6,912 visible (88 under). Files: out/s3/render.png, render_before_tufts.png, closeup_coat.png. Backup: build_backup_s3h/.
Also new in the skill: pet-vault-rules.md (owner pet vault rules for this bird).

## Tummy fix 2026-12-04 (owner: 'the fur in the tummy looks bad')
Cause: the breast under the chest plate was still a flat band of big diamond plates among the tufts. plumage.breast()
now lays tufts too (same tone rows, orange first row; plate random draws kept). 847 parts, about 6,846 visible.
Close-up: out/s3/closeup_tummy.png.

## Belly fix 2026-12-04 (owner red circle on the side view, belly front)
Cause: breast and low flank tufts (reach 1.7, lift 9) dangled below the body line like a ragged beard. Breast and
flank rows below FLANK_BELLY_A 125 now use BELLY_TUFT (reach 1.1, lift 4.5): short and flat. About 6,755 visible.
Then (owner: "Yes, shorten them") thigh tufts facing forward (b < THIGH_FRONT_B 60) use BELLY_TUFT too. About 6,720 visible (280 under).

## Belly cover 2026-12-04 (owner: 'the belly is still not covered', 'try again')
Cause: the old under-wing skip (TORSO_HIDDEN) left bare body that the leaned wing no longer hides, and the flat belly
tufts (1.1, 4.5) read as skin. Flank tufts now ignore the skip (tile tuft_skip=None; plate random draws unchanged),
BELLY_TUFT (1.3, 6.0). Tried extending the hip rows past their end: no visible change, reverted. 867 parts, about
6,914 visible (86 under). Close-up: out/s3/closeup_belly.png.

## Belly curtain fix 2026-12-04 (owner red circle: 'the fur is not covering the belly it is just hanging')
Cause: breast_surf was an upright plane, so its lower tufts hung like a curtain in front of a belly that curves back
under the body, leaving a dark hollow. breast_surf now sweeps back below BELLY_CURVE_R 405 (BELLY_CURVE_K .014) with
its normal turning down, so the tufts lie on the belly. About 6,954 visible (46 under).

## Wing feathers + beak 2026-12-04 (owner, voice: wing feathers stand up like hair before lightning; a floating part under the beak)
Causes: the anti-'wall' fan was too strong (FAN_OUT 18, twist up to .7, upward tilt .25); the lower bill sat 2-6 px below
the upper beak and stopped outside the skull. Fix: wing_feathers FAN_OUT 6, STAGGER 2, TWIST_RANGE (.2, .42), tilt .08;
head.LOWER_BEAK overlaps row 208 and roots at s 472 inside the skull. (Coverage helper still editing the body coat.)

## Eyes 2026-12-04 (owner, voice: 'his eyes are so far apart', 'make the eyes bigger and move them closer')
head.py: EYE (30, 462, 172) -> (24, 458, 172) (closer, forward to stay on the skull), EYE_SCALE 1.2 (almond, pupil,
socket), pupils removed (owner: "remove the pupils"; EYE_PUPILS False, overrides the pet-vault pupil rule), BROW_SHIFT (-6, -4, -6) so the brow follows the eye instead of covering it (first try without it hid the eyes).

## Coverage pass 2026-12-04 (owner: 'there are still some naked parts ... make sure everything is covered')
Helper agent (stopped by the owner's choice after about an hour on the slow viewer; its edits reviewed and kept):
covering.py surfaces now follow the cores' real polygon edges (VRING_POLY, HRING_POLY, _poly_reach), since the
ellipse let corner ridges poke through the tufts; thigh coat runs over the knee (KNEE_DROP 14, THIGH_COAT).
Then here: wing inner face (toward the body) was bare from the 3/4-back view -> wing_feathers.inner_face() big plates
(INNER_GRID, built last so no layout shifts); TUFT_SCALE 1.0 -> 1.12 for budget. 787 parts, about 6,852 visible
(148 under). Checked front, side, 3q, back, top, 3q_back (Forma). Not checked: the view from below.

## S4 colour and finish 2026-12-04 (owner approved S3: 'move on to step four')
- `model.py` GRAY_STAGE False. `common.COLOURS` re-sampled from the sheet and lifted for Forma's darker light (sheet
  gold fdb444 rendered c1943e, about 0.7x): plume 4a454c / 68626e / 302b34, orange ff7418, orange_light ffa22c,
  red e8401a, yellow ffcc22, gold ffc24c, gold_dark e09c30, beak ffc454, eye fff25a.
- Chest pattern as on the sheet front: orange chin V in the neck ruff (`plumage.CHIN_V`), orange band framing the plate
  (`plumage.CHEST_BAND`, diamond distance < 1.75 below row 300). Gold plate moved 8 px forward (`body.PLATE_FORWARD`):
  the neck tufts hid its top half.
- Flat stud texture: `model.STUD_PITCH` 0.2 (world units per stud, about two studs per tuft) -> `kit.STUD_PITCH` ->
  Forma `studs()` on every part: planar UVs + one flat stud texture multiplied on the part colour, in the GLB only
  (Forma's PNG previews and glb_views.py do not draw textures). No raised studs.
- Triangles: 7,134 total, 282 buried inside other solids, about 6,852 visible (148 under 7,000). No trim needed:
  no whole part is hidden (largest buried counts: torso 12, hips 12, lower beak 7), so the approved coverage is unchanged.
- Coverage check after S4: Forma front, side, 3q, back, top, left, 3q_back (`out/s4/render.png`, `render_more.png`)
  and the underside from the GLB (`render_under.png`): no bare core. NOTE: `tools/glb_views.py` had 'top' and 'under'
  swapped (fixed); the S3 'under' checks were really of the top. The real underside is covered (belly, between the
  thighs, rump tufts behind the feet).
- GLB: `out/s4/model.glb` (787 named parts, 11 textured materials, 1 stud image), reopened with glb_views.py.
- Review sheet: `out/s4/sheet.png`, mean IoU 0.72 (front .71, side .74, back .71). Close-ups: `closeup_head.png`,
  `closeup_plumage.png`, `closeup_feathers.png`, `closeup_legs.png`. Backup before S4: `build_backup_s4a/`.

## First animation 2026-12-04 (owner: 'just animate this model right now, in Blender'; S4 not yet approved)
`anim/flap_idle.py`, Blender 5.2.3 headless (no window; about 22 s for import, keys, GLB and 48 frames). Rigid groups of
`out/s4/model.glb` parented to 4 joints: wings at WING_PIVOT (74 parts a side, wing root stays on the body), head at
the neck top (79 parts), tail at the streamer roots (27); body, coat and legs stay still with the feet planted.
2 s loop at 24 fps: two wing beats (spread 34 deg, back edge up 10), head look left/right 12 deg with a 6 deg nod per
beat, tail sway 9 deg. Out: `out/anim/phoenix_flap_idle.gif` (3/4 front), `phoenix_flap_idle.glb` (one clip
'flap_idle'; Blender writes one clip per joint, merge_clips() joins them), `phoenix_flap_idle.blend`.
Checked: shoulders stay covered at full spread. Not checked: Roblox import of the clip (rigid-part GLB animation).

## Animation set v2 2026-12-04 (owner: first flap 'looks really unnatural, use REI animation'; loopable; variations; walk)
Cause of the rejected flap: each wing turned as ONE flat panel about the shoulder, with even timing both ways and no
lag (Rei Animation creature rule: wings move through shoulder -> elbow -> wrist, powered downstroke, slower recovery,
tips lagging; avoid flapping detached flat panels).
New: `anim/rig.py` (rigid rig: root, head, 3 wing segments a side split at the wing-bone joints, thigh -> shin -> foot
with 2-bone IK and backward hock, 5 tail chains of 5-6 segments), `anim/clips.py` (PCHIP keyed channels; tail and
wing tips replay the motion with a lag per segment), `anim/phoenix_anims.py` (headless Blender: check|full),
`anim/finish.py` (GIFs + one GLB). Clips (30 fps): idle 3 s (breathing, quick bird head snaps with holds, tail
drift), idle_look 3.5 s (head leads body by about 5 frames, weight shifts with planted feet, glance down),
idle_wing_stretch 4 s (anticipation dip, lift, two beats: 5-frame downstroke, 10-frame recovery, body lifts on each
downstroke, tail fans, fold), walk 1 s loop (2 steps, 60% stance, stride 1.2, swing leaves and lands at ground speed,
body bob/sway/roll/yaw, pigeon-style head hold and thrust, tail counter-sway).
Checks: every idle starts and ends at rest with zero speed (seam gap 0.0000), walk seam gap 0.0000, lowest foot point
0.000 in every clip. Out: `out/anim/phoenix_anims.glb` (one file, clips idle, idle_look, idle_wing_stretch, walk),
`<clip>_real.gif` (30 fps, 33/34 ms) and `_half.gif`, `walk_side_real.gif`, `idle_chain_real.gif` (variations chained).
Not done: 60 fps MP4, Roblox import of the clips (NOT VERIFIED). Honest: the wings are rigid segments, so the open
wing shows segment edges; from the side the folded wing hides most of the leg motion; first try `anim/flap_idle.py`
kept for comparison only (rejected).

## S4 differences still visible (honest list)
- Thighs: the sheet shows orange chevrons on black thighs; the model has a dark thigh with an orange and gold fringe.
- Tail: the front-view streamer between the legs is missing (S2 guess kept), and the back-view streamers are thin
  rods, where the sheet shows wide flat red and yellow ribbons.
- Shoulder guards read as large flat gold slabs in the front view; the sheet's guards are smaller with orange plumes.
- Eyes cannot glow in Forma; they are bright yellow but in shade from the front.
- Stud texture is not visible in any preview here; it shows in a texture-aware GLB viewer or after import.

## S3 differences still visible (honest list)
- Still the gray stage: feathers and cores share gray tones, so layers read by shape only until S4 colour.
- Chest V band and collar under the plate are still single masses; the breast chevrons cover only below the plate.
- Nape feathers are few (4 a side); the head still reads a little boxy from the side.
- The wing's inner face against the body is bare core (hidden in all four views; visible only from below).
- Tail unchanged (side-view drape, see S2).
- Front-edge wing column is MY READING of the sheet (side view orange feathers behind the guard drop = the folded
  wing's front edge seen in the front view).

## S2 (earlier) stage
S2 Gray shape built and approved. 86 parts, 1,576 triangles (about 1,458 visible), 0 build errors.
Build: `build/model.py` calls `body.py`, `head.py`, `limbs.py`, `wings.py`, `tail.py` (shared helpers `common.py`).
Run: `python -I tools\forma_kit.py models\ash_phoenix_v2\build\model.py --out models\ash_phoenix_v2\out\s2`.
Review: `out/s2/sheet.png` (drawing | model | colour | red outline; mean IoU 0.73: front 0.72, side 0.72, back 0.75),
`out/s2/render.png`, close-ups `closeup_head.png`, `closeup_legs.png`, `closeup_wing.png`. Backup of the first try:
`build_backup_s2a/`.

## S2 differences still visible (honest list)
- Wings are two convex gray masses; in the side view the flight mass bulges past the feather tips (S3 blades replace it).
- No neck ruff, head feathers, thigh feathers or back plumage yet (S3): the head reads boxy from the side.
- Views disagree on two things; I followed two views over one and say so:
  - shoulder guard height: front and back put its top near row 205, the side near 175 -> built at about 190;
  - lowest wing tips: front and back reach row 515, side shows orange pieces over the thigh there -> wing extended down.
- Tail: the side view curves the streamers back; the back view shows them hanging straight down between the legs. Built
  from the side view (clearest profile); the front-view centre streamer between the legs is therefore not visible. GUESSED.
- Chest V bands and collar are single gray masses; S3 splits them into chevron feathers.

## Owner approvals
- 2026-12-04: S1 parts maps approved; start S2.
- 2026-12-04: S2 gray shape approved (tail drape from the side view kept); start S3. Backup: build_backup_s2_final/.
- 2026-12-04: S3 coverings approved (owner, voice: "move on to step four"); start S4 colour and finish. Backup: build_backup_s3_final/.

## Files
- `refs/sheet.png`: the reference sheet (copy of `models/ash_phoenix/sheet.png`). `refs/owner_trace_hint.png`: the owner's traced screenshot.
- `trace/`: `regions.json` (trace_step, views front/side/back/head), `plan.json` and `parts_map_clean_front.png`, `parts_map_clean_side.png` (part_planner `--body bird`), `grid_*.png` gridded crops for hand measuring (`sheet_grid.py`).

## Rebuild the trace
```
python tools\trace\trace_step.py models\ash_phoenix_v2\refs\sheet.png --view front=26,30,381,667 --view side=392,32,917,667 --view back=919,28,1263,667 --view head=1837,14,2146,592 --depth ~/rei-briefs/models/depth-anything-v2-small/model.onnx --out models\ash_phoenix_v2\trace
python tools\trace\part_planner.py models\ash_phoenix_v2\trace\regions.json --name "Ash Phoenix v2" --body bird
```

- 2026-12-04: fresh build (not a repair).

## Open issues
- Upper side-view leg band reads orange and is labelled leg feather.
- Front view: the dark torso part still reaches into the inner wing shadow.
- Back and head-close-up views are traced but not planned (the planner reads front and side only).
