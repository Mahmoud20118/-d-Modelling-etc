// ---- TAIL: three layered streamers down the middle (yellow, orange, red-orange) plus a splayed red pair, each a diamond-section ribbon ending in a spear tip (ap_tail.py) ----
// The Blender ribbon had a colour per length band: here each band is its own solid (one flat colour per part), sharing rings so there is no gap.
const YELLOW = [[0, 650, 446], [0, 706, 464], [0, 770, 500], [0, 835, 524], [0, 886, 520]];
const ORANGE = [[0, 652, 452], [0, 706, 488], [0, 770, 540], [0, 835, 574], [0, 890, 582]];
const RED = [[0, 636, 458], [0, 668, 530], [0, 716, 598], [0, 772, 640], [0, 830, 648]];
const PAIR = [[34, 630, 446], [52, 652, 520], [80, 686, 584], [96, 726, 614]];
const GRADES = { yellow: ['fire_light', 'sun', 'sun_light'], orange: ['fire_deep', 'fire', 'fire_light'], red: ['ember_dark', 'ember', 'fire_deep'], pair: ['ember', 'fire_deep', 'ember'] };
const SPEARS = { yellow: 41, orange: 38, red: 40, pair: 30 };
const streamer = (name, path, width, thick, sign = 1, tag = '') => { const shades = GRADES[name], rings = path.map(([dx, s, r], i) => { const a = path[Math.max(i - 1, 0)], b = path[Math.min(i + 1, path.length - 1)], ts = b[1] - a[1], tr = b[2] - a[2], nn = Math.hypot(ts, tr) || 1, ns = -tr / nn, nr = ts / nn, k = 1 - .45 * i / (path.length - 1), w = width * k, h = thick * k;
    return [[sign * dx + w, s, r], [sign * dx, s + ns * h, r + nr * h], [sign * dx - w, s, r], [sign * dx, s - ns * h, r - nr * h]]; });
  for (let b = 0; b < path.length - 1; b++) skinS(`tail_${name}${tag} ribbon`, [rings[b], rings[b + 1]], shades[Math.min(Math.floor(b * 3 / (path.length - 1)), 2)]);
  // spear tip: flat arrowhead broad at the back, sharp at the tip, bent up or down like the picture
  const [dx, s, r] = path[path.length - 1], before = path[path.length - 2], ts0 = s - before[1], tr0 = r - before[2], nn = Math.hypot(ts0, tr0) || 1, ts = ts0 / nn, tr = tr0 / nn, ns = -tr, nr = ts, w = SPEARS[name] * .9;
  const tip = [sign * dx, s + ts * 70, Math.min(r + tr * 70 + (name === 'yellow' ? -26 : 14), 665)];
  hullS(`tail_${name}${tag} spear`, [[sign * dx + w, s + ns * 4, r + nr * 4], [sign * dx - w, s + ns * 4, r + nr * 4], [sign * dx, s - ts * 10 + ns * 10, r - tr * 10 + nr * 10], [sign * dx, s - ts * 10 - ns * 10, r - tr * 10 - nr * 10], [sign * dx + w * .5, s + ts * 34, r + tr * 34], [sign * dx - w * .5, s + ts * 34, r + tr * 34], tip], shades[2]); };
streamer('yellow', YELLOW, 27, 20); streamer('orange', ORANGE, 27, 20); streamer('red', RED, 28, 21);
streamer('pair', PAIR, 24, 14, 1, ' R'); streamer('pair', PAIR, 24, 14, -1, ' L');
return await runParts();
