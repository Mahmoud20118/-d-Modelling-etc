// HEAD Blizzard Owl-Griffin TAIL TUFT + LEG FUR LOCKS. RUN ORDER 5 of 5 (adds to the scene).
// HEAD Source: dragon_method/model/owl_tail.py (tuft core + four fans of feather blades, white over blue) and owl_legs.py (elbow, ankle, hock and stifle fur locks).
const TCORE = [[[0, -136, 12], 6, 6], [[0, -134, 46], 22, 21], [[0, -131, 82], 34, 33], [[0, -126, 118], 42, 40], [[0, -116, 148], 42, 42], [[0, -100, 168], 18, 18]];
skinP('tail_tuft_core', TCORE.map(([c, hx, hd]) => ring(c, hx, hd, 7)), 'pale_blue', false);
const tcentre = (h) => { const r = TCORE.slice().sort((a, b) => a[0][2] - b[0][2]); for (let i = 0; i + 1 < r.length; i++) { const a = r[i][0], b = r[i + 1][0]; if (h >= a[2] && h <= b[2]) return a[1] + (b[1] - a[1]) * (h - a[2]) / (b[2] - a[2]); } return r[r.length - 1][0][1]; };
// [colour, root h, root radius (x,d), tip h, tip radius (x,d), count, width, angle offset]
[['ice', 112, [40, 36], 22, [20, 18], 6, 44, 0], ['pale_blue', 80, [30, 27], 12, [10, 9], 5, 36, 36], ['white_mid', 162, [26, 24], 110, [52, 48], 6, 46, 30], ['white_lit', 166, [16, 16], 132, [46, 44], 4, 40, 0]]
  .forEach(([colour, h0, r0, h1, r1, count, width, turn], k) => { for (let i = 0; i < count; i++) { const q = rad(360 * i / count + turn), dx = Math.sin(q), dd = -Math.cos(q);
    blade(`feather_tail_tuft${k + 1}_${i + 1}`, [r0[0] * dx * .85, tcentre(h0) + r0[1] * dd * .85, h0], [r1[0] * dx, tcentre(h1) + r1[1] * dd, h1], width, [dx, dd, .25], colour, { thick: .14, widest: .45, lift: 2, sink: 3 }); } });
// leg fur locks (+x side, mirrored): [name, root, tip, width, facing]
const FRONT_LOCKS = [['elbow_tuft1', [52, 160, 150], [52, 140, 112], 38, [0, -1, -.2]], ['elbow_tuft2', [80, 164, 140], [86, 144, 106], 32, [.4, -1, 0]], ['ankle_cuff', [66, 262, 80], [68, 290, 50], 46, [0, 1, .4]]];
const HIND_LOCKS = [['hock_tuft', [60, -40, 104], [60, -68, 78], 36, [0, -1, 0]], ['stifle_tuft', [60, 82, 150], [62, 94, 118], 34, [0, 1, 0]], ['ankle_cuff', [64, 22, 70], [66, 44, 46], 44, [0, 1, .4]]];
for (const [s, t] of [[1, 'L'], [-1, 'R']]) for (const [pre, tab] of [['front', FRONT_LOCKS], ['hind', HIND_LOCKS]]) for (const [nm, r, p, w, fc] of tab)
  blade(`feather_leg_${pre}_${t}_${nm}`, [s * r[0], r[1], r[2]], [s * p[0], p[1], p[2]], w, [s * fc[0], fc[1], fc[2]], 'white_shade', { thick: .16, sink: 3 });
return await runParts();
