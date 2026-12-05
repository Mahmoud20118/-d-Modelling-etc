"""
REI Fast Generator Engine — built directly on faceted-creature-kit/kit.py.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT_DIR = HERE.parent / "faceted-creature-kit"

for p in (str(HERE), str(KIT_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy  # noqa: E402
import kit  # noqa: E402
from modules.antlers import build_antlers  # noqa: E402
from modules.archetypes import resolve_recipe  # noqa: E402
from modules.armour import build_armour  # noqa: E402
from modules.body import build_neck, build_torso  # noqa: E402
from modules.fur_and_tail import build_fur, build_tail_and_gear  # noqa: E402
from modules.head import build_head  # noqa: E402
from modules.hero_spirit import build_hero_spirit  # noqa: E402
from modules.legs import build_legs, build_paws  # noqa: E402
from modules.palette import register_palette  # noqa: E402


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for block in list(bpy.data.meshes):
        bpy.data.meshes.remove(block)
    for block in list(bpy.data.materials):
        bpy.data.materials.remove(block)
    for img in list(bpy.data.images):
        bpy.data.images.remove(img)


def build_creature(recipe: dict):
    cfg = resolve_recipe(recipe)
    colors = register_palette(kit, recipe.get("palette", {}), recipe.get("glowing"))

    ts = cfg.get("torso_scale", {})
    kit.space(
        sx=float(ts.get("sx", 1.0)),
        su=float(ts.get("su", 1.0)),
        sv=float(ts.get("sv", 1.0)),
        du=0.0,
        dv=0.0,
        push=0.0,
    )

    if recipe.get("builder") == "hero_traced" or recipe.get("archetype") == "jungle_spirit":
        build_hero_spirit(kit, cfg, colors)
        kit.clean_up(flat=0.4)
        kit.stud_uvs()
        kit.space()
        return

    torso_obj = build_torso(kit, cfg, colors)
    neck_obj = build_neck(kit, cfg, colors)
    leg_objs, fore_table, hind_table = build_legs(kit, cfg, colors)

    body = kit.union("torso", [torso_obj, neck_obj] + leg_objs)

    build_paws(kit, cfg, colors, fore_table, hind_table)
    head_info = build_head(kit, cfg, colors)
    build_antlers(kit, head_info, cfg, colors)
    build_armour(kit, cfg, colors, fore_table, hind_table)
    build_fur(kit, body, cfg, colors)
    build_tail_and_gear(kit, cfg, colors)

    kit.clean_up()
    kit.stud_uvs()
    kit.space()


def generate_from_recipe(recipe: dict, output_glb: str, output_blend: str = None):
    clear_scene()
    build_creature(recipe)

    mesh_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    tri_count = sum(
        sum(max(0, len(p.vertices) - 2) for p in o.data.polygons)
        for o in mesh_objs
    )
    vert_count = sum(len(o.data.vertices) for o in mesh_objs)
    budget = int(recipe.get("triangle_budget", 7000))

    print(f"[+] Built '{recipe.get('name', 'Creature')}': {len(mesh_objs)} parts, {vert_count} verts, {tri_count} triangles")
    if tri_count > budget:
        print(f"[!] WARNING: Triangle count ({tri_count}) exceeds budget ({budget})")
    else:
        print(f"[OK] Within triangle budget ({tri_count} / {budget})")

    out_glb = Path(output_glb).resolve()
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in mesh_objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out_glb), export_format="GLB", use_selection=True)
    print(f"[+] Exported GLB: {out_glb}")

    if output_blend:
        out_blend = Path(output_blend).resolve()
        out_blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
        print(f"[+] Saved Blend:  {out_blend}")


if __name__ == "__main__":
    argv = sys.argv
    if "--" in argv:
        args = argv[argv.index("--") + 1 :]
        if len(args) >= 2:
            recipe_path = Path(args[0])
            glb_path = args[1]
            blend_path = args[2] if len(args) > 2 else None
            recipe_data = json.loads(recipe_path.read_text(encoding="utf-8"))
            generate_from_recipe(recipe_data, glb_path, blend_path)
