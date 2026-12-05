---
type: doc
status: active
tags: [rei-max, style, studs, colour, budget]
relatedTo: [SKILL.md, pre-show-check.md]
---

# Style: flat colour, flat studs

This is the only file that mentions studs. To change game style later, edit only this file.

- **Colour:** flat colour per part. Sample colours from a close-up of the reference. No smooth blending between colours, no vertex-colour averaging. Glow only on eyes and gems.
- **Studs:** a flat stud texture, not raised squares (owner, 2026-11-28 and 2026-12-03). Same stud size across the model. How: set `STUD_PITCH` in the model script (world units per stud; Ash Phoenix v2 uses 0.2, about two studs per tuft) and pass it to `kit.STUD_PITCH`; `tools/forma_kit.py` adds Forma `studs(pitch)` to every part (world-space planar UVs + one flat tile in the GLB). Previews do not draw it; check the GLB's materials.
- **In Roblox** (owner 2026-12-04: 'don't forget the studded texture'): `roblox_export.py` gives every part flat stud UVs (0.2 world units per stud, each face projected on its main axis, like Forma `studs()`); the stud tile is uploaded once as an Image (`Documents/RoReiExport/stud_tile.png`, asset id in `roblox_ids.json`); `roblox_rig.luau` adds a SurfaceAppearance per part with that tile as ColorMap and `Color` = the part colour. Check in a Studio screenshot that studs show on light parts.
- **Tones in Forma:** its light renders colours about 0.7x the sheet; lift sampled colours by about 1/0.7 and check the render beside the sheet.
- **Shading:** flat shading everywhere. Crisp corners and edges. Whole flat faces meeting at sharp angles.
- **Budget:** 7,000 triangles or fewer after hidden-face removal. Check at 7,700 before trimming. Cull hidden faces only inside one rigid group if the model will be rigged later.
- **Export:** one GLB with named parts, reopened and checked after export.
