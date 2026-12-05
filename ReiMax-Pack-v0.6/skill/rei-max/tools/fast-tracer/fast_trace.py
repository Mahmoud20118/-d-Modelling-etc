"""Fast local ONNX creature edge tracer + failure gate for rei (Fine-tuned TEED + Depth/Part Gate).

Runs 100% locally on CPU via onnxruntime + OpenCV + NumPy (no PyTorch, no API calls).
Models (%USERPROFILE%\\rei-briefs\\models\\):
  - TEED (fine-tuned on 145 Rei faceted creatures): teed/teed.onnx + teed.onnx.data
  - DINOv2-Small Quantized (photo comparator):      dinov2-small/model_quantized.onnx
  - Depth Anything V2 Small (depth/tilt):           depth-anything-v2-small/model.onnx

Commands:
  python fast_trace.py status
  python fast_trace.py edges <image> --out <dir> [--crop L,T,R,B] [--threshold 0.5] [--max-side 1024]
  python fast_trace.py parts <image> --out <dir> [--crop L,T,R,B] [--threshold 0.5] [--min-area 0.004]
  python fast_trace.py gate  --trace-dir <dir> [--depth-npy <facet_depth.npy>] [--pieces-json <pieces.json>]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

MODELS_ROOT = Path(os.environ.get("REI_MODELS_DIR", str(Path.home() / "rei-briefs" / "models")))
TEED_MODEL = Path(os.environ.get("REI_TEED_MODEL", str(MODELS_ROOT / "teed" / "teed.onnx")))
DEPTH_MODEL = Path(
    os.environ.get("REI_DEPTH_MODEL", str(MODELS_ROOT / "depth-anything-v2-small" / "model.onnx"))
)
DINO_MODEL = Path(
    os.environ.get("REI_DINO_MODEL", str(MODELS_ROOT / "dinov2-small" / "model_quantized.onnx"))
)
# the kit's own checks (coverage limit, outline crossing), so the gate re-checks with the tracer's rules
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "faceted-creature-kit"))
import facet_trace  # noqa: E402


_SESSIONS: dict = {}


def _session(path: Path, threads: int = 2) -> ort.InferenceSession:
    """one session per model and thread count, kept for the process: step1.py traces all views' edges in one
    process, and loading TEED again for every view cost about a second each (2026-12-01)"""
    key = (str(path), threads)
    if key in _SESSIONS:
        return _SESSIONS[key]
    if not path.is_file():
        raise FileNotFoundError(f"Missing ONNX model: {path}")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = threads
    opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    _SESSIONS[key] = ort.InferenceSession(str(path), opts, providers=["CPUExecutionProvider"])
    return _SESSIONS[key]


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


def _apply_crop(img: np.ndarray, crop: tuple[int, int, int, int] | None) -> tuple[np.ndarray, tuple[int, int]]:
    if crop is None:
        return img, (0, 0)
    h, w = img.shape[:2]
    l, t, r, b = crop
    l = max(0, min(w - 1, l))
    t = max(0, min(h - 1, t))
    r = max(l + 1, min(w, r))
    b = max(t + 1, min(h, b))
    return img[t:b, l:r].copy(), (l, t)


def _pad_multiple(img: np.ndarray, mult: int = 16) -> tuple[np.ndarray, int, int]:
    h, w = img.shape[:2]
    nh = ((h + mult - 1) // mult) * mult
    nw = ((w + mult - 1) // mult) * mult
    if nh == h and nw == w:
        return img, h, w
    padded = cv2.copyMakeBorder(img, 0, nh - h, 0, nw - w, cv2.BORDER_REPLICATE)
    return padded, h, w


def run_teed_edges(
    img_bgr: np.ndarray,
    max_side: int = 1024,
    threshold: float = 0.5,
    threads: int = 2,
) -> tuple[np.ndarray, list[list[list[int]]], float, dict]:
    """Run fine-tuned TEED ONNX edge detector and return (edge_u8, contours, elapsed_s, qa)."""
    t0 = time.perf_counter()
    orig_h, orig_w = img_bgr.shape[:2]
    scale = min(1.0, max_side / max(orig_h, orig_w))
    work = (
        cv2.resize(img_bgr, (max(16, int(round(orig_w * scale))), max(16, int(round(orig_h * scale)))), cv2.INTER_AREA)
        if scale < 1.0
        else img_bgr
    )
    padded, wh, ww = _pad_multiple(work, 16)
    rgb = cv2.cvtColor(padded, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    inp = np.transpose(rgb, (2, 0, 1))[None, ...]
    sess = _session(TEED_MODEL, threads=threads)
    in_name = sess.get_inputs()[0].name
    out = sess.run(None, {in_name: inp})[0][0, 0][:wh, :ww]

    if float(out.min()) < -0.05 or float(out.max()) > 1.05:
        out = 1.0 / (1.0 + np.exp(-np.clip(out, -20.0, 20.0)))
    lo, hi = float(np.percentile(out, 2)), float(np.percentile(out, 99.5))
    norm = np.clip((out - lo) / (hi - lo), 0.0, 1.0) if (hi - lo) > 1e-5 else np.clip(out, 0.0, 1.0)
    if norm.shape[:2] != (orig_h, orig_w):
        norm = cv2.resize(norm, (orig_w, orig_h), interpolation=cv2.INTER_LINEAR)

    edge_u8 = (norm * 255.0).astype(np.uint8)
    binary = (norm >= threshold).astype(np.uint8) * 255
    edge_density = float(np.count_nonzero(binary)) / max(1, orig_h * orig_w)
    contours_raw, _ = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    contours: list[list[list[int]]] = []
    min_len = max(12.0, min(orig_h, orig_w) * 0.015)
    for cnt in contours_raw:
        if cv2.arcLength(cnt, False) < min_len:
            continue
        approx = cv2.approxPolyDP(cnt, 2.0, False)
        pts = [[int(p[0][0]), int(p[0][1])] for p in approx]
        if len(pts) >= 2:
            contours.append(pts)

    failures: list[dict] = []
    if len(contours) < 4:
        failures.append(
            {
                "code": "TEED_TOO_FEW_EDGES",
                "detail": f"only {len(contours)} contours",
                "fix": "Lower --threshold (e.g. 0.30) or brighten dark creature input.",
            }
        )
    if edge_density > 0.65:
        failures.append(
            {
                "code": "TEED_NOISE_SATURATION",
                "detail": f"edge density {edge_density*100:.1f}%",
                "fix": "Raise --threshold (e.g. 0.65) or tighten --crop around the single view.",
            }
        )
    qa = {"ok": len(failures) == 0, "edge_density": round(edge_density, 4), "failures": failures}
    return edge_u8, contours, time.perf_counter() - t0, qa


def _parse_crop(s: str) -> tuple[int, int, int, int]:
    parts = [p.strip() for p in s.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError(f"Expected L,T,R,B got: {s}")
    return int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3])


def cmd_status(_args: argparse.Namespace) -> int:
    info = {}
    for key, p in [
        ("depth_anything_v2_small", DEPTH_MODEL),
        ("teed_edges_finetuned", TEED_MODEL),
        ("dinov2_small_quantized", DINO_MODEL),
    ]:
        info[key] = {
            "path": str(p),
            "exists": p.is_file(),
            "size_mb": round(p.stat().st_size / 1e6, 2) if p.is_file() else 0.0,
        }
    print(json.dumps(info, indent=2))
    return 0 if all(v["exists"] for v in info.values()) else 1


def cmd_edges(args: argparse.Namespace) -> int:
    img_path = Path(args.image)
    out_dir = Path(args.out)
    raw = _read_bgr(img_path)
    img, (ox, oy) = _apply_crop(raw, args.crop)
    edge_u8, contours, elapsed, qa = run_teed_edges(
        img, max_side=args.max_side, threshold=args.threshold, threads=args.threads
    )
    sheet_contours = [[[x + ox, y + oy] for x, y in c] for c in contours]
    stem = img_path.stem
    edges_png = out_dir / f"{stem}_teed_edges.png"
    overlay_png = out_dir / f"{stem}_teed_overlay.png"
    contours_json = out_dir / f"{stem}_teed_contours.json"

    _write_png(edges_png, edge_u8)
    overlay = img.copy()
    overlay[edge_u8 >= int(args.threshold * 255)] = (40, 235, 255)
    _write_png(overlay_png, overlay)
    report = {
        "mode": "teed_edges",
        "image": str(img_path),
        "crop_offset": [ox, oy],
        "width": img.shape[1],
        "height": img.shape[0],
        "elapsed_s": round(elapsed, 3),
        "contour_count": len(contours),
        "qa": qa,
        "edges_png": str(edges_png),
        "overlay_png": str(overlay_png),
        "contours_json": str(contours_json),
    }
    contours_json.write_text(
        json.dumps({**report, "contours": contours, "sheet_contours": sheet_contours}, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2))
    return 0 if (qa["ok"] or args.no_gate) else 2


def _estimate_foreground(img_bgr: np.ndarray) -> np.ndarray:
    """Clean border-color foreground mask so watershed stays strictly inside the creature."""
    border = np.concatenate([img_bgr[0, :], img_bgr[-1, :], img_bgr[:, 0], img_bgr[:, -1]], axis=0)
    bg = np.median(border.astype(np.float32), axis=0)
    dist = np.linalg.norm(img_bgr.astype(np.float32) - bg[None, None, :], axis=-1)
    fg = (dist > 18.0).astype(np.uint8) * 255
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, k)
    # Keep only main connected creature body (ignore tiny border specks)
    n_lbl, labels, stats, _ = cv2.connectedComponentsWithStats((fg > 0).astype(np.uint8), connectivity=8)
    if n_lbl > 2:
        areas = stats[1:, cv2.CC_STAT_AREA]
        biggest = int(np.max(areas))
        clean = np.zeros_like(fg)
        for i, a in enumerate(areas, start=1):
            if a >= biggest * 0.02:
                clean[labels == i] = 255
        fg = clean
    return fg > 0


PART_MAX_SHARE = 0.5      # one part over half the creature is a leak, not a part (Sabretooth: 85-99%)
PART_BACKDROP_MAX = 0.03  # share of a part's polygon that may lie on backdrop (outline anti-aliasing)


def part_failures(parts: list[dict], fg: np.ndarray) -> list[dict]:
    """Hard failures of a parts split: a part over PART_MAX_SHARE of the foreground, or a part polygon that
    covers backdrop (its outline crossed the gap between the legs). Sabretooth 2026-12-01: `parts` said ok
    while one part held 85-99% of the creature and the rest were single stripes."""
    failures: list[dict] = []
    fg_px = max(1, int(np.count_nonzero(fg)))
    for item in parts:
        if item["area_px"] / fg_px > PART_MAX_SHARE:
            failures.append({
                "code": "PART_TOO_BIG",
                "detail": f"{item.get('id', 'a part')} holds {item['area_px'] / fg_px:.0%} of the creature",
                "fix": "TEED found no inner edges here; trace with step1.py (hand outlines + facets) instead.",
            })
        shape = np.zeros(fg.shape, np.uint8)
        cv2.fillPoly(shape, [np.int32(item["polygon"])], 1)
        inside = int(shape.sum())
        on_backdrop = int((shape.astype(bool) & ~fg).sum())
        if inside and on_backdrop / inside > PART_BACKDROP_MAX:
            failures.append({
                "code": "PART_COVERS_BACKDROP",
                "detail": f"{item.get('id', 'a part')}: {on_backdrop / inside:.0%} of its outline lies on backdrop",
                "fix": "The outline crosses a gap (e.g. between the legs); trace with step1.py instead.",
            })
    return failures


def pieces_failures(pieces_json: Path) -> tuple[list[dict], list[str]]:
    """Failures of a traced view: pieces.json must hold pieces, its trace_check.json (written by
    part_trace.py / step1.py beside it) must say the trace exited 0 with no problems, and the outlines
    themselves must not cross or hold a covered piece over 5% of the traced area (re-checked here)."""
    failures: list[dict] = []
    checked = [pieces_json.name]
    if not pieces_json.is_file():
        return [{"file": str(pieces_json), "code": "MISSING_PIECES_JSON",
                 "fix": "Run step1.py <folder> (or part_trace.py trace <job.json>)."}], checked
    data = json.loads(pieces_json.read_text(encoding="utf-8"))
    pieces = data.get("pieces", []) if isinstance(data, dict) else []
    if not pieces:
        failures.append({"file": str(pieces_json), "code": "EMPTY_PIECES", "fix": "Nothing was traced."})
    check = pieces_json.with_name("trace_check.json")
    checked.append(check.name)
    if not check.is_file():
        failures.append({"file": str(check), "code": "MISSING_TRACE_CHECK",
                         "fix": "Trace again with step1.py or part_trace.py: they write trace_check.json."})
    else:
        verdict = json.loads(check.read_text(encoding="utf-8"))
        if verdict.get("exit") != 0 or verdict.get("problems"):
            failures.append({"file": str(check), "code": "TRACE_FAILED", "details": verdict.get("problems", []),
                             "fix": "The trace itself failed; fix every CHECK line first."})
        for view, numbers in verdict.get("views", {}).items():
            if numbers.get("coverage", 0) < facet_trace.COVER:
                failures.append({"file": str(check), "code": "LOW_COVERAGE",
                                 "detail": f"{view}: {numbers.get('coverage', 0):.1%} of the body traced"})
            if numbers.get("loose") or numbers.get("crossing"):
                failures.append({"file": str(check), "code": "LOOSE_OR_CROSSING",
                                 "detail": f"{view}: {numbers.get('loose')} loose, {numbers.get('crossing')} crossing"})
    sizes = data.get("sizes", {}) if isinstance(data, dict) else {}
    for view, size in sizes.items():
        mine = [p for p in pieces if p.get("view") == view]
        problems, _ = facet_trace.polygon_checks(mine, size)
        if problems:
            failures.append({"file": str(pieces_json), "code": "BAD_OUTLINES", "details": problems[:20]})
    return failures, checked


def cmd_parts(args: argparse.Namespace) -> int:
    """Split creature into razor-sharp non-overlapping faceted parts using fine-tuned TEED + Watershed."""
    img_path = Path(args.image)
    out_dir = Path(args.out)
    raw = _read_bgr(img_path)
    img, (ox, oy) = _apply_crop(raw, args.crop)
    t0 = time.perf_counter()

    edge_u8, _contours, teed_s, teed_qa = run_teed_edges(
        img, max_side=args.max_side, threshold=args.threshold, threads=args.threads
    )
    h, w = img.shape[:2]
    fg = _estimate_foreground(img)
    fg_px = max(1, int(np.count_nonzero(fg)))

    # Interior basins = foreground pixels strictly inside TEED's closed edge barriers
    edge_bin = (edge_u8 >= int(args.threshold * 255)).astype(np.uint8)
    # Slightly close 1px gaps in TEED edges so neighboring armor plates stay cleanly separated
    edge_closed = cv2.morphologyEx(edge_bin, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    interior = (fg & (edge_closed == 0)).astype(np.uint8)

    # Label connected interior facets; filter tiny slivers as unknown so watershed assigns them cleanly
    n_lbl, comp, stats, _ = cv2.connectedComponentsWithStats(interior, connectivity=4)
    min_px = max(35, int(fg_px * args.min_area))
    markers = np.zeros((h, w), dtype=np.int32)
    # Marker 1 = definite background (outside creature)
    bg_sure = cv2.erode((~fg).astype(np.uint8), np.ones((5, 5), np.uint8), iterations=1) > 0
    markers[bg_sure] = 1

    next_id = 2
    for lbl in range(1, n_lbl):
        if int(stats[lbl, cv2.CC_STAT_AREA]) >= min_px:
            markers[comp == lbl] = next_id
            next_id += 1

    # Watershed using TEED edge strength as the elevation gradient (guarantees zero bleed across TEED edges!)
    grad_bgr = cv2.cvtColor(edge_u8, cv2.COLOR_GRAY2BGR)
    cv2.watershed(grad_bgr, markers)

    # Extract clean polygons for each foreground part (markers >= 2), clipped to foreground
    parts: list[dict] = []
    for mid in range(2, next_id):
        pmask = ((markers == mid) & fg).astype(np.uint8) * 255
        area = int(np.count_nonzero(pmask))
        if area < min_px:
            continue
        cnts, _ = cv2.findContours(pmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not cnts:
            continue
        biggest = max(cnts, key=cv2.contourArea)
        peri = cv2.arcLength(biggest, True)
        approx = cv2.approxPolyDP(biggest, max(1.5, peri * 0.006), True)
        poly = [[int(p[0][0]), int(p[0][1])] for p in approx]
        if len(poly) < 3:
            continue
        M = cv2.moments(biggest)
        cx = int(M["m10"] / M["m00"]) if M["m00"] else poly[0][0]
        cy = int(M["m01"] / M["m00"]) if M["m00"] else poly[0][1]
        parts.append(
            {
                "area_px": area,
                "fg_share": round(area / fg_px, 4),
                "centroid": [cx, cy],
                "polygon": poly,
                "sheet_polygon": [[px + ox, py + oy] for px, py in poly],
            }
        )

    parts.sort(key=lambda d: d["area_px"], reverse=True)
    for idx, item in enumerate(parts, start=1):
        item["id"] = f"part_{idx:02d}"
        item["part_trace_entry"] = [item["id"], item["polygon"], "poly"]

    # Render crisp semi-transparent colored part overlay with ID labels
    palette = [
        (60, 180, 255),
        (90, 235, 110),
        (240, 120, 255),
        (255, 220, 60),
        (255, 110, 90),
        (110, 245, 245),
        (160, 140, 255),
        (120, 255, 180),
    ]
    overlay = img.copy()
    fill_layer = img.copy()
    for idx, item in enumerate(parts):
        col = palette[idx % len(palette)]
        pts = np.array(item["polygon"], dtype=np.int32)
        cv2.fillPoly(fill_layer, [pts], col)
        cv2.polylines(overlay, [pts], True, col, 2)
    overlay = cv2.addWeighted(overlay, 0.65, fill_layer, 0.35, 0)
    for idx, item in enumerate(parts):
        col = palette[idx % len(palette)]
        pts = np.array(item["polygon"], dtype=np.int32)
        cv2.polylines(overlay, [pts], True, col, 2)
        cx, cy = item["centroid"]
        cv2.putText(overlay, str(idx + 1), (cx - 8, cy + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 3)
        cv2.putText(overlay, str(idx + 1), (cx - 8, cy + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)

    stem = img_path.stem
    parts_png = out_dir / f"{stem}_teed_parts.png"
    parts_json = out_dir / f"{stem}_teed_parts.json"
    _write_png(parts_png, overlay)

    total_covered = sum(p["area_px"] for p in parts)
    coverage = round(total_covered / fg_px, 4)
    failures: list[dict] = list(teed_qa.get("failures", []))
    if len(parts) < 2:
        failures.append(
            {
                "code": "TOO_FEW_PARTS",
                "detail": f"found only {len(parts)} parts",
                "fix": "Lower --threshold (e.g. 0.40) or --min-area (e.g. 0.002).",
            }
        )
    if coverage < 0.45:
        failures.append(
            {
                "code": "LOW_PART_COVERAGE",
                "detail": f"parts cover only {coverage*100:.1f}% of foreground",
                "fix": "Raise --threshold slightly (e.g. 0.60) so TEED lines are thinner, or lower --min-area.",
            }
        )
    failures += part_failures(parts, fg)
    qa = {"ok": len(failures) == 0, "coverage": coverage, "failures": failures}
    elapsed = time.perf_counter() - t0
    report = {
        "mode": "teed_watershed_parts",
        "image": str(img_path),
        "crop_offset": [ox, oy],
        "teed_s": round(teed_s, 3),
        "elapsed_s": round(elapsed, 3),
        "parts_found": len(parts),
        "coverage": coverage,
        "qa": qa,
        "parts_png": str(parts_png),
        "parts_json": str(parts_json),
    }
    parts_json.write_text(json.dumps({**report, "parts": parts}, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if (qa["ok"] or args.no_gate) else 2


def cmd_gate(args: argparse.Namespace) -> int:
    """Unified failure gate for TEED traces, part_trace pieces.json, and facet_depth.npy."""
    failures: list[dict] = []
    checked: list[str] = []

    if args.trace_dir:
        td = Path(args.trace_dir)
        for jf in sorted(td.glob("*.json")):
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
            except Exception as e:
                failures.append({"file": str(jf), "code": "BAD_JSON", "detail": str(e)})
                continue
            if "qa" in data and isinstance(data["qa"], dict):
                checked.append(jf.name)
                if not data["qa"].get("ok", True):
                    failures.append(
                        {"file": str(jf), "code": "TRACE_QA_FAILED", "details": data["qa"].get("failures", [])}
                    )

    if args.depth_npy:
        dp = Path(args.depth_npy)
        checked.append(dp.name)
        if not dp.is_file():
            failures.append({"file": str(dp), "code": "MISSING_DEPTH_NPY", "fix": "Re-run facet_depth.py."})
        else:
            arr = np.load(str(dp))
            valid = arr[np.isfinite(arr)]
            valid_ratio = float(valid.size) / max(1, arr.size)
            if valid.size < 100 or valid_ratio < 0.03:
                failures.append(
                    {
                        "file": str(dp),
                        "code": "DEPTH_EMPTY_OR_ALL_NAN",
                        "detail": f"valid_ratio={valid_ratio:.4f}",
                        "fix": "Check front_box/mask in depth_job.json and re-run facet_depth.py.",
                    }
                )
            else:
                spread = float(np.percentile(valid, 95) - np.percentile(valid, 5))
                if spread < 1e-4:
                    failures.append(
                        {
                            "file": str(dp),
                            "code": "DEPTH_FLAT_COLLAPSE",
                            "detail": f"p95-p5={spread:.6f}",
                            "fix": "Depth map collapsed flat; verify front_picture crop and ruler landmarks.",
                        }
                    )

    if args.pieces_json:
        found, names = pieces_failures(Path(args.pieces_json))
        failures += found
        checked += names

    verdict = {"ok": len(failures) == 0, "checked": checked, "failure_count": len(failures), "failures": failures}
    print(json.dumps(verdict, indent=2))
    return 0 if verdict["ok"] else 2


def main() -> int:
    p = argparse.ArgumentParser(description="Fast local ONNX edge tracing + failure gate (Fine-tuned TEED)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Check all local ONNX models")

    pe = sub.add_parser("edges", help="Extract crisp faceted edges with fine-tuned TEED ONNX")
    pe.add_argument("image")
    pe.add_argument("--out", required=True)
    pe.add_argument("--crop", type=_parse_crop, default=None, help="L,T,R,B crop box in sheet pixels")
    pe.add_argument("--threshold", type=float, default=0.5)
    pe.add_argument("--max-side", type=int, default=1024)
    pe.add_argument("--threads", type=int, default=2)
    pe.add_argument("--no-gate", action="store_true")

    pp = sub.add_parser("parts", help="Split creature into non-overlapping faceted parts (TEED + Watershed)")
    pp.add_argument("image")
    pp.add_argument("--out", required=True)
    pp.add_argument("--crop", type=_parse_crop, default=None, help="L,T,R,B crop box in sheet pixels")
    pp.add_argument("--threshold", type=float, default=0.55)
    pp.add_argument("--min-area", type=float, default=0.004, help="Min part share of creature foreground")
    pp.add_argument("--max-side", type=int, default=1024)
    pp.add_argument("--threads", type=int, default=2)
    pp.add_argument("--no-gate", action="store_true")

    pg = sub.add_parser("gate", help="Unified failure gate for TEED, depth, and part_trace outputs")
    pg.add_argument("--trace-dir", default=None)
    pg.add_argument("--depth-npy", default=None)
    pg.add_argument("--pieces-json", default=None)

    args = p.parse_args()
    if args.cmd == "status":
        return cmd_status(args)
    if args.cmd == "edges":
        return cmd_edges(args)
    if args.cmd == "parts":
        return cmd_parts(args)
    if args.cmd == "gate":
        return cmd_gate(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
