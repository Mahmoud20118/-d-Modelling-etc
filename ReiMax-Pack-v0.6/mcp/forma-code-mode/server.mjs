#!/usr/bin/env node
// Forma Code-Mode MCP server (stdio, no dependencies).
// Wraps one long-lived forma-mcp child process (scene + snapshots persist between calls) and exposes:
//   - forma_code   : CODE MODE: JS snippet that chains many forma.eval / inspect / tx / export calls in ONE tool call
//   - forma_status : forma-mcp binary path, version, and whether the child is alive
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import os from "node:os";
import vm from "node:vm";
import readline from "node:readline";

const FORMA_MCP = process.env.FORMA_MCP_BIN || path.join(os.homedir(), "ReiMax", "forma", "bin", "forma-mcp.exe");
const CALL_TIMEOUT_MS = 120000;
const MAX_LOG = 40000;

function childEnv() {                                    // explicit environment, never ambient inheritance
  const keep = ["PATH", "Path", "SystemRoot", "SYSTEMROOT", "windir", "ComSpec", "USERNAME", "USERPROFILE", "TEMP", "TMP", "OS"];
  const env = {};
  for (const k of keep) if (process.env[k] !== undefined) env[k] = process.env[k];
  return env;
}

// ---- persistent forma-mcp child -------------------------------------------------------------------------------
let child = null, nextId = 1, version = null;
const pending = new Map();

function failAll(reason) {
  for (const { reject, timer } of pending.values()) { clearTimeout(timer); reject(new Error(reason)); }
  pending.clear();
}

function rpc(method, params, timeoutMs = CALL_TIMEOUT_MS) {
  return new Promise((resolve, reject) => {
    const id = nextId++;
    const timer = setTimeout(() => { pending.delete(id); reject(new Error(`forma-mcp ${method} timed out`)); }, timeoutMs);
    pending.set(id, { resolve, reject, timer });
    child.stdin.write(JSON.stringify({ jsonrpc: "2.0", id, method, params }) + "\n");
  });
}

let starting = null;
async function ensureChild() {
  if (starting) return starting;                         // concurrent callers share one startup + handshake
  if (child && !child.killed && child.exitCode === null && version !== null) return;
  starting = startChild().finally(() => { starting = null; });
  return starting;
}

async function startChild() {
  if (!existsSync(FORMA_MCP)) throw new Error(`forma-mcp not found at ${FORMA_MCP} (set FORMA_MCP_BIN)`);
  child = spawn(FORMA_MCP, [], { cwd: path.dirname(FORMA_MCP), env: childEnv(), windowsHide: true, stdio: ["pipe", "pipe", "pipe"] });
  child.stderr.on("data", () => {});
  child.on("close", () => { child = null; failAll("forma-mcp exited"); });
  child.on("error", (e) => failAll(String(e)));
  readline.createInterface({ input: child.stdout }).on("line", (line) => {
    let m; try { m = JSON.parse(line); } catch { return; }
    const p = pending.get(m.id);
    if (!p) return;
    pending.delete(m.id); clearTimeout(p.timer);
    m.error ? p.reject(new Error(m.error.message || JSON.stringify(m.error))) : p.resolve(m.result);
  });
  const init = await rpc("initialize", { protocolVersion: "2024-11-05", capabilities: {}, clientInfo: { name: "forma-code-mode", version: "0.1.0" } }, 15000);
  version = init?.serverInfo?.version ?? null;
  child.stdin.write(JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }) + "\n");
}

async function callForma(tool, args) {
  await ensureChild();
  const r = await rpc("tools/call", { name: tool, arguments: args });
  const text = (r?.content || []).map((c) => c.text ?? "").join("\n");
  if (r?.isError) throw new Error(text || `forma ${tool} failed`);
  return text;
}

// ---- API exposed to code-mode scripts ---------------------------------------------------------------------------
const api = {
  eval: (code, opts = {}) => callForma("eval", { code: String(code), strict: opts.strict ?? true }),
  inspect: (topic) => callForma("inspect", topic ? { topic: String(topic) } : {}),
  tx: (action, tag) => callForma("tx", tag ? { action, tag: String(tag) } : { action }),
  export: (file, opts = {}) => callForma("export", { ...opts, path: path.resolve(String(file)) }),
  reset: () => callForma("tx", { action: "reset" }),
};

async function runCode(code, timeoutMs) {
  const logs = [];
  const fmt = (x) => (typeof x === "string" ? x : JSON.stringify(x));
  const ctx = vm.createContext({ forma: api, console: { log: (...a) => logs.push(a.map(fmt).join(" ")) }, JSON, Promise, Math, setTimeout });
  const result = await Promise.race([
    vm.runInContext(`(async () => {\n${code}\n})()`, ctx, { timeout: 5000 }),
    new Promise((_, rej) => setTimeout(() => rej(new Error("code mode timed out")), timeoutMs)),
  ]);
  return { result, logs: logs.join("\n").slice(-MAX_LOG) };
}

const TOOLS = [
  { name: "forma_code", description:
    "CODE MODE for Forma (pure-Rust headless 3D B-rep modeling). Runs a JavaScript async function body; chain many calls in one tool call instead of one-by-one. " +
    "In scope: forma.eval(pipeCode,{strict}) -> text diff (bbox/vol/manifold), forma.inspect(topic?) -> scene invariants or domain spec (topics: deform|curves|uv|remesh|scene), " +
    "forma.tx('checkpoint'|'rollback'|'undo'|'reset', tag?), forma.export(path,{part,scene,size}) -> .glb/.step/.3mf/.stl/.obj/.svg or 4-view .png, forma.reset(), console.log. " +
    "Scene state persists across calls. Forma-Pipe example: `flange = box(4,2,0.4) | cut(cyl(0.5,1))`. Call forma.inspect() first for the language reference. Return a value to get it back.",
    inputSchema: { type: "object", required: ["code"], properties: { code: { type: "string", description: "Async function body (JavaScript)." }, timeout_s: { type: "number", description: "Default 300." } } } },
  { name: "forma_status", description: "forma-mcp binary path, version, and whether the persistent process is running.", inputSchema: { type: "object", properties: {} } },
];

async function callTool(name, a = {}) {
  switch (name) {
    case "forma_code": return runCode(String(a.code || ""), (a.timeout_s || 300) * 1000);
    case "forma_status": await ensureChild(); return { binary: FORMA_MCP, version, running: !!child };
    default: throw new Error("unknown tool " + name);
  }
}

// ---- MCP stdio plumbing -----------------------------------------------------------------------------------------
const send = (m) => process.stdout.write(JSON.stringify(m) + "\n");
const rl = readline.createInterface({ input: process.stdin });
rl.on("line", async (line) => {
  let msg; try { msg = JSON.parse(line); } catch { return; }
  const { id, method, params } = msg;
  if (id === undefined) return;
  try {
    if (method === "initialize") send({ jsonrpc: "2.0", id, result: { protocolVersion: params?.protocolVersion || "2024-11-05", capabilities: { tools: {} }, serverInfo: { name: "forma-code-mode", version: "0.1.0" } } });
    else if (method === "tools/list") send({ jsonrpc: "2.0", id, result: { tools: TOOLS } });
    else if (method === "tools/call") {
      try {
        const out = await callTool(params.name, params.arguments || {});
        send({ jsonrpc: "2.0", id, result: { content: [{ type: "text", text: typeof out === "string" ? out : JSON.stringify(out, null, 2) }] } });
      } catch (e) { send({ jsonrpc: "2.0", id, result: { isError: true, content: [{ type: "text", text: String(e.message || e) }] } }); }
    } else if (method === "ping") send({ jsonrpc: "2.0", id, result: {} });
    else send({ jsonrpc: "2.0", id, error: { code: -32601, message: "method not found: " + method } });
  } catch (e) { send({ jsonrpc: "2.0", id, error: { code: -32603, message: String(e) } }); }
});
process.on("exit", () => { try { child?.kill(); } catch {} });
