"""
REI Generator — GLB Pet Kitbash / Hybrid Assembler.
Combines body/tail from one pet GLB in library/pets/ with head/front/limbs from another.

Usage:
    python hybrid.py --body 09_Beluga_Whale.glb --head 40_Sabertooth_Tiger.glb --out out/tiger_whale_hybrid
"""
import argparse
import os
from pathlib import Path
import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
PETS_DIR = HERE / "library" / "pets"


def extract_front_head(scene: trimesh.Scene, z_fraction: float = 0.25) -> trimesh.Scene:
    """Keep geometry in the front region (head/fangs/eyes) of a +Z-facing pet."""
    bmin, bmax = scene.bounds
    z_cut = bmin[2] + (bmax[2] - bmin[2]) * z_fraction
    out = trimesh.Scene()
    for name, geom in scene.geometry.items():
        g = geom.copy()
        v = g.vertices
        # Keep faces whose centroid Z >= z_cut
        f_centers_z = v[g.faces].mean(axis=1)[:, 2]
        mask = f_centers_z >= z_cut
        if not mask.any():
            continue
        g.update_faces(mask)
        g.remove_unreferenced_vertices()
        out.add_geometry(g, node_name=f"head_{name}", geom_name=f"head_{name}")
    return out


def build_hybrid(body_glb: Path, head_glb: Path, out_dir: Path, name: str = "hybrid") -> Path:
    body_scene = trimesh.load(str(body_glb), force="scene")
    head_scene = trimesh.load(str(head_glb), force="scene")

    # Align body's longest horizontal axis to +Z if it's currently along X
    b_ext = body_scene.extents
    if b_ext[0] > b_ext[2] * 1.3:
        rot = trimesh.transformations.rotation_matrix(np.radians(90), [0, 1, 0])
        body_scene.apply_transform(rot)

    # Trim the front head of the body so the grafted head sits cleanly
    bb_min, bb_max = body_scene.bounds
    body_len = bb_max[2] - bb_min[2]
    body_cut_z = bb_max[2] - body_len * 0.42

    hybrid = trimesh.Scene()
    for gname, geom in body_scene.geometry.items():
        g = geom.copy()
        # Keep main body/tail (skip old eyes/mouth at the front tip)
        f_z = g.vertices[g.faces].mean(axis=1)[:, 2]
        mask = f_z <= body_cut_z
        if not mask.any():
            continue
        g.update_faces(mask)
        g.remove_unreferenced_vertices()
        hybrid.add_geometry(g, node_name=f"body_{gname}", geom_name=f"body_{gname}")

    # Extract head from head_glb and scale it to match body width/height
    head_part = extract_front_head(head_scene, z_fraction=0.35)
    hb_min, hb_max = head_part.bounds
    h_ext = hb_max - hb_min
    b_width = bb_max[0] - bb_min[0]
    scale = (b_width * 1.05) / max(h_ext[0], 1e-4)
    head_part.apply_scale(scale)

    # Position head at the front cut plane of the body
    hb_min, hb_max = head_part.bounds
    h_center = (hb_min + hb_max) / 2.0
    b_center_x = (bb_min[0] + bb_max[0]) / 2.0
    b_center_y = (bb_min[1] + bb_max[1]) / 2.0
    shift = np.array([b_center_x - h_center[0], b_center_y - h_center[1] + 0.5, body_cut_z - hb_min[2] - 1.5])
    head_part.apply_translation(shift)

    for gname, geom in head_part.geometry.items():
        hybrid.add_geometry(geom, node_name=gname, geom_name=gname)

    # Center final hybrid at origin
    fmin, fmax = hybrid.bounds
    hybrid.apply_translation(-(fmin + fmax) / 2.0)

    out_dir.mkdir(parents=True, exist_ok=True)
    out_glb = out_dir / f"{name}.glb"
    hybrid.export(str(out_glb))
    return out_glb


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--body", default="09_Beluga_Whale.glb")
    p.add_argument("--head", default="40_Sabertooth_Tiger.glb")
    p.add_argument("--name", default="tiger_whale_hybrid")
    p.add_argument("--out", type=Path, default=HERE / "out" / "tiger_whale_hybrid")
    args = p.parse_args()

    body_path = Path(args.body) if Path(args.body).is_file() else PETS_DIR / args.body
    head_path = Path(args.head) if Path(args.head).is_file() else PETS_DIR / args.head
    out_glb = build_hybrid(body_path, head_path, args.out, args.name)
    s = trimesh.load(str(out_glb), force="scene")
    verts = sum(len(g.vertices) for g in s.geometry.values())
    tris = sum(len(g.faces) for g in s.geometry.values())
    print(f"[+] Hybrid exported: {out_glb} ({out_glb.stat().st_size} bytes, parts={len(s.geometry)}, verts={verts}, tris={tris})")
