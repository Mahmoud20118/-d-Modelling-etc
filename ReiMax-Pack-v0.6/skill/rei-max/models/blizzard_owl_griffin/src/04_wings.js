// HEAD Blizzard Owl-Griffin WINGS: two raised wings. RUN ORDER 4 of 5 (adds to the scene).
// HEAD Source: dragon_method/model/owl_wings.py. Each wing = closed base plate (11 level rings over the traced side outline), white arm band (upper arm + forearm tube) and fanned feather blades
// HEAD in roof-tile tiers (secondary blue, primary ice, greater/marginal/lesser coverts white) on BOTH faces, mapped onto a twisted wing surface x(d,h). The table WT below was computed once from
// HEAD the traced side/front/back wing polygons (per height h: side d front, d back, averaged inner x, outer x), so the silhouette follows all three views.
const WT = [[210, -109.4, -134.9, 83.9, 142.4], [220, -92.4, -132.5, 78.9, 145.6], [230, -75.5, -130.1, 74.9, 148.7], [240, -61.5, -127.6, 70.9, 150.3], [250, -47.5, -125.3, 67.7, 151.5], [260, -35.8, -123.3, 65.6, 152.9], [270, -26.1, -121.2, 63.5, 157.1], [280, -16.4, -119.2, 61.4, 166.8], [290, -5.0, -137.2, 59.6, 167.5], [300, 8.8, -153.0, 58.4, 167.5], [310, 22.6, -150.1, 57.2, 167.5], [320, 39.7, -147.2, 56.0, 167.5], [330, 185.4, -144.2, 54.8, 167.4], [340, 183.2, -141.3, 53.8, 167.8], [350, 174.2, -138.4, 53.2, 165.7], [360, 167.0, -133.2, 52.7, 169.9], [370, 161.5, -126.2, 52.1, 169.4], [380, 155.9, -119.2, 51.5, 167.9], [390, 155.0, -112.1, 51.3, 165.1], [400, 155.0, -85.9, 51.6, 162.3], [410, 156.4, -102.0, 51.8, 159.2], [420, 158.5, -94.5, 51.9, 156.9], [430, 160.6, -87.0, 52.0, 155.1], [440, 163.6, -78.6, 54.0, 154.6], [450, 168.4, -68.6, 52.1, 156.3], [460, 173.3, -58.6, 52.3, 156.0], [470, 179.1, -46.9, 52.5, 153.0], [480, 185.6, -31.6, 53.6, 149.2], [490, 191.8, -37.2, 54.7, 144.1], [500, 197.8, -29.1, 56.2, 138.4], [510, 201.9, -19.6, 61.0, 132.0], [520, 205.0, -2.2, 68.2, 126.6], [530, 205.9, 15.2, 72.0, 121.9], [540, 202.7, 37.5, 76.1, 116.3], [550, 198.5, 61.1, 80.5, 109.9], [560, 187.8, 90.3, 86.1, 102.1], [570, 149.6, 117.7, 97.1, 103.2]];
const TWIST = 2.4, STEP = 4, PLATE_THICK = 4;
const rowAt = (h) => { const hh = Math.min(Math.max(h, WT[0][0]), WT[WT.length - 1][0]); for (let i = 0; i + 1 < WT.length; i++) { const a = WT[i], b = WT[i + 1]; if (hh >= a[0] && hh <= b[0]) { const s = (hh - a[0]) / (b[0] - a[0]); return [1, 2, 3, 4].map(k => a[k] + (b[k] - a[k]) * s); } } return WT[WT.length - 1].slice(1); };
const wingX = (d, h) => { const [front, back, inner, outer] = rowAt(h), share = Math.min(1, Math.max(0, (front - d) / Math.max(front - back, 1))); return inner + (outer - inner) * (1 - (1 - share) ** TWIST); };
const wpoint = (d, h, s) => [s * wingX(d, h), d, h];
const wnormal = (d, h, s) => { const e = 3, ddd = (wingX(d + e, h) - wingX(d - e, h)) / (2 * e), ddh = (wingX(d, h + e) - wingX(d, h - e)) / (2 * e), n = nrm([1, -ddd, -ddh]); return [s * n[0], n[1], n[2]]; };
// base plate outline in the side plan (d, h)
const OUTLINE = [[180, 321], [188, 335], [170, 355], [155, 382], [155, 404], [162, 437], [175, 464], [188, 484], [200, 504], [207, 527], [200, 549], [185, 563], [160, 567], [130, 575], [98, 563], [60, 550], [18, 532], [-22, 509], [-40, 487], [-52, 467], [-82, 437], [-109, 401], [-111, 392], [-137, 355], [-154, 297], [-140, 291], [-118, 286], [-126, 247], [-136, 206], [-110, 210], [-76, 230], [-41, 250], [-22, 241], [18, 251], [58, 268], [98, 261], [144, 265], [165, 300]];
const outlineSpan = (h) => { const v = h + .37, xs = []; for (let i = 0; i < OUTLINE.length; i++) { const a = OUTLINE[i], b = OUTLINE[(i + 1) % OUTLINE.length]; if ((a[1] - v) * (b[1] - v) < 0) xs.push(a[0] + (v - a[1]) / (b[1] - a[1]) * (b[0] - a[0])); } xs.sort((p, q) => p - q); return xs.length >= 2 ? [xs[0], xs[xs.length - 1]] : null; };
const BAND_UPPER = [[[166, 326], 24], [[140, 345], 25], [[129, 372], 25], [[127, 404], 25]];
const BAND_FORE = [[[127, 404], 25], [[132, 440], 26], [[145, 474], 26], [[159, 505], 25], [[170, 533], 22], [[172, 553], 16], [[160, 566], 8]];
// feather tiers: [name, colour, roots (d,h), tips (d,h), width, offset from the plate mid-plane, thickness share]
const TIERS = [
  ['secondary', 'blue', [[150, 334], [116, 342], [82, 340], [48, 332]], [[84, 280], [44, 266], [6, 262], [-32, 254]], 46, 4, .15],
  ['primary', 'ice', [[100, 390], [62, 402], [22, 408], [-18, 409], [-58, 404], [-96, 395]], [[58, 330], [8, 298], [-40, 254], [-88, 222], [-132, 212], [-152, 296]], 56, 6, .15],
  ['greater', 'white_mid', [[142, 530], [128, 494], [116, 460], [107, 430], [104, 404]], [[-45, 472], [-80, 440], [-106, 406], [-45, 410], [30, 412]], 50, 9, .15],
  ['marginal', 'white_lit', [[178, 560], [130, 552], [80, 540]], [[90, 546], [30, 524], [-40, 488]], 48, 12, .15],
  ['lesser', 'white', [[146, 547], [120, 486], [103, 425], [112, 365]], [[108, 526], [86, 462], [72, 404], [84, 340]], 42, 15, .12]];
const mappedBlade = (name, root, tip, width, s, sign, offset, thick, colour) => { const [rd, rh] = root, [td, th] = tip, ad = td - rd, ah = th - rh, L = Math.hypot(ad, ah) || 1, pd = -ah / L, ph = ad / L;
  const at = (along, over, lift) => { const d = rd + ad * along + pd * over, h = rh + ah * along + ph * over, n = mul(wnormal(d, h, s), sign), rise = .08 + .92 * Math.min(1, along / .6); return add3(wpoint(d, h, s), mul(n, offset * rise + lift)); };
  const depth = width * thick; hullP(name, [at(0, width * .22, -1), at(0, -width * .22, -1), at(.4, width / 2, 0), at(.4, -width / 2, 0), at(.75, width * .3, 1.5), at(.75, -width * .3, 1.5), at(1, 0, 4), at(.42, width * .08, depth)], colour); };
for (const [s, t] of [[1, 'L'], [-1, 'R']]) {
  const rings = []; for (let h = 212; h <= 570; h += 34) { const sp = outlineSpan(h); if (!sp || sp[1] - sp[0] < 40) continue; const lo = sp[0] + 5, hi = sp[1] - 5, ds = [0, 1, 2, 3].map(i => hi + (lo - hi) * i / 3);
    rings.push(ds.map(d => add3(wpoint(d, h, s), mul(wnormal(d, h, s), PLATE_THICK / 2))).concat(ds.slice().reverse().map(d => sub(wpoint(d, h, s), mul(wnormal(d, h, s), PLATE_THICK / 2))))); }
  skinP(`wing_${t}_plate`, rings, 'white_shade', false);
  for (const [nm, path] of [['upper_arm', BAND_UPPER], ['forearm', BAND_FORE]]) skinP(`wing_${t}_${nm}`, tubeRings(path.map(([[d, h], r]) => [add3(wpoint(d, h, s), mul(wnormal(d, h, s), 4)), r]), 7), 'white_lit', false);
  for (const [tier, colour, roots, tips, width, offset, thick] of TIERS) { const count = roots.length;
    roots.forEach((r, i) => { for (const [face, sign] of [['out', 1], ['in', -1]]) { const off = offset + STEP * (count - 1 - i) / Math.max(count - 1, 1) - STEP / 2; mappedBlade(`feather_wing_${t}_${tier}${i + 1}_${face}`, r, tips[i], width, s, sign, off, thick, colour); } }); }
}
return await runParts();
