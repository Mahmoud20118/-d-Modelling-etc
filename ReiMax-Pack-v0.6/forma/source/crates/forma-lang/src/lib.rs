//! forma-lang: Dual notation parsers/evaluators for empirical LLM ablation.
//!
//! - Candidate A (`pipeline` / Forma-Pipe): In-distribution declarative/pipeline dialect
//!   (`name = prim(...) | op(...)`) with named keyword arguments and semantic selectors.
//! - Candidate B (`compact` / Forma-DSL): Compact EBNF-specified positional line-oriented DSL
//!   (`box f 4 2 .4` / `sub f cyl .5 1 @ ...`).

pub mod compact;
pub mod pipeline;

use forma_core::{Observation, Scene};
use std::collections::BTreeMap;
#[cfg(not(target_arch = "wasm32"))]
use std::time::Instant;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Dialect {
    Pipe,
    Compact,
}

impl Dialect {
    pub fn parse_name(s: &str) -> Result<Self, String> {
        match s.to_lowercase().as_str() {
            "pipe" | "forma-pipe" | "a" | "default" => Ok(Self::Pipe),
            "compact" | "dsl" | "forma-dsl" | "b" => Ok(Self::Compact),
            _ => Err(format!("unknown dialect '{s}' (use 'pipe' or 'compact')")),
        }
    }
}

/// Evaluate a script in the chosen dialect against a Scene, returning a compact Observation.
/// On any error, the Scene is automatically rolled back to its pre-eval state (transactional!).
pub fn eval_script(scene: &mut Scene, dialect: Dialect, src: &str) -> Result<Observation, String> {
    #[cfg(not(target_arch = "wasm32"))]
    let t0 = Instant::now();
    let prev = {
        let mut map = BTreeMap::new();
        for name in scene.part_names() {
            if let Ok(m) = scene.get_part(&name) {
                map.insert(name, forma_core::MeshInvariants::compute(m));
            }
        }
        map
    };
    scene.take_notes();
    scene.take_warnings();
    scene.push_undo();
    let res = match dialect {
        Dialect::Pipe => pipeline::eval_pipe(scene, src),
        Dialect::Compact => compact::eval_compact(scene, src),
    };
    match res {
        Ok(()) => {
            #[cfg(not(target_arch = "wasm32"))]
            let ms = t0.elapsed().as_secs_f64() * 1000.0;
            #[cfg(target_arch = "wasm32")]
            let ms = 0.0;
            Ok(scene.observe(ms, Some(&prev)))
        }
        Err(err) => {
            let _ = scene.undo();
            Err(err)
        }
    }
}

/// Formal GBNF grammar for zero-syntax-error constrained decoding (llama.cpp / XGrammar / vLLM).
pub const SPEC_PIPE_GBNF: &str = include_str!("../../../grammar/forma_pipe.gbnf");

/// Concise system prompt spec for Candidate A (Forma-Pipe), ~355 o200k tokens.
/// Keeps core MCP schema strictly <800 tokens; advanced Tier-1 domains load on-demand via `spec_topic`.
pub const SPEC_PIPE: &str = r#"Forma-Pipe (Z-up, unit-agnostic numbers, default meters, watertight 3D):
`name = expr | op | op` (multi-line `|`, math `+ - * / sqrt sin cos pi`, last assigned part exports).
Primitives (`at=(x,y,z)` or `[(x,y,z),...]`; `z0=Z` sets bottom):
- `box(sx,sy,sz, at=, z0=)` | `cyl(r,h, segs=32, axis=z, at=, z0=)` (`segs=6`: verts k*60deg)
- `cone(r0,r1,h)` | `sphere(r)` | `torus(R,r)` | `revolve([(r,z),...], segs=32)` (auto-closes r=0)
- `arc_tube(center=(x,y,z), rx=, rz=, start=-90, end=90, r=0.08)` | `tube([(x,y,z),...], r=0.08)`
- `extrude2d([(x,y),...], z0, z1, holes=)` | `pipe(ro,ri,h)` | `loft([(z,[(x,y),...]),...])` | `thread(r0,r1,pitch,turns)`
Ops (`|` or `op(m,...)`; `add`/`cut` take `at=(x,y,z)` or `[...]`):
- `add(b, at=)` | `cut(b, at=)` | `intersect(b)` | `mirror(x|y|z)` | `array(n,step)` | `radial(n,r=,axis=z)` | `shell(t, open_top=true)` | `subsurf(levels=1, crease=false)`
- `bevel(edges, w, segs=1)` (vertical|top_rim|bottom_rim|outer_rim|sharp|all) | `extrude(faces, d)` | `inset(faces, amt, depth=0)`
- `move(x,y,z)` | `rot(rx,ry,rz)` | `scale(sx,sy,sz)` | `align(x|y|z, min|center|max, val)` | `on(base)` | `align_z0(z)`
- `mat(name, color=(r,g,b), metallic=0.1, roughness=0.5)` | `color(r,g,b)` | `clearance(a,b)` | `section(p,z)`
- `units("mm")` (m|cm|mm|um|in|ft): declare the unit your numbers are in; .3mf/.step carry it, .glb is scaled to metres
More: `inspect(topic="creature|preview|signatures|tris|deform|curves|uv|remesh|scene")`"#;

/// Progressive on-demand Tier-1 domain specs (paid 0 tokens unless requested!).
pub fn spec_topic(topic: &str) -> Result<&'static str, String> {
    match topic.trim().to_lowercase().as_str() {
        "creature" => Ok(
            "Forma-Pipe // Creature solids (flat-shaded, flat colour, watertight):
             - `hull([(x,y,z),...])` — convex solid of 4+ points (dupes/interior/coplanar extras dropped; all-coplanar = error)
             - `skin([[ring0 pts],[ring1 pts],...], caps=true)` — closed solid through rings of the SAME N points (6/8-pt limb rings keep every ridge; unlike loft it never resamples). A 1-point ring at either end is a tip. Ring winding auto-detected.
             - `leaf(length, width, thick=width*0.15, belly=0.45, notch=0)` — flat blade/leaf: base z=0, tip z=length, width on X, thickness on Y; notch>0 cuts a V into the tip
             - `color(r,g,b)` — 0..1 or 0..255 (any channel >1 means 0..255); one flat colour per part. `flat()` is the default shading.
             - `half | mirror(x)` — welds half + mirror into ONE part (works when the half touches the plane). `mirror(x, about=c)` mirrors across x=c; `mirror(x, weld=false)` keeps two closed shells in one part (ONLY if they do not touch); `mirror(x, union=false)` returns the mirrored copy alone.
             - `studs(pitch=0.25)` — planar UVs (1 stud = 1 UV unit) + flat stud texture, embedded in `scene:true` GLB exports (texture is NOT shown in PNG previews, and single-part GLB keeps UVs only)
             - `inspect(\"tris\")` or `inspect(\"tris:7000\")` — triangles per part + total, and an ESTIMATE after hidden-face removal (faces whose centroid+vertices lie inside another part; touching/coplanar faces are not counted)"
        ),
        "preview" => Ok(
            "Forma-Pipe // Scene preview (PNG): `forma.export(\"m.png\", {size:900})` draws ALL parts, each with its own flat colour.
             - Default sheet = FRONT, SIDE, BACK, 3Q (2x2). Front looks along +Y, so build creatures FACING -Y; +X is the model's left in FRONT; SIDE looks along -X.
             - `views:[\"front\",\"side\",\"back\",\"left\",\"top\",\"3q\",\"3q_back\"]` picks views (1 view = one big image)
             - Close-up of a part group: `parts:[\"head*\"]` (exact name, `prefix*`, `*suffix`, `*infix*`) — draws only those parts, framed to them
             - Close-up of a region: `region:[x0,y0,z0,x1,y1,z1]` — draws parts whose bounding box touches it, camera framed on the region
             - `part:\"name\"` alone = that single part (legacy 4-view sheet). Result text reports parts drawn and triangle count.
             - `scene:true` with a .glb path = multi-node GLB with part names + colours"
        ),
        "signatures" => Ok(
            "Forma-Pipe // Exact signatures that are easy to get wrong:
             - `cyl(r, h, segs=32, axis=z)` / `prism(r, h, sides)` — same op; segs/sides MUST be a whole number (6.5 is an error)
             - `cone(r0, r1, h, segs=32)` — r0 = BOTTOM radius, r1 = TOP radius (0 for a point), h = height, centred on z=0
             - `loft([(z, [(x,y),...]), ...], segs=24)` — each section is (z, list of 2D points); sections are RESAMPLED to `segs` points (min 8). Need exact N-point rings? use `skin`
             - `box(sx,sy,sz)` is centred; use `at=(x,y,z)` or `z0=` to place; `rot=(rx,ry,rz)` degrees
             - `extrude2d([(x,y),...], z0, z1)` — 2D outline, z range"
        ),
        "deform" => Ok(
            "Forma-Pipe // Deform & Solidify:\n\
             - `solidify(t, offset=-1.0, open_top=false)` — true vertex-normal offset shell (safe on concave/curved shapes)\n\
             - `deform(\"bend\"|\"twist\"|\"taper\", axis=x|y|z, angle=45, factor=0.5, subdivs=0)` — auto-subdivides & deforms\n\
             - `deform(\"curve\", path=[(x,y,z),...], axis=x|y|z)` — parallel-transport curve warp (accepts `bezier()`/`nurbs()`)\n\
             - `deform(\"lattice\", corners=[8 Vec3 points])` — trilinear 3D FFD cage"
        ),
        "curves" => Ok(
            "Forma-Pipe // Curves & Sketch Holes:\n\
             - `bezier([(x,y,z),...], segs=24)` -> returns 3D path list for `tube()`, `sweep()`, `deform(\"curve\")`\n\
             - `nurbs([(x,y,z),...], degree=3, segs=32, weights=)` -> clamped Cox-de Boor NURBS 3D path\n\
             - `extrude2d(outer, z0, z1, holes=[[(x,y),...], ...])` -> watertight extrusion with inner holes (no booleans)\n\
             - `sweep(profile2d, path3d, scale_end=1.0, twist=0.0, closed=false)` -> tapered/twisted 3D rail sweep"
        ),
        "uv" | "normals" => Ok(
            "Forma-Pipe // Smooth Normals & LSCM UVs:\n\
             - `smooth(angle=35, weighted=true)` / `flat()` — auto-smooth & area/angle-weighted normals in GLB\n\
             - `unwrap(angle=45, margin=0.01)` — pure-Rust LSCM conformal UV unwrap + MaxRects atlas pack into [0,1]^2\n\
             - `decimate(ratio=0.5, faces=)` — Link-Condition QEM LOD reduction keeping WT=ok NM=0"
        ),
        "remesh" => Ok(
            "Forma-Pipe // Remesh, Bisect & Import:\n\
             - `remesh(voxel_size=0.08)` — pure-Rust Surface Nets voxel remesh (heals dirty/multi-shell meshes to watertight)\n\
             - `bisect(normal=(0,0,1), offset=0.0, clear_inner=false)` — exact watertight half-space plane cut + planar cap\n\
             - `load(\"path.glb|obj|stl\")` — import external 3D asset (or uploaded key in forma-server)"
        ),
        "scene" => Ok(
            "Forma-Pipe // Multi-Object glTF Scene Graph:\n\
             - Pass `scene: true` to MCP `export` or `--scene` to `forma eval --out scene.glb` to export all named parts as separate glTF 2.0 nodes with shared Arc<PolyMesh> instancing."
        ),
        other => Err(format!("unknown spec topic '{other}' (valid: creature, preview, signatures, tris, deform, curves, uv, remesh, scene)")),
    }
}

/// Concise system prompt spec + EBNF for Candidate B (Forma-DSL), ~330 o200k tokens.
pub const SPEC_COMPACT: &str = r#"Forma-DSL (Z-up, default meters, watertight 3D line DSL; last modified part exports):
EBNF:
  stmt := 'new' ID prim | ('add'|'sub'|'int') ID (ID|prim) ['@' x y z (',' x y z)*] | mod | tx
  prim := 'box' sx sy sz [opts] | 'cyl' r h [segs] [ax] [opts] | 'cone' r0 r1 h [segs] [ax] [opts]
        | 'sph' r [opts] | 'tor' R r [opts] | 'rev' segs r0,z0 r1,z1 ...
        | 'arc' cx cy cz rx rz a0 a1 r [segs] | 'tube' r x0,y0,z0 ... | 'ext2' z0 z1 x0,y0 ...
  opts := ('@' x y z | 'z0' z | 'ax' x|y|z | 'rot' rx ry rz)*
  mod  := 'bev' ID vertical|top_rim|bottom_rim|outer_rim|sharp|all w [segs]
        | 'shl' ID t [open|closed] | 'ext' ID top|bottom|sides d | 'ins' ID top|bottom a [d]
        | 'subdiv' ID n | 'mov'|'rot'|'scl' ID a b c | 'z0' ID z | 'mir' ID x|y|z
  tx   := 'ckpt' ID | 'rb' ID | 'undo' | 'units' m|cm|mm|um|in|ft
Notes: centered unless `@ x y z` or `z0 z`. `cyl` 6 segs vertices at k*60deg. `rev` auto-closes to r=0. `arc` is XZ ellipse (deg)."#;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_issue_2_unknown_kwargs_and_clamp_warnings() {
        let mut s = Scene::new();
        s.strict_manifold = true;
        // Unknown kwarg rejected
        let err = eval_script(&mut s, Dialect::Pipe, "p = box(1, 1, 1, foo=3)").unwrap_err();
        assert!(err.contains("unknown keyword argument 'foo'"), "err={err}");

        // Typo triggers "did you mean" suggestion
        let err2 = eval_script(&mut s, Dialect::Pipe, "p = box(1, 1, 1, widht=2)").unwrap_err();
        assert!(err2.contains("did you mean 'width'"), "err2={err2}");

        let err3 = eval_script(&mut s, Dialect::Pipe, "p = box(1, 1, 1) | bevel(vertical, 0.1, wdth=0.2)").unwrap_err();
        assert!(err3.contains("did you mean 'width'"), "err3={err3}");

        // Clamped segs emits WARN without failing valid geometry
        let obs = eval_script(
            &mut s,
            Dialect::Pipe,
            "p = loft([(0, [(-1,-1),(1,-1),(1,1),(-1,1)]), (2, [(-0.5,-0.5),(0.5,-0.5),(0.5,0.5),(-0.5,0.5)])], segs=200)",
        )
        .unwrap();
        assert!(obs.ok);
        assert!(
            obs.warnings.iter().any(|w| w.contains("loft: segs=200 clamped to 128")),
            "expected clamp warning, got {:?}",
            obs.warnings
        );
        assert!(obs.text.contains("WARN:"));
    }

    #[test]
    fn test_units_statement_sets_scene_unit_and_exports() {
        for (dialect, script) in [
            (Dialect::Pipe, "units(\"mm\")\ncase = box(100, 50, 20)"),
            (Dialect::Pipe, "case = box(100, 50, 20)\nunits(unit=\"MM\")"),
            (Dialect::Compact, "units mm\nnew case box 100 50 20"),
        ] {
            let mut s = Scene::new();
            s.strict_manifold = true;
            let obs = eval_script(&mut s, dialect, script).unwrap();
            assert_eq!(s.unit, forma_core::Unit::Millimeter, "script: {script}");
            assert!(obs.text.contains("unit=mm"), "obs={}", obs.text);
            let mesh = s.merged_mesh(None).unwrap();
            let step = String::from_utf8(s.export_mesh_bytes(&mesh, "step").unwrap()).unwrap();
            assert!(step.contains("SI_UNIT(.MILLI.,.METRE.)"));
            let zip = s.export_mesh_bytes(&mesh, "3mf").unwrap();
            assert!(String::from_utf8_lossy(&zip).contains("<model unit=\"millimeter\""));
        }
    }

    #[test]
    fn test_units_default_and_errors_roll_back() {
        let mut s = Scene::new();
        let obs = eval_script(&mut s, Dialect::Pipe, "p = box(1, 1, 1)").unwrap();
        assert_eq!(s.unit, forma_core::Unit::Meter);
        assert!(!obs.text.contains("unit="), "metre scenes keep the legacy observation text");

        let err = eval_script(&mut s, Dialect::Pipe, "units(\"parsec\")").unwrap_err();
        assert!(err.contains("unknown unit 'parsec'"), "err={err}");
        assert!(eval_script(&mut s, Dialect::Pipe, "units()").is_err());
        assert!(eval_script(&mut s, Dialect::Compact, "units").is_err());

        // A later failure in the same script undoes the unit change too.
        assert!(eval_script(&mut s, Dialect::Pipe, "units(\"in\")\nq = box(1, 1, nope=2)").is_err());
        assert_eq!(s.unit, forma_core::Unit::Meter);
    }

    #[test]
    fn test_issue_35_fallback_bevel_segs_warning() {
        let mut s = Scene::new();
        s.strict_manifold = true;
        let obs = eval_script(&mut s, Dialect::Pipe, "a = box(2, 2, 2) | bevel(all, 0.3, segs=4)").unwrap();
        assert!(obs.ok);
        assert!(
            obs.warnings.iter().any(|w| w.contains("fell back to 1-segment chamfer")),
            "expected fallback warning, got {:?}",
            obs.warnings
        );
    }

    #[test]
    fn test_deform_curve_positional_axis() {
        let mut s = Scene::new();
        s.strict_manifold = true;
        let obs = eval_script(
            &mut s,
            Dialect::Pipe,
            "p = box(2, 0.4, 0.4) | deform(\"curve\", [(0,0,0), (1,0.3,0), (2,0,0)], \"x\")",
        )
        .unwrap();
        assert!(obs.ok, "{}", obs.text);
        let p = s.get_part("p").unwrap();
        let bb = p.aabb();
        assert!(bb.max.y > 0.35, "expected X-axis curve warp to displace in Y, got bbox={bb:?}");
    }
}

#[cfg(test)]
mod creature_tests {
    use super::*;

    fn run(src: &str) -> Result<Scene, String> {
        let mut s = Scene::new();
        s.strict_manifold = true;
        eval_script(&mut s, Dialect::Pipe, src).map(|_| s)
    }

    #[test]
    fn hull_skin_leaf_callable_from_pipe() {
        let s = run("h = hull([(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1),(0.5,0.5,0.5)]) | color(200,40,40)\n\
                     k = skin([[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[(-0.5,-0.5,2),(0.5,-0.5,2),(0.5,0.5,2),(-0.5,0.5,2)]])\n\
                     l = leaf(3, 1, 0.2, notch=0.4) | move(5,0,0)\n\
                     p = hull(points=[(0,0,0),(2,0,0),(0,2,0),(0,0,2)], at=(9,0,0))").unwrap();
        for n in ["h", "k", "l", "p"] {
            let inv = forma_core::MeshInvariants::compute(s.get_part(n).unwrap());
            assert!(inv.watertight && inv.non_manifold_edges == 0, "{n}");
        }
        assert_eq!(s.get_part("h").unwrap().verts.len(), 8);
    }

    #[test]
    fn hull_errors_are_reported_and_roll_back() {
        let e = run("a = hull([(0,0,0),(1,0,0),(1,1,0),(0,1,0)])").unwrap_err();
        assert!(e.contains("coplanar"), "{e}");
        assert!(run("a = skin([[(0,0,0),(1,0,0),(0,1,0)],[(0,0,1),(1,0,1)]])").is_err());
    }

    #[test]
    fn color_accepts_unit_and_byte_ranges() {
        let s = run("a = box(1,1,1) | color(0.5,0.25,1)\nb = box(1,1,1) | color(255,128,0)").unwrap();
        let ca = s.get_part("a").unwrap().materials[0].color;
        let cb = s.get_part("b").unwrap().materials[0].color;
        assert!((ca[0] - 0.5).abs() < 1e-6 && (ca[2] - 1.0).abs() < 1e-6);
        assert!((cb[0] - 1.0).abs() < 1e-6 && (cb[1] - 128.0 / 255.0).abs() < 1e-6 && cb[2] == 0.0);
    }

    #[test]
    fn mirror_about_weld_and_union_modes_keep_one_part() {
        let s = run("a = box(1,1,1) | move(3,0,0) | mirror(x, about=1, weld=false)\n\
                     b = hull([(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]) | mirror(x)\n\
                     c = box(1,1,1) | move(3,0,0) | mirror(x, about=1, union=false)").unwrap();
        let a = s.get_part("a").unwrap().aabb();
        assert!((a.min.x + 1.5).abs() < 1e-9 && (a.max.x - 3.5).abs() < 1e-9);
        let b = s.get_part("b").unwrap();
        assert!((b.aabb().size().x - 2.0).abs() < 1e-9 && (b.signed_volume() - 2.0).abs() < 1e-6);
        let c = s.get_part("c").unwrap().aabb();
        assert!((c.min.x + 1.5).abs() < 1e-9 && (c.max.x + 0.5).abs() < 1e-9);
    }

    #[test]
    fn studs_op_flags_materials() {
        let s = run("a = box(1,1,1) | color(0.2,0.4,0.9) | studs(0.5)").unwrap();
        let m = s.get_part("a").unwrap();
        assert!(m.materials.iter().all(|x| x.studs) && m.faces.iter().all(|f| !f.uvs.is_empty()));
    }

    #[test]
    fn creature_docs_topics_exist_and_error_lists_them() {
        for t in ["creature", "preview", "signatures"] {
            assert!(spec_topic(t).unwrap().len() > 100, "{t}");
        }
        assert!(spec_topic("signatures").unwrap().contains("cone(r0, r1, h"));
        assert!(spec_topic("signatures").unwrap().contains("(z, [(x,y)"));
        assert!(spec_topic("preview").unwrap().contains("parts:"));
        let e = spec_topic("zzz").unwrap_err();
        assert!(e.contains("creature") && e.contains("preview") && e.contains("signatures"));
    }
}
