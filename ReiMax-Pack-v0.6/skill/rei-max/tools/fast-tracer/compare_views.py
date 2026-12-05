"""Fast local visual comparison for rei-hybrid (DINOv2-Small quantized ONNX, 24.45 MB).

Compares a reference image against a Blender render 100% locally on CPU in <1 second:
  - Global DINOv2 structural similarity (0.0 to 1.0)
  - Spatial 14x14 patch-by-patch mismatch heatmap (highlights exact wrong regions in red)
  - 3x3 named region scores (top_left .. bottom_right) + worst regions list for Claude
  - Foreground silhouette IoU + side-by-side visual diff PNG

Usage:
  python compare_views.py <reference.png> <render.png> --out <out_dir> [--size 224]
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

MODELS_ROOT = Path(os.environ.get("REI_MODELS_DIR", str(Path.home() / "rei-briefs" / "models")))
DINO_MODEL = Path(
    os.environ.get("REI_DINO_MODEL", str(MODELS_ROOT / "dinov2-small" / "model_quantized.onnx"))
)
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)

REGION_NAMES = [
    ["top_left", "top_center", "top_right"],
    ["mid_left", "center", "mid_right"],
    ["bottom_left", "bottom_center", "bottom_right"],
]


def _read_bgr(path: Path) -> np.ndarray:
    buf = np.fromfile(str(path), dtype=np.uint8)
    img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(f"Cannot read image: {path}")
    return img


def _write_png(path: Path, img: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, enc = cv2.imencode(".png", img)
    if not ok:
        raise RuntimeError(f"Failed to encode PNG: {path}")
    enc.tofile(str(path))


def _prep(img_bgr: np.ndarray, size: int) -> np.ndarray:
    size = max(14, (size // 14) * 14)
    rgb = cv2.cvtColor(cv2.resize(img_bgr, (size, size), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
    arr = (rgb.astype(np.float32) / 255.0 - MEAN) / STD
    return np.transpose(arr, (2, 0, 1))[None, ...]


def _cosine(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    an = a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-8)
    bn = b / np.maximum(np.linalg.norm(b, axis=-1, keepdims=True), 1e-8)
    return np.sum(an * bn, axis=-1)


def _foreground_mask(img_bgr: np.ndarray, size: int = 256) -> np.ndarray:
    small = cv2.resize(img_bgr, (size, size), interpolation=cv2.INTER_AREA)
    border = np.concatenate([small[0, :], small[-1, :], small[:, 0], small[:, -1]], axis=0)
    bg = np.median(border.astype(np.float32), axis=0)
    dist = np.linalg.norm(small.astype(np.float32) - bg[None, None, :], axis=-1)
    return dist > 22.0


def compare(ref_path: Path, ren_path: Path, out_dir: Path, size: int = 224, threads: int = 2) -> dict:
    if not DINO_MODEL.is_file():
        raise FileNotFoundError(f"Missing DINOv2 ONNX model: {DINO_MODEL}")
    t0 = time.perf_counter()
    size = max(14, (size // 14) * 14)
    grid = size // 14

    ref_bgr = _read_bgr(ref_path)
    ren_bgr = _read_bgr(ren_path)

    opts = ort.SessionOptions()
    opts.intra_op_num_threads = threads
    opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    sess = ort.InferenceSession(str(DINO_MODEL), opts, providers=["CPUExecutionProvider"])
    in_name = sess.get_inputs()[0].name

    batch = np.concatenate([_prep(ref_bgr, size), _prep(ren_bgr, size)], axis=0)
    feats = sess.run(None, {in_name: batch})[0]  # [2, 1 + grid*grid, 384]

    cls_sim = float(_cosine(feats[0, 0], feats[1, 0]))
    patch_sim = _cosine(feats[0, 1:], feats[1, 1:]).reshape(grid, grid)
    mean_patch_sim = float(np.mean(patch_sim))

    # 3x3 region summary
    regions: dict[str, float] = {}
    ys = np.array_split(np.arange(grid), 3)
    xs = np.array_split(np.arange(grid), 3)
    for r in range(3):
        for c in range(3):
            sub = patch_sim[np.ix_(ys[r], xs[c])]
            regions[REGION_NAMES[r][c]] = round(float(np.mean(sub)), 4)

    worst_regions = [k for k, _ in sorted(regions.items(), key=lambda kv: kv[1])[:3]]

    # Silhouette IoU
    m_ref = _foreground_mask(ref_bgr)
    m_ren = _foreground_mask(ren_bgr)
    inter = int(np.count_nonzero(m_ref & m_ren))
    union = int(np.count_nonzero(m_ref | m_ren))
    sil_iou = round(inter / union, 4) if union else 0.0

    # Visual 3-panel comparison: Reference | Render | Mismatch Heatmap on Render
    panel = 384
    ref_p = cv2.resize(ref_bgr, (panel, panel), interpolation=cv2.INTER_AREA)
    ren_p = cv2.resize(ren_bgr, (panel, panel), interpolation=cv2.INTER_AREA)
    diff_map = np.clip(1.0 - patch_sim, 0.0, 1.0)
    lo, hi = float(np.percentile(diff_map, 10)), float(np.percentile(diff_map, 98))
    if hi - lo > 1e-4:
        diff_vis = np.clip((diff_map - lo) / (hi - lo), 0.0, 1.0)
    else:
        diff_vis = diff_map
    heat = cv2.applyColorMap(
        cv2.resize((diff_vis * 255).astype(np.uint8), (panel, panel), interpolation=cv2.INTER_CUBIC),
        cv2.COLORMAP_JET,
    )
    blended = cv2.addWeighted(ren_p, 0.55, heat, 0.45, 0)
    strip = np.concatenate([ref_p, ren_p, blended], axis=1)

    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{ref_path.stem}_vs_{ren_path.stem}"
    diff_png = out_dir / f"{stem}_diff.png"
    diff_json = out_dir / f"{stem}_diff.json"
    _write_png(diff_png, strip)

    elapsed = time.perf_counter() - t0
    verdict = (
        "STRONG_MATCH"
        if cls_sim >= 0.85 and mean_patch_sim >= 0.70
        else "PARTIAL_MATCH"
        if cls_sim >= 0.65
        else "MISMATCH"
    )
    report = {
        "verdict": verdict,
        "elapsed_s": round(elapsed, 3),
        "global_similarity": round(cls_sim, 4),
        "mean_patch_similarity": round(mean_patch_sim, 4),
        "silhouette_iou": sil_iou,
        "worst_regions": worst_regions,
        "regions": regions,
        "diff_png": str(diff_png),
        "reference": str(ref_path),
        "render": str(ren_path),
    }
    diff_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> int:
    p = argparse.ArgumentParser(description="Fast local DINOv2-Small visual comparison")
    p.add_argument("reference")
    p.add_argument("render")
    p.add_argument("--out", required=True)
    p.add_argument("--size", type=int, default=224, help="Input size (multiple of 14; 224=fast, 336=higher detail)")
    p.add_argument("--threads", type=int, default=2)
    args = p.parse_args()
    rep = compare(Path(args.reference), Path(args.render), Path(args.out), size=args.size, threads=args.threads)
    print(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
