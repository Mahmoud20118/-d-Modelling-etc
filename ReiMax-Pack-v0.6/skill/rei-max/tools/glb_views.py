"""Rei Max review viewer: render a multi-part GLB to one flat-shaded, flat-coloured
multi-view PNG. Pure Python (standard library only), so every session and account
gets the same image.

Usage:
  python glb_views.py model.glb out.png [--views front,side,back,q,top]
         [--size 450] [--front +z] [--only PREFIX] [--exclude PREFIX]
         [--zoom 1.0] [--bg 190,190,196]

Views (tile order, left to right, top to bottom): front, side, back, q (three-quarter),
top, under. All tiles share one scale so sizes are comparable.
--front: the axis the creature faces (default +z, matching Forma builds). Up is +y.
--only / --exclude: keep or drop nodes whose name starts with PREFIX (close-ups of a head:
  --only head_ ; use --zoom 2.5 to fill the tile).
Prints part count, triangle count and bounding box.
"""
import argparse
import json
import math
import struct
import sys
import zlib

VIEW_ANGLES = {  # (azimuth deg around up axis from the front, elevation deg)
    "front": (0, 0), "side": (90, 0), "back": (180, 0),
    "q": (35, 15), "top": (0, -89), "under": (0, 89),   # el sign: rotate_x(p, -el) brings +89 the BOTTOM forward (fixed 2026-12-04, they were swapped)
}
FRONT_ROT = {"+z": 0, "+x": 90, "-z": 180, "-x": 270}  # rotate model so its front faces +z


def load_glb(path):
    data = open(path, "rb").read()
    if data[:4] != b"glTF":
        raise ValueError("not a GLB file: " + path)
    off, js, binc = 12, None, b""
    while off < len(data):
        ln, typ = struct.unpack_from("<I4s", data, off)
        chunk = data[off + 8:off + 8 + ln]
        if typ == b"JSON":
            js = json.loads(chunk.decode("utf-8"))
        elif typ == b"BIN\x00":
            binc = chunk
        off += 8 + ln
    if js is None:
        raise ValueError("GLB has no JSON chunk")
    return js, binc


def accessor(js, binc, idx):
    a = js["accessors"][idx]
    bv = js["bufferViews"][a["bufferView"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
    fmt = {5126: "f", 5123: "H", 5125: "I", 5121: "B", 5122: "h"}[a["componentType"]]
    size = struct.calcsize(fmt)
    stride = bv.get("byteStride") or size * ncomp
    base = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    out = []
    for i in range(a["count"]):
        out.append(struct.unpack_from("<" + fmt * ncomp, binc, base + i * stride))
    return out


def mat_mul(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def node_matrix(n):
    if "matrix" in n:
        m = n["matrix"]  # column-major
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t = n.get("translation", [0, 0, 0])
    q = n.get("rotation", [0, 0, 0, 1])
    s = n.get("scale", [1, 1, 1])
    x, y, z, w = q
    r = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[r[0][0] * s[0], r[0][1] * s[1], r[0][2] * s[2], t[0]],
            [r[1][0] * s[0], r[1][1] * s[1], r[1][2] * s[2], t[1]],
            [r[2][0] * s[0], r[2][1] * s[1], r[2][2] * s[2], t[2]],
            [0, 0, 0, 1]]


def collect_triangles(js, binc, only, exclude):
    """Return list of (v0, v1, v2, rgb) in world space, plus a part-name list."""
    tris, names = [], []
    ident = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    cache = {}

    def visit(ni, parent):
        n = js["nodes"][ni]
        m = mat_mul(parent, node_matrix(n))
        name = n.get("name", "")
        if "mesh" in n and (not only or name.startswith(only)) and not (exclude and name.startswith(exclude)):
            names.append(name)
            for prim in js["meshes"][n["mesh"]]["primitives"]:
                if prim.get("mode", 4) != 4:
                    continue
                key = (n["mesh"], id(prim))
                if key not in cache:
                    pos = accessor(js, binc, prim["attributes"]["POSITION"])
                    idx = (accessor(js, binc, prim["indices"]) if "indices" in prim
                           else [(i,) for i in range(len(pos))])
                    cache[key] = (pos, [i[0] for i in idx])
                pos, idx = cache[key]
                col = (0.7, 0.7, 0.7)
                if "material" in prim:
                    pbr = js["materials"][prim["material"]].get("pbrMetallicRoughness", {})
                    bc = pbr.get("baseColorFactor", [0.7, 0.7, 0.7, 1])
                    col = (bc[0], bc[1], bc[2])
                wp = [(m[0][0] * p[0] + m[0][1] * p[1] + m[0][2] * p[2] + m[0][3],
                       m[1][0] * p[0] + m[1][1] * p[1] + m[1][2] * p[2] + m[1][3],
                       m[2][0] * p[0] + m[2][1] * p[1] + m[2][2] * p[2] + m[2][3]) for p in pos]
                for i in range(0, len(idx) - 2, 3):
                    tris.append((wp[idx[i]], wp[idx[i + 1]], wp[idx[i + 2]], col))
        for c in n.get("children", []):
            visit(c, m)

    scene = js["scenes"][js.get("scene", 0)]
    for r in scene["nodes"]:
        visit(r, ident)
    return tris, names


def rotate_y(p, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c + p[2] * s, p[1], -p[0] * s + p[2] * c)


def rotate_x(p, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (p[0], p[1] * c - p[2] * s, p[1] * s + p[2] * c)


def render_view(tris, az, el, size, scale, center, bg):
    """Orthographic, camera on +z looking toward -z after rotating the model.
    Nearer = larger z. Flat shading, light from upper-left-front."""
    w = h = size
    zbuf = [-1e18] * (w * h)
    pix = bytearray(bytes(bg) * (w * h))
    lx, ly, lz = -0.45, 0.65, 0.62
    ln = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / ln, ly / ln, lz / ln
    cx, cy, cz = center
    half = size / 2.0
    for v0, v1, v2, col in tris:
        pts = []
        for v in (v0, v1, v2):
            p = (v[0] - cx, v[1] - cy, v[2] - cz)
            p = rotate_x(rotate_y(p, -az), -el)
            pts.append(p)
        (ax, ay, az_), (bx, by, bz), (qx, qy, qz) = pts
        ux, uy, uz = bx - ax, by - ay, bz - az_
        vx, vy, vz = qx - ax, qy - ay, qz - az_
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        nl = math.sqrt(nx * nx + ny * ny + nz * nz)
        if nl < 1e-12:
            continue
        nx, ny, nz = nx / nl, ny / nl, nz / nl
        if nz < 0:
            nx, ny, nz = -nx, -ny, -nz
        k = 0.42 + 0.58 * max(0.0, nx * lx + ny * ly + nz * lz)
        rgb = (min(255, int(col[0] * k * 255)), min(255, int(col[1] * k * 255)), min(255, int(col[2] * k * 255)))
        sx = [half + p[0] * scale for p in pts]
        sy = [half - p[1] * scale for p in pts]
        sz = [p[2] for p in pts]
        minx = max(0, int(math.floor(min(sx))))
        maxx = min(w - 1, int(math.ceil(max(sx))))
        miny = max(0, int(math.floor(min(sy))))
        maxy = min(h - 1, int(math.ceil(max(sy))))
        d = (sy[1] - sy[2]) * (sx[0] - sx[2]) + (sx[2] - sx[1]) * (sy[0] - sy[2])
        if abs(d) < 1e-9:
            continue
        for y in range(miny, maxy + 1):
            py = y + 0.5
            row = y * w
            for x in range(minx, maxx + 1):
                px = x + 0.5
                l0 = ((sy[1] - sy[2]) * (px - sx[2]) + (sx[2] - sx[1]) * (py - sy[2])) / d
                l1 = ((sy[2] - sy[0]) * (px - sx[2]) + (sx[0] - sx[2]) * (py - sy[2])) / d
                l2 = 1 - l0 - l1
                if l0 < -1e-6 or l1 < -1e-6 or l2 < -1e-6:
                    continue
                z = l0 * sz[0] + l1 * sz[1] + l2 * sz[2]
                i = row + x
                if z > zbuf[i]:
                    zbuf[i] = z
                    j = i * 3
                    pix[j], pix[j + 1], pix[j + 2] = rgb
    return pix


def write_png(path, width, height, rgb):
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")
    open(path, "wb").write(png)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("glb")
    ap.add_argument("out")
    ap.add_argument("--views", default="front,side,back,q")
    ap.add_argument("--size", type=int, default=450)
    ap.add_argument("--front", default="+z", choices=list(FRONT_ROT))
    ap.add_argument("--only", default="")
    ap.add_argument("--exclude", default="")
    ap.add_argument("--zoom", type=float, default=1.0)
    ap.add_argument("--bg", default="190,190,196")
    a = ap.parse_args()

    js, binc = load_glb(a.glb)
    tris, names = collect_triangles(js, binc, a.only, a.exclude)
    if not tris:
        sys.exit("no triangles found (check --only / --exclude)")
    fr = FRONT_ROT[a.front]
    if fr:
        tris = [(rotate_y(v0, fr), rotate_y(v1, fr), rotate_y(v2, fr), c) for v0, v1, v2, c in tris]
    xs = [p[i] for t in tris for p in t[:3] for i in (0,)]
    ys = [p[1] for t in tris for p in t[:3]]
    zs = [p[2] for t in tris for p in t[:3]]
    center = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2)
    radius = 0.5 * math.sqrt((max(xs) - min(xs)) ** 2 + (max(ys) - min(ys)) ** 2 + (max(zs) - min(zs)) ** 2)
    scale = a.zoom * (a.size * 0.46) / max(radius, 1e-9)
    bg = tuple(int(v) for v in a.bg.split(","))
    views = [v.strip() for v in a.views.split(",") if v.strip()]
    for v in views:
        if v not in VIEW_ANGLES:
            sys.exit("unknown view '%s' (choose from %s)" % (v, ", ".join(VIEW_ANGLES)))
    cols = min(len(views), 3) if len(views) > 4 else min(len(views), 2) if len(views) in (2, 4) else len(views)
    rows = (len(views) + cols - 1) // cols
    W, H = cols * a.size, rows * a.size
    sheet = bytearray(bytes(bg) * (W * H))
    for n, v in enumerate(views):
        az, el = VIEW_ANGLES[v]
        tile = render_view(tris, az, el, a.size, scale, center, bg)
        ox, oy = (n % cols) * a.size, (n // cols) * a.size
        for y in range(a.size):
            src = y * a.size * 3
            dst = ((oy + y) * W + ox) * 3
            sheet[dst:dst + a.size * 3] = tile[src:src + a.size * 3]
        for y in range(a.size):  # thin tile divider
            sheet[((oy + y) * W + ox) * 3:((oy + y) * W + ox) * 3 + 3] = bytes((120, 120, 128))
        for x in range(a.size):
            sheet[(oy * W + ox + x) * 3:(oy * W + ox + x) * 3 + 3] = bytes((120, 120, 128))
    write_png(a.out, W, H, sheet)
    print("parts=%d triangles=%d views=%s size=%dx%d" % (len(names), len(tris), "|".join(views), W, H))
    print("bbox=[%.2f,%.2f,%.2f]..[%.2f,%.2f,%.2f]" % (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)))
    print("tile order (left to right, top to bottom): " + ", ".join(views))


if __name__ == "__main__":
    main()
