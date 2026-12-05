// Drive forma-mcp.exe directly: node sandbox/mcp_run.mjs script.json  ([{tool:"eval",args:{code}}...])
import { spawn } from "node:child_process";
import { readFileSync } from "node:fs";
import readline from "node:readline";
const bin = process.env.FORMA_MCP_BIN || new URL("../target/release/forma-mcp.exe", import.meta.url).pathname.slice(1);
const steps = JSON.parse(readFileSync(process.argv[2], "utf8"));
const c = spawn(bin, [], { stdio: ["pipe", "pipe", "inherit"] });
const rl = readline.createInterface({ input: c.stdout });
const waiters = [];
rl.on("line", (l) => waiters.shift()?.(JSON.parse(l)));
const call = (method, params) => new Promise((res) => { waiters.push(res); c.stdin.write(JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }) + "\n"); });
await call("initialize", {});
for (const s of steps) {
  const r = await call("tools/call", { name: s.tool, arguments: s.args });
  console.log(`--- ${s.tool}${r.result.isError ? " [ERROR]" : ""}\n${r.result.content[0].text}`);
}
c.stdin.end();
