//! Creature-oriented solids: convex `hull`, ring-section `skin` and notched `leaf` blades.
//!
//! Every builder returns a closed, outward-wound (CCW seen from outside), flat-faced solid.

use crate::math::Vec3;
use crate::mesh::PolyMesh;
use smallvec::smallvec;

const MAX_HULL_POINTS: usize = 4096;

struct HullFace {
    v: [usize; 3],
    n: Vec3,
    d: f64,
    alive: bool,
}

fn plane_of(p: &[Vec3], v: [usize; 3]) -> (Vec3, f64) {
    let n = (p[v[1]] - p[v[0]]).cross(p[v[2]] - p[v[0]]);
    let l = n.len_sq().sqrt();
    if l <= 0.0 {
        return (Vec3::ZERO, 0.0);
    }
    let n = n * (1.0 / l);
    (n, n.dot(p[v[0]]))
}

/// Convex hull (watertight triangle solid) of a 3D point cloud.
///
/// Duplicates and interior/coplanar-redundant points are dropped. Errors when fewer than four
/// points are given, any is non-finite, or all points are (nearly) coplanar/collinear.
pub fn make_hull(points: &[Vec3], op_id: u32) -> Result<PolyMesh, String> {
    if points.len() < 4 {
        return Err(format!("hull needs at least 4 points, got {}", points.len()));
    }
    if points.len() > MAX_HULL_POINTS {
        return Err(format!("hull supports at most {MAX_HULL_POINTS} points, got {}", points.len()));
    }
    if points.iter().any(|p| !(p.x.is_finite() && p.y.is_finite() && p.z.is_finite())) {
        return Err("hull points must be finite".into());
    }
    let (mut lo, mut hi) = (points[0], points[0]);
    for &p in points {
        lo = lo.min(p);
        hi = hi.max(p);
    }
    let scale = (hi - lo).len_sq().sqrt().max(1e-12);
    let eps = scale * 1e-9;

    // Deduplicate.
    let mut pts: Vec<Vec3> = Vec::with_capacity(points.len());
    for &p in points {
        if !pts.iter().any(|q| (*q - p).len_sq() <= eps * eps) {
            pts.push(p);
        }
    }
    if pts.len() < 4 {
        return Err("hull needs 4 distinct points".into());
    }

    // Initial simplex.
    let i0 = (0..pts.len()).min_by(|&a, &b| pts[a].x.total_cmp(&pts[b].x)).unwrap();
    let i1 = (0..pts.len())
        .max_by(|&a, &b| (pts[a] - pts[i0]).len_sq().total_cmp(&(pts[b] - pts[i0]).len_sq()))
        .unwrap();
    let dir = pts[i1] - pts[i0];
    if dir.len_sq().sqrt() <= eps {
        return Err("hull points are all identical".into());
    }
    let i2 = (0..pts.len())
        .max_by(|&a, &b| {
            dir.cross(pts[a] - pts[i0]).len_sq().total_cmp(&dir.cross(pts[b] - pts[i0]).len_sq())
        })
        .unwrap();
    let nrm = dir.cross(pts[i2] - pts[i0]);
    if nrm.len_sq().sqrt() <= eps * scale {
        return Err("hull points are collinear (need a 3D solid)".into());
    }
    let nrm = nrm.normalized();
    let i3 = (0..pts.len())
        .max_by(|&a, &b| nrm.dot(pts[a] - pts[i0]).abs().total_cmp(&nrm.dot(pts[b] - pts[i0]).abs()))
        .unwrap();
    if nrm.dot(pts[i3] - pts[i0]).abs() <= eps * 10.0 {
        return Err("hull points are all coplanar (need a 3D solid, not a flat sheet)".into());
    }

    let centroid = (pts[i0] + pts[i1] + pts[i2] + pts[i3]) * 0.25;
    let mut faces: Vec<HullFace> = Vec::new();
    let add_face = |faces: &mut Vec<HullFace>, mut v: [usize; 3]| {
        let (mut n, mut d) = plane_of(&pts, v);
        if n.dot(centroid) - d > 0.0 {
            v.swap(1, 2);
            n = -n;
            d = -d;
        }
        faces.push(HullFace { v, n, d, alive: true });
    };
    for tri in [[i0, i1, i2], [i0, i1, i3], [i0, i2, i3], [i1, i2, i3]] {
        add_face(&mut faces, tri);
    }

    let mut used = vec![false; pts.len()];
    for i in [i0, i1, i2, i3] {
        used[i] = true;
    }
    loop {
        // Furthest point outside the current hull.
        let mut best: Option<(usize, f64)> = None;
        for (pi, p) in pts.iter().enumerate() {
            if used[pi] {
                continue;
            }
            let dist = faces.iter().filter(|f| f.alive).map(|f| f.n.dot(*p) - f.d).fold(f64::MIN, f64::max);
            if dist > eps && best.map_or(true, |(_, bd)| dist > bd) {
                best = Some((pi, dist));
            }
        }
        let Some((pi, _)) = best else { break };
        used[pi] = true;
        let p = pts[pi];
        let visible: Vec<usize> = (0..faces.len()).filter(|&f| faces[f].alive && faces[f].n.dot(p) - faces[f].d > eps).collect();
        // Horizon = directed edges of visible faces whose reverse is not also in a visible face.
        let mut edges: Vec<(usize, usize)> = Vec::new();
        for &f in &visible {
            let v = faces[f].v;
            for k in 0..3 {
                edges.push((v[k], v[(k + 1) % 3]));
            }
        }
        let horizon: Vec<(usize, usize)> =
            edges.iter().copied().filter(|&(a, b)| !edges.contains(&(b, a))).collect();
        for &f in &visible {
            faces[f].alive = false;
        }
        for (a, b) in horizon {
            let v = [a, b, pi];
            let (n, d) = plane_of(&pts, v);
            // Orientation is inherited from the removed face (a->b is CCW from outside).
            faces.push(HullFace { v, n, d, alive: true });
        }
    }

    // Emit mesh from used vertices only.
    let mut m = PolyMesh::new();
    let mut remap = vec![usize::MAX; pts.len()];
    for f in faces.iter().filter(|f| f.alive) {
        let mut ids = [0usize; 3];
        for (k, &vi) in f.v.iter().enumerate() {
            if remap[vi] == usize::MAX {
                remap[vi] = m.add_vert(pts[vi]);
            }
            ids[k] = remap[vi];
        }
        m.add_face(smallvec![ids[0], ids[1], ids[2]], op_id, None);
    }
    let inv = crate::invariants::MeshInvariants::compute(&m);
    if !inv.watertight || inv.non_manifold_edges > 0 || m.signed_volume() <= 0.0 {
        return Err(format!(
            "hull produced an invalid solid (WT={} NM={}); points may be nearly degenerate",
            inv.watertight, inv.non_manifold_edges
        ));
    }
    Ok(m)
}

/// Closed solid skinned through `rings` (each ring a closed loop of the same point count `n >= 3`).
///
/// A ring with exactly one point acts as a pole (cone tip) and is only allowed at the first or last
/// position. Ring winding is detected automatically and the result is always outward-wound.
pub fn make_skin(rings: &[Vec<Vec3>], caps: bool, op_id: u32) -> Result<PolyMesh, String> {
    if rings.len() < 2 {
        return Err("skin needs at least 2 rings".into());
    }
    let n = rings.iter().map(|r| r.len()).filter(|&l| l != 1).max().unwrap_or(0);
    if n < 3 {
        return Err("skin rings need at least 3 points".into());
    }
    for (i, r) in rings.iter().enumerate() {
        let pole = r.len() == 1 && (i == 0 || i == rings.len() - 1);
        if r.len() != n && !pole {
            return Err(format!(
                "skin ring {i} has {} points but ring size is {n} (one-point rings are poles, only first/last)",
                r.len()
            ));
        }
        if r.iter().any(|p| !(p.x.is_finite() && p.y.is_finite() && p.z.is_finite())) {
            return Err(format!("skin ring {i} has a non-finite point"));
        }
    }
    let mut m = PolyMesh::new();
    let ids: Vec<Vec<usize>> = rings.iter().map(|r| r.iter().map(|&p| m.add_vert(p)).collect()).collect();
    for w in 0..rings.len() - 1 {
        let (a, b) = (&ids[w], &ids[w + 1]);
        for j in 0..n {
            let j1 = (j + 1) % n;
            match (a.len() == 1, b.len() == 1) {
                (true, true) => return Err("skin needs at least one full ring".into()),
                (true, false) => {
                    m.add_face(smallvec![a[0], b[j1], b[j]], op_id, Some("side"));
                }
                (false, true) => {
                    m.add_face(smallvec![a[j], a[j1], b[0]], op_id, Some("side"));
                }
                (false, false) => {
                    m.add_face(smallvec![a[j], a[j1], b[j1], b[j]], op_id, Some("side"));
                }
            }
        }
    }
    if caps {
        if ids[0].len() > 1 {
            let f: Vec<usize> = ids[0].iter().rev().copied().collect();
            m.add_face(f.into_iter().collect::<smallvec::SmallVec<[usize; 4]>>(), op_id, Some("bottom"));
        }
        let last = ids.last().unwrap();
        if last.len() > 1 {
            m.add_face(last.iter().copied().collect::<smallvec::SmallVec<[usize; 4]>>(), op_id, Some("top"));
        }
    }
    if m.signed_volume() < 0.0 {
        for f in &mut m.faces {
            f.verts.reverse();
        }
    }
    let inv = crate::invariants::MeshInvariants::compute(&m);
    if !inv.watertight || inv.non_manifold_edges > 0 || m.signed_volume() <= 1e-12 {
        return Err(format!(
            "skin produced an invalid solid (WT={} NM={} vol={:.6}); check ring order/caps",
            inv.watertight,
            inv.non_manifold_edges,
            m.signed_volume()
        ));
    }
    Ok(m)
}

/// Flat leaf/blade: length along +Z (base at z=0, tip at z=length), width along X, thickness along Y.
///
/// `belly` (0..1) is where the blade is widest, `notch` > 0 cuts a V notch of that depth into the
/// tip (two prongs). Faces are flat; the outline is extruded, so it stays watertight even when
/// concave.
pub fn make_leaf(length: f64, width: f64, thick: f64, belly: f64, notch: f64, op_id: u32) -> Result<PolyMesh, String> {
    if !(length.is_finite() && width.is_finite() && thick.is_finite() && belly.is_finite() && notch.is_finite())
        || length <= 1e-9
        || width <= 1e-9
        || thick <= 1e-9
    {
        return Err(format!("leaf needs positive length/width/thick (got {length}, {width}, {thick})"));
    }
    if !(0.05..=0.95).contains(&belly) {
        return Err(format!("leaf belly must be within 0.05..0.95 (got {belly})"));
    }
    if notch < 0.0 || notch >= length * (1.0 - belly) {
        return Err(format!(
            "leaf notch must be within 0..{:.4} (shorter than the tip taper), got {notch}",
            length * (1.0 - belly)
        ));
    }
    let hw = width * 0.5;
    let base_hw = hw * 0.18;
    let bz = length * belly;
    // Right side bottom -> tip, then left side tip -> bottom (CCW seen from +Y... outline in x,z).
    let mut right = vec![(base_hw, 0.0), (hw * 0.82, bz * 0.45), (hw, bz)];
    right.push((hw * 0.78, bz + (length - bz) * 0.45));
    let mut outline: Vec<(f64, f64)> = right.clone();
    if notch > 0.0 {
        let prong = hw * 0.14;
        outline.push((prong, length));
        outline.push((0.0, length - notch));
        outline.push((-prong, length));
    } else {
        outline.push((0.0, length));
    }
    for &(x, z) in right.iter().rev() {
        outline.push((-x, z));
    }
    // extrude2d works in (x,y) with z thickness; rotate +90deg about X to send y -> +Z length.
    let mut m = crate::primitives::make_extrude_2d(&outline, -thick * 0.5, thick * 0.5, op_id)?;
    m.rotate_deg(90.0, 0.0, 0.0);
    if m.signed_volume() < 0.0 {
        for f in &mut m.faces {
            f.verts.reverse();
        }
    }
    Ok(m)
}

/// Flat stud texture: gives every face planar UVs where one stud cell = one UV unit (`pitch` model
/// units per stud) and flags the mesh materials so GLB scene export embeds a tiled, flat (no
/// relief) stud texture that multiplies the part colour. Geometry is untouched.
pub fn apply_studs(mesh: &mut PolyMesh, pitch: f64) -> Result<(), String> {
    if !pitch.is_finite() || pitch <= 1e-9 {
        return Err(format!("studs pitch must be positive (got {pitch})"));
    }
    for fi in 0..mesh.faces.len() {
        let n = mesh.face_normal(fi);
        let (ax, ay, az) = (n.x.abs(), n.y.abs(), n.z.abs());
        let uvs: Vec<[f32; 2]> = mesh.faces[fi]
            .verts
            .iter()
            .map(|&vi| {
                let p = mesh.verts[vi];
                let (u, v) = if az >= ax && az >= ay {
                    (p.x, p.y)
                } else if ay >= ax {
                    (p.x, p.z)
                } else {
                    (p.y, p.z)
                };
                [(u / pitch) as f32, (v / pitch) as f32]
            })
            .collect();
        mesh.faces[fi].uvs = uvs;
    }
    if mesh.materials.is_empty() {
        mesh.materials.push(crate::mesh::Material::default());
    }
    for m in &mut mesh.materials {
        m.studs = true;
    }
    Ok(())
}

/// 32x32 tileable flat stud tile as PNG: light disc with a slightly darker rim on a mid-grey
/// plate. Used as a multiplier on the part colour, so it reads as a flat printed stud pattern.
pub fn stud_texture_png() -> Vec<u8> {
    const N: usize = 32;
    let mut rgb = vec![0u8; N * N * 3];
    for y in 0..N {
        for x in 0..N {
            let (dx, dy) = (x as f64 + 0.5 - N as f64 / 2.0, y as f64 + 0.5 - N as f64 / 2.0);
            let r = (dx * dx + dy * dy).sqrt();
            let g: u8 = if r < 9.0 {
                255
            } else if r < 11.5 {
                188
            } else {
                226
            };
            let i = (y * N + x) * 3;
            rgb[i] = g;
            rgb[i + 1] = g;
            rgb[i + 2] = g;
        }
    }
    crate::render::encode_png(N as u32, N as u32, &rgb)
}
