---
type: reference
status: current
tags: [forma, creature, preview, hull, skin, leaf, mirror, studs, triangle-budget]
relatedTo: [README.md, SKILL.md]
---

# Forma creature-modeling tools (v0.4.2 + creature pass)

Built for low-poly faceted creatures made of hundreds of small, flat-coloured, closed solids.
Everything is flat-shaded with one flat colour per part. Call all of it from `forma_code`
(`forma.eval`, `forma.export`, `forma.inspect`) or the raw `forma-mcp` tools `eval`/`export`/`inspect`.

> After rebuilding `forma-mcp.exe`, restart the MCP child process (`/mcp` reconnect, or restart the
> `forma-code-mode` server) — a running child keeps using the old binary.

## 1. Whole-scene colour preview (PNG)

`forma.export("model.png", {size: 900})` now draws **every part** with its own colour
(before: only the last evaluated part, effectively uncoloured).

| option | meaning |
|---|---|
| *(none)* | all parts, 2x2 sheet: FRONT, SIDE, BACK, 3Q (three-quarter) |
| `views:[...]` | any of `front side back left top 3q 3q_back` (1 view = 1 large image, 2 = 2 tiles, 3-4 = 2x2) |
| `parts:["head*","skull"]` | only matching parts (exact, `prefix*`, `*suffix`, `*infix*`), framed to them = **part-group close-up** |
| `region:[x0,y0,z0,x1,y1,z1]` | parts whose bounding box touches the box; camera framed on the box = **region close-up** |
| `part:"name"` | that one part (legacy 4-view sheet unless `views`/`region` also given) |
| `size` | total image width in px (default 900 for scene sheets) |

The reply reports `parts=N tris=M`. `scene:true` + a `.glb` path still exports a multi-node GLB with
part names and colours.

**Facing convention:** FRONT looks along **+Y**, so a creature that faces **-Y** shows its face in FRONT.
+X appears on the right in FRONT. SIDE looks along -X. Z is up.

```js
await forma.export("C:/out/all.png", {size: 1000});
await forma.export("C:/out/head.png", {size: 800, parts: ["head_*","skull"], views: ["front","side","3q"]});
await forma.export("C:/out/zoom.png", {size: 700, region: [-1.5,-3.4,1.4, 1.5,-1.2,3.2], views: ["3q"]});
```

Example (16-part coloured demo from `sandbox/creature_demo.mjs`, run with `node sandbox/mcp_run.mjs`):

![scene preview](creature_preview_example.png)

## 2. New primitives (all watertight, WT=ok NM=0, outward-wound)

- `hull([(x,y,z),...])` — convex solid of 4+ points. Duplicate, interior and coplanar-redundant points are
  dropped. All-coplanar/collinear input is an error (not a broken solid). Output is triangles.
- `skin([[ring0 pts],[ring1 pts],...], caps=true)` — closed solid through rings that all have the **same N
  points** (6- and 8-point ridged limb rings). Unlike `loft`, rings are not resampled, so every ridge survives.
  A one-point ring at the first/last position is a tip. Ring winding/order is detected automatically.
- `leaf(length, width, thick=width*0.15, belly=0.45, notch=0)` — flat blade. Base at z=0, tip at z=length,
  width on X, thickness on Y. `notch>0` cuts a V into the tip (two prongs). Move/rotate it into place.
- All three accept the usual `at=`, `rot=`, `z0=`.

```
skull = hull([(-0.55,-2.4,2.4),(0.55,-2.4,2.4),(0.7,-1.6,2.9),(-0.7,-1.6,2.9),(0,-2.9,2.1),(0,-1.5,1.9)]) | color(70,140,80)
leg   = skin([[(.3,0,0),(.15,.26,0),(-.15,.26,0),(-.3,0,0),(-.15,-.26,0),(.15,-.26,0)],
              [(.25,0,.8),(.12,.2,.8),(-.12,.2,.8),(-.25,0,.8),(-.12,-.2,.8),(.12,-.2,.8)]])
horn  = leaf(1.2, 0.35, 0.12, belly=0.4, notch=0.2) | rot(-60,0,0) | move(0.4,-1.8,2.8)
```

## 3. Colour, mirror, studs

- `color(r,g,b)` accepts 0..1 **or** 0..255 (any channel > 1 means 0..255; before, 0..255 clamped to white).
- `half | mirror(x)` — half + mirror welded into **one named part** (use when the half touches the plane).
  `mirror(x, about=c)` mirrors across x=c. `mirror(x, weld=false)` keeps original + mirror as two closed
  shells of one part with no boolean (fast; only valid when the shells do **not** touch — touching shells are
  rejected as overlapping). `mirror(x, union=false)` returns only the mirrored copy.
- `studs(pitch=0.25)` — flat stud texture (no raised geometry): planar UVs with 1 stud = 1 UV unit, and the
  scene GLB (`scene:true`) embeds a 32x32 tiled flat stud tile (nearest-filtered, repeat) that multiplies the
  part colour. Not shown in PNG previews; the single-part GLB export keeps the UVs but not the image.

## 4. Triangle budget

`forma.inspect("tris")` (or `"tris:7000"` for another budget) prints triangles per part (largest first),
the total, an **estimate** of hidden faces and the visible count vs. budget:

```
tris: total=36 hidden~=12 visible~=24 budget=7000 -> OK, 6976 under budget
```

A face counts as hidden only when its centroid and all its vertices are strictly inside the same other
part (ray parity, two directions). Faces on a shared boundary (touching/coplanar) are **not** counted, so
the real after-culling number can be lower than reported. Culling is a report only: geometry is not
stripped (stripping would break watertightness).

## 5. Docs and signatures

`forma.inspect("creature" | "preview" | "signatures")` prints the in-tool docs for all of the above.
Signatures that tripped earlier tests: `cone(r0, r1, h, segs=32)` (r0 bottom, r1 top, h height),
`prism(r, h, sides)` = `cyl` and takes a **whole-number** `sides`, `loft([(z,[(x,y),...]),...])` with each
section `(z, list of 2D points)`; loft resamples sections to `segs` points (min 8) — use `skin` for exact rings.

## 6. Tests

`crates/forma-core/tests/creature_tools.rs` (14 tests: hull incl. coplanar/duplicate/degenerate input, skin, leaf, pixel-colour checks of the scene preview and close-ups, triangle report, studs/GLB) and `creature_tests` in `crates/forma-lang/src/lib.rs` (pipe calls, `color` ranges, `mirror` modes, docs topics).

## 7. Known limits

- Hull output is triangles (no merged n-gon facets); coplanar triangle pairs are invisible in flat shading.
- `skin` side quads are split into two triangles when the quad is not planar; caps are n-gons ear-clipped.
- Hidden-face count is an estimate (see 4); no automatic removal.
- Stud texture is only embedded by the scene GLB exporter, not shown in PNG previews, `.obj`/`.stl`/`.step`.
- The preview uses simple orthographic views with dark feature edges (dihedral > 22°) and screen-space AO;
  nearby colours can be slightly darkened. It is a review aid, not a final render.
- Not changed: `Scene::render_preview`/`merged_mesh(None)` (still last part, used by CLI/server/tests);
  the `forma-code-mode` wrapper's tool description (outside this repo) still lists the old option names.
- `cargo test --workspace`: `fuzz_invariants::test_seeded_extreme_argument_chains_end_valid_or_in_a_clean_error`
  already failed before this work (baseline) and still does.
