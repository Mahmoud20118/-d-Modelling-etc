---
type: spec
status: active
tags: [rei-max, hard-rules, owner-rules, limbs, feet, anatomy, fur, lure-a-pet-vault]
relatedTo: [SKILL.md, pre-show-check.md, taste.md, limbs.md, anatomy.md, pet-vault-rules.md]
---

# HARD RULES (owner, 2026-12-04): must be followed on every creature

Owner: "put all of the rules from Lure a Pet Vault inside Rei Max, not the dream loop rules but the other rules, inside
a rules.md, and set the rules as hard rules which basically means you must follow these rules".
Source: Lure a Pet Vault `OWNER_RULES.md` sections 1, 2, 3, 3b, 3c (owner rules of 2026-11-27 to 2026-12-02), copied
whole; the 52 dream-loop rules (section 4) are left out on purpose. Taste rules are in [taste.md](taste.md).

**Every new Rei Max rule is added here** (owner 2026-12-04), in its section, whatever other file also gets it.
**How to apply:** every rule below is checked on every show by LOOKING at the side, front, back and 3/4 back renders
(and close-ups), not only by numbers. A failed rule is fixed before showing; never listed as a known issue.
**Authority:** the owner's current words > this file > every other Rei Max file. The only exception written into
the rules themselves: **the reference wins** where it clearly draws something different (see the end of section 3b);
log the measurement that shows it in the model's STATUS.md. Old tool names from the vault are history: meet each rule
with Rei Max's tools (Forma renders, `--closeup`, `glb_views.py`, the review sheet, gridded crops, `probe.py`).

## 1. Limbs: divided into segments and set at angles
- **Legs:** a 6-sided ridged skin with wide knees and cuffs and pinched joints, sunk into the torso. Hind legs zigzag.
- One 6-sided ridged skin per leg:
  - 7 to 9 rings where wide knees and cuffs alternate with pinched joints, and the ring centres step back and forth;
  - the rows zigzag (hip high, knee forward, ankle back, foot forward);
  - separate upper, lower and pad pieces that overlap at each joint, with the top ring sunk inside the torso.
- Hind legs zigzag: thigh down and back to the hock, then down and forward. Far legs are traced and built on their own.
- Front leg nearly straight. Legs angular and thick, never straight posts: wide knees and cuffs, pinched joints, a clear
  zigzag, sharp ridges.
- **Bent-limb requirement:** never model a limb as one straight post, rod, or stack of collinear blocks. In the neutral
  pose, the species' joints visibly change direction in at least one useful view: shoulder/hip -> upper segment ->
  elbow/knee -> lower segment -> wrist/hock/ankle -> foot. Specify bend direction, joint landmarks, segment lengths and
  how the foot bears weight before building. Use real angular offsets and overlapping joint masses; a seam, colour
  change or decorative band does not count as a bend. Keep planted feet aligned to the ground and the limb
  load-bearing. Avoid identical mirrored stick legs when stance, anatomy or the reference calls for staggered or
  asymmetric placement. Preserve the approved silhouette and species body plan; never force mammal bends onto another
  structure.

## 2. Feet: smaller
- **Size:** feet bigger than the leg were rejected. A paw is only a little wider and longer than the ankle above it,
  even if the picture draws it larger: about 70 wide over a 66 wide ankle, height 0.82 and toe length 0.78 of the
  traced paw. Keep the sheet's paw SHAPE (round, domed toes, claws).
- Three big pale domed toes plus one small shaded inner toe, a thin dark slit between toes, a dark claw at the foot of
  each toe, and a darker heel. Four equal small toes were judged among the worst parts.

## 3. Anatomy ("the anatomy is still lacking")
- **Measure, don't guess.** Read torso and leg edges off the traced side outline every ~20 rows. Hand-typed rings and
  thin spikes gave a body called "straight sticks, nothing like the reference".
- **Torso:** separate chest, waist and hip masses, as bulky and full as the reference: a deep chest, thick shoulders
  and a broad back, widths measured from the front and back views. A thin, lean torso was rejected. Separate masses,
  never one blob.
- **Fur fullness:** dense, overlapping layers cover every area the reference shows furred: neck, shoulders, back,
  flanks, hips, chest and leg tops. No bare body in any view; sparse fur reads as "balding".
- Species-appropriate torso masses (chest, ribcage, waist, hips), never one generic box. For limb-heavy creatures, do a
  **Limb Anatomy & Joint Transition Pass** from shoulder/hip through upper limb, elbow/knee, lower limb, wrist/carpus or
  hock/ankle into the hand, paw, hoof or talons; inspect both the bare anatomy and the assembled model.

## 3b. Naked anatomy build rules (N-1 to N-10)
Checked on the side, front, back and 3/4 back renders of the bare body before any covering.
- **N-1/N-2 Legs are FUSED, grown from a raised mass (latest owner wording):** each leg is ONE skin running from a
  raised shoulder/thigh mass down to the sole, fused into the torso (one surface, no seam, no stuck-on disc). The
  raised mass stands proud of the torso in the front, back and side views (the leg "pops out", like LEGO), and its
  top flows rounded into the body like the round end of a chicken drumstick, never cut off, flat or sliced. Bends
  spread over 3-4 rows; joints are a bulge of the rows, not separate knobs.
- **N-3 Muscles SCULPTED into the surface:** never separate blobs or stuck-on parts. The rings of each limb and the body
  swell and pinch, cross-sections bulge where the muscle is (deltoid, upper arm, forearm, chest, flank, thigh, gaskin,
  rump), with sharp facet ridges and a crease where one muscle meets the next, like an anatomy model. A smooth "normal"
  body fails, and so do glued-on lumps.
- **N-4 Aesthetic, magical physique:** match the reference's heroic proportions (deep chest, strong shoulders, tight
  waist, powerful rounded rump, elegant neck), measured off the reference, never toned down to "realistic normal".
- **N-5 Backside and front get their own pass:** from behind, round full rump with two separate glute masses and a
  parted thigh V; from the front, two pectoral masses and shoulder bulges. Compare each against the reference's back
  and front views.
- **N-6 Joints a little smaller:** knee, hock, wrist and fetlock are only a little wider than the shaft above and
  below: defined, never oversized knobs, not too small either.
- **N-7 The head matches the reference:** skull shape, brow, muzzle length and taper, cheek planes, eye size and
  placement and ears are compared to the reference head close-up every round (side and front at the same zoom) until
  they read the same. A head that "looks weird" next to the reference fails, whatever the numbers say.
- **N-8 Slim nose bridge:** the muzzle top between the eyes and the nose is small and narrow, never a wide thick block.
- **N-9 Eye sockets, eyes and mouth match the reference:** socket shape and depth, eye size, slope and spacing, and the
  closed mouth line with its lip and jaw shape, measured off the head close-up and compared side and front at the same
  zoom every round.
- **N-10 Intentional facet division:** the surface is split into deliberate flat planes that follow the muscles
  (shoulder, upper arm, forearm, knee diamond, ribcage, flank, thigh, gaskin, rump, neck) and the head's planes (brow
  ridge, forehead diamond, cheek, muzzle top and side, nose, socket), with a sharp ridge where two planes meet. Never a
  smooth skin, never even ring bands, never an even diamond grid (read as random). Trace the sheet's facet lines
  (ridge/valley lines are shape, material lines are only colour) and place the model's planes on them.
- **Reference wins:** every rule in sections 1 to 3c applies by default. Where the approved reference clearly draws
  something different (legs tucked in, a wide nose, big joints...), follow the reference for that part and note the
  measurement that shows the contradiction in the model's STATUS.md.

## 3c. Fur covering
- **F-1 Fewer, chunkier, thicker fur pieces, never bald.** Owner: "the fur needs to be thicker, bigger and less fur
  placed, but that doesn't mean the model will be bald". Use FEWER, BIGGER, THICKER pieces (chunky faceted plates or
  locks with real thickness, not thin strands or many small shards), and still cover every region the reference draws
  furred: overlapping rows close completely, no bare core in any view. Thick where the reference is thick (mane,
  chest, tail).

## 4. Rei Max's own rules (hard, owner 2026-12-04: "put those rules that are not inside rules.md inside rules.md")
Every rule from Rei Max's other files that sections 1-3c do not already hold. The source file keeps the detail; this
list is the must-follow version. Dream-loop rules (R-numbers in pet-vault-rules.md) stay out, as the owner asked.

### 4a. Owner decisions and process (SKILL.md)
- Flat colour per part; flat stud texture, never raised studs; no smooth colour blending; flat shading everywhere.
- Approved reference set: Gorilla King, Hydra, Jungle Spirit only; never the Tiger or the Sabretooth as an example.
- Triangle budget 7,000 after the final pass; build first, trim last (S2/S3 may run to about 12,000; trim once at S4,
  hidden pieces first, then a full coverage check again).
- Fixed stages with an owner review after each; never continue past a stop without the owner's OK. Anatomy and head
  are their own stages, approved before the rest of the body.
- Decide, don't ask: take the sensible default (folder, format, clips, real animation IDs) and say so.
- Abandonment = rejection: a model quit without a verdict is logged "abandoned (rejected)" and never used as an example.
- Measured numbers from the sheet, never proportions from memory; deterministic builds (named constants, fixed seeds).
- Back up `build/` before every round; change only what the owner named; compare before and after.
- After ONE vague "still wrong" or a failed guess, ask the owner to circle the spot (or a 2-4 option question); never
  guess twice. Three failed tries on one fault: change the method on one small part.
- Never claim a render matches the reference without showing the beside-the-picture comparison; say plainly what fails.
- Roblox files always go to `%USERPROFILE%\Documents\RoReiExport` and upload from there, without asking.

### 4b. Anatomy and head (anatomy.md)
- Every readable form is its own closed solid with its own flat tone; never one lofted skin over a whole body
  (a head is about 25 solids).
- Head built back to front: skull with real eye pockets, nose bridge, forehead plate; slanted brow with a dark shadow
  strip; cheek block and ridge, muzzle with stepped pads, nose, thin mouth line; slim jaw, chin plate, seated inner ear.
- Eyes deep, never proud; at most 15% of an eye hidden in any view; nothing (brow, fur, marking) across an eye.
- Jaw long, slim and tapered, closed under the muzzle, reaching almost to the nose; fangs rooted, clipping nothing.
- Each part grows where it would on the real animal (mane from head top and sides, horns from the skull, tail from
  the rump); ask before building an ambiguous shape (beard, tuft, strap).
- The side view is as good as the front (head profile steps: nose, muzzle, brow, forehead).
- Fix posture before covering: back slope, hip height, leg bends, head height against the side view.
- No level closed rings on legs (they read as bracelets); leg top about twice the ankle.
- Armour and ornaments: slanted, tapering to points, open runs not closed rings; pointed V cuffs; gems in framed
  holders; straps and vines never cover gems or runes; keep their count, thickness, tilt and seating.
- Build the back from the back view, top and underside from theirs; mark guessed views GUESSED; where views disagree,
  follow the majority and say so.

- **Anatomy = measured ring stations (learned from the Gorilla King, owner 2026-12-04: "find out how the monkey king's
  anatomy was made and use that, don't copy paste").** The trunk is three masses (chest, waist, hips), each ONE skin
  through vertical slices `(s, top row, bottom row, half width)`: back and belly lines from the side view, width from
  the front view, ring = 8-point barrel (narrow top, full flanks, narrower belly). Each limb is ONE skin through
  horizontal rings, one every ~25 rows, each ring its own measured rectangle `(row, front, back, inner, outer)`
  (front/back = side-view columns, inner/outer = front-view dx), chamfered; pinches, bulges and zigzag live in the
  numbers. NEVER fixed-radius tubes or ellipsoid blobs for limbs (pill shapes, rejected). Last leg ring sinks into
  the foot; muscle = extra overlapping masses in their own tone. Tools: `common.trunk_ring`, `limb_ring`, `skin_rings`.

- **Chest, abs and muscle masses: slab + patch + blend wings, faceted (owner 2026-12-04: "this is already way better, save this
  method into Rei Max, blend it a little on the side").** Do NOT sculpt muscle with displaced rings (read as 'invisible
  rings' / 'a texture'), stuck-on boxes ('placed parts'), or a smooth-union body (lost the faceted look). Build it the
  Gorilla King way: plain trunk masses (chest/waist/hips skins), plus (1) a raised CHEST SLAB hull (pec plate, lighter
  tone, front ~12 px proud, rooted 30+ px inside), (2) a BELLY PATCH hull (the abs, lighter tone), (3) lower mid-tone
  BLEND WINGS hulls that carry the slab and patch down onto the flanks (stepped transition, no cliff edge), all mirrored
  and chiselled. Keep the sculpt local to the named region; a whole-body method change needs the owner's OK first.
  Code: models/skull_gorilla/build/body.py (CHEST_SLAB, CHEST_WRAP, BELLY_PATCH, BELLY_WRAP, hullp).

### 4c. Limbs (limbs.md)
- Joint Transition pass: map the load path as constants before building; each segment its own mass and taper; the foot
  grows out of the lower leg (never a shoe block); the limb top sinks into the torso; upper and lower pieces overlap
  at every pivot (no gap, no knife-edge contact).
- Use the species' own bends; fore and hind limbs look clearly different; body mass sits over the feet.
- Check the bare limb close-up and the finished silhouette (front, side, 3q, game distance): a segmented limb that
  still reads as a post fails.
- Bird leg: thigh -> hidden knee -> hock (the visible backward "knee") -> tarsus slanting down and forward -> toes,
  one connected chain; talons splay and grip. Bird wing: a shoulder-to-wrist bone carrying layered flight feathers.
- Dog/cat: shoulder -> upper arm -> elbow -> forearm -> carpus -> paw; hip -> thigh -> stifle -> lower leg ->
  rear-pointing hock -> metatarsus -> paw. Horse: carpus a deliberate change of plane, angled hock, hoof grows from
  the leg. Serpentine dragon: the body curve never turns legs into stilts. Tentacles and fins are not jointed limbs.
- Review order: silhouette, segment lengths, joints and attachment; then armour, feathers, fur; claws and gems last.

### 4d. Birds, wings, feathers (pet-vault-rules.md, owner items)
- The wing swells like a diamond in section: thickest along the arm, thin at the tips; rows on both faces.
- Folded wings are angled (lean out at the bottom, tip swept up and back, curved top edge), join the body at the
  shoulder with no daylight, and fan in layers: never upright slabs, never a wall, never static hair.
- Feather = diamond-section blade: ridge on both faces, widest at 55-65% of the length, pointed tip, 25-35% as thick as
  wide; two-tone halves meet on the ridge.
- Bird toes: separate tapered segments with gaps, a big hooked talon curving to the floor; feet thick and rounded,
  never flat wedges; a cuff overlaps the foot top. Beak closed, no tongue; lower beak overlaps the upper and roots in
  the skull. Eyes sized and spaced like the sheet (not on the skull sides); brow and sockets move with the eye.
- Spend triangles on face and signature parts, never cut eyes or beak.

### 4e. Covering (pre-show-check Never again, anatomy.md)
- Covering wraps the body edge to edge (plates or the tuft coat), never small blades hanging off it; one style per
  surface. Where the body faces down (belly, thigh fronts) tufts are short and flat and the surface curves under.
- No bare body anywhere: check the covering alone and the full model from front, side, 3q, back, top, 3q back and from
  below (between and under the wings, belly, between the legs, rump and tail root, neck to chest).
- Skipped "hidden" zones are re-checked after any pose change; left and right coats meet over the spine and throat.
- Not so flat it reads as skin, not so long it reads as a beard (judge the side view).

- **Mane / fur: sawtooth tiers of FAT WEDGES seated on the real body (owner 2026-12-04: "make the hair chunky", "in Lure a Pet Vault
  there might be some stuff that will help"; the vault rule: fur was rejected twice, as thin shards and as melted lumps).**
  One tier = ONE solid sawtooth: n+1 root points along a path on the body surface (shared by neighbours, so no gaps) and n
  tips; each tuft is a short, wide wedge with wide shoulders, a raised ridge on the outside (about .3 of its width) and a
  buried pole inside the body. Tiers are staggered half a tuft and half overlapped (length about 2 x tier spacing), 6-9
  tufts per tier (few and fat), tones graded by row so the tiers read from behind too. Seat the roots by RAY CAST on the exported
  body (`build/seat_mane.py` -> `mane_seats.json`; re-run it whenever the body changes). Never a thin kit leaf or a hand-placed shard.

- **Mane as zigzag-hem SHEETS, the Gorilla King way (owner 2026-12-04: "find out how the fur was made with Gorilla King and do the same").**
  Learned from `models/gorilla_king/build.js` lines 60-77: a dark hump core under the fur; each TIER is ONE lofted skin across the body
  whose columns are 5-point cross-sections [top, mid, hem, mid under, top under]; the hem rows alternate long (tip) and short (valley), so
  one sheet has a pointed zigzag hem; 4-5 tiers overlap, alternating a light and a mid tone, ending in a V; a few big locks fan out as
  accents. Seat the columns on the real body (`seat_mane.py`: ray cast, then SMOOTH the height field and take normals from the smoothed
  field, or the sheets self-intersect). Supersedes the single-tuft wedge/leaf builds for the back; those stay as fallback references.

- **Mane tuning and ambiguous part words (owner 2026-12-05, Skull Gorilla S3; lessons 36-40).**
  - One change at a time on the mane; keep a numbered backup of each state. If the owner says a version "looks flat" or "was better", revert to the last approved one and redo only the narrow ask. Never round all hems to fix pointy tips: cap the tips or raise the tip lift.
  - Sheet tiers lift along ONE shared direction per tier (per-column normals cross and self-intersect). Head arcs use 4+ tufts (3 fails). Mane ends where the reference's torso ends (soft-V end line, tufts shrink, never sliced).
  - When a word like "head", "hands" or "feet" could mean the covering or the solid part, say which in one line or show a labelled close-up before building. "Shape the head" meant the cranium under the mane, not the mane or the face. Leave named-off parts (the face) strictly alone.
  - Hands and feet: fist centred over the wrist, blocks touching with bevel .55, toes near-square and stubby, middle toes tallest, instep joins leg to toes; check the SIDE view for floating parts before showing.

### 4f. Colour, studs, taste ([style-studs.md](style-studs.md), [taste.md](taste.md))
- Colours sampled from the reference and lifted for Forma's darker light (about 1/0.7); glow only on eyes and gems.
- Same stud size across the model (0.2 world units); in Roblox, stud UVs plus one tinted tile on every part, colours
  restored after import.
- Every taste rule in taste.md is hard: mood (mythical, fierce-but-kinda-cute), closed mouths, no scars, eyes with
  pupils (unless the model's STATUS records an owner exception), recessed glow, no props, nothing poking through,
  nothing floating, no holes.

### 4g. Animation and Roblox ([animate.md](animate.md))
- Load the rei-animation skill before authoring; Blender only headless.
- Wings bend at shoulder, elbow and wrist; downstroke faster than recovery; tips lag. Never one flat panel.
- Idle + at least 2 variations + walk; every idle starts and ends at rest with zero speed; fix every engine FAIL.
- Every repeated feature (heads, necks, streamers) moves on its own timing with a visible range.
- Touching gestures are measured with `probe.py`; free limbs never dip below the ground; the creature fills the frame.
- Roblox: colours restored, studs visible, facing -Z, on the ground, every Animator playing in a play-test, real
  animation IDs saved in `RoReiExport/roblox_ids.json`.

### 4h. Pet benchmarks (measured on 60 Steal-an-Egg pets, [pet-study/RULES.md](pet-study/RULES.md), 2026-12-04)
Numbers in brackets are pet ids in [pet-study/REPORT.md](pet-study/REPORT.md); taste.md and the rules above win on conflict.
- Pick a triangle tier at planning: simple 500-1,800 (Snowy Owl [51], Sabertooth [40]), medium 2,000-5,000 (Orca [37],
  Bluejay [18], Rhino [55]), complex 5,000-7,000 (Yeti [64], Gargoyle [21]); 7,000 stays the cap. Only multi-head or
  full-coat pets passed 10,000 (Cerberus [12], King Mammoth [29]): under the cap, fewer bigger tufts.
- The head gets 20-40% of the triangles (Cosmic Gorilla 22% [14], Scorpion 27% [41], Orca 37% [37], Yeti 43% [64]).
- Head size in the side view: fierce beast about 20-25% of body length and 35-50% of height, head top at or just below
  the back line, pushed forward (Oni Tiger [36], Sabertooth, Stormclaw Wolf [49], Rhino); horse, giraffe, dragon: smaller
  head held at the top of the silhouette (Skeleton Horse [50], Volt Giraffe [63], Ice Dragon [24]); bird head about
  35-40% of height (Bluejay); biped head about 15-20% of height, a third or less of shoulder width (Gargoyle, Maple
  Gorilla [59]).
- Fierce face: brow shelf, slanted eyes on the front planes either side of the nose bridge, both visible from the front,
  eye its own coloured part; fangs as rooted parts; horns from the top-back of the skull (Oni Tiger, Gargoyle, Rhino,
  Volt Giraffe, Flaming Bull [19]).
- Every joint sinks a third to a half of the limb's thickness (Cosmic Gorilla, Yeti, Bronto [11]); all feet on one
  ground line; nothing floats (51 of 52 pets).
- Gray-shape box ratios (height:length, width:length): quadruped about 0.64 and 0.47; winged wider than long (about
  1.2); aquatic about 0.48 and 0.52; check against the sheet and say why when off (medians of 18, 9 and 10 pets).
- Markings, stripes and belly patches are thin overlay parts following the body surface, each its own colour slot
  (Oni Tiger, Volt Giraffe, Tideler [04]); keep 3-4 light-to-dark steps so a one-colour recolour still reads
  (Golden Sunlion [23], Golden Mammoth [26]).

### 4i. Plate armour and owner-corrections from the Stone Lizard (owner 2026-12-04)
- **Armour = the sheet's traced plates** on a dark core, built with `tools/armour/traced_armour.py` per
  [tools/armour/armour.md](tools/armour/armour.md), wherever the sheet draws plates or armour. Never an even brick grid
  and never a few big hand-placed blocks instead (both rejected; owner: "this one was better, make the armor like this").
- A spine of plates is ONE connected chain of wide links that overlap their neighbours, each with its accent panel on
  the top face and the side windows the sheet draws; never separate thin fins. The tail continues the body as plain
  stacked links shrinking to the tip; nothing stuck on the outside of the curl.
- The head is connected: skull runs back into the neck, crest pieces root deep in the skull; no gap in the side view.
- When the owner says an earlier version was better, rebuild from THAT version's files (keep a backup per round) and
  change only what they named; do not stack a new redesign on top.
- At session start, and again whenever the owner says "reread rei max", reread SKILL.md and every file it names as
  must-read (rules.md, taste.md): the skill can change during a session.

- **Armour seams are hairline** (owner 2026-12-04): the core barely shows between plates (traced_armour SEAM .03).
  No bare core anywhere: a merged giant facet is split into plate-sized pieces, never built as one flat slab.
- **The tail grows out of the torso:** the torso ends over the hind leg and tapers into a thick tail root; never a
  torso stretched to fill the outline with a stub tail stuck on the end.
- **Core narrowed by the plate lift from the start:** build the dark core about the average plate lift narrower than
  the sheet (Stone Lizard: torso -16, legs -12 sheet px), so the armoured outline lands on the sheet (width ratio
  within about 1.05). Owner had to ask "narrow the body" when the armour came out 13% wide.
- **Read the armour report every build:** traced_armour prints `armour <view>: N built, skipped ...`. Mark zones
  that other parts cover on purpose with `ta.ZONE` (head, spine, tail, open gaps); every remaining NO SURFACE plate is
  a hole: fix it or name it before showing ("the non armoured body is leaking through" came from silent skips).
- **No flat fronts:** front and back plates sit on a rounded face (barrel: sweeping back toward the shoulders, the jaw
  and the belly) over a core pushed a little inside; raise them (`lift_k`) when the sheet's chest plates stand proud.
- **Mouth from the sheet's mouth crop:** compare side and front at the same zoom; the sheet's tooth size and count
  (chunky, upper and lower rows interlocking), lip gap and jaw thickness; needle teeth over a thin jaw failed.
- **Detail is measured per view:** bolts, studs and gems are read off every view that draws them (the front and back
  draw their own) and seated on the armour's outer face (`side_surface`, `view_surface`), never on core numbers.
- **S4 trim never removes coverage:** trim plates with `reduce` (grow, never shrink; spike guard on), fewer ring
  sides on hidden blocks, no invisible bevels; compare the top and underneath views before and after the trim.

### 4j. Skull Gorilla S3 and process (owner 2026-12-04/05, each cost review rounds)
- **One change per round, keep the best.** When the owner likes a version ("the first version where you got the handoff was better"),
  that file is the base: change ONE constant at a time, never stack redesigns, keep the liked version as `*_best` and revert
  at once if the owner or the numbers say worse (the teeth, base shell, tent and scallop tries all regressed).
- **Numbers every round, before showing:** the build output `errs` must be empty (a failed part is a bare patch) and the review
  sheet IoU may not drop more than .03 against the best version; otherwise revert and say so. When parts were removed from
  the model (arms), crop the reference below them with `cut: ["top"]` or the scale mismatch gives a false score.
- **Gravity and layers on covering:** fur hangs (crown low, sides long, head tufts droop; radial petals around the face read as a
  sunflower), tiers overlap as clear layers, the head mane and back mane must connect (check the side view for a dark
  gap; flat roofs need rays from above). The back mane ends where the torso ends, with a natural soft-V end (per-column end
  line, shrink tufts whole), never one flat cut and never down over the rump.
- **Words that name two parts get a question.** "Head", "face", "hair" can mean skull, face plates, mane or the dark cranium
  (owner: "not the mane, the actual head, leave the face alone"). Before building, ask which, with a labelled picture or 2-4
  options, and write the answer in STATUS.
- **Use the Lure a Pet Vault before a covering stage** (`Downloads\Lure a Pet Vault.zip`, read only, never run its code): fur and
  feet notes in `Leo/Workflow/Feet and fur.md`, `Traced Pets Kit/skill/traced-pets/SKILL.md`, examples `hp_*.py`. The owner had to
  point to it ("there might be some stuff that will help").
- **Part sheets:** when the owner proposes per-part reference sheets, use `tools/part_refs/` or give them the GPT prompt
  (`gpt-part-sheets-prompt.md`); do not spend rounds cutting by hand.
- **Hand off before the context runs out.** When the session context shows DEPLETED or CRITICAL, write STATUS and start a fresh
  session with a full brief (`start_session`) instead of running more render rounds in a full session.
- **Blender and helper scripts get absolute output paths** (a relative path wrote renders into `C:\out\sdf`); stray folders are
  reported, deleting them is the owner's call.
- **A decision the owner made stays made.** Parts the owner removed "for now" (forearms and fists) come back only when the
  owner asks for them (they did, in pass 22); a helper's later turns follow the owner's newest message, so check its STATUS
  entries, not only the report of its last turn.
