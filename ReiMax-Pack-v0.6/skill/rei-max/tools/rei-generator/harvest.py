"""
REI Fast Generator — Hero Part Harvester.
Registers the latest approved hero creature .py scripts into the immutable library/
catalog so future recipes can mix, match, override, or fork their components
without ever deleting or mutating the original hero asset.

Usage:
    python harvest.py <source_script_or_dir> --name <hero_name> --parts torso,head,legs,mane,tail --notes "..."
"""
import argparse
import json
import os
import shutil
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIB_DIR = HERE / "library"
CATALOG_PATH = LIB_DIR / "catalog.json"


def load_catalog() -> dict:
    if CATALOG_PATH.is_file():
        # utf-8-sig: the catalog may carry a BOM (e.g. written by PowerShell)
        cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8-sig"))
        cat.setdefault("heroes", {})
        return cat
    return {"version": 1, "heroes": {}}


def save_catalog(cat: dict):
    LIB_DIR.mkdir(parents=True, exist_ok=True)
    # write-then-replace so an interrupted save never truncates the existing catalog
    tmp = CATALOG_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cat, indent=2), encoding="utf-8")
    os.replace(tmp, CATALOG_PATH)


def _check_name(name: str):
    """Hero/variant names are single folder names inside library/ (no paths, no '..')."""
    if not name or name in (".", "..", "variants") or any(c in name for c in '/\\:'):
        raise ValueError(f"Invalid library name: {name!r}")


def harvest(source: Path, name: str, parts: list, notes: str = "", extra_files: list = None):
    src = source.resolve()
    if not src.exists():
        raise FileNotFoundError(f"Source not found: {src}")

    _check_name(name)
    dest_dir = LIB_DIR / name
    # Library is append-only: never overwrite an existing hero entry or its files
    if name in load_catalog().get("heroes", {}) or dest_dir.exists():
        raise FileExistsError(f"Hero '{name}' already exists in {LIB_DIR}; harvest under a new name or use 'fork'")
    dest_dir.mkdir(parents=True)

    saved_files = []
    if src.is_file():
        target = dest_dir / src.name
        shutil.copy2(src, target)
        saved_files.append(src.name)
    else:
        for py in sorted(src.glob("*.py")):
            shutil.copy2(py, dest_dir / py.name)
            saved_files.append(py.name)

    for ef in extra_files or []:
        ep = Path(ef).resolve()
        if not ep.is_file():
            raise FileNotFoundError(f"Extra file not found: {ep}")
        if (dest_dir / ep.name).exists():
            raise FileExistsError(f"Extra file name clashes with an already harvested file: {ep.name}")
        shutil.copy2(ep, dest_dir / ep.name)
        saved_files.append(ep.name)

    cat = load_catalog()
    cat["heroes"][name] = {
        "name": name,
        "source_path": str(src),
        "harvested_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "files": saved_files,
        "parts": parts,
        "notes": notes,
        "immutable": True,
    }
    save_catalog(cat)
    print(f"[+] Harvested '{name}' ({len(saved_files)} files, parts={parts}) -> {dest_dir}")


def fork_part(hero_name: str, new_name: str):
    """Non-destructive fork: clone a hero's module folder so edits never alter the original."""
    _check_name(hero_name)
    _check_name(new_name)
    src_dir = LIB_DIR / hero_name
    if not src_dir.is_dir():
        raise FileNotFoundError(f"Hero '{hero_name}' not found in {LIB_DIR}")
    dst_dir = LIB_DIR / "variants" / new_name
    if dst_dir.exists():
        raise FileExistsError(f"Variant '{new_name}' already exists at {dst_dir}; pick a new name")
    shutil.copytree(src_dir, dst_dir)
    print(f"[+] Forked '{hero_name}' -> {dst_dir} (original untouched)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Harvest or fork hero creature modules.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add", help="Harvest latest approved hero script(s) into library/")
    p_add.add_argument("source", type=Path)
    p_add.add_argument("--name", required=True)
    p_add.add_argument("--parts", default="torso,neck,head,legs,paws,fur,tail")
    p_add.add_argument("--notes", default="")
    p_add.add_argument("--extra", action="append", default=[])

    p_fork = sub.add_parser("fork", help="Clone an existing hero into library/variants/<new_name>")
    p_fork.add_argument("hero")
    p_fork.add_argument("new_name")

    p_ls = sub.add_parser("list", help="List all harvested heroes in catalog")

    args = parser.parse_args()
    if args.cmd == "add":
        parts = [p.strip() for p in args.parts.split(",") if p.strip()]
        harvest(args.source, args.name, parts, args.notes, args.extra)
    elif args.cmd == "fork":
        fork_part(args.hero, args.new_name)
    elif args.cmd == "list":
        cat = load_catalog()
        for k, v in cat.get("heroes", {}).items():
            print(f"- {k}: parts={v['parts']} ({v['harvested_at']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
