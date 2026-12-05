//! Triangle budget report with an estimate of hidden (buried) faces.
//!
//! Creature models are built from hundreds of overlapping closed solids. Faces buried inside
//! another solid never show, so the budget that matters is the count after removing them.
//! A face counts as hidden only when its centroid AND all its vertices lie strictly inside the
//! same other part (checked with ray parity along two skew directions). This is an estimate:
//! coplanar/touching faces on a shared boundary are NOT counted as hidden.

use crate::math::{Aabb, Vec3};
use crate::mesh::PolyMesh;
use crate::scene::Scene;

pub const DEFAULT_TRI_BUDGET: usize = 7000;

#[derive(Debug, Clone)]
pub struct PartTris {
    pub name: String,
    pub tris: usize,
    pub hidden: usize,
}

#[derive(Debug, Clone)]
pub struct TriReport {
    pub parts: Vec<PartTris>,
    pub total: usize,
    pub hidden: usize,
    pub budget: usize,
}

impl TriReport {
    pub fn visible(&self) -> usize {
        self.total - self.hidden
    }

    /// Human/LLM readable report (largest parts first).
    pub fn to_text(&self, max_rows: usize) -> String {
        let vis = self.visible();
        let status = if vis <= self.budget {
            format!("OK, {} under budget", self.budget - vis)
        } else {
            format!("OVER budget by {}", vis - self.budget)
        };
        let mut out = format!(
            "tris: total={} hidden~={} visible~={} budget={} -> {status}\nparts={} (name: tris, hidden~)",
            self.total,
            self.hidden,
            vis,
            self.budget,
            self.parts.len()
        );
        let mut rows: Vec<&PartTris> = self.parts.iter().collect();
        rows.sort_by(|a, b| b.tris.cmp(&a.tris).then(a.name.cmp(&b.name)));
        for r in rows.iter().take(max_rows) {
            out.push_str(&format!("\n  {}: {}, {}", r.name, r.tris, r.hidden));
        }
        if rows.len() > max_rows {
            out.push_str(&format!("\n  ... {} more parts", rows.len() - max_rows));
        }
        out
    }
}

struct Solid {
    tris: Vec<[Vec3; 3]>,
    bb: Aabb,
}

fn solid_of(m: &PolyMesh) -> Solid {
    let mut tris = Vec::new();
    for fi in 0..m.faces.len() {
        for [a, b, c] in m.triangulate_face(fi) {
            tris.push([m.verts[a], m.verts[b], m.verts[c]]);
        }
    }
    Solid { tris, bb: m.aabb() }
}

fn ray_hits(o: Vec3, d: Vec3, t: &[Vec3; 3]) -> bool {
    let (e1, e2) = (t[1] - t[0], t[2] - t[0]);
    let p = d.cross(e2);
    let det = e1.dot(p);
    if det.abs() < 1e-14 {
        return false;
    }
    let inv = 1.0 / det;
    let s = o - t[0];
    let u = s.dot(p) * inv;
    if !(0.0..=1.0).contains(&u) {
        return false;
    }
    let q = s.cross(e1);
    let v = d.dot(q) * inv;
    if v < 0.0 || u + v > 1.0 {
        return false;
    }
    e2.dot(q) * inv > 1e-9
}

fn inside(s: &Solid, p: Vec3) -> bool {
    const DIRS: [[f64; 3]; 2] = [[0.5773, 0.3317, 0.7461], [-0.2691, 0.8421, -0.4676]];
    if p.x < s.bb.min.x || p.y < s.bb.min.y || p.z < s.bb.min.z || p.x > s.bb.max.x || p.y > s.bb.max.y || p.z > s.bb.max.z {
        return false;
    }
    DIRS.iter().all(|d| {
        let dv = Vec3::new(d[0], d[1], d[2]).normalized();
        s.tris.iter().filter(|t| ray_hits(p, dv, t)).count() % 2 == 1
    })
}

fn hidden_faces(mi: usize, meshes: &[(&String, &PolyMesh)], solids: &[Solid]) -> usize {
    let m = meshes[mi].1;
    let mut hidden = 0;
    for fi in 0..m.faces.len() {
        let f = &m.faces[fi];
        if f.verts.len() < 3 {
            continue;
        }
        let pts: Vec<Vec3> = f.verts.iter().map(|&v| m.verts[v]).collect();
        let c = pts.iter().fold(Vec3::ZERO, |a, &p| a + p) * (1.0 / pts.len() as f64);
        let covered = solids.iter().enumerate().any(|(oi, s)| {
            oi != mi && inside(s, c) && pts.iter().all(|&p| inside(s, p))
        });
        if covered {
            hidden += m.triangulate_face(fi).len();
        }
    }
    hidden
}

impl Scene {
    /// Triangle count per part and total; `cull` also estimates buried faces.
    pub fn triangle_report(&self, budget: usize, cull: bool) -> TriReport {
        let names = self.part_names();
        let meshes: Vec<(&String, &PolyMesh)> =
            names.iter().filter_map(|n| self.get_part(n).ok().map(|m| (n, &**m))).collect();
        let solids: Vec<Solid> = if cull { meshes.iter().map(|(_, m)| solid_of(m)).collect() } else { Vec::new() };
        let mut parts = Vec::with_capacity(meshes.len());
        for (i, (n, m)) in meshes.iter().enumerate() {
            let tris: usize = (0..m.faces.len()).map(|f| m.triangulate_face(f).len()).sum();
            let hidden = if cull { hidden_faces(i, &meshes, &solids) } else { 0 };
            parts.push(PartTris { name: (*n).clone(), tris, hidden });
        }
        let total = parts.iter().map(|p| p.tris).sum();
        let hidden = parts.iter().map(|p| p.hidden).sum();
        TriReport { parts, total, hidden, budget }
    }
}
