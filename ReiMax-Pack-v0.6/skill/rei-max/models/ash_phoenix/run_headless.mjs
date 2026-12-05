// dev runner: spawns its own forma-mcp (same binary as the forma_code tool) and runs script files in order in ONE scene.
// usage: node run_headless.mjs build_01_body.js ... build_05_tail.js render.js
import { spawn } from "node:child_process"; import readline from "node:readline"; import vm from "node:vm"; import fs from "node:fs"; import path from "node:path";
const BIN = process.env.FORMA_MCP_BIN || ((process.env.USERPROFILE || process.env.HOME) + "\\ReiMax\\forma\\bin\\forma-mcp.exe");
const child = spawn(BIN, [], { cwd: path.dirname(BIN), windowsHide: true, stdio: ["pipe", "pipe", "pipe"] });
child.stderr.on("data", () => {});
let id = 1; const pending = new Map();
readline.createInterface({ input: child.stdout }).on("line", (l) => { let m; try { m = JSON.parse(l); } catch { return; } const p = pending.get(m.id); if (!p) return; pending.delete(m.id); m.error ? p.rej(new Error(m.error.message)) : p.res(m.result); });
const rpc = (method, params) => new Promise((res, rej) => { const i = id++; pending.set(i, { res, rej }); child.stdin.write(JSON.stringify({ jsonrpc: "2.0", id: i, method, params }) + "\n"); });
await rpc("initialize", { protocolVersion: "2024-11-05", capabilities: {}, clientInfo: { name: "dev", version: "0" } });
child.stdin.write(JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }) + "\n");
const call = async (tool, args) => { const r = await rpc("tools/call", { name: tool, arguments: args }); const t = (r?.content || []).map(c => c.text ?? "").join("\n"); if (r?.isError) throw new Error(t); return t; };
const api = { eval: (c, o = {}) => call("eval", { code: String(c), strict: o.strict ?? true }), inspect: (t) => call("inspect", t ? { topic: String(t) } : {}), tx: (a, t) => call("tx", t ? { action: a, tag: t } : { action: a }), export: (f, o = {}) => call("export", { ...o, path: path.resolve(String(f)) }), reset: () => call("tx", { action: "reset" }) };
for (const file of process.argv.slice(2)) {
  const code = fs.readFileSync(file, "utf8"); const logs = [];
  const ctx = vm.createContext({ forma: api, console: { log: (...a) => logs.push(a.join(" ")) }, JSON, Promise, Math, setTimeout });
  const t0 = Date.now();
  try { const r = await vm.runInContext(`(async () => {\n${code}\n})()`, ctx, { timeout: 300000 }); console.log("== " + path.basename(file) + " (" + (Date.now() - t0) + " ms)\n" + JSON.stringify(r, null, 1)); if (logs.length) console.log(logs.join("\n")); }
  catch (e) { console.log("== " + path.basename(file) + " FAILED: " + e.message); }
}
child.kill(); process.exit(0);
