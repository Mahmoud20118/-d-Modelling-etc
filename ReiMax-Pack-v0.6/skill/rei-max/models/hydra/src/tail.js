// ---- TAIL: eight segments, two spikes each, underside plates (hydra_body.py build_tail + hydra_details.py tail_plates) ----
// joints (x, d, h) and half width, posed curled as in the front picture
const TAIL = [[[0, -20, 222], 52], [[28, -90, 180], 44], [[85, -155, 125], 37], [[160, -205, 88], 31], [[245, -228, 72], 26], [[325, -218, 80], 21], [[382, -192, 122], 17], [[392, -178, 185], 12], [[352, -170, 238], 2]];
const OUTER_SKIN = .96;
const tailFrame = (a, b) => { const axis = nrm(sub(b, a)); let side = nrm([axis[1], -axis[0], 0]), up = nrm(cross(side, axis)); if (up[2] < 0) { up = mul(up, -1); side = mul(side, -1); } return { axis, side, up }; };
for (let n = 0; n < TAIL.length - 1; n++) { const [a, wa] = TAIL[n], [b, wb] = TAIL[n + 1]; const { axis, side, up } = tailFrame(a, b); const start = sub(a, mul(axis, wa * .3)); const num = n + 1;
  const rg = (c, w) => [[.5, .95], [1, .15], [.6, -.8], [-.6, -.8], [-1, .15], [-.5, .95]].map(([sx, sz]) => add3(c, add3(mul(side, sx * w), mul(up, sz * w))));
  skinP(`tail_${num}`, [rg(start, wa * OUTER_SKIN), rg(b, wb * 1.02)], 'red');
  if (num < TAIL.length - 1) [.28, .74].forEach((share, st) => { const w = wa + (wb - wa) * share, root = add3(lerp(a, b, share), mul(up, w * .75)), tip = sub(add3(root, mul(up, w * .85)), mul(axis, w * .85)); spikeP(`tail_${num} spike ${st + 1}`, root, tip, w * .95, w * .3, 'red_dark'); });
  if (n < TAIL.length - 2) { const at = (sh, ac, below) => { const w = wa + (wb - wa) * sh; return sub(add3(lerp(a, b, sh), mul(side, ac * w)), mul(up, below * w)); };
    hullP(`tail_${num} plate`, [at(.1, .55, .82), at(.1, -.55, .82), at(.9, .5, .82), at(.9, -.5, .82), at(.1, 0, .98), at(.78, 0, 1.06), at(.5, 0, .5)], 'red_light'); } }
