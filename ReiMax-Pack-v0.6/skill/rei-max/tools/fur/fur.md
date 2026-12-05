---
type: doc
status: active
tags: [rei-max, fur, mane, sheets, ray-cast, tool]
relatedTo: [SKILL.md, rules.md, lessons.md]
---
# fur: sheet tiers seated on the real body (Skull Gorilla S3, 2026-12-04/05)

Method (learned from the Gorilla King `build.js` lines 60-77 and the Lure a Pet Vault fur kit, not copied):
1. `seat_surface.py` (run with `python`, needs numpy, scipy, trimesh): ray-casts the exported mane-free body
   GLB from behind (grid by dx and row) and from above (the flat roof of neck and shoulders, grid by dx and s), SMOOTHS the
   height field and takes normals from it. Re-run it after any body change. Raw hit normals make sheets self-intersect.
2. `example_mane_sheets.py` (the live Skull Gorilla `mane.py`): dark hump core, back tiers as ONE skin per tier (5-point
   columns [top, mid, hem, mid under, top under]), tiers overlapping, bridge tiers over the roof, head arcs that droop.
3. What breaks a build (`errs` lists 'self-intersecting surface'): neighbouring columns lifted by different amounts, a hem
   end at full lift (pull it back with CURL), too few tufts on an arc, a tier that starts where the surface folds. Fix
   with ONE lift direction per tier (average normal), the same lift for all columns, a curl on the hem, 5 tufts per arc.
4. Rounded hem: 4 columns per tuft, length `sin(pi u)^POW` (POW .35 back, .6 head), valley .4-.6. Pointed hem: 2 columns.
5. Natural end of the mane: per-column end line (soft V), shrink a tuft whole near it instead of slicing it.
Never ship a build whose `errs` is not empty: a failed tier is a bare patch.
