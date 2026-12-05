//! Whole-scene preview: every selected part drawn together with its own flat colour.
//!
//! The legacy `Scene::render_preview` shows only the last-modified part. These helpers merge
//! parts (colours survive via `PolyMesh::append_mesh`) and render front/side/back/3-quarter
//! sheets, optionally restricted to a part group or a bounding region (close-ups).

use crate::math::{Aabb, Vec3};
use crate::mesh::PolyMesh;
use crate::scene::{Scene, SceneError};

/// Default sheet: front, side, back and three-quarter views.
pub const DEFAULT_VIEWS: [&str; 4] = ["front", "side", "back", "3q"];

/// Which parts / views a scene preview should draw.
#[derive(Debug, Clone, Default)]
pub struct PreviewSpec {
    /// Part selectors: exact name, `prefix*`, `*suffix` or `*infix*`. Empty = all parts.
    pub parts: Vec<String>,
    /// Region `[x0,y0,z0,x1,y1,z1]`: only parts whose bounding box touches it are drawn and the
    /// cameras frame the region itself.
    pub region: Option<[f64; 6]>,
    /// View names; empty = [`DEFAULT_VIEWS`].
    pub views: Vec<String>,
}

/// What a preview actually drew.
#[derive(Debug, Clone)]
pub struct PreviewInfo {
    pub parts_drawn: Vec<String>,
    pub triangles: usize,
    pub width: usize,
    pub height: usize,
}

fn matches_selector(name: &str, pat: &str) -> bool {
    let (starts, ends) = (pat.starts_with('*'), pat.ends_with('*') && pat.len() > 1);
    let core = pat.trim_matches('*');
    match (starts, ends) {
        (true, true) => name.contains(core),
        (true, false) => name.ends_with(core),
        (false, true) => name.starts_with(core),
        (false, false) => name == pat,
    }
}

fn region_aabb(r: &[f64; 6]) -> Aabb {
    let mut bb = Aabb::empty();
    bb.include(Vec3::new(r[0].min(r[3]), r[1].min(r[4]), r[2].min(r[5])));
    bb.include(Vec3::new(r[0].max(r[3]), r[1].max(r[4]), r[2].max(r[5])));
    bb
}

impl Scene {
    /// Names of the parts `spec` selects (sorted, as the scene stores them).
    pub fn select_parts(&self, spec: &PreviewSpec) -> Result<Vec<String>, SceneError> {
        let region = spec.region.as_ref().map(region_aabb);
        let mut out = Vec::new();
        for name in self.part_names() {
            if !spec.parts.is_empty() && !spec.parts.iter().any(|p| matches_selector(&name, p)) {
                continue;
            }
            if let Some(rb) = &region {
                let pb = self.get_part(&name)?.aabb();
                if !pb.overlaps(rb, 1e-9) {
                    continue;
                }
            }
            out.push(name);
        }
        if out.is_empty() {
            return Err(if self.part_names().is_empty() {
                SceneError::EmptyScene
            } else {
                SceneError::OpFailed(format!(
                    "preview selected no parts (parts={:?} region={:?}; scene has: {})",
                    spec.parts,
                    spec.region,
                    self.part_names().join(", ")
                ))
            });
        }
        Ok(out)
    }

    /// One mesh holding every named part, materials (colours) preserved.
    pub fn scene_mesh(&self, names: &[String]) -> Result<PolyMesh, SceneError> {
        let mut out = PolyMesh::new();
        for n in names {
            out.append_mesh(self.get_part(n)?);
        }
        Ok(out)
    }

    /// Render the selected parts as a multi-view sheet. Returns `(info, rgb)`.
    pub fn render_scene_rgb(
        &self,
        spec: &PreviewSpec,
        size: usize,
    ) -> Result<(PreviewInfo, Vec<u8>), SceneError> {
        let names = self.select_parts(spec)?;
        let mesh = self.scene_mesh(&names)?;
        let views: Vec<&str> = if spec.views.is_empty() {
            DEFAULT_VIEWS.to_vec()
        } else {
            spec.views.iter().map(|s| s.as_str()).collect()
        };
        let frame: Option<Vec<Vec3>> = spec.region.as_ref().map(|r| {
            let bb = region_aabb(r);
            let (a, b) = (bb.min, bb.max);
            let mut pts = Vec::with_capacity(8);
            for &x in &[a.x, b.x] {
                for &y in &[a.y, b.y] {
                    for &z in &[a.z, b.z] {
                        pts.push(Vec3::new(x, y, z));
                    }
                }
            }
            pts
        });
        let (w, h, rgb) = crate::render::render_sheet_rgb(&mesh, size, &views, frame.as_deref())
            .map_err(SceneError::OpFailed)?;
        let triangles = (0..mesh.faces.len()).map(|f| mesh.triangulate_face(f).len()).sum();
        Ok((PreviewInfo { parts_drawn: names, triangles, width: w, height: h }, rgb))
    }

    /// Render the selected parts and write a PNG.
    pub fn render_scene_png(
        &self,
        path: &std::path::Path,
        spec: &PreviewSpec,
        size: usize,
    ) -> Result<PreviewInfo, SceneError> {
        let (info, rgb) = self.render_scene_rgb(spec, size)?;
        let bytes = crate::render::encode_png(info.width as u32, info.height as u32, &rgb);
        std::fs::write(path, bytes).map_err(|e| SceneError::OpFailed(format!("write {}: {e}", path.display())))?;
        Ok(info)
    }
}
