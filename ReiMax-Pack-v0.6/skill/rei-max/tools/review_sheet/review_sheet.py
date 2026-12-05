"""Rei Max review-sheet maker: reference sheet + model GLB -> one row per view with four columns
  drawing | model | colour ref | model outline (the model's silhouette in red over the drawing),
plus silhouette metrics. The sheet is a helper: the owner's eyes decide.

  python review_sheet.py CONFIG.json [--out DIR]

See review_sheet.md for the config format, the alignment rule and the limits.
Needs numpy, cv2 and PIL (install them with pip) and ..\\glb_views.py (reused for loading and rendering).
"""
import argparse
import json
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True  # never write .pyc into the shared tools folder
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import glb_views as gv  # noqa: E402  (loader and orthographic renderer from Rei Max)

BANDS = 10            # row-profile bands from top to bottom of the reference silhouette
WORK = 600            # longest side (px) the reference crop is reduced to for all measuring
FILL_FRAC = 0.015     # background holes smaller than this share of the silhouette are filled
BLOB_FRAC = 0.015     # missing / extra blobs smaller than this share of the reference are ignored
RED = (225, 25, 25)


# ---------------------------------------------------------------- reference side
def read_rgb(path):
    return np.array(Image.open(path).convert("RGB"))


def guess_background(rgb):
    """Most common colour along the crop border (quantised), averaged."""
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]]).astype(int)
    keys = (border[:, 0] // 8) * 1024 + (border[:, 1] // 8) * 32 + border[:, 2] // 8
    return border[keys == np.bincount(keys).argmax()].mean(0)


def reference_silhouette(rgb, thr, bg=None, open_px=None):
    """Foreground = colour far from the background (Lab distance > thr). Thin grid lines are removed
    by a small opening (edges then grown back), the largest blob is kept, small holes are filled."""
    h, w, _ = rgb.shape
    bg = guess_background(rgb) if bg is None else np.array(bg, float)
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(float)
    bg_lab = cv2.cvtColor(np.uint8([[bg]]), cv2.COLOR_RGB2LAB)[0, 0].astype(float)
    m = (np.sqrt(((lab - bg_lab) ** 2).sum(2)) > thr).astype(np.uint8)
    k = open_px or max(3, int(round(min(h, w) / 150)) | 1)
    ker = np.ones((k, k), np.uint8)
    opened = cv2.morphologyEx(m, cv2.MORPH_OPEN, ker)
    m = cv2.dilate(opened, np.ones((3, 3), np.uint8), iterations=2) & m
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab_img, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    if n < 2:
        raise SystemExit("reference silhouette is empty: check the crop box, 'thr' or 'bg'")
    big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    keep = lab_img == big
    for i in range(1, n):  # extra parts: keep sizeable ones that do not touch the box (neighbour views do)
        x, y, bw, bh, a = stats[i]
        touches = x == 0 or y == 0 or x + bw == w or y + bh == h
        if i != big and a >= 0.02 * stats[big, cv2.CC_STAT_AREA] and not touches:
            keep |= lab_img == i
    keep = keep.astype(np.uint8)
    inv = (1 - keep).astype(np.uint8)
    n, li, st, _ = cv2.connectedComponentsWithStats(inv, connectivity=4)
    for i in range(1, n):  # holes that do not touch the border and are small: interior colour matched the bg
        x, y, bw, bh, a = st[i]
        if x > 0 and y > 0 and x + bw < w and y + bh < h and a < FILL_FRAC * keep.sum():
            keep[li == i] = 1
    return keep.astype(bool), bg


def drawing_from(rgb, ref_mask):
    """Grey line-art: colour gradients as dark lines on near-white, silhouette edge darker.
    Grid lines have weak gradients so they stay faint."""
    f = cv2.GaussianBlur(rgb, (0, 0), 0.8).astype(np.float32)
    mag = np.zeros(rgb.shape[:2], np.float32)
    for c in range(3):
        mag = np.maximum(mag, cv2.magnitude(cv2.Sobel(f[:, :, c], cv2.CV_32F, 1, 0), cv2.Sobel(f[:, :, c], cv2.CV_32F, 0, 1)))
    g = 252 - np.clip(mag * 0.55, 0, 215)
    edge = cv2.morphologyEx(ref_mask.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    g[edge] = np.minimum(g[edge], 70)
    return np.repeat(g.astype(np.uint8)[:, :, None], 3, 2)


# ---------------------------------------------------------------- model side
def load_model(path, front):
    js, binc = gv.load_glb(path)
    tris, _ = gv.collect_triangles(js, binc, "", "")
    if not tris:
        raise SystemExit("GLB has no triangles: " + path)
    fr = gv.FRONT_ROT[front]
    if fr:
        tris = [(gv.rotate_y(a, fr), gv.rotate_y(b, fr), gv.rotate_y(c, fr), col) for a, b, c, col in tris]
    pts = [p for t in tris for p in t[:3]]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return tris, [(lo[i] + hi[i]) / 2 for i in range(3)]


def project_extent(tris, center, az, el):
    """View-space bbox (x right, y up) of the model at unit scale."""
    xs, ys = [], []
    for t in tris:
        for v in t[:3]:
            p = gv.rotate_x(gv.rotate_y((v[0] - center[0], v[1] - center[1], v[2] - center[2]), -az), -el)
            xs.append(p[0])
            ys.append(p[1])
    return min(xs), max(xs), min(ys), max(ys)


def render_model(tris, center, az, el, scale, ext):
    """Flat white mask render (no shading holes) and the normal flat-coloured render, same camera."""
    size = int(2 * max(abs(v) for v in ext) * scale) + 10
    white = [(a, b, c, (1.0, 1.0, 1.0)) for a, b, c, _ in tris]
    m = gv.render_view(white, az, el, size, scale, center, (0, 0, 0))
    mask = np.frombuffer(bytes(m), np.uint8).reshape(size, size, 3).max(2) > 0
    c = gv.render_view(tris, az, el, size, scale, center, (235, 235, 235))
    colour = np.frombuffer(bytes(c), np.uint8).reshape(size, size, 3).copy()
    ys, xs = np.nonzero(mask)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    return mask[box[1]:box[3], box[0]:box[2]], colour[box[1]:box[3], box[0]:box[2]]


def bbox(mask):
    ys, xs = np.nonzero(mask)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


# ---------------------------------------------------------------- comparison
def place(canvas_shape, m_mask, m_col, x0, y0):
    H, W = canvas_shape
    mask = np.zeros((H, W), bool)
    col = np.full((H, W, 3), 235, np.uint8)
    h, w = m_mask.shape
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb > xa and yb > ya:
        sub = m_mask[ya - y0:yb - y0, xa - x0:xb - x0]
        mask[ya:yb, xa:xb] = sub
        col[ya:yb, xa:xb][sub] = m_col[ya - y0:yb - y0, xa - x0:xb - x0][sub]
    return mask, col


def iou(a, b):
    u = (a | b).sum()
    return float((a & b).sum()) / u if u else 0.0


def zone(f):
    return ("at the very top" if f < .12 else "in the upper part" if f < .35 else "at mid height" if f < .65
            else "in the lower part" if f < .88 else "at the bottom / feet")


def describe(ref, mod, top, bottom, left, right, ratio_w):
    """Plain-English lines from the row profile (10 bands) plus uncovered / extra blobs."""
    lines = []
    if abs(ratio_w - 1) > 0.05:
        lines.append("model is %d%% %s than the reference overall (after matching scale)" % (
            round(abs(ratio_w - 1) * 100), "wider" if ratio_w > 1 else "narrower"))
    edges = np.linspace(top, bottom + 1, BANDS + 1).astype(int)
    rw = ref.sum(1).astype(float)
    mw = mod.sum(1).astype(float)
    bands = [(rw[a:b].mean(), mw[a:b].mean()) for a, b in zip(edges[:-1], edges[1:])]
    peak = max(r for r, _ in bands) or 1.0
    diffs = []
    for r, m in bands:
        diffs.append(0.0 if r < 0.03 * peak else (m - r) / r)
    i = 0
    while i < BANDS:
        s = 1 if diffs[i] > 0.10 else -1 if diffs[i] < -0.10 else 0
        if not s:
            i += 1
            continue
        j = i
        while j + 1 < BANDS and (1 if diffs[j + 1] > 0.10 else -1 if diffs[j + 1] < -0.10 else 0) == s:
            j += 1
        mean = np.mean(diffs[i:j + 1])
        what = "missing" if s < 0 and mean < -0.9 else "%d%% too %s" % (round(abs(mean) * 100), "wide" if s > 0 else "narrow")
        lines.append("model is %s %s (%d-%d%% down from the top)" % (what, zone((i + j + 1) / 2 / BANDS), i * 10, (j + 1) * 10))
        i = j + 1
    area = ref.sum()
    ker = np.ones((5, 5), np.uint8)
    for label, blob in (("reference not covered by the model", ref & ~mod), ("model sticks out of the reference", mod & ~ref)):
        b = cv2.morphologyEx(blob.astype(np.uint8), cv2.MORPH_OPEN, ker)
        n, li, st, cen = cv2.connectedComponentsWithStats(b, connectivity=8)
        found = sorted([(st[k, cv2.CC_STAT_AREA], cen[k]) for k in range(1, n) if st[k, cv2.CC_STAT_AREA] >= BLOB_FRAC * area], key=lambda t: -t[0])
        for a, (cx, cy) in found[:3]:
            fx, fy = (cx - left) / max(1, right - left), (cy - top) / max(1, bottom - top)
            lines.append("%s: blob of %.1f%% of the reference at %s, %s" % (
                label, 100 * a / area, "left" if fx < .33 else "right" if fx > .67 else "centre",
                "top" if fy < .33 else "bottom" if fy > .67 else "middle"))
    return lines or ["silhouette matches within the 10% band tolerance"]


def compare_view(name, v, rgb_sheet, tris, center, known_ppu):
    x0, y0, x1, y1 = v["box"]
    crop = rgb_sheet[y0:y1, x0:x1]
    mask0, bg = reference_silhouette(crop, v.get("thr", 12), v.get("bg"), v.get("open"))
    f = min(1.0, WORK / max(crop.shape[:2]))
    if f < 1:
        crop = cv2.resize(crop, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        mask0 = cv2.resize(mask0.astype(np.uint8), (crop.shape[1], crop.shape[0]), interpolation=cv2.INTER_NEAREST).astype(bool)
    ref = mask0
    rx0, ry0, rx1, ry1 = bbox(ref)
    Wr, Hr = rx1 - rx0, ry1 - ry0
    cam = v.get("cam", name if name in gv.VIEW_ANGLES else "q")
    az, el = v.get("az", gv.VIEW_ANGLES[cam][0]), v.get("el", gv.VIEW_ANGLES[cam][1])
    ex = project_extent(tris, center, az, el)
    Wu, Hu = ex[1] - ex[0], ex[3] - ex[2]
    cut = v.get("cut", [])
    match = v.get("match", "width" if ("bottom" in cut or "top" in cut) else "height")
    scale = (Wr / Wu) if match == "width" else (Hr / Hu)
    if "scale_like" in v:  # views drawn at one sheet scale: reuse the px-per-unit measured on another view
        scale, match = known_ppu[v["scale_like"]] * f, "shared with " + v["scale_like"]
    m_mask, m_col = render_model(tris, center, az, el, scale, (ex[0], ex[1], ex[2], ex[3]))
    flip_opt = v.get("flip", "auto" if cam not in ("front", "back", "top", "under") else False)
    H, W = ref.shape
    pad = int(0.15 * max(H, W))
    CH, CW = H + 2 * pad, W + 2 * pad
    ref_c = np.zeros((CH, CW), bool)
    ref_c[pad:pad + H, pad:pad + W] = ref
    rb = (rx0 + pad, ry0 + pad, rx1 + pad, ry1 + pad)
    best = None
    for flip in ([False, True] if flip_opt == "auto" else [bool(flip_opt)]):
        mm, mc = (m_mask[:, ::-1], m_col[:, ::-1]) if flip else (m_mask, m_col)
        mh, mw = mm.shape
        ys = rb[1] if ("bottom" in cut) else rb[3] - mh   # top-aligned if the bottom is cut, else bottom-aligned
        for xmode, xs in (("centre", (rb[0] + rb[2] - mw) // 2), ("left", rb[0]), ("right", rb[2] - mw)):
            mk, cl = place((CH, CW), mm, mc, xs, ys)
            for e in cut:  # the sheet cropped the creature on this edge: clip the model the same way
                if e == "bottom": mk[pad + H:] = False
                if e == "top": mk[:pad] = False
                if e == "left": mk[:, :pad] = False
                if e == "right": mk[:, pad + W:] = False
            sc = iou(ref_c, mk)
            if best is None or sc > best[0]:
                best = (sc, mk, cl, flip, xmode)
    sc, mk, cl, flip, xmode = best
    ref_col = np.full((CH, CW, 3), bg, np.uint8)
    ref_col[pad:pad + H, pad:pad + W] = crop
    ref_draw = np.full((CH, CW, 3), 252, np.uint8)
    ref_draw[pad:pad + H, pad:pad + W] = drawing_from(crop, ref)
    # tighten the canvas around both silhouettes
    ux0, uy0, ux1, uy1 = bbox(ref_c | mk)
    m = 14
    sl = (slice(max(0, uy0 - m), min(CH, uy1 + m)), slice(max(0, ux0 - m), min(CW, ux1 + m)))
    ref_c, mk, cl, ref_col, ref_draw = ref_c[sl], mk[sl], cl[sl], ref_col[sl], ref_draw[sl]
    top, bottom = ry0 + pad - sl[0].start, ry1 + pad - sl[0].start
    left, right = rx0 + pad - sl[1].start, rx1 + pad - sl[1].start
    mx0, my0, mx1, my1 = bbox(mk)
    ratio_w = (mx1 - mx0) / Wr if "right" not in cut and "left" not in cut else float("nan")
    area = ref_c.sum()
    metrics = {
        "view": name, "camera": cam, "az_el": [az, el], "box": v["box"], "flip_model": flip, "x_align": xmode,
        "match": match, "cut_edges": cut,
        "iou": round(sc, 3),
        "model_outside_ref_pct": round(100 * (mk & ~ref_c).sum() / area, 1),
        "ref_not_covered_pct": round(100 * (ref_c & ~mk).sum() / area, 1),
        "bbox_w_ratio": None if math.isnan(ratio_w) else round(ratio_w, 3),
        "bbox_h_ratio": round((my1 - my0) / Hr, 3),
        "px_per_model_unit": round(scale / f, 2),
        "ref_bbox_px": [int(Wr / f), int(Hr / f)],
    }
    metrics["summary"] = describe(ref_c, mk, top, bottom, left, right, 1.0 if math.isnan(ratio_w) else ratio_w)
    return metrics, ref_draw, cl, ref_col, mk, ref_c


def outline_row(ref_draw, mk, ref_c, model_col, ref_col, label, iou_txt, header):
    """Compose one row: scale the four cells to a shared size, draw the red model outline."""
    h, w = ref_draw.shape[:2]
    s = min(430 / h, 470 / w)
    size = (max(1, int(w * s)), max(1, int(h * s)))
    r = lambda im, nearest=False: cv2.resize(im, size, interpolation=cv2.INTER_NEAREST if nearest else cv2.INTER_AREA)
    draw, col = r(ref_draw), r(ref_col)
    mk_s = r(mk.astype(np.uint8), True)
    mod = r(model_col)
    mod[~(mk_s > 0)] = 235
    over = draw.copy()
    cs, _ = cv2.findContours(mk_s, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(over, cs, -1, RED, 1, cv2.LINE_AA)
    cells = [draw, mod, col, over]
    gap = np.full((size[1], 6, 3), 255, np.uint8)
    row = np.concatenate([x for c in cells for x in (c, gap)][:-1], 1)
    cv2.putText(row, label, (6, size[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (60, 60, 60), 1, cv2.LINE_AA)
    cv2.putText(row, iou_txt, (3 * (size[0] + 6) + 6, size[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.45, RED, 1, cv2.LINE_AA)
    if header:
        strip = np.full((22, row.shape[1], 3), 255, np.uint8)
        for i, t in enumerate(("drawing", "model", "colour ref", "model outline")):
            cv2.putText(strip, t, (i * (size[0] + 6) + 6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, RED, 1, cv2.LINE_AA)
        row = np.concatenate([strip, row], 0)
    return row


def write_png(path, rgb):
    ok, buf = cv2.imencode(".png", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    buf.tofile(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("--out", help="output folder (default: the config's folder)")
    a = ap.parse_args()
    cfg_path = os.path.abspath(a.config)
    base = os.path.dirname(cfg_path)
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    out = os.path.abspath(a.out) if a.out else base
    os.makedirs(out, exist_ok=True)
    rel = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    sheets = {}  # reference images by path; a view may override the model-wide "reference"
    tris, center = load_model(rel(cfg["glb"]), cfg.get("front", "+z"))
    rows, all_m, known = [], [], {}
    for i, (name, v) in enumerate(cfg["views"].items()):
        print("view", name, "...", flush=True)
        ref_path = rel(v.get("reference", cfg["reference"]))
        if ref_path not in sheets:
            sheets[ref_path] = read_rgb(ref_path)
        m, draw, mcol, rcol, mk, rc = compare_view(name, v, sheets[ref_path], tris, center, known)
        rows.append(outline_row(draw, mk, rc, mcol, rcol, name, "IoU %.2f" % m["iou"], i == 0))
        all_m.append(m)
        known[name] = m["px_per_model_unit"]
    W = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 6), (0, W - r.shape[1]), (0, 0)), constant_values=255) for r in rows]
    write_png(os.path.join(out, "sheet.png"), np.concatenate(rows, 0))
    scales = [m["px_per_model_unit"] for m in all_m if m["match"] == "height"]  # only independent height matches
    note = None
    if len(scales) > 1 and max(scales) / min(scales) > 1.10:
        note = "views imply different sheet scales (%.0f%% spread): per-view height matching used, so cross-view size cannot be judged" % (100 * (max(scales) / min(scales) - 1))
    res = {"name": cfg.get("name", ""), "glb": cfg["glb"], "reference": cfg["reference"],
           "rule": "per view: model scaled so its silhouette height (or width if match=width) equals the reference silhouette's; bottom- (or top-) aligned; x aligned by centre/left/right, whichever gives the best IoU; side/q views auto-mirrored if that fits better",
           "mean_iou": round(float(np.mean([m["iou"] for m in all_m])), 3), "scale_note": note, "views": all_m}
    json.dump(res, open(os.path.join(out, "metrics.json"), "w", encoding="utf-8"), indent=1)
    txt = ["%s  mean IoU %.2f" % (cfg.get("name", ""), res["mean_iou"])]
    for m in all_m:
        txt.append("")
        txt.append("[%s] IoU %.2f | model outside ref %.1f%% | ref not covered %.1f%% | width ratio %s | height ratio %.2f | %s-matched, x=%s%s" % (
            m["view"], m["iou"], m["model_outside_ref_pct"], m["ref_not_covered_pct"], m["bbox_w_ratio"], m["bbox_h_ratio"],
            m["match"], m["x_align"], ", mirrored" if m["flip_model"] else ""))
        txt += ["  - " + s for s in m["summary"]]
    if note:
        txt += ["", "note: " + note]
    open(os.path.join(out, "metrics.txt"), "w", encoding="utf-8").write("\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    main()
