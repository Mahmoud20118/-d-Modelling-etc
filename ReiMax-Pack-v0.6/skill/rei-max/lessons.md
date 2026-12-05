---
type: doc
status: active
tags: [rei-max, lessons, forma, porting, workflow]
relatedTo: [SKILL.md, reference-set.md, CHANGELOG.md]
---

# Lessons from porting the three approved models to Forma (2026-12-03)

Read before starting or changing a build. These come from porting Jungle Spirit, Gorilla King and Hydra. Add new lessons here, merge old ones, keep it short.

## How the approved models are built

1. One recipe: **points measured from the reference sheet** become separate closed solids, each with one flat colour. Convex pieces use `hull`, torsos and limbs use ring `skin` (6 or 8 points per ring), fur, leaves and feathers are layered flat `leaf` blades. Symmetric parts are built as an R and an L copy.
2. **The measured numbers are the quality.** A head built by eye looked rough; the same head from the traced numbers looked right at once. Never type proportions from memory. Get coordinates from a trace of the sheet.
3. **Covering decides the triangle budget.** Gorilla King: 136 parts, 3,972 triangles. Jungle Spirit: 429 parts, 9,436 triangles, because of leaves. Count fur, leaf and feather pieces first; plan the budget around them.

## Forma facts (the new build)

4. Check `forma.inspect('creature')` lists `hull`, `skin`, `leaf` before building. If not, the running forma-mcp is old: restart it (stop the old `forma-mcp.exe` processes; the tool restarts on next use). Source: `%USERPROFILE%\Documents\Forma`, branch `feat/creature-preview-hull` (uncommitted when ported).
5. World frame: **Z up, creature faces -Y, +X is its left in the front view.** Sheet pixels (dx, s, r) map to world with one function: x = dx*0.02, y = (s-640)*0.02, z = (561-r)*0.02.
6. Rotations in a pipe are standard right-handed and apply in order. `rotate(a,0,0) | rotate(0,b,0) | rotate(0,0,g)` equals Rz*Ry*Rx. Place a blade along a direction with its face toward a given vector by deriving those three angles from the basis (see `leafAt` in `models/jungle_spirit/build.js`).
7. `forma_code` keeps no JS helpers between calls: every script carries its own helper block. Keep each paste to one part family; split large models into several scripts (Hydra uses six).
8. Native preview: `forma.export(png,{size:1000,views:['front','side','3q','back']})`; close-up `parts:['head_*']`. Name parts with prefixes (`head_`, `leg_`, `wing_`, `mane_`) so close-ups work. `inspect('tris')` gives the budget. `tools/glb_views.py` is the fallback viewer and also opens approved Blender GLBs for comparison.

## Known quality gaps of the ports (fix when the owner asks)

9. One colour per part loses Blender's light and dark side bands on skins.
10. Native `leaf` has no side notches, curved spine or 3 tones.
11. Some parts could not be one solid (Hydra: 3 head fins, 9 wing bands rebuilt from thin prisms). Join per bone before rigging.
12. Studs work end to end: Forma `studs()` for previews and GLB, flat stud UVs + one tinted tile in Roblox ([style-studs.md](style-studs.md)).

## Process lessons

13. **"0 build errors" does not mean it looks right.** Open the render every time. Reading the Hydra render showed it was the red colour stage while the owner's screenshot was the grey shape stage.
14. **Settle which source is "approved" before porting.** Gorilla King had three candidate scripts; Hydra has `model` and `model_v2` (`model_v2` loads a later rebuild). Match the owner's screenshot, say which source was used, and ask when it is unclear.
15. **New creatures: trace first, then build from the trace.** Hand-measured gridded crops give the outlines (S1); `tools/trace/facet_parts.py` cuts the sheet into its plates with depth levels. On plated creatures those traced plates ARE the armour (`tools/armour/traced_armour.py`, chosen over hand-placed blocks and a brick grid). Stone Lizard taught the rest of the method (all in armour.md): narrow the core by the lift, split merged giant facets, read the skip report, round the front faces, seat detail with the surface readers, trim by growing plates. Hand-placed solids stay for head, spine chain, eyes, claws, spikes.
16. Big ports go well as parallel sessions: give each a template (`models/jungle_spirit/`), the source paths, the owner decisions, and one folder to write in; update the shared docs from their `STATUS.md` afterwards.
17. Tool habits that bit: a write hook may block the first write of a file (state callers, data and the instruction, then retry). **Never run a delete in the same batch as a write**; a blocked write plus a successful delete lost a script once.
18. Save every working script to the skill right after it works. The Forma scene is not saved anywhere else.

## From rebuilding five more creatures (Avalanche Drake, Bloom Elk-Lion, Blizzard Owl-Griffin, Verdant Elk, Ash Phoenix; 2026-12-03)

Each folder in `models/` has a `STATUS.md` with its own "What I learned". Shared points:

19. **Dev loop:** keep helper block and each part family as source files, concatenate, run them with `node models/hydra/run_headless.mjs` (its own forma-mcp, one eval about 13 ms), read the PNG, paste into the real `forma_code` tool only once at the end. Use forward slashes in export paths.
20. **Replay old Blender scripts instead of retyping:** a stub module that records `hull/block/tube/loft` calls turned Blender scripts into exact Forma data (Bloom Elk-Lion). Generalise it; this is the default porting method.
21. **Coverings seated by Blender ray casts have no Forma equivalent.** Five workable answers: analytic cores (ellipse rings), extract seats from the last good GLB, a small JS ray cast with END CAPS on the hit surface, an implicit-surface ray march, or a `surf(s,row)` body-width lookup. Pick one and share it in `tools/forma_helpers.js`.
22. **Triangle costs (this Forma build):** native `leaf` is about 32 triangles (40 with a notch), not 18; a 6 to 8-point hull blade is 8 to 14. Use hull blades for hundreds of scales, feathers or leaves, native `leaf` only for hero pieces. Covering is 60 to 65% of the budget; hidden core skins cost 1,300 to 2,100 more (8 sides instead of 10 saved about 250). Plan the fur budget first, then thin the cores.
23. **Faithful ports reproduce the old faults** (weak heads, boxy torsos, thin leaves, bare cores). After a port run the render check for bare core at chest top, belly, haunch back and leg fronts, and judge head and torso against the sheet by eye. Choose the complete source build, not the newest folder, and treat `build()` as the truth, not the file (unused old tables exist).
24. **The Blender failures of the Verdant Elk were method failures:** depth-map slabs, morphological skeletons and silhouette extrusions failed; hand-measured part-by-part polygons worked. Gridded crops of the sheet (20 px grid, 2x to 6x zoom) gave points to about plus or minus 3 px in minutes: a stage-1 tool for every new sheet (see `models/verdant_elk/sheet_grid.py`).
25. **Body covering WRAPS, it does not hang** (owner correction, Ash Phoenix v2, 2026-12-04): on these sheets plumage and fur are big chunky plates (40 to 55 sheet px) tiling the whole body edge to edge. Build each plate from corners sampled ON the surface (top edge and side corners at the cell size, lifted lower point as the chevron tip, a few px of thickness), in an overlapping brick grid per surface, including end caps the view looks at (rump face, breast). Blades from a root along a direction stick out and read as small hanging fur. Blade facing still decides what you see: pick the face per layer from the view where it should read (front rows face forward, side petals face out, crest shingles face up and back). Example: `models/ash_phoenix_v2/build/covering.py` `chunk()`. **Tuft coat = the DEFAULT for fur, feathers and scales** (owner 2026-12-04: "it covers the whole body and it looks good"; owner 'Fur tuft lab' picture, 2026-12-04; for fur, feathers or scales): many small locks at about 8 tris (`covering.tuft`, 6-point hull: root edge, two side corners, lifted ridge, pointed tip down the flow, buried keel) placed by `coat_points`: evenly spaced dart throwing with a fixed seed, then a gap-fill pass on a fine grid, hidden zones skipped. Half the cost of a plate, so about twice the pieces; start each area half a cell early so left and right coats meet over the spine and throat. Switch: `plumage.COAT_STYLE`. A covering surface must follow the body where it curves under (belly): an upright patch there makes tufts hang like a curtain over a hollow (owner, red circle).
26. **Safety rules when building:** `skin` can self-intersect on narrow rings (guard ring spans or use one hull per strip); parts are variables, so names must be valid and unique (`+30` and `-30` clash: use `p30`/`m30`); a colour change along a length needs one solid per band; judge tones in the Forma render (its lighting is darker than Blender's); eyes: cut a pocket from the skull and check the FRONT render.

## From animating four creatures and shipping them to Roblox (2026-12-04)

27. **Rigid creatures animate well as joint deltas:** each joint is an empty holding its world delta from rest; parts
    weld to it; poses compose in Python (`tools/creature_anim/engine.py`). Lagged copies of one driver give tails,
    necks and wing tips free follow-through; the price is that every lagged chain must finish `lag x segments` before an
    idle ends. One-piece limbs swing and slide (R6-style translation); they cannot touch the body without an elbow cut.
28. **Measure, don't squint:** a probe that prints the distance between two parts at the contact frame settled in one
    run what three picture rounds could not (the gorilla's shoulder sat far behind its chest). Same for Roblox: fit the
    import's axes from a dozen measured parts (rms 0) instead of assuming the importer's convention.

## From the Skull Gorilla body (2026-12-04)

29. **Anatomy comes from measured rings, not shapes picked by eye.** Fixed-radius tubes + ellipsoid blobs gave pill
    limbs (owner: "fix body"; then "find out how the monkey king's anatomy was made"). The Gorilla King recipe: trunk
    = vertical slices (s, top, bottom, half); limb = horizontal rings (row, front, back, inner, outer); see anatomy.md.
    Read every ring off gridded crops; add a final ring that sinks into the foot so there is no gap.
30. **Muscle is a smooth union of ellipsoids, not rings or stuck-on parts** (owner 2026-12-04, after ring displacement
    read as 'invisible rings' / 'a texture' and glued blocks as 'placed parts'). Research recipe: block out primary masses,
    add each muscle as an ellipsoid along its fibre direction, smooth-union (Blender metaballs), keep creases by small gaps,
    then Decimate (planar, then collapse) to the triangle budget. PoC: models/skull_gorilla/build/sdf_body.py. Tune against renders.
31. **Keep the faceted look; apply new methods locally** (owner 2026-12-04: the smooth-union muscle body 'lost the whole point to make it faceted ... I like the old model better'). Muscle research is applied to the named region only (chest/abs) on the existing faceted build; a whole-body method change needs the owner's OK first. Smooth-union (metaball) bodies come out soft, not LEGO-faceted.
32. **Chest/abs recipe that the owner approved:** chest slab + belly patch + mid-tone blend wings, faceted hulls (anatomy.md,
    rules.md 4b). Three other methods were tried and rejected on the Skull Gorilla: ring displacement, glued blocks, smooth union.
33. **Fur that matches the sheet = Gorilla King sheet tiers on ray-cast seats** (owner 2026-12-04/05; replaces the single-wedge, leaf and
    notched-leaf tries, which gave thin shards, crystals or needle spikes). One skin per tier, zigzag or rounded hem, dark hump core, bridge tiers from
    ABOVE over the roof, head arcs that droop, one lift direction per tier, smoothed seats. Self-intersect failures and their fixes: tools/fur/fur.md.
34. **Process: smallest change, best version kept, numbers each round** (owner: "the first version where you got the handoff was better"). Five tries
    in a row regressed (teeth, base shell, tent, scallop, shallow valley): revert on the first drop, ask which part when the owner is vague,
    hand off to a fresh session when the context is full (rules.md 4j).
