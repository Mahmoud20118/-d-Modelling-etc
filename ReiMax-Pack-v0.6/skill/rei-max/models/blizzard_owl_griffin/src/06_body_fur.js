// HEAD Blizzard Owl-Griffin BODY FUR: shingle rows of thin white fur locks over the haunches, flanks, belly sides, front and hind legs. RUN ORDER 6 of 6 (adds to the scene; run after build_01 to build_05).
// HEAD Why it exists: the Blender build left haunch, flank and leg cores as bare smooth balls (owner rule: no bare core under fur). The source covers these with 3 haunch tufts and a belly fringe only;
// HEAD this script is NEW (not in the Blender scripts): rows are placed by ray hits on the body rings (same body data pasted below), tips down and back, alternating white / shade white.
bodyRings((name, rings) => addTree(name, rings));            // surface only
const rowOf = (n, side, tag, rows, okFn, length, width, back = .45, lift = 0) => rows.forEach(([h, ds], i) => ds.forEach((d, k) => {
  const r = hit([side * 400, d, h], [-side, 0, 0], okFn); if (!r) return;
  tile(`feather_${n}_${tag}_${i + 1}_${k + 1}`, r.p, r.n, length, width, (i + k) % 2 ? 'white_shade' : 'white_mid', [0, -back, -1]); }));
for (const [s, t] of SIDES) {
  // haunch ball: six rows, last row on the thigh's lower swell
  rowOf('haunch', s, t, [[266, [-30, 0, 30, 54]], [240, [-42, -14, 14, 42, 66]], [214, [-48, -20, 8, 36, 64]], [188, [-42, -12, 18, 46]], [162, [-32, -2, 28, 56]], [136, [-14, 16, 44]]], (n) => n === `torso_haunch_${t}`, 38, 36, .5);
  // haunch back: three rows facing the rear (rays from behind), tips down, so the rump reads furred in the back view
  [[250, [40, 66, 92]], [214, [44, 72, 98]], [178, [48, 76, 102]]].forEach(([h, xs], i) => xs.forEach((x, k) => { const r = hit([s * x, -500, h], [0, 1, 0], (n) => n === `torso_haunch_${t}`); if (!r) return;
    tile(`feather_haunchback_${t}_${i + 1}_${k + 1}`, r.p, r.n, 36, 34, (i + k) % 2 ? 'white_shade' : 'white_mid', [0, 0, -1]); }));
  // flank: waist and breast sides, three rows
  rowOf('flank', s, t, [[282, [30, 70, 110, 150]], [250, [20, 60, 100, 140]], [220, [34, 78, 120]]], (n) => n === 'torso_waist' || n === 'torso_breast' || n === 'torso_pelvis', 40, 38, .5);
  // front leg: upper arm and forearm; hind leg: gaskin and metatarsus
  rowOf('foreleg', s, t, [[210, [222]], [180, [214]], [150, [204]], [118, [214]], [88, [226]]], (n) => n.startsWith(`leg_front_${t}`), 32, 40, .1);
  rowOf('hindleg', s, t, [[140, [60, 20]], [112, [-4, 30]], [82, [-24]], [58, [-6]]], (n) => n.startsWith(`leg_hind_${t}`), 30, 36, .1);
}
return await runParts();
