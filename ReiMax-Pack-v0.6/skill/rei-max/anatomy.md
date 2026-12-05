---
type: doc
status: active
tags: [rei-max, creature-anatomy, faceted, head, legs, fur]
relatedTo: [SKILL.md, pre-show-check.md]
---

# Anatomy rules (tool-independent)

Distilled from the approved builds (Gorilla King, Hydra, Jungle Spirit). Load this at the Gray shape stage.

## Core idea

Every readable form is **its own closed solid with its own flat tone**. Never one lofted skin over a whole body. A head is about 25 solids; Hydra is about 414 parts in total. Mirror a half where the creature is symmetric.

## Head (build back to front)

1. Skull with real eye pockets, then nose bridge, forehead plate.
2. Slanted brow with a dark brow-shadow strip, then the eye.
3. Cheek block and cheek ridge, muzzle block with two stepped pads, nose, thin mouth line.
4. Slim jaw and chin plate, ear with a seated inner ear.

- Eyes sit **deep, never proud**. Open the socket outward. At most 15% of an eye may be hidden in any view; if the bridge covers it, narrow the bridge and push the eyes out slightly.
- **Jaw: long, slim, tapered**, closed under the muzzle with a thin mouth line, reaching almost to the nose. Fangs are rooted and clip nothing.
- Each part grows where it would on a real animal: mane from head top and sides, horns or antlers from the skull, tail from the rump. If a shape is ambiguous (beard, tuft, strap), **ask before building it**.
- The **side view must be as good as the front**: head profile steps (nose, muzzle, brow, forehead). Compare a face close-up beside the picture.

## Torso and posture

- Separate chest, waist and hip masses, as **bulky and full as the reference** (deep chest, thick shoulders, broad back). Lean only if the reference is lean.
- Measure widths from the traced front and back outlines about every 20 rows. Never type rings by hand.
- Fix **posture before covering**: back slope, hip height, leg bends, head height against the side view. Do not build the masses as separate blocks (the gorilla "was not crouching").

## Legs and paws

Full limb rules (joint transitions, bent-limb check, chains per body plan): [limbs.md](limbs.md).

- One closed 6-sided ridged skin per leg, 4 to 9 rings, top about twice the ankle. Wide knees and cuffs alternate with pinched joints, ring centres zigzag. Hind leg: thigh down and back to the hock, then down and forward. Top ring sunk into the torso. Far legs are traced and built separately.
- No level closed rings (they read as bracelets).
- **Paws only slightly wider than the ankle.** Three big pale domed toes plus one small shaded inner toe, a dark slit, a dark claw seated in each toe, a darker heel.

## Covering (fur, feathers, leaves, scales)

- Where the reference shows a covering, build **separate layered overlapping solids** in the picture's sizes, directions and overlap order. Smooth only where the picture is smooth (beak, shins, talons, bands).
- Fur and leaves: closed notched three-tone blades (raised midrib, two halves, darker underside; about 18 triangles, 26 for the largest front and back ones), in named layers over a dark core, tips down and back, roots on the real surface, uneven left and right, never as thick as wide, no mirrored copies.
- Fur layer plan: bright front bib, darker layer behind, broad rows down neck and back, crest rows behind the ears, swept side points, chest drape. Tips radiate in tiers, not a smooth hood.
- Feathers fan from the hand, never stacked slats.
- **Coverage check in every view including the back:** no bare core, no "balding". Spend the triangle budget on fur and keep hidden body plain.

## Armour and ornaments

Slanted, tapering to points, open runs not closed rings; vines slant; pointed V cuff; gems seated in framed holders; straps and vines never cover gems or runes. Keep the count **and** thickness, tilt and seating of every ornament.

## Back and unseen views

Build the back from the back view, top and underside from their views; mark any guessed view as GUESSED. Where views disagree, follow the majority of front, top and the clearest profile, and say so.

## Measured ring stations (the Gorilla King method, learned 2026-12-04)

How the approved Gorilla King anatomy is made (`models/gorilla_king/build_body.js`), restated as a method:
1. **Trunk:** chest, waist, hips = three skins. Slices are VERTICAL (one per side-view column): `(s, top, bottom, half)`.
   The side view gives the back line (top) and belly line (bottom), the front/back view the width. 3-5 slices per mass.
2. **Limbs:** one skin per limb through HORIZONTAL rings, one per ~25 rows. Each ring is `(row, front, back, inner,
   outer)`: front/back are side-view columns, inner/outer are front-view dx. Thick thigh, pinched knee, wide cuff, the
   bend of a zigzag leg: all come from the per-row numbers, never from a radius.
3. **Read the numbers off gridded crops** (10 px grid, 3-4x zoom, `build/grid_crop.py`): left edge, right edge, every
   25 rows, for the front view and again for the side view. A raised arm is read the same way, row by row.
4. **Muscle** = extra overlapping masses of another tone on top (shoulder hull, chest slab, belly patch, neck hump).
5. The last ring of a leg sinks into the foot; fists and feet are their own hulls (heel, toes, knuckles).
Skull Gorilla: first attempt used fixed-radius tubes and ellipsoid blobs and read as pills; rebuilding with per-ring
measurements (and an armpit pinch at row 262, elbow bulge at row 212) raised the body to front .86 / side .79 / back .84.

## Chest and abs: slab + patch + blend wings (Skull Gorilla, owner 2026-12-04)

Learned from the Gorilla King (`body_chest slab`, `body_belly patch`) and refined so it blends at the sides:
1. Trunk = plain masses (chest, waist, hips) from vertical slices. No ring displacement, no smooth union.
2. **Chest slab:** one hull per side (mirrored), pec-plate outline from the sheet (6-7 front points + the same points
   pushed back 35 px), front ~12 px proud of the chest, lighter tone. The inner edge meets the sternum at dx ~6.
3. **Belly patch:** one hull per side for the abs, front ~6-10 px proud, same lighter tone, narrowing to a V at the
   pelvis. (Six ab blocks, if the sheet draws them, are cut into this patch later, not stuck on.)
4. **Blend wings:** a second, lower hull per side in a mid tone (`slate_mid`), front only ~3-5 px proud, reaching from the
   slab/patch edge out to the flank and shoulder, so the raised plate steps down in two stages instead of ending in a cliff.
5. Everything is faceted hulls with flat tones; check the front, side and 3/4 renders.
Rejected on this model: displaced ring stacks, glued blocks, metaball smooth-union body (kept in models/skull_gorilla/build/sdf_body*.py as reference).
