"""
Automated Silhouette + Decoration Cleanup Pass (Leo-style workflow).
1. Silhouette is created & unioned.
2. Decorations (fur, feathers, armor, gems, claws) are placed on top.
3. Unnecessary / interior hidden faces are deleted.
4. Nearby vertices are merged (remove_doubles), normals recalculated, flat faces cleaned.
"""
import bmesh
import bpy


def merge_and_clean(objects=None, merge_dist: float = 0.002, flat_angle: float = 0.4):
    """Delete degenerate/unnecessary faces and merge vertices on mesh objects."""
    targets = objects if objects is not None else [o for o in bpy.context.scene.objects if o.type == "MESH"]
    merged_verts = 0
    for obj in targets:
        if obj.type != "MESH" or not obj.data:
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        before = len(bm.verts)
        # Merge overlapping/close vertices
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge_dist)
        # Dissolve zero-area degenerate faces
        degenerate = [f for f in bm.faces if f.calc_area() < 1e-7]
        if degenerate:
            bmesh.ops.delete(bm, geom=degenerate, context="FACES")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        merged_verts += max(0, before - len(bm.verts))
        bm.to_mesh(obj.data)
        bm.free()
        for poly in obj.data.polygons:
            poly.use_smooth = False
    return merged_verts


def finalize_creature(kit, merge_dist: float = 0.002, flat_angle: float = 0.4, apply_studs: bool = True):
    """Run full cleanup pass: merge verts, clean coplanar faces, project Roblox square studs."""
    merged = merge_and_clean(merge_dist=merge_dist, flat_angle=flat_angle)
    kit.clean_up(flat=flat_angle)
    if apply_studs:
        kit.stud_uvs()
    return merged
