// ---- LEGS: ridged eight-sided shin skin, feathered thigh, two gold bands, dark foot with three toes and gold claws (ap_legs.py) ----
const LEG_DX = 60;
const RINGS = [[396, 594, 44, 56], [412, 596, 46, 60], [446, 601, 46, 62], [482, 605, 40, 50], [512, 606, 32, 36], [534, 605, 25, 28], [556, 604, 27, 29], [580, 603, 24, 26], [603, 601, 27, 28], [625, 600, 25, 28], [642, 599, 28, 32]];   // [row, centre s, half dx, half ds]
const THIGH_ROWS = [[412, 'ash', 30], [432, 'ash_warm', 32], [452, 'ash_light', 32], [472, 'fire', 34], [492, 'fire_deep', 32]];
for (const [sign, tag] of [[1, 'R'], [-1, 'L']]) { const cx = sign * LEG_DX;
  skinS(`leg_${tag} shin`, RINGS.map(([r, cs, hx, hs]) => octagon(r, cx, cs, hx, hs, .4)), 'ash_dark');
  for (const [top, bottom, tilt] of [[550, 568, 3], [600, 616, 3]]) {
    skinS(`leg_${tag} gold band`, [octagon(top, cx, 604 - tilt, 33, 35, .4), octagon(bottom, cx, 602 + tilt, 32, 34, .4)], 'gold');
    skinS(`leg_${tag} gold band lip`, [octagon(top - 3, cx, 604 - tilt, 31, 33, .4), octagon(top + 2, cx, 604 - tilt, 35, 37, .4)], 'gold_light'); }
  hullS(`leg_${tag} foot`, [[cx - 24, 584, 624], [cx + 24, 584, 624], [cx - 27, 622, 640], [cx + 27, 622, 640], [cx - 27, 622, 668], [cx + 27, 622, 668], [cx - 22, 548, 668], [cx + 22, 548, 668], [cx - 20, 552, 650], [cx + 20, 552, 650]], 'ash_dark');
  for (const [off, reach] of [[-19, 516], [0, 502], [19, 516]]) { const tx = cx + off + (off ? -2 * sign : 0);
    hullS(`leg_${tag} toe`, [[tx - 9, 574, 646], [tx + 9, 574, 646], [tx - 9, 574, 668], [tx + 9, 574, 668], [tx - 7, reach + 18, 654], [tx + 7, reach + 18, 654], [tx - 7, reach + 18, 668], [tx + 7, reach + 18, 668]], 'ash');
    shardS(`leg_${tag} claw`, [tx, reach + 22, 658], [tx, reach - 14, 668], 15, 13, 'gold_light', [0, 0, 1], false, .4); }
  hullS(`leg_${tag} heel`, [[cx - 24, 614, 640], [cx + 24, 614, 640], [cx - 20, 632, 656], [cx + 20, 632, 656], [cx - 18, 626, 668], [cx + 18, 626, 668]], 'ash_dark');
  // thighs covered all the way round (inner faces too) with flat shingles; the shin below the band stays a plain ridged solid
  const S = rowsSolid([RINGS], cx, .4); let made = 0;
  THIGH_ROWS.forEach(([row, tone, length], k) => { for (let j = 0; j < 12; j++) { const th = -180 + (j + (k % 2 ? .5 : 0)) * 360 / 12;
      if (lay(S, `leg_${tag} thigh feather`, th, row, length, row < 480 ? 34 : 30, tone, { centre: () => [cx, 603], lift: 3.5 })) made++; } });
}
return await runParts();
