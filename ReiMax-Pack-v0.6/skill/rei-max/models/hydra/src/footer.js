// ---- build: evaluate every part (a part with a fallback list is rebuilt from that list if Forma rejects the first try), report errors and triangles ----
const errs = [], seen = new Set(), fell = [];
const vn = (n) => n.replace(/[^A-Za-z0-9_]/g, '_');
for (const [n, e, alt] of parts) { if (seen.has(vn(n))) errs.push('DUPLICATE NAME ' + n); seen.add(vn(n));
  try { await forma.eval(`${vn(n)} = ${e}`); } catch (x) {
    if (!alt || !alt.length) { errs.push(n + ': ' + String(x.message).slice(0, 110)); continue; }
    fell.push(n); for (let i = 0; i < alt.length; i++) { try { await forma.eval(`${vn(n)}_t${i} = ${alt[i]}`); } catch (y) { errs.push(n + ' t' + i + ': ' + String(y.message).slice(0, 90)); } } } }
return { added: parts.length, fellBackToTriangles: fell.length, errs, tris: String(await forma.inspect('tris')).split('\n')[0] };
