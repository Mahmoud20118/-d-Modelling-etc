---
type: doc
status: active
tags: [blender, python, low-poly, creature, toolkit]
relatedTo: [rei]
---

# Faceted creature kit

Working Blender code for a low-poly armoured creature with square studs: the saber-tooth tiger job of November 2026. Read the [playbook](../../references/faceted-creature-playbook-20261125.md) first. This is a **starting point from one asset** (draft: its last version was not yet owner-approved, and it has not been imported into an engine, rigged or animated). Take shapes and colours from the new asset's own reference.

## Files

| File | Holds |
|---|---|
| `kit.py` | coordinate system, studded materials, hulls, banded skins, boolean union, locks with hooked tips, swept strips, hidden-surface removal |
| `body.py` | torso, neck and tail profiles and stripe bands |
| `legs.py` | legs as front and back edge profiles, faint ridges, stripes, paws |
| `head.py`, `mane.py`, `armour.py` | the tiger's own parts, as examples of each technique |
| `build.py` | assembly, views, triangle limit, mesh report, GLB and .blend export |
| `check.py` | loose parts, fang clipping, hidden-surface comparison, GLB re-import |
| `traced.py` | one solid per traced fur lock (`traced`) or hard-edged armour plate (`relief`) |
| `reference.py` | enlarged gridded crops of the sheet; side-by-side, edge and owner-drawing comparison with an overlap score (system Python) |
| `feature_check.py` | does fur or foliage hide eyes, gems or markings; are covering pieces blades or stones |
| `parts_map.py` | the picture split into flat outlined parts with their colours, the first thing to make from a reference (system Python with OpenCV) |
| `silhouette.py` | the body outline found from the reference picture itself, hidden stretches, flat shape check (system Python with OpenCV) |
| `studio.py` | ready-made cameras, pictures and checks for any creature, one command per stage (system Python with OpenCV) |
| `studio_blender.py` | the Blender half of `studio.py`; not run by hand |
| `test_studio.py`, `studio_fixture.py` | tests for the two files above, on a box creature with planted faults |
| `part_trace.py` | **part-by-part tracing**: enlarged crops, one named outline per piece, and a gate that fails when a traced piece is missing from the `.glb` ([how to](../../references/part-tracing.md)). Since 2026-11-29 outlines are snapped by `facet_trace.py` (job `"snap": false` keeps the old way) |
| `facet_trace.py` | **snug tracing** (Fire Griffin, 2026-11-29): pieces built from the picture's own flat faces, so outlines hug real edges and never cross; unmarked faces traced too (`fill`); line maps as edges (`line_maps`); `layer`/`over` stacking; `surface` covered or smooth (`smooth`). `trace` fails on under 97% coverage, loose or crossing outlines, or a covered piece over 5% of the body ([guide](../../references/creature-part-by-part-build.md#snug-traced-pieces-fire-griffin-2026-11-29)) |
| `traced_pieces.py` | Blender: builds those outlines into closed thin creased pieces, wrapped on the body |
| `test_part_trace.py` | tests for `part_trace.py` and `facet_trace.py` (15: snapping, coverage, covered/smooth, crossing, stacking) |
| `depth.py`, `depth_blender.py` | **depth from the side view** (trial): how far forward each head feature sits in the reference, a gray depth picture, and the same measured on the model ([how to](../../references/depth-from-reference.md)) |
| `test_depth.py` | tests for `depth.py` |
| `kit.leaf`, `kit.on_surface`, `test_leaf.py` | closed 4-triangle diamonds rooted on the real surface, for leaves, feathers and flat pelts, and their test |
| `line_map.py`, `test_line_map.py` | **which lines are shape**: silhouette, part edge, convex ridge, concave valley or colour only, per view ([build guide](../../references/creature-build-guide.md)), and its tests. `--inked` traces the **whole creature** from the picture's own drawn lines, keeps a far leg separate (`behind`) and draws named `parts` with what is still blank in red. Dark sheets: job keys `brighten`, `gold_edges`, `hand_lines`; `--grid` writes an enlarged crop with sheet-pixel ticks |
| `quick.py --pair`, `kit.gray_stage`, `test_quick.py`, `test_gray.py` | the reference box beside a rendered close-up; a gray stage that keeps pale and dark parts apart, without studs or glow; and their tests |
| `measure.py`, `test_measure.py` | **how far the outline is off, in numbers**: parts missing or spilling over, slices too wide or narrow, and a red and blue difference picture; runs inside `studio.py check --ref` (`--parts`, `--skip`) |
| `facet_model.py`, `test_facet_model.py` | trial: one solid per facet from `facets.json`; front faithful, side and back invented |
| `facet_depth.py`, `test_facet_depth.py` | **a tilt for every facet** from a depth model on this PC, placed by the tracing ([how to](../../references/depth-from-reference.md)), and its tests |
| `creature.py` | **start here**: `new` makes a creature folder with a starter model and job files; `check` and `final` run every gate in one command ([quick path](../../references/creature-quick-path.md)) |
| `test_creature.py` | tests for `creature.py` |
| `example_creature.py` | working recipes for torso, legs, paws, head, jaw, eyes, fur, tail and armour ([build guide](../../references/creature-build-guide.md)) |
| `midline.py`, `test_midline.py` | the true mirror centre of the front and back views, in sheet and crop pixels, and its tests |
| `trace_set.py` | **the default first step**: crops, part maps, body silhouette, flat shape, decorations and everything pictures, `trace_points.json` (usage at the top of the file) |

`traced.py`, `reference.py` and `feature_check.py` come from the later Frost Warden wolf and Jungle Spirit builds. They were smoke-tested on this machine on a copy of this folder, and have not yet been used on a new build. The settings file for `reference.py` is described at the top of that script.

## Check and final (studio.py)

Write only the creature. `studio.py` owns the cameras, pictures and mesh checks, so do not write camera code or check scripts. It works with any part names. Give it a `.blend`, or a `.py` file whose `build()` makes the creature in an empty scene, materials and stud UVs included, without rendering or saving. The creature faces -Y with Z up. Only mesh objects count; objects hidden from renders and names starting `floor` or `grid ` are ignored.

During a stage (`<kit>` is this folder):

```powershell
python <kit>\studio.py check creature.py out\check --ref ref\views --keep-clear eye
```

It writes `out\check\sheet.png`: side, front, `q_front` and `q_back`, each beside `ref\views\<view>.png|jpg|webp` when present. Crop each reference tightly to the creature, because the whole reference picture is scaled to the model's height. Add `--colour` for colours.

Once, at the end:

```powershell
python <kit>\studio.py final creature.py out\final --name Creature --close head=skull,jaw --close feet="fore paw,hind paw"
```

It removes hidden surfaces and compares before with after, writes 8 gray views before and after, 8 colour views and 3 pictures per close-up, then saves `Creature.blend` and `Creature.glb` and reopens the `.glb`.

| Option | Meaning |
|---|---|
| `--budget N` | triangle ceiling, default 7000. `check` counts before hidden surfaces are removed, `final` after |
| `--size N` | picture size in pixels, default 800 |
| `--keep-clear NAME` | for parts whose name starts with NAME, report the share hidden in each view and which parts hide it. Repeatable |
| `--close label=name,name` | `final` only: close-ups of parts whose names start with these |

It **fails** (exit code 1) on: over budget, open parts, loose parts (including a floating piece inside a merged part), see-through pixels after trimming (marked in `trim_diff`), a reopened `.glb` with a different triangle count, a close-up whose names match nothing, a missing, blank, black or old picture, an unreadable reference, and a Blender crash or timeout. `report.json` holds the full lists.

Reading the results:
- Covered shares are **not judged**. A part set into the head always shows some share from the head. Read which parts cover it, then look at the picture.
- A side or 3/4 view leaves out the part on the far side of the creature.
- A misspelt `--keep-clear` name prints a warning and does not fail.
- **Check the model before `final`.** The saved `.blend` is trimmed and triangulated, so running `check` on it reports open parts. It also holds the tool's lights and camera instead of the original ones.
- Not covered: the fur blade check (`feature_check.thick_pieces`), teeth clipping the mouth, whether textures survive (materials without one are only listed), engine import, rig and animation.

Set the `BLENDER` environment variable to use another Blender. Test the tool with `python test_studio.py` (21 tests, about a minute on this machine).

Measured on the tiger rebuild (2026-11-26, about 9,500 to 11,200 triangles, this PC low on free memory): `check` 8 to 23 seconds, `final` 32 to 65 seconds.

## Run the tiger example

From this folder, with Blender 5.2.3 (copy the folder into the new project before editing it):

```powershell
$env:CREATURE_OUT = "<project output folder>"
```

```powershell
& "%USERPROFILE%\AppData\Local\bloxbot\blender-tools\blender-5.2.3\blender-5.2.3-windows-x64\blender.exe" -b --factory-startup --python build.py
```

```powershell
& "%USERPROFILE%\AppData\Local\bloxbot\blender-tools\blender-5.2.3\blender-5.2.3-windows-x64\blender.exe" -b --factory-startup --python check.py -- "<empty scratch folder>"
```

Name views after `--` to render only those, for example `-- left front`.

## Adapting it

- Points are (side offset, length position, row) in the reference sheet's pixels; 100 px = 1 unit, ground at row 995, front toward the low end of the length axis.
- Replace `TORSO`, `FRONT` and `REAR` with values read from the new side view, then overlay before adding detail.
- `kit.space()` scales, shifts or pushes a group of parts; a negative `push` pulls inward.
- `ROOT_PART`, `FANG`, `GUM_ROW` and `MOUTH_PARTS` at the top of `check.py` name the parts it tests.
- The square stud image comes from the LihFolk stud pack.
