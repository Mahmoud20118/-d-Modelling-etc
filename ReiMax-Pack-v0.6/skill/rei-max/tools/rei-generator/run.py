"""
REI Fast Generator CLI Runner.
Instant local generation of low-poly faceted animals from compact JSON recipes.

Usage:
    python run.py recipes/frost_wolf.json --out out/frost_wolf
    python run.py recipes/frost_wolf.json --out out/frost_wolf --check
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT_DIR = HERE.parent / "faceted-creature-kit"

DEFAULT_BLENDERS = [
    Path(r"%USERPROFILE%\AppData\Local\BlenderHeadless\blender-4.5.15-windows-x64\blender.exe"),
    Path(r"%USERPROFILE%\AppData\Local\bloxbot\blender-tools\blender-5.2.3\blender-5.2.3-windows-x64\blender.exe"),
]


def find_blender() -> str:
    env_b = os.environ.get("BLENDER_EXE")
    if env_b and Path(env_b).is_file():
        return env_b
    for cand in DEFAULT_BLENDERS:
        if cand.is_file():
            return str(cand)
    found = shutil.which("blender")
    if found:
        return found
    raise FileNotFoundError("Could not locate blender.exe. Set BLENDER_EXE environment variable.")


def write_studio_model_py(recipe_path: Path, out_dir: Path) -> Path:
    """Emit a tiny model.py wrapper so quick.py / studio.py can inspect and QA any recipe."""
    model_py = out_dir / "model.py"
    code = f'''"""Auto-generated studio.py wrapper for {recipe_path.name}."""
import json
import sys
from pathlib import Path

sys.path.insert(0, r"{HERE}")
import engine  # noqa: E402

RECIPE = json.loads(Path(r"{recipe_path.resolve()}").read_text(encoding="utf-8"))


def build():
    engine.build_creature(RECIPE)
'''
    model_py.write_text(code, encoding="utf-8")
    return model_py


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a low-poly faceted animal from a JSON recipe.")
    parser.add_argument("recipe", type=Path, help="Path to JSON recipe file")
    parser.add_argument("--out", type=Path, required=True, help="Output folder")
    parser.add_argument("--check", action="store_true", help="Also run quick.py render & QA gate")
    args = parser.parse_args()

    recipe_path = args.recipe.resolve()
    if not recipe_path.is_file():
        parser.error(f"Recipe not found: {recipe_path}")

    recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
    name = recipe.get("name", recipe_path.stem)

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    glb_path = out_dir / f"{name}.glb"
    blend_path = out_dir / f"{name}.blend"

    # Always emit a studio-compatible model.py alongside the output
    write_studio_model_py(recipe_path, out_dir)

    blender = find_blender()
    cmd = [
        blender,
        "-b",
        "-noaudio",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "-P",
        str(HERE / "engine.py"),
        "--",
        str(recipe_path),
        str(glb_path),
        str(blend_path),
    ]
    env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    res = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    for line in (res.stdout + "\n" + res.stderr).splitlines():
        if line.startswith(("[+]", "[OK]", "[!]", "Error", "Traceback")):
            print(line)
    if res.returncode != 0:
        print(res.stderr)
        return res.returncode

    if args.check:
        quick_py = KIT_DIR / "quick.py"
        if quick_py.is_file():
            print("[*] Running faceted-creature-kit quick.py QA check...")
            qres = subprocess.run([sys.executable, str(quick_py), str(out_dir)], env=env)
            return qres.returncode
        print(f"[!] quick.py not found at {quick_py}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
