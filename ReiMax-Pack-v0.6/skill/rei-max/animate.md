---
type: doc
status: active
tags: [rei-max, animation, rigging, roblox-export, creature-anim]
relatedTo: [SKILL.md, pre-show-check.md, lessons.md, tools/creature_anim]
---

# S5 Animate and S6 Roblox (owner workflow, 2026-12-04)

Load the **rei-animation** skill first (owner: "use REI animation"); its creature rules decide the motion. Blender runs
headless only (`-b --factory-startup`, no window; owner's laptop has little memory). Modeling stays in Forma.

## S5 Animate (stop for the owner's review)

1. **Rig spec** `models/<Name>/anim/spec.py` for `tools/creature_anim/engine.py` (examples: `gorilla_king`,
   `jungle_spirit`, `hydra`): `JOINTS` (name, parent, pivot; pivots from geometry with `g.end`, `g.nearest_mid`),
   `assign(name, centre)` part -> joint, `LEGS` (one-piece limbs aim + slide; two-piece use 2-bone IK; `elbow`+`pole`
   for reaching), `CHAINS` (tails, necks, wing segments: lagged copies of a driver channel), `SPLITS` to cut a
   one-piece limb at an elbow when a gesture needs one. The animation-time cut never touches the model file.
2. **Clips** in the spec (`curves.Clip`: PCHIP keys per channel `<joint>_rx|ry|rz|tx|ty|tz`; a `Gait` for walks).
   Default set: `idle` + 2 variations + `walk`. Behave like the real animal: name the reference animal and its
   behaviours in the spec docstring (gorilla knuckle-walk and chest beat, elk graze and antler toss, monitor-lizard
   walk with an S-curve spine, snake-like necks).
3. **Craft rules** (each one an owner correction):
   - wings bend at shoulder -> elbow -> wrist, the downstroke is faster than the recovery, tips lag; never one flat panel;
   - every idle starts and ends on the shared rest pose with zero speed, so idles chain in any order; lagged chains
     finish their keys `lag x segments` early or the seam opens;
   - repeated features (heads, streamers) each get their own timing and a visible range (heads up to about 30 deg);
   - one-piece limbs that must touch the body need an elbow (`SPLITS`) and usually a shoulder slide (`_sx/_sy/_sz`).
4. **Check, then render:** `engine.py ... check` renders 2 to 4 frames per clip (3/4 + side) and prints seam, rest and
   floor results; a line with **FAIL** must be fixed first. Contact gestures: measure with
   `tools/creature_anim/probe.py` (distance, height) instead of guessing from pictures. Then `full` and
   `tools/creature_anim/finish.py` (30 fps GIFs with 33/34 ms frames, half speed, idle chain, one GLB with every clip).
5. Show the owner: each clip's GIF, the idle chain, the walk from the side. **STOP.**

## S6 Roblox (owner standing rule: files in `%USERPROFILE%\Documents\RoReiExport`, upload from there, do not ask)

Load the Roblox skills (`list_roblox_skills`, `rbx-import-asset`). Real animation IDs are the default.
1. `tools/creature_anim/roblox_export.py` (Blender): GLB with parts named `<joint>__<rrggbb>__<part>` (the importer
   drops plain colours and wraps each part in a Model named after the node), stud texture per
   [style-studs.md](style-studs.md), no images; split into files of 450 parts (787 failed with "Unknown Error"); baked 30 fps joint deltas JSON.
2. Upload each GLB (Model); insert; turn to face -Z (models arrive at a random angle);
   stand on the ground; read ~12 part positions.
3. `tools/creature_anim/roblox_clips.py <model> <measured.json>` fits the axis turn (exact, rms 0) and writes one
   KeyframeSequence `.rbxmx` per clip; upload each as an **Animation** asset (Open Cloud accepts them).
4. `tools/creature_anim/roblox_rig.luau` (+ pivots from `<model>_rig.json`): RootPart, `J_<joint>` parts on Motor6Ds,
   welds, colour from the name, the stud texture (style-studs.md), AnimationController,
   `Animations` folder with the IDs. Scale with `Model:ScaleTo` (the Animator scales the motion too: measured 4.00x).
5. Play-test: every creature's Animator has a playing track and moving joints; screenshot. IDs go in
   `RoReiExport/roblox_ids.json`. **STOP.**
