// Rei Max Forma helpers (paste at the top of a forma_code call). Tested 2026-12-03.
// Build each part in a LOCAL frame: x right, y up, z forward (face toward +z).
// P() rotates the part by (90,0,0) so it lands in Forma world: Z up, creature faces -Y.
// Every part is its own named closed solid with a flat colour. Prefix names: head_, mane_, antler_, leg_fl_ ...
// Rotation facts (measured): a loft runs along local +z. rotate(-p,0,0) lifts it toward +y; rotate(0,yaw,0) turns +z toward +x.
const f = (n) => Number(n).toFixed(3);
const sq = (w, t) => `(${f(-w)},${f(-t)}),(${f(w)},${f(-t)}),(${f(w)},${f(t)}),(${f(-w)},${f(t)})`;
// 8-point ring (w half-width, h half-height, cy/cx offsets): trunk/head/limb sections.
const oct = (w, h, cy = 0, cx = 0) => { const k = 0.45; return [[-w*k,-h],[w*k,-h],[w,-h*k],[w,h*k],[w*k,h],[-w*k,h],[-w,h*k],[-w,-h*k]].map(p => `(${f(p[0]+cx)},${f(p[1]+cy)})`).join(','); };
// secs = [[z, w, h, cy, cx], ...] -> closed solid through the rings (use for skull, muzzle, jaw, torso masses).
const loftO = (secs) => 'loft([' + secs.map(([z,w,h,cy,cx]) => `(${f(z)},[${oct(w,h,cy||0,cx||0)}])`).join(',') + '])';
// Notched-style leaf / fur blade: base, wide middle, pointed tip (4-point sections).
const leaf = (len, wid, th) => `loft([(0,[${sq(wid*0.5,th*0.5)}]),(${f(len*0.5)},[${sq(wid,th)}]),(${f(len)},[${sq(wid*0.04,th*0.2)}])])`;
// Slim tapered beam: antler segments, tines, claws, fangs.
const beam = (len, th) => `loft([(0,[${sq(th,th)}]),(${f(len)},[${sq(th*0.7,th*0.7)}])])`;
// Point a +z solid along pitch (up, deg) and yaw (deg), then move.
const place = (expr, pitch, yaw, x, y, z) => `${expr} | rotate(${f(-pitch)},0,0) | rotate(0,${f(yaw)},0) | move(${f(x)},${f(y)},${f(z)})`;
// Direction vector -> [pitch, yaw] degrees for place().
const dirPY = (dx, dy, dz) => { const l = Math.hypot(dx,dy,dz); dx/=l; dy/=l; dz/=l; return [Math.asin(dy)*180/Math.PI, Math.atan2(dx,dz)*180/Math.PI]; };
const parts = [];
const P = (name, expr, rgb) => parts.push([name, `${expr} | rotate(90,0,0) | color(${rgb.map(f).join(',')}) | flat()`]);
// After adding parts: for (const [n,e] of parts) await forma.eval(`${n} = ${e}`);
// Then: await forma.export('<path>.glb', {scene:true});  and run tools/glb_views.py on it.
// Notes: no hull(); prism() takes whole-number args; cone(r1,r2,h); mirror a half by building both sides with s=+1,-1.
