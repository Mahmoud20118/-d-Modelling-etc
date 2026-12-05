// Build a Forma model headlessly and export a GLB (copied from models/hydra/run_headless.mjs, trimmed).
// usage: node forma_export_glb.mjs OUT.glb build1.js [build2.js ...]
// All scripts run in order in ONE scene, like pasting them into forma_code one after another.
import { spawn } from "node:child_process"; import readline from "node:readline"; import vm from "node:vm"; import fs from "node:fs"; import path from "node:path";
const BIN = process.env.FORMA_BIN || "%USERPROFILE%\\ReiMax\\forma\\bin\\forma-mcp.exe";
const [OUT, ...files] = process.argv.slice(2);
if (!OUT || !files.length) { console.log("usage: node forma_export_glb.mjs OUT.glb build1.js [build2.js ...]"); process.exit(1); }
const child = spawn(BIN, [], { cwd: path.dirname(BIN), env: { ...process.env }, windowsHide: true, stdio: ["pipe", "pipe", "pipe"] });
const killTimer = setTimeout(() => { console.log("TIMEOUT after 5 min"); child.kill(); process.exit(2); }, 300000);
child.stderr.on("data", () => {});
let id = 1; const pending = new Map();
readline.createInterface({ input: child.stdout }).on("line", (l) => { let m; try { m = JSON.parse(l); } catch { return; } const p = pending.get(m.id); if (!p) return; pending.delete(m.id); m.error ? p.rej(new Error(m.error.message)) : p.res(m.result); });
const rpc = (method, params) => new Promise((res, rej) => { const i = id++; pending.set(i, { res, rej }); child.stdin.write(JSON.stringify({ jsonrpc: "2.0", id: i, method, params }) + "\n"); });
await rpc("initialize", { protocolVersion: "2024-11-05", capabilities: {}, clientInfo: { name: "review_sheet", version: "0" } });
child.stdin.write(JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }) + "\n");
const call = async (tool, args) => { const r = await rpc("tools/call", { name: tool, arguments: args }); const t = (r?.content || []).map(c => c.text ?? "").join("\n"); if (r?.isError) throw new Error(t); return t; };
const api = { eval: (c, o = {}) => call("eval", { code: String(c), strict: o.strict ?? true }), inspect: (t) => call("inspect", t ? { topic: String(t) } : {}), tx: (a, t) => call("tx", t ? { action: a, tag: t } : { action: a }), export: (f, o = {}) => call("export", { ...o, path: path.resolve(String(f)) }), reset: () => call("tx", { action: "reset" }) };
let failed = false;
for (const file of files) {
  const logs = []; const ctx = vm.createContext({ forma: api, console: { log: (...a) => logs.push(a.join(" ")) }, JSON, Promise, Math, setTimeout });
  try { const r = await vm.runInContext(`(async () => {\n${fs.readFileSync(file, "utf8")}\n})()`, ctx, { timeout: 60000 }); console.log("== " + path.basename(file) + " ok " + JSON.stringify(r)?.slice(0, 300)); if (logs.length) console.log(logs.join("\n").slice(0, 500)); }
  catch (e) { console.log("== " + path.basename(file) + " FAILED: " + e.message); failed = true; }
}
if (!failed) { fs.mkdirSync(path.dirname(path.resolve(OUT)), { recursive: true }); console.log(await api.export(OUT, { scene: true })); }
clearTimeout(killTimer); child.kill(); process.exit(failed ? 1 : 0);
