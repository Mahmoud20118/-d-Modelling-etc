---
type: note
status: active
tags: [rei-max, avalanche-drake, forma-port, status]
relatedTo: [rei-max, hydra, gorilla_king]
---

# Avalanche Drake in Forma (2026-12-03)

Stage: 2-3 port (shape and covering together), built from the old Blender numbers. **Not owner-reviewed.** Verdict: none. It reads as the same creature (slate scaled ice drake, cyan horns, five dorsal crystals, folded bat wings, crystal tail club) but it does **not** match the sheet closely; real mismatches are listed below.

## Source used, and why
- **Final source = the top-level `Documents\Creatures\Avalanche Drake\model.py` (29 Nov 18:28) + `shingles.py`**, reference `ref\sheet.png` (copied here as `sheet.png`). It is the only complete, coloured, covered build: `out\final` has 594 parts, 6,548 triangles, GLB and views.
- **Not used:** `dragon_method\model\drake_*.py` (30 Nov, `gray_r4`). It is newer, but it is a grey-stage "Hydra-style" rebuild with hull-spike scales and no colour stage; its own four-view comparison looks further from the sheet than `out\final`. Its coordinates are also a different system (x, d from the hip, h). Also not used: `model_r1.py`, `model_retry1_shards.py`, `model_wave1.py`, `model_v1_backup.py` (older rounds). I found no `HANDOFF.md`/`APPROVED_PROCESS.md` for this creature, so "final" is my judgement from dates and the `out\final` report, not an owner statement.
- `kit.py` meanings used: `block` = symmetric hull from right-hand points, `hull(both=True)` = R and L copies, `loft`/`skin` = ring skin, `tube` = faceted tapered sleeve.

## What is built
Run in order, one `forma_code` call each (01 resets the scene): `build_01_body.js`, `build_02_head.js`, `build_03_wings.js`, `build_04_scales.js`. Each carries its own helper block. `render.png` (front, side, 3q, back) and `head.png` (head close-up) are in this folder.

| Script | Contents | Parts | Triangles |
|---|---|---|---|
| 01 body | torso core, 4 leg cores, tail core, neck ruff core, 4 paws (pad + 4 toes), 12 chest chevrons, belly bands | 49 | ~1,380 |
| 02 head | skull, snout, nose pad, mouth, lower jaw, chin, brows, crest, cheeks, eyes, nostrils, 2 horns (+ inner) | 19 | ~440 |
| 03 wings | 5 dorsal crystals + 5 side blades, tail club (ball + shards), wings (arm, 4 fingers, 8 slabs each side) | 48 | ~970 |
| 04 scales | 502 faceted blades: torso 186, legs 223, tail 45, neck ruff 34, back 8, face 6 | 502 | ~4,016 |

**Total: 618 parts, 6,818 triangles, about 6,386 after hidden-face removal (budget 7,000: OK, about 600 free). 0 build errors.** Flat colour per part (the Blender palette: `sc_*`, `plate`, `core`, `cry_*`, `pale_*`). No studs yet.

## How it was checked, and limits
- All four scripts were run in order through `models\hydra\run_headless.mjs` (same forma-mcp binary and vm wrapper as `forma_code`), 0 errors, and rendered from that run. **They were not pasted through the `forma_code` tool itself** (only `forma.inspect('creature')` was called there: hull, skin, leaf present). The largest script is 15 KB (04), so paste it in a fresh call and watch for a size problem.
- Compared by eye against `sheet.png` (front, side, back, 3q, head) with different cameras. Not pixel-compared. The Blender GLB was not re-rendered.

## Comparison with the reference sheet (real mismatches)
1. **Head is the weakest part.** Source numbers give a short pig-like snout, a flat box skull and small eyes; the sheet has a longer wedge head with a steep nose rise, V-shaped brow, big pale cheek triangles and a frame of face plates. I enlarged cheeks and eyes and added six face-ruff blades; it is still not close. The same weakness is visible in the Blender `out\final` front view.
2. **Posture / silhouette.** Torso is a near-flat box back; the sheet has humped shoulders and a rump sloping into a thick, curved tail. Our tail is a stubby tapered tube with a visible bump where it leaves the torso. Legs read as straight columns, a little long.
3. **Scale covering is more uniform than the sheet.** The sheet shows large overlapping rows with varied tone; ours are small regular blades in two tones per height band. Blender's 280 traced-cell seats and their sampled tones are **not** used (see lessons), so the tone pattern is invented.
4. **Colour is darker and bluer** than the sheet's mid slate-blue with pale tips (Forma preview lighting plus the dark `core` showing between blades).
5. **Wings:** flat triangular slabs, half open, flaring out low; the sheet's wings sit higher on the shoulder, fold closer, and have a scalloped one-piece membrane.
6. **Horns** are thinner than the sheet's thick faceted crystal horns; the big diamond crest plate is small and low.
7. **Chest bib:** pale chevrons exist but are stacked grey slabs placed by an analytic front lookup, not the sheet's crisp V plates.
8. Dorsal crystals, tail club, paws with four toes and the pale belly band are in place and read like the sheet; the club has fewer shards than the sheet's cluster.
9. **No bare core in the four views**, but dark core still shows in small gaps between blades (more at the lower flanks and between the legs).

## Gaps (known)
- One closed solid per readable form holds, except wings (membranes are many 8-triangle slabs) and the scale mass (502 separate blades).
- Scale seats are computed on analytic cores, so changing a core table in 01 means changing the copy in 04 as well (they are duplicated; no shared state between calls).
- Stud texture not applied; no GLB exported; no rig pivots.

## What I learned
- **Pick the complete build, not the newest one.** Two lines existed: top-level `model.py` (29 Nov, coloured, covered) and `dragon_method` (30 Nov, grey only, worse-looking). Newer folder date did not mean better; compare their renders against the sheet before porting.
- **Blender covering used ray casting (BVH) from the sheet views; Forma has none.** That was the one thing that could not be ported literally. It worked to compute seats analytically on the core tables (ellipse rings for torso, ellipses for legs, a circle tube for the tail) and re-use the Blender blade, spacing (27-30 px), 23 px minimum gap and "skip if buried in another core". Rule for the skill: build covering from analytic cores, so every seat is computable without a ray cast; this should become a shared helper (`wrapEllipse`, `blade`) in `tools/forma_helpers.js`.
- **Native `leaf` costs 32 triangles (40 with a notch); a 6-point `hull` blade costs 8.** For hundreds of scales use the hull blade; use `leaf` only where about 100 pieces or fewer are needed. Scales were 60% of the triangle budget here (about 4,000 of 6,800); the hidden core skins cost about 1,300 more and could be made coarser.
- **Faithful numbers are not good numbers.** Torso, legs and paws ported cleanly, but the source head was already weak in Blender and stays weak in Forma. For old models the owner judged mixed, expect to fix the head by eye or re-trace it; do not call it matched.
- **A normal on a tapering loft needs the implicit-gradient form.** My first scale normals had the along-axis tilt in the wrong units (pixels instead of per-radius), which would have made rump blades stand straight out; use the gradient of the ellipse equation (x/hw)^2 + (dy/hh)^2 with hw and hh varying along u.
- **Cheap loop that worked:** keep the helper block and each part family as source files, concatenate them, and run them through `run_headless.mjs` (one eval about 13 ms, 500 evals about 6 s), then read the PNG. No re-pasting between iterations. Do the final real-tool paste only once.
- **Coverage fixes came from reading renders, not from numbers:** the front chest sides, the rump underside and the top of the legs were bare until I opened the back and front views; run the "no bare core in any view" check on every render.
- **Forma's preview lighting is darker than Blender's**, so the same hex tones look navy; tone choices should be judged in the Forma render, not from the hex list.
- **Two coordinate systems live in the same project folder** (`model.py` uses u = side column and v = row + 335; `drake_*.py` uses x, d from the hip, h up). One world function `W(x, u, row)` per script, stated in its header, avoids mixing them.
- **The write hook asks for facts on the first creation of every file** (and the first Bash call, and the first edit): state callers, data and the instruction once per file, then retry; it is not a failure.
