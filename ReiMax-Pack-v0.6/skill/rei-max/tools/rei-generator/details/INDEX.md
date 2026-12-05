# REI Generator Brain (`details/` + `faceted-creature-kit`)

Follows the **Bare-Outline Brain** architecture:
1. **Reference, Tracing & Depth (`../faceted-creature-kit/`)** — measure the reference before building:
   - `trace_set.py` — crops, part maps, body silhouette, flat shape, decorations, `trace_points.json`
   - `parts_map.py` & `silhouette.py` — flat outlined parts + body outline extraction
   - `line_map.py` & `part_trace.py` — silhouette/ridge/valley lines + per-part traced outlines
   - `midline.py` — true mirror centerline of front/back views
   - `depth.py` & `facet_depth.py` — depth estimation and per-facet tilt from side views
   - `measure.py`, `feature_check.py`, `check.py`, `quick.py`, `studio.py` — outline overlap score, eye clearance, loose parts, fang clipping, 4-view sheet & final export
2. **Fresh Silhouette First** — work out the new creature's own silhouette using `kit.py` (`oct_u`, `oct_v`, `skin`, `loft`, `union`).
3. **Bare-Outline Detail Scripts (`details/`)** — flexible Python blueprints (adjust length, width, taper, curve, segment count directly instead of ugly uniform scaling):
   - `fur_and_feathers.py` — `add_surface_fur_rows()`, `add_shingled_cape()`, `add_feather_fan()`
   - `eye_sockets.py` — `carve_eye_sockets_and_eyes()`, `add_flush_relief_plane()`
   - `paws_and_claws.py` — `add_sculpted_toes()`
   - `armor_and_terraces.py` — `add_layered_terrace_plate()`, `add_spiral_wrap()`
   - `cleanup.py` — `merge_and_clean()`, `finalize_creature()` (delete unnecessary faces, merge verts, clean flat faces, stud UVs)
4. **Harvested Hero References (`../library/catalog.json`)** — `jungle_spirit`, `crowned_gorilla`, `saber_tiger`, `antler_king` (immutable reference builds).
