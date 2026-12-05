---
type: note
status: active
tags: [rei-max, method, tracing, height-map, detail-budget, training]
relatedTo: [SKILL.md, lessons.md, anatomy.md]
---

# Method notes from the maker of the reference models (owner's friend "Leo", Discord, shared 2026-12-03)

Second-hand advice, paraphrased from screenshots the owner shared. It is what Leo says works for his own pet-generation skill (Python generating Blender code, 3 to 4 minutes per model). Treat it as ideas to test, not as proven for Rei Max. Items marked TEST need a trial before becoming rules.

## The core method

1. **Tracing + height map.** Teach the tool to trace the reference image, then make height projections (3 views) following colour. Colour regions on the sheet become flat plateaus of height (grey levels); the model reads depth from them. His words: reading depth via the reference is "the only reason my skill works". The depth image he showed has stepped plateaus per coloured region, not smooth neural depth. TEST for Rei Max (see caution below).
2. **Python programs make the things you need** (height maps, traces, scripts), not image generation. Use Claude to write the programs.
3. **Orthographic references** (front, side, back, top) are what he mostly needs to get close.
4. **Trace includes curves:** a horn or crest is a traced polyline with control points along its spine (green circles on a red dotted path), which then drives a tube; regions are segmented by colour (a head traced into plateau regions).

## Detail goes only where it is needed

5. "Put detail into areas that need it, strip detail from areas that don't." A maned lion needs a detailed head and tail, not neck or body. A torso with vines needs less detail; an arm with a bracelet puts the detail in the bracelet. Make a short **detail plan** per creature before modeling (focal parts, parts to keep plain). This also controls the triangle budget.
6. His "higher poly" is about 2 to 3k triangles (first trainings made 8 to 10k, then dropped to 3k). Rei Max's budget is the owner's 7,000; the lesson is the habit of stripping detail, not the number.

## Covering and face rules (specify per animal)

7. **Feathers are diamonds; fur is usually triangle lumps.** Duck feathers differ from woolly-mammoth fur: specify the covering style for each creature type. Covering types are the many areas that must be described; that is the real work of training.
8. **Eyes always need depth:** under a brow ridge and above a cheek.
9. Build **anatomy blowouts**: split the model into the parts that would move (all tail segments, chest as belly parts, a brow ridge linked into the head) and build each part, then assemble, like preparing a model for 3D printing or an armature. Our one-closed-solid-per-form rule already points this way.

## Training process he used

10. Send all your own models and have it inspect them first. Then send references and expect poor models. Then keep giving every touch-up until it is semi-good. Then add the tracing and height-map methods. After months it gets closer; now he mass prompts.
11. Save learned data so it is never needed again (his sculpt then low-poly with normal maps was only for generating training data).
12. Review comments that worked were specific and about small parts ("chest as multiple parts for a belly, flames as flat strips instead of pointed peaks, brow ridge not linked into the model, tail not rounded like a flame"). Write corrections that way.
13. He took the logic of Tripo's smart-mesh low-poly workflow as inspiration.

## Cost and rules

14. **Cut costs with Python scripts; the hard part is knowing where to cut.** Build rules, skills and scripts that speed the process up, but he warns against long lists ("90 lists of rules": no, 90 scripts).
15. His self-improving "dream loop" writes rules after problems and auto-updates, by pet type, design and description. **Once the prompt works he stops the auto-update to avoid conflicting rules, then fixes rules by hand.** Rei Max has no auto-updating rules on purpose.
16. A 20 MB vault of the right material beats 100 GB vaults.
17. His generator **combines premade detail scripts** (mostly feather and fur designs) and works out the silhouette itself, then applies details from things that are known to work.

## Caution (from our own experience)

The Verdant Elk's Blender builds failed with depth-map slabs and silhouette extrusion, while hand-measured parts worked (see `lessons.md` item 24). Leo's method uses colour-stepped height levels to place traced parts, not to extrude. When testing it, use the height map only to decide depth and layer order of measured regions, and compare against the sheet by eye after every step.

## Open question the owner may ask Leo

One before-and-after model plus the exact skill instruction he added between them: that would show how specific his rules get.

## Methods shown in the owner's screenshots (added 2026-12-03, to adopt; NOT yet told to the trace session)

18. **Four-column review sheet per view** (an armoured ram example, one row per view: 3q front, side, front, back, 3q back): `drawing` (grey line art of the reference), `model` (render of the built model, same camera), `colour ref` (the coloured reference), and `model outline` (the model's silhouette drawn as a thin red line on top of the grey drawing). The red outline shows at a glance where the model is too wide, narrow, tall or short against the sheet. Adopt this as the stage-review image and as an objective mismatch check (area of the model silhouette outside or inside the drawing's silhouette). Needs: same-camera orthographic renders, silhouette extraction, scale/offset alignment to the drawing.
19. **Reference cut into pieces (a parts map for the AI to learn from):** the picture is NOT a model. It is the reference image (a dragon head) cut into its parts, shown beside the original: each plate is a flat piece with a dark outline between pieces, and the pieces are shaded differently (the shade carries depth). Purpose: teach the AI where each part sits, how deep it is relative to its neighbours (which is in front of which), and how to build it (one solid per piece). So the trace step's main output is this parts map plus the depth shading, produced from the reference, for the AI to read before it builds. (Owner's correction, 2026-12-03.)
20. **Centreline with control points:** a long thin region (a crest, horn or tail) is reduced to a dotted spine path with about 8 green control points; the control points drive a tube or a chain of solids.
21. **Anatomy blowout drawings:** the owner or the tool draws the cut lines on the reference where parts separate (tail segments, belly rings), so each moving segment is its own part, then assembled.

Order to use them: 19 and 20 are stage 1 (trace), 21 is the stage-1 detail plan, 18 is the review image for stages 2 to 4.
