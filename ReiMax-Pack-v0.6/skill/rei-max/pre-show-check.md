---
type: doc
status: active
tags: [rei-max, review, checklist, stop-points]
relatedTo: [SKILL.md, anatomy.md]
---

# Pre-show check and review protocol

Run this before showing the owner anything. It is a list of things the owner can see. Passing it says the model is sound, not that it looks right; only the owner's verdict counts.

## Checklist

- [ ] **Every HARD RULE in [rules.md](rules.md) passes** (limbs, feet, anatomy, N-1 to N-10, F-1), checked by looking at the side, front, back and 3/4 back renders; a failure is fixed before showing, never listed as a known issue.

- [ ] Side view is as good as the front view (head profile steps visible).
- [ ] Head is built from separate toned solids; eyes deep, at most 15% hidden in any view.
- [ ] Long, slim, tapered jaw closed under the muzzle; fangs rooted.
- [ ] Nothing hangs from the wrong place (mane, horns, tail grow from where they would).
- [ ] Fur or feather layers are uneven, rooted, and cover every view including the back; no bare core.
- [ ] Legs are thick, zigzag and ridged, not posts; paws are small. Each limb visibly bends at its own joints, sinks into the body and overlaps at every pivot ([limbs.md](limbs.md)).
- [ ] Torso is as bulky as the reference.
- [ ] Ornaments keep their count and their thickness, tilt and seating.
- [ ] Covered regions of the reference were built as layered solids, not a smooth skin.
- [ ] Flat colour per part, flat stud texture, flat shading, glow on eyes and gems only.
- [ ] Taste per [taste.md](taste.md): closed mouth (teeth only), no scars, pupils (unless the model's STATUS says otherwise), recessed glow, no props, nothing poking through.
- [ ] Triangles: S2/S3 up to about 12,000 is fine (build first, trim last); at S4, 7,000 or fewer after hidden-face removal, followed by a fresh full coverage check.
- [ ] The review image uses the same camera for the reference and the model.

## Never again: owner corrections on Ash Phoenix v2 (2026-12-04)

Each one cost the owner a review round. Check every item on every show; a failed item is fixed before showing,
never listed as a "known issue". Fast pictures: `forma_kit.py ... --closeup PREFIX` (about 11 s for everything).

**Covering (fur, feathers, scales)**
- [ ] Big shapes, wrapping the body: covering hugs the surface edge to edge (plates or the tuft coat in
  lessons.md 25), never small blades hanging off it. One style per surface; no plate band left among tufts.
- [ ] **No bare body anywhere.** Render the covering alone (`--closeup plumage_`) AND the full model from front,
  side, 3q, back, top, 3q_back (Forma) and `glb_views.py --views under` (Forma has no view from below): any smooth core visible in the full render is a
  fail. Check between the wings, under the wings, belly, between the legs, rump and tail root, neck-to-chest.
- [ ] Skipped "hidden" zones are re-checked after ANY pose change (the leaned wing exposed the under-wing skip).
- [ ] Left and right coats meet over the spine and throat (start each area half a cell early).
- [ ] Nothing dangles below the silhouette: where the body faces down (belly, thigh fronts) tufts are short and
  flat, and the covering surface curves under with the body; an upright patch there hangs like a curtain.
- [ ] Not so flat it reads as skin, not so long it reads as a beard: judge the side view.

**Wings**
- [ ] Folded wings are angled, not upright slabs: one shared pose for every wing point (lean out at the bottom,
  tip swept up and back, curved top edge / wrist bone). Check front width stays within about 10% of the sheet.
- [ ] Wing joins the body at the shoulder (a root mass from body to wing), no daylight from top or under view.
- [ ] Feather rows are a layered fan, not a wall (rows not all at one distance from the body) and not static
  hair (fan-out, twist and up-tilt kept small: FAN_OUT about 6, twist under .45). Look at the side and 3q views.

**Legs and feet** (full rules: [limbs.md](limbs.md))
- [ ] Measure the leg from the gridded side crop before building: birds zigzag (thigh forward, hock back,
  tarsus slanting DOWN AND FORWARD). A straight or backward-leaning shin fails. Cuffs sit square to the bone.
- [ ] The foot grows out of the leg: one ankle-to-sole mass whose top sits inside the shin's last ring/cuff.
  A wedge foot with the shin landing on top fails. Toes keep their height (no flat slivers).

**Head**
- [ ] Every head part is attached: the lower beak overlaps the upper beak's edge and roots inside the skull.
  Side close-up of `head_` at full size: no gap, no floating slab.
- [ ] Eyes sized and spaced like the sheet (not set far apart on the skull sides); when an eye moves, its
  brow, lids and socket move with it. Both eyes clearly visible from the front.
- [ ] Head plated like the body, deep almond sockets, shaped hooked beak (parent session corrections).

**Process**
- [ ] Wing inner faces (toward the body) are covered too: check the 3q_back view.
- [ ] Covering surfaces follow the core's real polygon edges, not an ellipse inside it, or the core's corner
  ridges poke through (neck front, back top, thigh sides).
- [ ] Helpers get the fast commands in their brief (`--closeup`, Forma views incl. top and 3q_back) and a time
  limit; check on any helper after 15 minutes and take over if it is stuck on slow tools (one ran an hour).
- [ ] After ONE vague "still wrong" or a failed guess, ask the owner to circle the spot; do not guess a second
  time (the belly took four rounds of guessing, one circle).
- [ ] Triangle budget: the counter treats faces buried inside other solids as hidden, so thinning a hidden core
  can RAISE the visible count. Re-run the count after every trim.

## Never again: animation and Roblox (2026-12-04)

Method and tools: [animate.md](animate.md). Each item cost the owner a round.
- [ ] Loaded the **rei-animation** skill before authoring (owner: "use REI animation").
- [ ] Wings bend in segments (shoulder, elbow, wrist), downstroke faster than recovery, tips lag. One flat panel turning
  at the shoulder fails ("looks really unnatural").
- [ ] Idle + at least 2 variations + walk; every idle starts and ends at rest with zero speed. The engine prints
  **FAIL** for a seam or rest offset over .001 or a foot/hand under the ground: fix every FAIL before showing.
- [ ] Every repeated feature moves on its own: each head, neck and streamer has its own timing and a range you can see
  in the GIF (owner: "each of the dragon's heads needs to move").
- [ ] A gesture that touches something (fist on chest, paw stamp, jaw) is **measured** with `probe.py` at the contact
  frames: gap near 0 at the hit, height where the reference puts it. One picture round at most, then probe.
- [ ] Free limbs (not on IK) never dip below the ground: no forward dip or overshoot while they are free.
- [ ] Framing: the creature fills the GIF (large wingspans shrink it; set CAMS scale).
- [ ] Roblox: colours restored (importer leaves everything grey), studs visible, facing -Z, standing on the ground,
  every Animator playing with moving joints in a play-test; files in `Documents\RoReiExport` without asking.

## Never again: Stone Lizard (2026-12-04)

- [ ] Re-read SKILL.md and rules.md at the start of every stage: they changed mid-session and three hard-rule fails
  (open mouth, no pupils, four equal toes) reached the owner.
- [ ] Plated creature: armour is the traced plates ([tools/armour/armour.md](tools/armour/armour.md)); fail if the
  body shows an even brick grid or bare core between plates wider than the seams (front, side, back, 3q, 3q_back).
- [ ] Spine chain links touch and carry the accent on top (3q and back views); tail is plain stacked links, no boxes
  stuck on the curl (tail close-up, side view).
- [ ] Head joins the neck with no gap and every crest piece roots in the skull (head close-up, side view).
- [ ] Mouth closed with teeth showing (or the sheet's grin when the owner chose it; note it in STATUS); eyes have the sheet's pupil (slit); feet have 3 big toes + 1 small inner toe
  and a darker heel (rules.md 2; front and legs close-ups).
- [ ] Width check on the review sheet: front and back width ratio within about 1.05 (core narrowed by the lift).
- [ ] Armour report read: no NO SURFACE plate outside a marked ZONE (build output, every view); then look at
  front, side, back, 3q and top for bare core, flat slabs and plates hanging into leg gaps.
- [ ] Tail grows out of the hips (side and top views); chest front is rounded, not one flat plane (3q view).
- [ ] Mouth crop of the sheet beside the head close-up at the same zoom: tooth size and count, lip gap, jaw thickness.
- [ ] Detail (bolts) present in every view the colour ref draws it (front, side, back), none floating.
- [ ] After an S4 trim: top and underneath views before and after side by side; no new spikes, no new bare core.

## Never again: Skull Gorilla S3 and process (2026-12-05)

Each item cost the owner rounds. Full rules: rules.md 4j, 4b, 4e. Tools: [tools/fur/fur.md](tools/fur/fur.md), [tools/part_refs/part_refs.md](tools/part_refs/part_refs.md).
- [ ] Build output `errs` is EMPTY and the part count equals the script's (a failed tier is bare body).
- [ ] Review sheet run this round; IoU not more than .03 below the best version; if worse, revert BEFORE showing and say what failed.
- [ ] ONE change since the version the owner last liked (the diff is one constant or one function); the liked version is saved as `*_best`.
- [ ] Muscle: no stacked rings or banding, no stuck-on blocks, faceted look kept (slab + patch + blend wings, rules.md 4b); front, side and 3/4 looked at.
- [ ] Fur: hangs with gravity (crown low, no sunflower), layers visible, side view has no dark gap between head mane and back mane, back mane ends at the torso end with a natural soft end, tips as the owner asked (pointed or rounded).
- [ ] Which part did the owner mean ("head", "face", "hair")? Asked and logged when two parts fit.
- [ ] Parts the owner removed "for now" stay removed until the owner asks for them back; read a helper's STATUS entries, not only its last report.
- [ ] Context bracket DEPLETED/CRITICAL: STATUS written and a fresh session started instead of another round.

## What to show at each stop

- **Trace:** line maps and part maps, plus my list of readings ("is the pale triangle a bib?") as questions.
- **Gray shape:** every view beside the picture, a head close-up, a paw close-up, a wing or arm close-up, and an honest list of what still differs. Mark guessed views.
- **Coverings:** the same sheets plus paw and armour close-ups.
- **Colour and finish:** comparison sheets and what still differs.

Never write "matches the reference" without showing the beside-the-picture comparison. Log the owner's verdict in the model's `STATUS.md`.

## Correction protocol

1. Back up before changing anything.
2. Change only what the owner named.
3. Compare before and after and show both.
4. Three failed tries on the same fault: change the method on one small part instead of retrying.
5. If the owner's feedback is vague ("still wrong") or a fix already failed once, **stop and ask** with a short multiple-choice question (2 to 4 options, each saying what it will look like).
6. If the owner draws on the picture, treat the drawing as measurements and lay it over the render.
7. If the owner quits mid-build without a verdict, record the model as abandoned (rejected).
