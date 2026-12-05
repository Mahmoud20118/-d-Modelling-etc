// ---- LEGS: four zigzag legs (upper, haunch plate, lower, foot pad, four clawed toes + knuckles) (hydra_legs.py + toe knuckles of hydra_details.py) ----
// rings are level sections: (x outward, d, h, half width across, half depth front to back). Right side typed, left = mirror.
const FRONT = { upper: [[78, 262, 288, 24, 30], [100, 262, 245, 44, 56], [112, 248, 180, 40, 48], [112, 236, 125, 28, 30]], lower: [[111, 232, 152, 27, 28], [116, 250, 105, 31, 34], [118, 278, 46, 24, 25]], paw: [[118, 275, 66, 25, 25], [122, 290, 34, 35, 34], [123, 295, 3, 37, 36]] };
const HIND = { upper: [[70, 5, 280, 24, 38], [102, 8, 245, 46, 70], [122, 28, 180, 42, 56], [130, 40, 118, 26, 32]], lower: [[130, 46, 152, 26, 30], [134, 6, 105, 28, 30], [138, -28, 68, 21, 23]], paw: [[138, -30, 90, 22, 22], [142, -8, 34, 32, 31], [143, -1, 3, 36, 35]] };
const FEET = { front: [122, 302], hind: [142, 8] };
const TOES = [[-35, -26, 48], [-12, -8, 60], [12, 9, 60], [35, 29, 48]];    // side step, splay degrees, length
const legRing = (s, x, d, h, w, dp) => [[.45, 1], [1, .5], [1, -.5], [.45, -1], [-.45, -1], [-1, -.5], [-1, .5], [-.45, 1]].map(([sx, sd]) => [s * (x + w * sx), d + dp * sd, h]);
const limb = (name, rows, s) => skinP(name, rows.map(r => legRing(s, ...r)), 'red');
const toeFrame = (s, x, d, splay) => { const t = splay * Math.PI / 180, ah = [Math.sin(t), Math.cos(t)], ac = [Math.cos(t), -Math.sin(t)]; return (along, over, h) => [s * (x + ah[0] * along + ac[0] * over), d + ah[1] * along + ac[1] * over, h]; };
for (const [kind, shape] of [['front', FRONT], ['hind', HIND]]) for (const [s, tag] of [[1, 'R'], [-1, 'L']]) {
  limb(`leg_${kind}_${tag} upper`, shape.upper, s); limb(`leg_${kind}_${tag} lower`, shape.lower, s); limb(`foot_${kind}_${tag} pad`, shape.paw, s);
  { const [x, d, h, w, dp] = shape.upper[1], out = x + w;   // raised angular plate outside each upper leg
    hullP(`leg_${kind}_${tag} upper plate`, [[out + 9, d - 4, h - 14], [out - 14, d + dp * .75, h - 8], [out - 14, d - dp * .75, h - 8], [out - 20, d, h + 27], [out - 8, d - 6, h - 80], [out - 26, d, h - 10]].map(([px, pd, ph]) => [s * px, pd, ph]), 'red'); }
  const [fx, fd] = FEET[kind];
  TOES.forEach(([step, splay, length], i) => { const at = toeFrame(s, fx + step, fd + 14 - Math.abs(step) * .25, splay), nm = `foot_${kind}_${tag} toe ${i + 1}`;
    hullP(nm, [at(-14, 10, 2), at(-14, -10, 2), at(-10, 7, 32), at(-10, -7, 32), at(length * .6, 10, 27), at(length * .6, -10, 27), at(length, 7, 2), at(length, -7, 2), at(length, 4, 16), at(length, -4, 16)], 'red');
    tubeP(nm + ' claw', [[at(length - 8, 0, 11), 8], [at(length + 11, 0, 15), 6], [at(length + 24, 0, 1), 1]], 'claw', 4);
    spikeP(nm + ' knuckle', at(length * .5, 0, 24), at(length * .3, 0, 39), 17, 11, 'red'); });
}
