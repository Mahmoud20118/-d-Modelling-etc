---
type: doc
status: active
tags: [rei-max, creature-anatomy, limbs, legs, joints]
relatedTo: [anatomy.md, pre-show-check.md, SKILL.md]
---

# Limb rules (from the Rei Creature Vault, owner request 2026-12-04)

Source: `Documents/Rei_Creature_Vault/Research/limb-anatomy-and-voxel-scale.md` (owner-approved lessons, 2026-10-18
and 2026-10-22) and `Anatomy/Legs and paws.md` (already in [anatomy.md](anatomy.md) "Legs and paws"). Ported for Forma
builds. Left out on purpose: the solid-voxel scale benchmark, the Blender voxel-converter notes and gait animation
(rigging and animation are out of scope here). Read at S2 (gray shape) and whenever legs, arms or wings look wrong.
The reference sheet still decides stance and proportions; these rules are construction checks, not permission to
change the design.

## Joint Transition pass (use when limbs look like stacked blocks or do not connect)

1. **Map the load path** before building, in side and front view: shoulder or hip -> upper segment -> elbow or knee
   -> lower segment -> wrist/carpus or hock/ankle -> paw, hoof, hand or talons. Write these points as (dx, s, r)
   constants at the top of the limb script.
2. **Each segment gets its own mass and taper** for the species. A joint changes direction or width for a reason.
   Show the transition into the foot: the foot grows out of the lower leg, it is not a shoe block stuck on.
3. **Connect through the body.** The top of the limb sinks into the torso (shoulder and upper limb read as one
   sloping mass); in the front view the limbs attach through the body, never float beside it.
4. **Overlap at every pivot.** Upper and lower pieces share volume at the joint; no gap, no knife-edge contact.

## Bent-limb silhouette check

- A joint list is not enough: the built limb must **visibly bend**. Straight parallel segments read as posts even
  when the parts meet at a knee. Pick the bend plane and direction from the side view, then build upper and lower
  segments with clear axis changes.
- Use the species' own bends, not one generic bent-leg template. Fore and hind limbs look clearly different.
- The planted foot must still hold the body up: body mass sits over the feet.
- Check the bare limb (close-up of the limb prefix alone) and the finished silhouette in front, side and 3q views,
  at game-camera distance too. A segmented limb that still reads as a straight post FAILS.

## Limb chains by body plan

- **Bird (phoenix, owl-griffin hind legs):** the long visible lower leg is the tarsus, not a mammal calf. The real
  knee sits high and is hidden under the thigh feathers where the sheet shows it; build thigh -> hidden knee ->
  hock (the visible backward "knee") -> tarsus -> toes as one connected chain. Talons splay and grip the ground.
- **Bird wing:** a shoulder-to-wrist bone (leading edge) carries overlapping flight-feather layers: primaries anchored
  at the hand, secondaries overlapping along the arm. Never a thin flat plate.
- **Dog or cat (canid, feline):** foreleg shoulder -> upper arm -> elbow -> forearm -> carpus -> paw; hind leg hip ->
  thigh -> stifle -> lower leg -> rear-pointing hock -> metatarsus -> paw. The hock is its own change of direction;
  never a straight rear bar. Feline: heavy shoulder blade mass, digitigrade stance; keep the sheet's toe count.
- **Horse or unicorn:** shoulder and upper foreleg are one sloping mass; upper and lower limb taper distinctly; the
  carpus is a deliberate change of plane; pastern and hoof stay in line; the hind leg has an angled hock; the hoof
  grows from the leg.
- **Four-legged serpentine dragon:** the body and tail keep their flowing curve, but that curve must not turn the
  legs into stilts: each leg keeps its own shoulder-elbow-wrist or hip-knee-hock-foot bends, claws grounded, spaced
  so the body looks supported.
- **Tentacles and fins are not jointed limbs:** plan their taper, attachment and rays from the views; never apply
  the hoof, paw or hock recipe to them.

## Review order (when the model looks noisy or wrong)

Compare in this order: primary silhouette, segment lengths, joint placement and attachment; then secondary
armour, feathers or fur; then claws and gems last. If the limb reads noisy, make the main pieces bigger and
reduce repeated surface pieces before adding detail. Record mismatches honestly; a clean build is not approval.
