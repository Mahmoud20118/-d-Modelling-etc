---
name: rei-max
description: Build low-poly faceted, stud-textured creature models (bosses, pets, mounts) from a multi-view reference sheet using Forma (headless B-rep, no Blender), with owner review at every stage. Use for new creature builds and for improving Rei Max itself.
---

# Rei Max

Status: v0.6 (2026-12-05): charter, stages S1-S6, knowledge files, review tools, Forma ports of eight creatures; Ash Phoenix v2 built through S4 with owner reviews; Ash Phoenix, Gorilla King, Jungle Spirit and Hydra animated (S5) and shipped to Roblox with real animation IDs (S6). A Forma-side trace step for brand-new creatures is still missing. Version and history: see [CHANGELOG.md](CHANGELOG.md).

## Purpose

Make faceted low-poly creatures that match the owner's best work: **Gorilla King, Hydra, Jungle Spirit (Verdant)**. Input is a multi-view reference sheet (with a grid overlay). Output is a model the owner can later import into Roblox Studio. Stud texture is the current style; keep it a single swappable setting so another game style can replace it.

Why this skill exists: the earlier `rei` skill made great models in its first days, then decayed as gates, scripts and "highest priority" rules piled up. Rei Max is the lean restart. `rei-test` (the 29 Nov copy) and the Creature Vault are reference material only, never loaded by default.

## Tools

- **Forma** (`mcp__forma-code-mode__forma_code`): the only modeling and preview tool for now. Build, then export a 4-view PNG in the same call so each look costs one step.
- **Axes in Forma (measured 2026-12-03):** Z is up, the creature faces **-Y**, +X is its right side. The GLB export converts this to Y-up facing +Z, which is what the viewer expects.
- **Forma build needed:** the one with `hull`, `skin`, `leaf`, `studs`, `inspect('tris')` (check: `forma.inspect('creature')` must list them; if not, the running forma-mcp is old and must be restarted).
- **Native preview (use first):** `forma.export('x.png',{size:1000,views:['front','side','3q','back']})` draws all parts in flat colour. Close-up: `parts:['head_*']`. Triangle budget: `forma.inspect('tris')`. Source of truth for a model: `models/<Name>/build.js` (example: `models/jungle_spirit/build.js`, ported from the approved Blender numbers).
- **Fallback review image:** `python -I tools/glb_views.py model.glb out.png --views front,side,back,q` (pure Python, about 10 s for 4 views; flat colour and flat shading; all tiles share one scale). Close-up: `--only head_ --zoom 2.5`. Extra views: `top`, `under`. Name part groups with a prefix (`head_`, `leg_fl_`, `fur_`) so `--only` works. Export GLB with `forma.export(path,{scene:true})`; Forma's own PNG preview is not used (it shows one part).
- **Stage 1 trace (parts map):** `python tools\trace\trace_step.py <image> <outdir>` writes `parts_map_<view>.png` (reference | numbered pieces shaded by depth), `regions.json` and spines; `trace_to_kit.py` turns them into kit-style `(dx, s, r)` tables; see `tools\trace\trace.md`. Then `python tools\trace\part_planner.py` merges the pieces into about 50 labelled parts per view and writes `parts_map_clean_<view>.png` + `plan.json` + `detail_plan.md`: show the clean map to the owner for approval (S1 stop). Build from it with hand-written kit-style scripts using its measured coordinates; the automatic `plan_to_kit.py` build looked worse than by eye (slab mane, plain face), so treat it as a starting skeleton only.
- **Stage-review sheet:** `python tools\review_sheet\review_sheet.py` makes the four-column sheet (grey drawing | model | colour ref | model outline in red over the drawing) with silhouette metrics; see `tools\review_sheet\review_sheet.md`. The picture is the check; the number only says which row to look at.
- **Plate armour (owner's choice 2026-12-04):** creatures drawn with plates or armour get the sheet's own traced plates on a dark core: `tools/trace/facet_parts.py` (S1) then `tools/armour/traced_armour.py`, method and settings in [tools/armour/armour.md](tools/armour/armour.md); example `models/stone_lizard/build/plates.py`. Read its `armour <view>:` skip report every build; `forma_kit` also writes `out/tris.txt` (full per-part triangle report for the S4 trim).
- **Kit-style scripts:** `tools/forma_kit.py` runs a Blender-kit-style Python script (at/hull/skin/shard/leaf/rail/cut/mass/pair) and renders it in Forma (see `tools/forma_kit.md`; example `models/saber_head/saber_head.py`). Use it for NEW creatures; the same script can run in real Blender. **Fast close-ups:** add `--closeup PREFIX` (repeatable, e.g. `--closeup plumage_ --closeup feathers_`) to get `closeup_<prefix>.png` from Forma's own renderer: whole build plus all pictures in about 11 s. Forma views: front, side, back, left, top, 3q, 3q_back (no view from below); use `glb_views.py --views under` only for the underside, and the review sheet once per stage, not per fix (each costs minutes).
- **Modeling: not Blender** (too slow). **Animation (S5) and Roblox export (S6): headless Blender** (owner 2026-12-04; `-b`, no window), tools in `tools/creature_anim/`, method in [animate.md](animate.md).
- **Roblox export (owner standing rule, 2026-12-04):** files for Roblox Studio always go to `%USERPROFILE%\Documents\RoReiExport` (an approved MCP upload folder) and upload from there; do not ask where. Animation rig and clips: `tools/creature_anim/`.
- **Pet benchmarks:** [pet-study/RULES.md](pet-study/RULES.md) (60 Steal-an-Egg pets measured: triangle tiers, head share and size, joints, box ratios, colour slots; evidence and renders in `pet-study/REPORT.md`). Read at planning (S1/S2). `pet-study/scripts/render.py model.obj out --mode kd --noalign` renders any OBJ in flat part colours.
- **REI Fast Generator (`tools/rei-generator/`):** recipe-driven local low-poly creature generator (`run.py`, `modules/`, `details/`) with `tools/faceted-creature-kit/` and `library/catalog.json` (5 heroes + 60 Steal an Egg `.glb` pets in `library/pets/`); see [tools/rei-generator/README.md](tools/rei-generator/README.md).
- **Part sheets and fur tools (2026-12-05):** `tools/part_refs/` (gridded crops and one-sheet-per-part, plus the GPT prompt for part sheets) and `tools/fur/` (ray-cast seats + Gorilla King style sheet tiers; read its fur.md before any covering stage). The **Lure a Pet Vault** (`Downloads\Lure a Pet Vault.zip`, read only) holds fur, feet and eye notes: read them before S3.

## Same results in every session (read first)

The skill's own files are the only source of truth. Account, session, memory and global rules must not change the outcome.

1. **Start of every session:** read this file, the **HARD RULES** in [rules.md](rules.md) (must be followed on every creature; owner 2026-12-04), [lessons.md](lessons.md), the last 5 lines of `CHANGELOG.md`, and only the on-demand files the current stage names. [method-notes.md](method-notes.md) holds second-hand method ideas (tracing, height maps, detail plan) to read before planning a NEW creature. Do not load `rei`, `rei-test` or the Vault unless the owner asks.
2. **If a global rule, memory or old skill disagrees with this file, this file wins.** Say so to the owner instead of silently mixing them.
3. **Everything that matters is written in files here**, never only in chat or memory: rules, stage results, owner approvals, and the build script of every approved model (saved in `models/<Name>/` with its reference sheet and final turnaround).
4. **Resume from files, not recall.** Each model keeps a `models/<Name>/STATUS.md` (current stage, last owner approval, open complaints). A new session continues from that file.
5. **Deterministic builds:** build scripts take their numbers from named constants at the top (sizes, counts, seeds). Do not use random values without a fixed seed, so a rebuild gives the same model.
6. **Record the model and account used** (e.g. "Opus 5.5, account B") in the changelog for any change to this skill, so a quality change can be traced.
7. **One copy only:** `.claude\skills\rei-max`. Copies for Codex or Antigravity are made on request, from this copy, never edited separately.
8. **Switching Claude accounts:** on this PC all accounts read the same `.claude` folder, so they get the same skill. Nothing may live only in one account's memory or settings. If an account runs on another machine, a web session, or a different config folder, it does not have this skill: copy the whole `rei-max` folder there first and say so to the owner. Do not rebuild from memory.

## Shape (do not change without the owner)

1. `SKILL.md` stays **under 120 lines**: purpose, consistency rules, stage list, stop points, the pre-show check. Nothing else.
2. Everything else goes in small on-demand files in this folder (`anatomy.md`, `heads.md`, `fur-feathers.md`, `bad-results.md`, `style-studs.md`, a Forma helper file). Link them; never paste them in here.
3. **Fixed stages, one owner review after each.** Never continue past a stop without the owner's OK. When trusted, the owner will say so and reviews move to the final stage only.
4. **Decide, don't ask:** when a choice has a sensible default (folder, format, real animation IDs, which clips), take it and say so; ask only what only the owner can decide (owner 2026-12-04: 'so I don't have to tell you what to do and where').
5. **Anatomy and head are their own stages**, approved before the rest of the body.
6. **No mandatory ML or trace tooling, no dream loops; the only hard rules are [rules.md](rules.md)** (owner's exception, 2026-12-04). Checks are things the owner can see in a render, written as a checklist.
7. **Reference set:** the three best models, each with its reference sheet, final turnaround and build script, kept as a short list with one line on why it is good.
8. One style file holds the stud texture. Nothing else mentions studs.

## Owner decisions (2026-12-03, settled)

- **Taste** (personality, mouths, eyes, glow, the owner's words and what they mean): [taste.md](taste.md).
- **Colour:** flat colour per part. **Studs:** flat stud texture, not raised squares. No smooth colour blending.
- **Approved set:** Gorilla King, Hydra, Jungle Spirit only. **Not the Tiger, not the Sabretooth.**
- **Torso:** bulky and full for furred or maned creatures; lean only if the reference is lean.
- **Covering default (owner 2026-12-04):** fur, feathers and scales are built as the Ash Phoenix v2 **tuft coat** (dense, evenly spaced locks plus gap-fill that wrap the WHOLE body; copy `covering.tuft`, `coat_points` and the surface functions from `models/ash_phoenix_v2/build/covering.py`, the region setup from `plumage.py`). Big plates only where the sheet clearly draws plates or armour.
- **Triangle budget:** 7,000 after the final pass. **Build first, trim last** (owner 2026-12-04): in S2 and S3 do not trim to fit; work up to about 12,000 so coverage and shape fixes are not slowed by trim-and-recheck rounds. Trim to 7,000 once in S4 (hidden pieces first, then the least visible), then run the full coverage check again (all Forma views + the view from below), since trimming can reopen bare spots.
- **Abandonment = rejection.** If the owner quits a model without a verdict, treat it as disliked and given up. Log it in that model's `STATUS.md` as "abandoned (rejected)", note the last stage reached, and never use it as an approved example.
- **Review:** the owner reviews every stage for now; this changes only when the owner says so.

## Rules for any session that edits Rei Max

- **"Improve the skill"** (or "improve Rei Max", "learn from your mistakes"): always run [improve.md](improve.md); never ask what it means.

- Read this file first. Follow the Shape above.
- **Every new rule goes into [rules.md](rules.md)** as a hard rule (owner 2026-12-04), in the matching section, even when it also goes into another file (pre-show-check, lessons, taste, a topic file).
- **Prune as you add.** For each lesson added, remove or merge an older one. If `SKILL.md` would pass 120 lines, move content to an on-demand file instead.
- Record every owner correction as a dated line in `CHANGELOG.md` with the cause ("X looked wrong because Y"), then turn it into one checklist item if it will recur.
- Do not copy the old skill's stacked "CRITICAL / HIGHEST PRIORITY" sections. At most one short non-negotiables list.
- Test any change on a reference-set creature (e.g. Jungle Spirit sheet) in a fresh session before calling it better.
- Tell the owner plainly when something fails; never claim a render matches the reference without looking at it.

## Stages (stop and wait for the owner's OK after each)

Per model, keep one folder `models/<Name>/` with `refs/` (pictures untouched), `build/` (one script per part family, under about 250 lines each, all numbers as named constants at the top, plus one `model` script that calls them), `out/` (renders, GLB) and `STATUS.md`. Back up `build/` before every round.

- **S1 Trace (no 3D):** centre line, hand outlines per view and per part (far limbs separate, face lines by hand), line types (outline, part edge, raised, sunk, colour-only), one shared coordinate sheet, joint plan. Show line maps and my readings as questions. **STOP.**
- **S2 Gray shape:** torso masses, neck, legs, paws, head (about 25 solids), fur core, armour masses, in the order in [anatomy.md](anatomy.md); legs, arms and wings per [limbs.md](limbs.md). Fix posture first. Show every view beside the picture, close-ups of head and paw, and an honest list of what differs. **STOP.**
- **S3 Coverings:** fur or feather layers, vines, runes, gems, straps. No approved shape changes. **STOP.**
- **S4 Colour and finish:** per [style-studs.md](style-studs.md); final triangle count, hidden-face removal, GLB export and reopen. **STOP.**
- **S5 Animate** (when asked): rig spec, idle + 2 variations + walk, check frames and probes, GIFs; per [animate.md](animate.md). **STOP.**
- **S6 Roblox** (when asked): export to `Documents\RoReiExport`, upload, rig in Studio, real animation IDs, play-test; per [animate.md](animate.md). **STOP.**

Owner rules from the pet vault (wings, feathers, legs, head, attachment, taste): [pet-vault-rules.md](pet-vault-rules.md). Before every show, run [pre-show-check.md](pre-show-check.md), including its **Never again** list (every owner correction so far, as a visible check). Judge against [reference-set.md](reference-set.md). Load other files only when their stage needs them.
