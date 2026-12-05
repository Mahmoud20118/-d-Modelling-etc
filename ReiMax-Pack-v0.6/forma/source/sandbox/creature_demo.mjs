// Builds a small coloured, faceted multi-part creature to exercise hull/skin/leaf/mirror/preview.
import { writeFileSync } from "node:fs";
const out = process.argv[2];
const L = [];
const ring = (n, rx, ry, z, x0 = 0, y0 = 0) => "[" + Array.from({ length: n }, (_, i) => { const a = Math.PI * 2 * i / n; return `(${(x0 + rx * Math.cos(a)).toFixed(3)},${(y0 + ry * Math.sin(a)).toFixed(3)},${z})`; }).join(",") + "]";
// body: 8-point rings, facing -Y so head is toward -Y; body lies along Y -> build along Z then rotate
L.push(`torso = skin([${ring(8,0.9,0.7,0)},${ring(8,1.2,0.95,1)},${ring(8,1.1,0.9,2)},${ring(8,0.6,0.5,3)}]) | rot(90,0,0) | move(0,1.5,1.6) | color(60,120,70)`);
L.push(`belly = hull([(-0.5,-1.0,0.9),(0.5,-1.0,0.9),(0.6,0.4,0.9),(-0.6,0.4,0.9),(0,-0.6,0.55),(0,0.2,0.55),(-0.3,-0.9,1.3),(0.3,-0.9,1.3)]) | color(220,200,120)`);
L.push(`skull = hull([(-0.55,-2.4,2.4),(0.55,-2.4,2.4),(0.7,-1.6,2.9),(-0.7,-1.6,2.9),(-0.5,-2.9,2.1),(0.5,-2.9,2.1),(-0.45,-1.5,1.9),(0.45,-1.5,1.9)]) | color(70,140,80)`);
L.push(`head_jaw = hull([(-0.4,-2.9,1.95),(0.4,-2.9,1.95),(0.35,-1.7,1.75),(-0.35,-1.7,1.75),(0,-3.2,2.0),(-0.3,-2.7,1.65),(0.3,-2.7,1.65)]) | color(50,100,60)`);
L.push(`head_eye = hull([(0.45,-2.5,2.55),(0.7,-2.4,2.6),(0.7,-2.2,2.75),(0.45,-2.3,2.8),(0.62,-2.55,2.7)]) | color(240,200,40) | mirror(x, weld=false)`);
L.push(`head_horn = leaf(1.2,0.35,0.12,belly=0.4) | rot(-60,0,0) | move(0.4,-1.8,2.8) | color(230,225,200) | mirror(x, weld=false)`);
L.push(`head_notch = leaf(0.9,0.5,0.1,notch=0.25) | rot(-20,0,0) | move(0,-1.6,2.95) | color(200,70,50)`);
L.push(`leg_front = skin([${ring(6,0.32,0.32,0,0.8,-0.7)},${ring(6,0.26,0.26,0.8,0.85,-0.7)},${ring(6,0.3,0.3,1.4,0.8,-0.7)}]) | color(55,110,65) | mirror(x, weld=false)`);
L.push(`leg_back = skin([${ring(6,0.36,0.36,0,0.85,1.1)},${ring(6,0.28,0.28,0.9,0.9,1.1)},${ring(6,0.34,0.34,1.5,0.85,1.1)}]) | color(55,110,65) | mirror(x, weld=false)`);
L.push(`foot_front = hull([(0.6,-1.2,0),(1.0,-1.2,0),(1.0,-0.4,0),(0.6,-0.4,0),(0.7,-0.7,0.25),(0.9,-0.7,0.25),(0.8,-1.35,0.05)]) | color(40,80,50) | mirror(x, weld=false)`);
L.push(`tail = skin([${ring(6,0.5,0.45,0)},${ring(6,0.35,0.3,1)},${ring(6,0.2,0.18,2)},[(0,0,3.2)]]) | rot(-90,0,0) | move(0,1.3,1.7) | color(60,120,70)`);
for (let i = 0; i < 5; i++) L.push(`spike_${i} = leaf(${(0.7 - i * 0.07).toFixed(2)},0.3,0.1) | move(0,${(-1.2 + i * 0.7).toFixed(2)},${(2.55 - Math.abs(i - 2) * 0.1).toFixed(2)}) | color(230,120,40)`);
writeFileSync(out, JSON.stringify([
  { tool: "eval", args: { code: L.join("\n") } },
  { tool: "inspect", args: { topic: "tris" } },
  { tool: "export", args: { path: process.argv[3] + "/creature_all.png", size: 1000 } },
  { tool: "export", args: { path: process.argv[3] + "/creature_head.png", size: 800, parts: ["head_*", "skull"], views: ["front", "side", "3q", "3q_back"] } },
  { tool: "export", args: { path: process.argv[3] + "/creature_region.png", size: 700, region: [-1.5, -3.4, 1.4, 1.5, -1.2, 3.2], views: ["3q"] } },
  { tool: "export", args: { path: process.argv[3] + "/creature.glb", scene: true } },
]));
