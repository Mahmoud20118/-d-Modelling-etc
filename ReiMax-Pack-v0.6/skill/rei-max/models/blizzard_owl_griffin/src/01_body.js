// HEAD Blizzard Owl-Griffin BODY + LEGS + PAWS. RUN ORDER 1 of 5 (it resets the scene).
// HEAD Source: Creatures/Blizzard Owl-Griffin/dragon_method/model/owl_body.py + owl_legs.py (numbers read off the traced sheet).
// HEAD Torso masses (breast, waist, pelvis, croup), shoulder and haunch balls, neck core, throat, tail stem, 4 leg pairs of 2 segments, 4 paws with 4 toes + 4 claws each.
await forma.reset();
bodyRings((name, rings, colour) => skinP(name, rings, colour, true));
hullP('neck_throat', THROAT, 'white_mid');
// domed paw: level rings bottom to top ((x, d, h), half_x, half_d); front trace paw x 11..124, side d 194..315; hind back trace x 12..121, d -58..77
const FRONT_PAW = [[[66, 256, 1], 50, 56], [[67, 254, 24], 55, 60], [[64, 242, 52], 44, 46], [[61, 232, 72], 27, 28]];
const HIND_PAW = [[[66, 4, 1], 50, 52], [[66, 2, 24], 54, 56], [[65, -10, 48], 42, 40], [[63, -20, 68], 26, 22]];
const TOE_ARC = [-52, -17, 17, 52], CLAW_LEN = 30;
const paw = (name, rings, s) => {
  skinP(`${name}_pad`, rings.map(([c, hx, hd]) => ring(mirX(c, s), hx, hd, 10)), 'white', false);
  const [cx, cd] = rings[1][0], rx = rings[1][1], rd = rings[1][2];
  TOE_ARC.forEach((ang, i) => { const q = rad(ang), ox = Math.sin(q), od = Math.cos(q), tx = cx + ox * rx * .62, td = cd + od * rd * .9, ac = [od, -ox];
    const at = (along, over, h) => [s * (tx + ox * along + ac[0] * over), td + od * along + ac[1] * over, h];
    hullP(`${name}_toe${i + 1}`, [at(-14, 13, 0), at(-14, -13, 0), at(10, 12, 0), at(10, -12, 0), at(-6, 0, 32), at(8, 0, 25), at(16, 0, 8)], 'white_lit');
    hullP(`${name}_claw${i + 1}`, [at(6, 7, 22), at(6, -7, 22), at(4, 0, 30), at(10, 0, 8), at(CLAW_LEN * .6, 0, 20), at(CLAW_LEN, 0, 0)], 'slate'); });
};
for (const [s, t] of SIDES) { paw(`foot_front_${t}`, FRONT_PAW, s); paw(`foot_hind_${t}`, HIND_PAW, s); }
return await runParts();
