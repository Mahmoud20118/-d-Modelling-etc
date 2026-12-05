//! Tests for the creature-modeling toolset: hull, skin, leaf, scene preview, triangle budget, studs.

use forma_core::budget::DEFAULT_TRI_BUDGET;
use forma_core::math::Vec3;
use forma_core::preview::PreviewSpec;
use forma_core::primitives::make_box;
use forma_core::solids::{apply_studs, make_hull, make_leaf, make_skin};
use forma_core::{Material, MeshInvariants, PolyMesh, Scene};

fn v(x: f64, y: f64, z: f64) -> Vec3 {
    Vec3::new(x, y, z)
}

fn cube_corners() -> Vec<Vec3> {
    let mut p = Vec::new();
    for &x in &[0.0, 1.0] {
        for &y in &[0.0, 1.0] {
            for &z in &[0.0, 1.0] {
                p.push(v(x, y, z));
            }
        }
    }
    p
}

fn assert_closed_solid(m: &PolyMesh, volume: f64) {
    let inv = MeshInvariants::compute(m);
    assert!(inv.watertight, "not watertight");
    assert_eq!(inv.non_manifold_edges, 0);
    assert!(inv.consistent_winding, "inconsistent winding");
    assert!((m.signed_volume() - volume).abs() < 1e-6, "volume {} != {volume}", m.signed_volume());
}

fn colored(mut m: PolyMesh, rgb: [f32; 3]) -> PolyMesh {
    m.assign_material(
        Material { name: "c".into(), color: [rgb[0], rgb[1], rgb[2], 1.0], metallic: 0.1, roughness: 0.5, studs: false },
        None,
    );
    m
}

#[test]
fn hull_of_cube_is_watertight_with_unit_volume() {
    assert_closed_solid(&make_hull(&cube_corners(), 1).unwrap(), 1.0);
}

#[test]
fn hull_drops_coplanar_duplicate_and_interior_points() {
    let mut p = cube_corners();
    p.extend([v(0.5, 0.5, 0.0), v(0.5, 0.5, 1.0), v(0.0, 0.5, 0.5), v(0.5, 0.5, 0.5), v(0.2, 0.3, 0.4)]);
    p.extend(cube_corners()); // duplicates
    let h = make_hull(&p, 1).unwrap();
    assert_closed_solid(&h, 1.0);
    assert_eq!(h.verts.len(), 8, "only the 8 corners are hull vertices");
}

#[test]
fn hull_of_tetra_and_skew_cloud() {
    assert_closed_solid(&make_hull(&[v(0., 0., 0.), v(1., 0., 0.), v(0., 1., 0.), v(0., 0., 1.)], 1).unwrap(), 1.0 / 6.0);
    let cloud: Vec<Vec3> = (0..60)
        .map(|i| {
            let t = i as f64;
            v((t * 0.7).sin() * 2.0, (t * 1.3).cos() * 1.5, (t * 0.37).sin() + t * 0.01)
        })
        .collect();
    let h = make_hull(&cloud, 1).unwrap();
    let inv = MeshInvariants::compute(&h);
    assert!(inv.watertight && inv.non_manifold_edges == 0 && inv.consistent_winding);
    assert!(h.signed_volume() > 0.0);
}

#[test]
fn hull_rejects_degenerate_input() {
    assert!(make_hull(&[v(0., 0., 0.), v(1., 0., 0.), v(0., 1., 0.)], 1).is_err());
    let flat = [v(0., 0., 0.), v(1., 0., 0.), v(1., 1., 0.), v(0., 1., 0.), v(0.5, 0.5, 0.0)];
    assert!(make_hull(&flat, 1).unwrap_err().contains("coplanar"));
    let line = [v(0., 0., 0.), v(1., 0., 0.), v(2., 0., 0.), v(3., 0., 0.)];
    assert!(make_hull(&line, 1).is_err());
    assert!(make_hull(&[v(f64::NAN, 0., 0.), v(1., 0., 0.), v(0., 1., 0.), v(0., 0., 1.)], 1).is_err());
}

fn square_ring(r: f64, z: f64, n: usize) -> Vec<Vec3> {
    (0..n)
        .map(|i| {
            let a = std::f64::consts::TAU * i as f64 / n as f64;
            v(r * a.cos(), r * a.sin(), z)
        })
        .collect()
}

#[test]
fn skin_keeps_exact_ring_points_and_is_closed() {
    for n in [6usize, 8] {
        let rings = vec![square_ring(1.0, 0.0, n), square_ring(0.7, 1.0, n), square_ring(0.4, 2.0, n)];
        let m = make_skin(&rings, true, 1).unwrap();
        assert_eq!(m.verts.len(), 3 * n, "no resampling");
        let inv = MeshInvariants::compute(&m);
        assert!(inv.watertight && inv.non_manifold_edges == 0 && inv.consistent_winding);
        assert!(m.signed_volume() > 0.0);
    }
}

#[test]
fn skin_is_outward_for_either_ring_order_and_supports_tip() {
    let up = vec![square_ring(1.0, 0.0, 6), square_ring(0.5, 1.0, 6), vec![v(0.0, 0.0, 2.0)]];
    let a = make_skin(&up, true, 1).unwrap();
    let mut down = up.clone();
    down.reverse();
    let b = make_skin(&down, true, 1).unwrap();
    assert!(a.signed_volume() > 0.0 && b.signed_volume() > 0.0);
    assert!((a.signed_volume() - b.signed_volume()).abs() < 1e-9);
    assert!(MeshInvariants::compute(&b).watertight);
}

#[test]
fn skin_rejects_mismatched_rings_and_open_skins() {
    assert!(make_skin(&[square_ring(1.0, 0.0, 6)], true, 1).is_err());
    assert!(make_skin(&[square_ring(1.0, 0.0, 6), square_ring(1.0, 1.0, 8)], true, 1).is_err());
    assert!(make_skin(&[square_ring(1.0, 0.0, 6), square_ring(1.0, 1.0, 6)], false, 1).is_err());
}

#[test]
fn leaf_plain_and_notched_are_closed_with_right_extents() {
    for notch in [0.0, 0.5] {
        let m = make_leaf(3.0, 1.0, 0.2, 0.45, notch, 1).unwrap();
        let inv = MeshInvariants::compute(&m);
        assert!(inv.watertight && inv.non_manifold_edges == 0 && inv.consistent_winding, "notch={notch}");
        let bb = m.aabb();
        assert!((bb.max.z - 3.0).abs() < 1e-9 && bb.min.z.abs() < 1e-9);
        assert!((bb.size().x - 1.0).abs() < 1e-9 && (bb.size().y - 0.2).abs() < 1e-9);
        assert!(m.signed_volume() > 0.0);
    }
    assert!(make_leaf(3.0, 1.0, 0.2, 0.45, 2.0, 1).is_err(), "notch longer than taper");
    assert!(make_leaf(0.0, 1.0, 0.2, 0.45, 0.0, 1).is_err());
}

fn two_color_scene() -> Scene {
    let mut s = Scene::new();
    s.set_part("red", colored(make_box(1.0, 1.0, 1.0, 1), [0.9, 0.1, 0.1])).unwrap();
    let mut g = colored(make_box(1.0, 1.0, 1.0, 1), [0.1, 0.9, 0.1]);
    g.translate(v(3.0, 0.0, 0.0));
    s.set_part("head_green", g).unwrap();
    let mut b = colored(make_box(1.0, 1.0, 1.0, 1), [0.1, 0.1, 0.9]);
    b.translate(v(6.0, 0.0, 0.0));
    s.set_part("tail_blue", b).unwrap();
    s
}

fn dominant_counts(rgb: &[u8]) -> (usize, usize, usize) {
    let (mut r, mut g, mut b) = (0, 0, 0);
    for p in rgb.chunks(3) {
        let (pr, pg, pb) = (p[0] as i32, p[1] as i32, p[2] as i32);
        if pr > pg + 50 && pr > pb + 50 {
            r += 1;
        } else if pg > pr + 50 && pg > pb + 50 {
            g += 1;
        } else if pb > pr + 50 && pb > pg + 50 {
            b += 1;
        }
    }
    (r, g, b)
}

#[test]
fn scene_preview_draws_every_part_with_its_own_colour() {
    let s = two_color_scene();
    let (info, rgb) = s.render_scene_rgb(&PreviewSpec::default(), 600).unwrap();
    assert_eq!(info.parts_drawn.len(), 3);
    assert_eq!((info.width, info.height), (600, 600));
    let (r, g, b) = dominant_counts(&rgb);
    assert!(r > 500 && g > 500 && b > 500, "all three colours must be visible: {r} {g} {b}");
}

#[test]
fn scene_preview_close_up_by_part_group_and_region() {
    let s = two_color_scene();
    let spec = PreviewSpec { parts: vec!["head*".into()], views: vec!["front".into()], ..Default::default() };
    let (info, rgb) = s.render_scene_rgb(&spec, 400).unwrap();
    assert_eq!(info.parts_drawn, vec!["head_green".to_string()]);
    let (r, g, b) = dominant_counts(&rgb);
    assert!(g > 2000 && r == 0 && b == 0, "only green, large: {r} {g} {b}");

    // Region around x=6 selects only the blue tail.
    let spec = PreviewSpec { region: Some([5.0, -1.0, -1.0, 7.0, 1.0, 1.0]), views: vec!["front".into()], ..Default::default() };
    let (info, rgb) = s.render_scene_rgb(&spec, 400).unwrap();
    assert_eq!(info.parts_drawn, vec!["tail_blue".to_string()]);
    let (r, g, b) = dominant_counts(&rgb);
    assert!(b > 2000 && r == 0 && g == 0);
}

#[test]
fn scene_preview_errors_are_clear() {
    let s = two_color_scene();
    let spec = PreviewSpec { parts: vec!["nope*".into()], ..Default::default() };
    assert!(s.render_scene_rgb(&spec, 300).unwrap_err().to_string().contains("selected no parts"));
    let spec = PreviewSpec { views: vec!["sideways".into()], ..Default::default() };
    assert!(s.render_scene_rgb(&spec, 300).unwrap_err().to_string().contains("unknown view"));
    assert!(Scene::new().render_scene_rgb(&PreviewSpec::default(), 300).is_err());
}

#[test]
fn scene_preview_png_is_a_png() {
    let s = two_color_scene();
    let p = std::env::temp_dir().join("forma_creature_preview_test.png");
    s.render_scene_png(&p, &PreviewSpec::default(), 300).unwrap();
    let bytes = std::fs::read(&p).unwrap();
    assert_eq!(&bytes[..8], &[0x89, b'P', b'N', b'G', 0x0d, 0x0a, 0x1a, 0x0a]);
    let _ = std::fs::remove_file(p);
}

#[test]
fn triangle_report_counts_parts_and_buried_faces() {
    let mut s = Scene::new();
    s.set_part("big", make_box(4.0, 4.0, 4.0, 1)).unwrap();
    s.set_part("buried", make_box(1.0, 1.0, 1.0, 1)).unwrap(); // fully inside big
    let mut far = make_box(1.0, 1.0, 1.0, 1);
    far.translate(v(10.0, 0.0, 0.0));
    s.set_part("far", far).unwrap();
    let r = s.triangle_report(DEFAULT_TRI_BUDGET, true);
    assert_eq!(r.total, 36);
    assert_eq!(r.hidden, 12, "only the buried box is hidden");
    assert_eq!(r.visible(), 24);
    assert!(r.to_text(10).contains("OK"));
    let over = s.triangle_report(10, true);
    assert!(over.to_text(10).contains("OVER budget by 14"));
    assert_eq!(s.triangle_report(100, false).hidden, 0);
}

#[test]
fn studs_add_uvs_and_scene_glb_embeds_flat_texture() {
    let mut m = colored(make_box(1.0, 1.0, 1.0, 1), [0.5, 0.5, 0.9]);
    apply_studs(&mut m, 0.25).unwrap();
    assert!(m.faces.iter().all(|f| f.uvs.len() == f.verts.len()));
    // A 1-unit face spans 4 stud cells.
    let f = &m.faces[0];
    let (umin, umax) = f.uvs.iter().fold((f32::MAX, f32::MIN), |a, u| (a.0.min(u[0]), a.1.max(u[0])));
    assert!((umax - umin - 4.0).abs() < 1e-4);
    assert!(apply_studs(&mut m, 0.0).is_err());

    let mut s = Scene::new();
    s.set_part("studded", m).unwrap();
    s.set_part("plain", colored(make_box(1.0, 1.0, 1.0, 1), [0.1, 0.1, 0.1])).unwrap();
    let glb = s.export_scene_glb_bytes(true).unwrap();
    let text = String::from_utf8_lossy(&glb);
    assert!(text.contains("baseColorTexture") && text.contains("image/png") && text.contains("\"wrapS\":10497"));
    // Without studs there is no texture block.
    let mut s2 = Scene::new();
    s2.set_part("plain", colored(make_box(1.0, 1.0, 1.0, 1), [0.1, 0.1, 0.1])).unwrap();
    assert!(!String::from_utf8_lossy(&s2.export_scene_glb_bytes(true).unwrap()).contains("baseColorTexture"));
}
