// node assemble.mjs : writes build_0N_*.js = header comment + src/_helpers.js + src/0N_*.js. Edit src/, never the build_ files.
import fs from "node:fs"; import path from "node:path"; import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const helpers = fs.readFileSync(path.join(here, "src", "_helpers.js"), "utf8");
const SRC = "%USERPROFILE%\\Documents\\Creatures\\Ash Phoenix\\ (Blender-era scripts; model.py is the final entry)";
const HEAD = {
  "01_body": ["body", "ap_body.py (masses, chest plate, chevron feather rows)", "1 of 5 (RESETS the scene)", "neck/chest/waist/hips masses, gold chest plate, layered body feathers all round"],
  "02_head": ["head", "ap_head.py (skull, face, beak, crest, ruff)", "2 of 5", "skull, brow, deep eye, hooked beak, 3-spike crest, ruff of dark feathers"],
  "03_legs": ["legs", "ap_legs.py (ridged shin, gold bands, foot, thigh feathers)", "3 of 5", "two legs with feathered thighs, gold bands, three toes and gold claws"],
  "04_wings": ["wings", "ap_wings.py (retry-2 ROWS: four feather rows rooted along the arm, pauldrons)", "4 of 5", "dark core, four overlapping feather rows, gold pauldrons with studs"],
  "05_tail": ["tail", "ap_tail.py (three streamers plus a splayed pair)", "5 of 5", "five ribbons with spear tips, one solid per colour band"],
};
for (const [key, [what, source, order, built]] of Object.entries(HEAD)) {
  const body = fs.readFileSync(path.join(here, "src", key + ".js"), "utf8");
  const header = `// Ash Phoenix ${what.toUpperCase()}, ported from the Blender build to Forma (2026-12-03). NOT owner-reviewed.\n// Source: ${SRC} -> ${source}. Numbers are the sheet pixels (dx, s, r) of ref/sheet.png, carried over unchanged.\n// RUN ORDER ${order}. Paste into ONE forma_code call (or run_headless.mjs). Built: ${built}. See STATUS.md for results and known gaps.\n`;
  fs.writeFileSync(path.join(here, `build_${key}.js`), header + helpers + body);
}
console.log("assembled", Object.keys(HEAD).length);
