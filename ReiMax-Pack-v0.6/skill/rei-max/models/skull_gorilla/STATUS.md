---
type: status
status: active
tags: [rei-max, skull-gorilla, s1]
relatedTo: [SKILL.md, build/landmarks_s1.py, trace/]
---
# Skull Gorilla (ice yeti): STATUS

- Stage: **S1 Trace done, waiting for owner OK** (2026-12-04, Sonnet 5.5). Last owner approval: none yet.
- Reference: `refs/sheet.png` (front, side facing left, back, head close-up; ground row about 512; grid-free).
- Trace: `trace/trace3_{front,side,back,head}.png` (reference | line trace | parts by depth | depth), `trace/facets.json` (124/102/82/98 parts). Silhouette numbers: `build/landmarks_s1.py` (from `build/measure_s1.py`).
- Owner exceptions (current words beat taste.md): **scars/slashes are wanted** (taste.md says none); skull eye sockets are black recesses with no pupil piece; skull mouth shows teeth/fangs closed.
- Plan: head first (own stage, approve before body); mane = chunky overlapping pointed leaf tiers wrapping head, shoulders, whole back to a V over the hips (plates, not tuft strands, as the owner asked); scars = recessed grooves with raised tan rim.

## S2a Head (2026-12-04, Sonnet 5.5): waiting for owner OK
- S1 approved by owner ("Approve S1, start S2"). Head built first, own stage, approved before the body (owner brief).
- Build: `build/model.py` -> `head.py` (28 parts, 782 tris, 676 visible), helpers `common.py`. Head numbers are close-up px (`trace/g_head_face.png`) mapped by `cu()` (k .46, skull 200 px in the close-up vs 92-95 px in the front view); depths from the side view (`trace/g_side_head.png`).
  Run: `python -I tools/forma_kit.py models/skull_gorilla/build/model.py --out models/skull_gorilla/out/s2_head --closeup head_`
- Renders: `out/s2_head/closeup_head.png` (4 views), `closeup_front.png`, `closeup_side.png`, `head_compare.png` (reference | model, front and side). Backup `build_bak_s2_head_show/`.
- Real recesses: eye sockets are 38 px deep pockets cut through skull, brow and cheek with a black back wall; nostrils cut 32 px; mouth line is a dark slot.
- Differences listed to owner: fang tips pointier, built from 4 straight slabs; brow plates read flatter and higher than the sheet's heavy slanted ridge; side view is stepped slabs (no sideways-opening socket, forehead slope is one wedge); lower-jaw plate a little narrow; fangs sit in front of the jaw (front view) though the side view puts them ~12 px further back; the dark box behind the skull is a placeholder fur core, the mane is S3.
- Exceptions kept: scars wanted (taste.md says none); no pupil pieces in the sockets.
- Owner approved S2a head (2026-12-04, 'Approve head'). Next: S2b body (torso masses, arms, fists, legs, feet, fur core).

## S2b Body (2026-12-04, Sonnet 5.5): waiting for owner OK
- Build: `build/body.py` (+ helpers in `common.py`: tube, blob, mass, box), `build/model.py` runs head + core + body. 96 parts, 3,078 tris (2,592 visible); S2 budget is about 12,000, trim to 7,000 at S4.
  Run: `python -I tools/forma_kit.py models/skull_gorilla/build/model.py --out models/skull_gorilla/out/s2 --closeup head_`
- Review: `out/s2/sheet.png` (drawing | model | colour ref | red outline), `metrics.txt`. IoU front .85, side .80, back .84 (mean .83). Backups: `build_bak_s2_head_show/` (head only), `build_bak_s2_show/` (body before the last fist/foot fix).
- Limb reading (owner to confirm): the sheet draws SIX limbs, built as drawn: 2 raised arms with fists, 2 big front legs (outer pillars, 5 cream toes), 2 smaller hind legs (inner, 3 round toes).
- Differences: mane absent (the covering of head, shoulders, back; S3), so tops and the back are narrower than the sheet; no scars yet (S3); torso masses are smooth hulls, no muscle sculpting or ab detail beyond 6 blocks + 2 pecs; elbows and shoulders read as separate lumps; head sits a little forward of the chest in the side view; feet are blocks with 5 / 3 toe blocks, no heel/claw detail.

## S2b fix round 1 (2026-12-04, owner: "Fix body first", no detail given)
- Cause of the fault I could name: the sheet's upper arm is one big mass from shoulder to the front-leg tops (scarred bulge x 40-130, rows 250-340); I had left a gap there (front 13% too narrow at mid height).
- Done: hanging upper-arm mass (tube + triceps blob) under each raised arm, wider shoulders on the chest, zigzag front legs (thigh forward, knee forward, ankle back), zigzag hind legs (thigh back, knee back, shin forward). 102 parts, 3,282 tris. IoU front .86, side .78, back .84.
- Backups: `build_bak_s2_before_fix/`, `build_bak_s2_fix1/`. Still waiting for the owner to say which part is wrong (one vague "fix", one guess made).

## S2b rebuild with the Gorilla King ring method (2026-12-04, owner: "find out how the monkey king's anatomy was made and use that")
- Learned from `models/gorilla_king/build_body.js` (not copied): trunk = 3 masses of vertical slices (s, top, bottom, half), limbs = one skin of horizontal rings (row, front, back, inner, outer). Written to rules.md 4b, anatomy.md, lessons.md #29.
- Rebuilt `build/body.py` from per-row numbers read off `trace/g_f_legs.png`, `g_s_lower.png`, `g_front_body.png` (old tube version kept as `build/body_v1_tubes.py`). 76 parts, 2,898 tris. IoU front .86, side .79, back .84.
- Still differs: mane absent (S3); raised arms still read as long columns (the sheet's forearm leans in toward the fist); torso masses smooth; hind-leg and side-view bulk under the mane unverified; head a little forward of the chest.
- Backups: `build_bak_s2_before_fix/`, `build_bak_s2_fix1/`, `build_bak_s2_rings/`.

## 2026-12-04 muscle sculpt + leg fix (owner: muscles looked placed, then "like invisible rings", "fix his leg")
- Removed the glued-on muscle parts (pec, abs, oblique, pelvic V, deltoid, knee cap; old file `build/body_v4_glued_muscle.py`). Trunk is now ONE skin of 38 horizontal rings whose front swells/pinches (`build/sculpt.py`: pec lobes + shelf, sternum groove, clavicle ridge, 3 ab segments with creases, obliques); limbs refined to ~18-row steps with muscle swells (deltoid, biceps, elbow, quad, knee, calf, haunch).
- Owner: reads as tight invisible rings (horizontal banding from the ring method). Not fixed yet.
- Leg fix guess 1: rounded drumstick tops sunk into the body (`sculpt.round_top`), taller hind foot. Owner did not say what is wrong with the leg; waiting for the answer (one guess made).
- Forearms and fists still removed (owner). GPT part sheets still to come. Backups: build_bak_s2_sculpt2/.

## 2026-12-04 owner: "are you sure you sculpted the abs and chest? it looks like a texture"
- Honest finding: the sculpt was real geometry but too shallow and sampled in thin rows, so it read as banding/texture. Round 3: bolder pecs (up to 34 px, shelf under them), square-wave ab plates (14 px proud of the creases), deep crease under the pecs, trunk split into three skins (chest, abdomen in slate_light, pelvis) for zone tones. Backup build_bak_s2_sculpt3/.
- Still reads as thin horizontal ribs in the front view (the visible belly is narrow between the front legs, rings give ribs, not plates). The ring method cannot make convincing muscle forms. Waiting on the owner's choice of method (see reply).

## 2026-12-04 owner: "find out how to actually sculpt muscles, research how professional modelers do it, then apply"
- Research (subagent, web; sources thin and not read in full, numbers are estimates to tune): pros block out primary masses, add each muscle as its own ellipsoid along its fibres, smooth-union them (smooth-min) with tight creases, then reduce. Sources: Inigo Quilez smin (iquilezles.org/articles/smin), Blender Decimate / remesh manual, Polycount topology thread, Hampton "Figure Drawing: Design and Invention".
- Applied as a proof of concept: `build/sdf_body.py` (headless Blender): 41 muscle ellipsoids (ribs, belly, pelvis, neck hump, traps, pecs, serratus, 2x3 ab blocks, obliques, lats, deltoid, biceps, triceps, front and hind leg muscles) -> metaball smooth union -> Decimate planar 9 deg -> collapse to 3,600 tris. Out: `out/sdf/body.obj`, `out/sdf/sdf_views.png`.
- First result: muscles now BLEND into one surface with real creases (abs, pec shelf), no stuck-on parts, no rings. Too soft/blobby and not faceted enough; ab blocks tiny; neck hump reads as a ball; side view framing cropped. Not yet combined with head/feet or reviewed against the sheet. Stray folder C:\out\sdf (render path slip) left in place for the owner to delete.

## 2026-12-04 SDF body tuned (owner: "Yes, tune it")
- `build/sdf_body.py` now: bigger/gapped ab blocks and pecs, smaller neck ball moved forward, planar angle 14 deg, collapse to 2,800 tris, correct camera framing, and merges the approved Forma head parts + feet/heel/toe boxes from `out/s2/model.glb` (placeholder head_fur_core and head_throat dropped). Run: `blender -b --factory-startup -P build/sdf_body.py -- out/sdf 2800 out/s2/model.glb`. Out: `out/sdf/combined.glb`, `body.obj`, `sdf_views.png`.
- Review sheet on `combined.glb` gave IoU 0.68 with the model drawn far too large/cropped: the Blender glTF export does not match the glb_views reader (scale/orientation bug in my export step). The Blender renders are the valid check for now; numeric silhouette check still to fix.
- Still differs: no mane and no scars yet (S3); arm stumps (forearms/fists removed, owner); body still soft and organic next to the sheet's crisp faceting; head not joined to the body (small gap/no neck); abs tiny; colours single slate. Triangles: body 2,800 + head/feet parts, not yet counted in total.

## 2026-12-04 SDF body round 2 ("Yes, go ahead")
- The IoU 0.68 earlier was NOT an export bug: the reference silhouette still held the removed forearms/fists, so the sheet scaled my shorter model up. Review now compares below the elbows (`out/sdf/boxes.json`, cut top). IoU front .82, side .83, back .82 (before the last leg widening; see sheet.png for current).
- Added neck2 (head-to-chest), bigger ab blocks (stiffness 2.4), harsher planar clean-up (18 deg), collapse to 2,400 tris, wider front shin/ankle and hind shin/ankle. Backups build/sdf_body_v1..v4.py.
- Still differs: mane and scars (S3); arms stop at the elbow (owner); body softer than the sheet's crisp look; front legs a little thin at the feet; side view lower middle too wide; head still a separate-looking block on the neck.

## 2026-12-04 owner: "I like the old model better ... apply the research but only sculpt the muscle a bit"
- Decision: the faceted Forma model (ring skins, measured numbers) is the base again; the smooth-union (SDF) body is parked: `build/sdf_body*.py`, `out/sdf/` kept as reference only, not part of the model.
- Light research sculpt applied ONLY to the chest/abs (`build/sculpt.py`, previous: `sculpt_v2_before_light.py`): pec lobes drift outward going up (fibres toward the armpit), sharp shelf and crease under the pecs, ab plates as flat-topped steps (rings only at plate edges, fewer rings). Everything else (legs, arms, hips, head, feet) unchanged. 57 parts, 4,288 tris (3,470 visible). Backup `build_bak_s2_faceted_light/`.
- Rule for next time: sculpt changes stay local to the named region; never rebuild the whole body with a new method without asking (owner: "it got ruined").

## 2026-12-04 owner: "do the chest and abs the way you did the Gorilla King"
- Trunk back to plain vertical-slice masses (chest, waist, hips) + a raised CHEST SLAB hull (pec plate, lighter tone, front ~12 px proud, rooted at s 524) and a BELLY PATCH hull (the abs, lighter tone), both mirrored (`body.py` CHEST_SLAB, BELLY_PATCH, hullp). Ring-sculpted trunk kept as `build/body_v6_sculpted_trunk.py` and `build/sculpt.py` (unused now). 60 parts, 2,594 tris (2,206 visible). Backup `build_bak_s2_gk_chest/`.
- Still: no ab block grooves (the sheet has a 6-block ab grid), no mane/scars (S3), arms stop at the elbow, forearms/fists removed (owner), waiting for GPT part sheets.

## 2026-12-04 owner: "way better; save this method into Rei Max; blend it a little on the side"
- Added blend wings: `CHEST_WRAP` and `BELLY_WRAP` hulls in `slate_mid`, stepping the slab and patch down onto the flanks. 64 parts, 2,654 tris (2,257 visible). Backup `build_bak_s2_gk_blend/`.
- Method saved in Rei Max: rules.md 4b, anatomy.md (chest and abs section), lessons.md #32, CHANGELOG.

## S3 Coverings, pass 1 (2026-12-04): NOT GOOD, do not show as done
- Built `build/mane.py` (head tiers + back rows) and `build/scars.py` (5 scars), run by `build/model.py`; out/s3/. Pass 1 (kit.leaf3, then kit.leaf thick .30): leaves read as thin spiky shards, head tufts stick out at the viewer instead of lying flat in tiers, back rows are thin vertical strands, bare slate body shows through, scar patches are tilted floating boxes. Fails the brief (chunky plates that WRAP, overlapping brick pattern, no bare body, recessed slashes in a raised rim).
- Backups: `mane_v1_shards.py`, `build_bak_s3_pass1/`.
- Next steps for a fresh session (read this file, rules.md 4e, anatomy.md covering section, models/ash_phoenix_v2/build/covering.py `tuft`):
  1. Mane plates: build each as a thick faceted HULL plate (broad pointed 6-8 point outline, 8-12 px thick, root edge sunk into the surface), lying ON the surface (normal = surface normal at the root: head tiers flat in front-facing planes, back plates tilted down and back), brick overlap, 3 tones by row; cover head sides, shoulders, whole back to the waist, V over the hips; check top, below, back, 3/4 back for bare body.
  2. Scars: patch hull flush with the surface (use the local surface normal and body numbers), slashes as real cuts with a dark floor; check the sign of dx (image-right = which sign).
  3. Run review sheet; budget 7,000 after trim in S4 (S3 may run to about 12,000).

## S3 Coverings, pass 2 (2026-12-04, after owner: "try again", "make the hair chunky", "Lure a Pet Vault might help")
- Learned from the vault (Downloads/Lure a Pet Vault.zip: Workflow/Feet and fur.md, traced-pets SKILL.md, hp_hedgehog.py): fat wedge tiers, shared roots, half-overlap, ray-cast seating, root dark / tip light. Applied in `build/mane.py` (3 head halo tiers + back tiers from the neck to a V over the hips) with `build/seat_mane.py` (run `python build/seat_mane.py out/s2/model.glb` after any body change; needs the mane-free body GLB). Scars: `build/scars.py` (rim 3 px, depth 18).
- Result: out/s3/render.png, sheet.png. 156 parts, 3,994 tris (3,286 visible). IoU below the elbows: front .91, side .77, back .91.
- Differs: wedges read as crystals, not the sheet's broad leaf plates; mane does not sweep back as far in the side view and is narrower than the sheet's back mane; bare dark torso top/sides; one tone per wedge (the sheet grades light/dark per row); scars are tilted flat patches with small slashes, shoulder scars hidden by the mane; forearms and fists still removed.
- Backups: build_bak_s3_pass1/, build_bak_s3_pass2/, mane_v1_shards.py, mane_v2_leafplates.py.

## S3 pass 3: mane shape and reach (owner: "Mane shape and reach", 2026-12-04)
- `build/mane.py`: tufts flare wider than their root slot (FLARE .24) so neighbours overlap like tiles (broader plates), tiers lengthen toward the bottom (46 + 0.13 per row), tips sweep back off the body (LIFT .34), wider fan over the shoulders (+56), 38 px tuft width, V over the hips with a leading centre tuft (x1.3). First try (length .24, lift .50, centre x1.8) overshot into giant spears and was pulled back.
- Result out/s3/: 139 parts, 3,824 tris (3,147 visible). Below the elbows: IoU front .91, side .80 (was .77), back .91. Backup build_bak_s3_pass3/.
- Still differs: plates are still faceted wedges, not the sheet's notched leaf shapes; back mane still shorter and the V stubbier than the sheet's (tip near row 440); bare dark torso at top/sides in places; one tone per plate; scars unchanged (tilted flat patches); forearms/fists removed.

## S3 pass 4 (owner: "fix the fur even more", 2026-12-04): tried, WORSE, reverted to pass 3
- Tried in `build/mane_v4_teeth_base_shell.py`: (a) a side tooth on every tuft (second wedge) for a notched leaf look: produced thin needle spikes all over the mane (IoU front .70, side .59, back .70); (b) a dark root-colour base shell under the mane: showed as a pale lid on the back; (c) graded tones, longer lower tiers and a x1.5 centre tuft: centre tuft became a spear. With teeth off (flag TEETH) the numbers were still lower than pass 3 (.88/.77/.88 vs .91/.80/.91).
- Restored `build/mane.py` = pass 3 (`mane_v3_wedges.py`). A real notched-leaf shape needs a different construction (a single outline plate with notches, not a convex hull plus extra wedges): not done.

## S3 pass 5: notched leaves (owner: "Build notched leaves", 2026-12-04)
- `build/mane.py`: each tuft is now ONE notched leaf (`notched_leaf`: skin of 3-point rings, alternating wide/narrow, ridge, bowed spine, base sunk into the body), width 1.75 x its root slot, THICK .42. Sawtooth tier layout and ray-cast seating unchanged. Previous: `mane_v3b_before_notched.py`; backup `build_bak_s3_notched/`.
- Result: 139 parts, 5,644 tris (4,911 visible; S3 limit about 12,000, trim to 7,000 in S4). Below the elbows IoU front .92, side .77, back .91.
- Differs: leaves read as a feathery fan (many small notches) next to the sheet's few broad leaf plates; head halo looks like a swept fan, not tiers of leaves lying around the face; back mane still shorter than the sheet's with a stubby V; one tone per leaf; some bare dark torso at the top; scars still tilted flat patches; forearms/fists removed.

## S3 pass 6: broader leaves (owner: "Broader leaves", 2026-12-04)
- `build/mane.py`: fewer, broader notched leaves: back tuft 46 px (was 38), head tiers 7/9/7 tufts (was 9/11/9), leaf width 1.30 x its root slot, only two shallow notches (PROFILE 6 rings), bow .06, lift .28, ridge height .20 x width (flatter plates). Tried and rejected on the way: tuft 54 + width 1.45 + bow .10 + ridge .42 (huge slabs sticking out, side IoU .73); ridge .42 at the middle setting (pyramids). Previous versions `mane_v5_notched_narrow.py`, `mane_v6_broad_pyramids.py`; backup `build_bak_s3_broad/`.
- Result out/s3: 127 parts, 4,870 tris (4,158 visible). Below the elbows IoU front .90, side .80, back .90.
- Differs: leaves still read as angular crystal plates with a hard ridge (the sheet's are soft pointed leaves lying flat on the body in tiers); head halo is a cluster of plates, not tiers around the face; back mane shorter than the sheet's, stubby V; one tone per leaf; some bare dark torso; scars still tilted flat patches; forearms and fists removed.

## S3 pass 7: fur the Gorilla King way (owner: "find out how the fur was made with Gorilla King and do the same", 2026-12-04)
- Learned from `models/gorilla_king/build.js` lines 60-77 (hump core + one skin per tier with zigzag hem + accent locks). `build/mane.py` rewritten: dark hump core (`mane_deep`), 5 back tiers as single sheets (columns [top, mid, hem, mid under, top under], tips alternate with valleys at .42, tip lift 30), V over the hips; head = three sheet arcs around the skull swept back 46 px. Previous version `mane_v7_leaf_tufts.py`; backup `build_bak_s3_gk_sheets/`.
- `build/seat_mane.py` now smooths the ray-cast height field (gaussian 2.0) and derives normals from it (raw normals made 4 of 5 tiers self-intersect).
- Result: 83 parts, 4,002 tris (3,269 visible). Below the elbows IoU front .86, side .78, back .85 (leaf-tuft pass 6 was .90/.80/.90: the new back looks right but the head cap is wider/narrower than the sheet's fan).
- Differs: head mane is a hood-like cap, the sheet has leaf tufts fanning wider than the shoulders with a tall tuft on top; no accent locks (GK fan/flank/drape) yet; one tone per sheet; scars still tilted patches; forearms/fists removed.

## S3 pass 8: thicker and denser (owner: "thicker and denser", 2026-12-04)
- `build/mane.py`: 8 back tiers (tops 192-396, spacing about 26-34) instead of 5, tip spacing 36 (was 46), thicker sheets (top lift 6, mid lift x.8, tip/valley lift 38/20, sink 12), head 4 arcs (5/6/5/6 tips) instead of 3; centre tuft capped above the ground (min(ln*1.25, 507-top)). Top tier first failed (self-intersect) -> start row 192. Previous `mane_v8_gk_sheets.py`; backup `build_bak_s3_dense/`.
- Result: 87 parts, 4,686 tris (3,847 visible). Below the elbows IoU front .90, side .82 (best so far), back .90.
- Differs: tiers are thin pointed spikes, the sheet's are broad rounded leaf shapes; head mane is still a cap; no accent locks; one tone per sheet; scars still tilted patches; forearms/fists removed.

## S3 pass 9 (owner: "idk it looks so weird" -> picked head mane + back mane; "make them connected"; "look uneven and chunkier"), 2026-12-04
- `build/mane.py`: softer/broader tips (TIP_SPACING 54, VALLEY .66), fanned head arcs (3/4/3/4 tips, tall top tuft x1.9, arc 160 deg), centre tuft shorter (min(ln*1.1, 470-top)); CONNECTED: head arcs sweep back per tier (HEAD_SWEEPS 30/52/76/98) so the outer arcs reach the first back tier; UNEVEN: fixed per-tip length pattern (UNEVEN list, deterministic); CHUNKIER: TOP_LIFT 8, tip/valley lift 44/24, sink 14; last back tier moved to row 390 (it self-intersected at 396). Previous `mane_v10_soft_broad.py`, `mane_v9_dense_spiky.py`; backup `build_bak_s3_connected/`.
- Result out/s3/render.png: 87 parts, 4,226 tris (3,413 visible). Review sheet not re-run this round.
- Looks: head cap now flows over the neck into the back mane (connected); back hem uneven and chunky. Still: the head cap is large smooth panels (reads as a hood), top of the back behind the head is a flat grey panel, no accent locks, one tone per sheet, scars tilted patches, forearms/fists removed. Context of the session is nearly full: continue in a fresh session from this file.

## S3 pass 10 (owner: "the head mane and back mane is not connected", "the head mane makes the head look like a sunflower"), 2026-12-04
- Cause of "not connected": back tiers are placed by ray casts from behind (rows), which cannot see the flat roof of the neck and shoulders (s 470-640, rows ~186-215). Fix: `build/seat_mane.py` now also ray-casts from ABOVE (roof grid, key 'roof' in mane_seats.json) and `build/mane.py` has `BRIDGE` tiers (s 484/514/546/578, `bridge_tier`, `roof()`), 91 parts. Self-check: it built with no errors.
- Sunflower: head tufts radiated evenly in a plane. Now `HEAD_DROOP` 1.15 pulls the side tufts down (gravity), top tuft stays up. Previous `mane_v12_bridge_sunflower.py`, `mane_v11_connected_claim.py`, `seat_mane_v1.py`; backup `build_bak_s3_bridge_droop/`.
- Result out/s3/render.png: 91 parts, 4,490 tris (3,640 visible). Looks: head mane drapes round the face like a mane; mane runs head -> back in the side view. Still: top tuft is a very tall cone (TOP_BOOST 1.9), a dark block (shoulder/arm stump top) still shows in the side view between the head mane and the back tiers, so the connection is partial; no accent locks; one tone per sheet; scars tilted patches; forearms/fists removed. Review sheet not re-run.

## S3 pass 11 (owner: "add more fur"), 2026-12-04
- Tried: darker under-layer + wider shoulder/flank coverage + a 5th head arc (`mane_v14_tent_failed.py`): the 5th head arc (sweep 118) became a giant flat tent over the back and 2 back tiers self-intersected -> reverted to pass 10 (`mane_v13_droop.py`).
- Kept: only a darker UNDER-LAYER of back tiers (tops +12, length x.8, tone mane_dark) between the main tiers. Under-layer tiers 20 and 24 fail to build (self-intersecting surface; not visible), the other six build. 97 parts, 4,986 tris (3,970 visible). Backup `build_bak_s3_more_fur/`.
- To fix next: the two failed under-layer tiers, a real way to add fur over the shoulders/flanks (the seat grid only reaches dx +-140 and the shoulder roof needs its own tiers), the dark block that still shows above the shoulders in the side view, the very tall top tuft, accent locks, scars.

## S3 pass 12 (owner: "make the fur layered and gravity exists you know"; before that "too pointy, curve it"), 2026-12-04
- Curving the hem failed twice (scallop hems with 4 columns per tuft, with and without curl: most tiers self-intersected; `mane_v16_scallop_curl_failed.py`, `mane_v17_scallop_nocurl_failed.py`; shallower valleys also failed 3 tiers: `mane_v18_shallow_valley.py`). Restored `mane_v15_underlayer.py` as the base.
- Gravity + layers: `build/mane.py` = v15 with TIP_LIFT 22 / VALLEY_LIFT 12 (hangs, less flare), HEAD_DROOP 1.7 (head tufts hang down), TOP_BOOST 1.0 and head tuft length x(.5+.5|sin a|) (low crown, long hanging sides). Result out/s3/render.png: 99 parts built 97, 5,046 tris (4,057 visible). Head arcs 0 and 2 fail to build (self-intersecting), so only arcs 1, 3 (and the bridge/back tiers) show on the head. Backup `build_bak_s3_gravity/`.
- Looks: crown no longer a cone/sunflower, head fur hangs like long hair, back is layered overlapping tiers. Still: pointy tips (not curved), dark block above the shoulders in the side view, the head arcs 0 and 2 missing, no accent locks, scars tilted patches, forearms/fists removed.

## S3 pass 13 (owner: "too pointy, curve it a little"), 2026-12-05
- Rounded hems WORK now. `build/mane.py`: every tuft has SUB=4 columns (valley, shoulder, crown, shoulder) with hem shape sin(pi u)^POW (POW .35 back, .6 head): a blunt scallop, not a point. Two things made the earlier SUB=4 tries fail: (1) the hem lifted by a different amount per column (tip 22 / valley 12) so neighbouring offset points crossed -> now ONE lift for all columns (LIFTC, mean of tip and valley lift); (2) the hem end sat at full lift -> CURL .5 pulls it back toward the body. VALLEY .60. Bridge tier 3 still failed at every position/length until moved to row 560 / length 60 (then all build).
- Head: with SUB=4 and 3-4 tufts the arcs became a smooth hood, so head arcs got HEAD_N=2 extra tufts (5/6/5/6), HEAD_VALLEY .4, HEAD_POW .6: reads as hanging locks with soft ends. Head arcs 0 and 2 build again.
- Result out/s3/render.png: 99 parts, `errs` empty, 7,258 tris (5,596 visible; S3 limit about 12,000, trim in S4). Backups: `build_bak_s3_roundtips/` (before), `build/mane_v19_rounded_tips.py` (this version). Review sheet not re-run.
- Looks: back tiers have scalloped rounded hems, layered, hanging; head halo is rounded layered locks. Still differs: the back hems are now low waves, less chunky than the old pointed tufts (the side view lost the jagged silhouette), the head arcs still form a big flat slab behind the head in the side view, dark block above the shoulders remains, no accent locks, claw scars tilted flat patches, forearms/fists removed.

## S3 pass 14 (owner: "now the fur looks flat" -> "layer it and lift it a little"), 2026-12-05
- Cause of flat: pass 13 rounded the hems by keeping them low (lift 17, curl .5). Now back tiers lift along ONE shared direction per tier (`tier_dir`, average normal), so parallel offsets cannot cross: HEM_LIFT 30, CURL .7, LAYER_STEP 1.5 (each tier down the back stands off a little more, so the overlaps show). Per-column normal lifts failed most tiers at HEM_LIFT 26+. Under-layer (UNDER_LIFT 17) and neck bridge tiers (BRIDGE_LIFT 17) keep the old low hem: bridge 3 and under-layer 25/27 failed when lifted. Version `build/mane_v20_layered_lift.py`; before: `mane_v19_rounded_tips.py`.
- Result: 99 parts, `errs` empty, 7,258 tris. Back view shows overlapping rounded shingles with shadow lines. Differs: head arcs unchanged (not lifted), side view bumpy at the hips, bridge tiers still low, review sheet not re-run.

## S3 pass 15 (owner: "looks weird, the first version where you got the handoff was better"), 2026-12-05
- Reverted `build/mane.py` to the handoff version (pass 12, gravity settings; copy in `build_bak_s3_roundtips/`). The rounded-hem pass (`mane_v19_rounded_tips.py`) and the lifted layered pass (`mane_v20_layered_lift.py`) are kept as files, not live. Result: back to 99 parts built 97 (head arcs 0 and 2 fail), 5,046 tris, pointy tips as before.
- Lesson: the owner liked pass 12's silhouette; rounding it changed the look too much. Next try, if asked: round ONLY the tips of pass 12 with the smallest change (e.g. cap each tip with a small blunt end), not a new hem profile.

## S3 pass 16 (owner: "lift the tip of the fur"), 2026-12-05
- On the handoff mane only `TIP_LIFT` changed: 22 -> 30 (tips stand further off the body; valley lift 12, lengths, layers and everything else unchanged). 38 built too but read spikier in the side view; 46 broke two more tiers (back4, back24). Before: `build/mane_v21_before_tiplift.py`.
- Result out/s3/render.png: same failures as the handoff (head arcs 0 and 2 self-intersect, not visible), 97 parts, 5,046 tris. Tips are not rounded (still points); they lift off the body more, giving a slightly shaggier hem in the side and back views.

## S3 pass 17 (owner: "the back mane reaches too long, it should reach till where the torso ends"), 2026-12-05
- `build/mane.py`: new constant `MANE_END_ROW = 430` (hips bottom is about row 432 in body.py): every back tier's hem is capped there (`end = min(top + ln, MANE_END_ROW)`), and the old 470 cap on the centre tuft is gone. Nothing else changed (TIP_LIFT 30 stays). Before: `build/mane_v22_before_endcap.py`.
- Result out/s3/render.png: 97 parts, 5,046 tris, same two invisible head-arc failures as before. The side and back views show the fur ending at the bottom of the hips with the legs clear below. The lowest tiers are now short, so their tips are stubbier than the upper ones.

## S3 pass 18 (owner: "it is still reaching his ass"), 2026-12-05
- Pass 17 capped the back mane at row 430 (hips bottom), which still covered the rump. Now `MANE_END_ROW` 392 (waist, above the rump), and a tier that would be shorter than `MIN_TIER` 22 is dropped (the lowest main tier and all lowest under-layer tiers disappear). 372 also built but is higher than needed. Before: `build/mane_v23_before_waistcap.py`.
- Result out/s3/render.png: 4,888 tris, same two invisible head-arc failures. Side and back views: fur ends at the waist, the rump and legs show bare dark body below it. The V over the hips is gone (the old lowest tiers ended in a V).

## S3 pass 19 (owner: "make the cut natural"), 2026-12-05
- The waist cap of pass 18 sliced every tip off at one row (flat cut edge). Now each column has its own end line, `MANE_END_ROW` 398 at the centre rising `EDGE_RISE` 38 toward the sides (power 1.6, a soft V), and a tuft near it is SHRUNK whole (`ln * room / length`, minimum `MIN_LEN` 8) instead of cut, so its tooth shape stays. Tiers shorter than `MIN_TIER` 22 are still dropped. Before: `build/mane_v24_before_taper.py`.
- Result out/s3/render.png: 94 parts, 4,888 tris, same two invisible head-arc failures. Side and back views: the lowest tiers taper to a V of small teeth ending at the waist, rump and legs bare below. Differs: the bottom V is a bit small and stubby next to the upper tiers; the side view still shows a flat dark panel above the shoulders.

## S3 pass 20 (owner: "looks good now, shape the head"; "the face looks good" = head MANE, not the skull), 2026-12-05
- Head arcs 0 and 2 failed because they had 3 tufts; all four arcs now have 5 tufts (`HEAD_TIERS`), so they all build (errs empty). New constants `CROWN_LEN` .55 / `SIDE_LEN` .85 (tuft length at the crown / at the sides, replaces the fixed .5 + .5|sin a|) and `HEAD_DROOP` 1.4 (was 1.7). Before: `build/mane_v25_before_headshape.py`.
- Tried and rejected: crown tuft length 1.0-1.3 (a giant pyramid / vertical wall over the head). Result out/s3/render.png: 5,140 tris, errs empty. Front view: full layered halo around the face, skull clear, locks hanging to the chest.
- Differs from the sheet: the sheet's head mane is a fan of pointed leaf tufts with a tall tuft on top and a beard of locks under the chin; ours is a smooth layered hood without a tall crown leaf, and the side view still shows the vertical arcs as a wall behind the head.

## S3 pass 21 (owner: "head is too squared", circled the dark block behind the face; "not the mane, the actual head, leave the face alone"), 2026-12-05
- Only the dark cranium (`fur_core`, `build_core` in `build/head.py`) changed: it was a 3-slice hull with a boxy section (p .6) and a flat top. Now an egg: ellipsoid of 7 rings (`CORE_CENTRE` (238, 498), `CORE_AXES` (58, 36, 52), `CORE_ROWS`, `CORE_ROUND` 1.0, `CORE_N` 14), domed top and rounded back. Face plates, brow, eyes, nose, teeth, fangs and the mane are untouched. Before: `build/head_v1_before_roundcore.py`.
- Result: 96 parts, errs empty, 5,276 tris. The head close-up (`out/s3/closeup_head.png`) shows a rounded faceted skull behind the face; in the full render most of it is covered by the mane, so the change shows mainly at the front around the face and from the back/top where the mane is open.
- The head mane outline (boxy arch, peaked crown) from pass 20 is a separate item and is not changed.

## S3 pass 22 (owner: "now fix the hands and feets"), 2026-12-05
- Hands: brought the forearms and fists back (they had been removed "for now"). Forearm rows restored to the wrist (row 150); the fist is a rounded bone hull centred on the wrist, with 4 touching knuckle blocks on top (middle two taller), 4 curled finger blocks in front and a thumb across them. First try sat forward of the wrist and floated in the side view, with gapped blocks reading like a castle wall; fixed by centring on the wrist and letting the blocks touch.
- Feet: first try had long breadstick toes; now stubby near-square toes (4 front, 3 hind) with the middle toes tallest, a heel pad right behind, and a slate instep hull joining the leg to the toes. Bevel .55 on all foot and fist blocks.
- Result out/s3/render.png: 120 parts, errs empty, 6,236 tris (S4 budget 7,000). Before: `build/body_v7_before_hands_feet.py`.
- Still differs: the fist reads as flat banded blocks from the front (the sheet's is a rounder clenched fist); the forearm is a straight column, the sheet's leans in toward the head; no claws; hind foot only restyled lightly; head, mane and scars untouched.
