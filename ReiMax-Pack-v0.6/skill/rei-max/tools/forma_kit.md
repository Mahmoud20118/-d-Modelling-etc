---
type: doc
status: active
tags: [rei-max, forma, kit, adapter]
relatedTo: [forma_kit, saber_head]
---

# forma_kit: write like the Blender kit, render in Forma

`tools/forma_kit.py` (standard library only) answers the owner's `faceted-creature-kit` API with Forma solids. A creature script written in kit style runs under real Blender **or** through this adapter, unchanged.

## Run

```powershell
python -I tools\forma_kit.py models\saber_head\saber_head.py            # build + render
python -I tools\forma_kit.py models\saber_head\saber_head.py --no-render # only write the JS
python -I tools\forma_kit.py <script.py> --out <dir>                    # other output folder
```

Writes next to the script (or in `--out`): `<script>.forma.js` (self-contained, can also be pasted into ONE `forma_code` call), `_forma_run.mjs` (the headless runner, regenerated each run), `render.png` (4 views, 1000 px), `closeup_front.png`, `closeup_side.png`. The build prints part count, errors and `forma.inspect('tris')`, and whether `inspect('creature')` lists `skin(` (the NEW Forma build). Needs node (`C:\Program Files\nodejs\node.exe`) and `%USERPROFILE%\ReiMax\forma\bin\forma-mcp.exe`; both paths are constants at the top of `forma_kit.py`.

## Writing a script that works in both worlds

```python
try:
    import bpy
    import kit                 # the owner's real kit, inside Blender
except ImportError:
    import forma_kit as kit    # this adapter (the runner also registers it as `kit`)
```

Same calls as `kit.py`: `P`, `space`, `hull`, `block`, `skin`, `loft`, `tube`, `rail`, `shard`, `leaf`, `plate`, `gem`, `flow`, `cut`, `oct_u`, `oct_v`, `COLOURS`/`GLOWING`, `material`. Points are `(x, u, v)` kit pixels; scripts add their own `at(dx, s, r)` as in `spirit_common.py`. Groups become part-name prefixes (`'04 head'` gives `head_...`).

## What differs from Blender (by design)

- **One flat colour per solid.** A `skin` asked for several face colours takes the commonest one. `GLOWING` has no emission in Forma's preview (use a bright colour).
- **`leaf3(...)`** (adapter only): the notched, two-tone leaf of `spirit_common.leaf`, built as two skin wedges sharing a raised midrib (about 36 triangles). The underside tone has no part of its own. Scripts call it only when `hasattr(kit, 'leaf3')` and fall back to `kit.leaf` in Blender.
- **`rail`** becomes one hull per segment (a bend cannot fold a solid); closed rails work.
- **`cut`** is Forma's `| cut(hull)` boolean; the pocket wall keeps the part's colour (Blender painted it `void`). Cuts are stored on the part object, so cut right after building it.
- S4: set `kit.STUD_PITCH` (> 0) for the flat stud texture on every part; every run also writes `model.glb` (scene, named parts) next to the renders.
- `flow` is a bent shard (one convex hull). `union`, `facet`, `cull_hidden`, `clean_up`, `stud_uvs` do nothing (Forma keeps one closed solid per form and removes hidden faces itself). `on_surface` raises (needs Blender geometry).
- Coplanar hull points get the kit's thin slab (`FLAT`), because Forma rejects all-coplanar hulls.

## Not covered

Scripts that import `bmesh` or `mathutils` themselves (`spirit_common.py` does, for its own leaf, and calls `kit._finish` and `kit.material`) cannot run here; see "What I learned" in `models/saber_head/STATUS.md`.
