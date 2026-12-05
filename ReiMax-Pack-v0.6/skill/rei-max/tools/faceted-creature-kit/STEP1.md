---
type: doc
status: active
tags: [rei, creature-tracing, step1]
relatedTo: [faceted-creature-kit]
---
# Step 1: trace a creature sheet (read only this)
1. Put the sheet in `<folder>/ref/`; `step1.py <folder> --grid` writes a gridded close-up per view and its OX, OY, Z.
   Write one hand-outline file per view, `<folder>/trace_src/<view>_parts.py`:
   `OX, OY, Z = 287, 9, 5` (sheet x, y of the zoomed grid's corner, zoom) and `P = {"head": [(10, 290), ...]}`,
   points in zoomed pixels (sheet x = OX + x / Z). Outline every body mass and every fur area; `BEHIND = {...}`
   for parts behind others. A `.json` file `{"origin": [OX, OY], "zoom": Z, "parts": {...}}` works too.
2. Write `<folder>/step1.json`:
```json
{"picture": "ref/sheet.png",
 "layout": [null, "front", "side", "back", "side_r", "head"],
 "parts": "trace_src/{view}_parts.py",
 "fur": ["crown fur", "mane L", "tail fur"],
 "rename": {"tail": "tail fur"}, "smooth": [], "out": "trace_step1",
 "teed": {"picture": "ref/sheet_x5.png", "scale": 5}, "line_map": "lines_job.json"}
```
   `layout`: every figure on the sheet, left to right, `null` for a title card. `fur`: outline names that are fur,
   feathers or scales (each lock becomes its own piece); every other outline is smooth. `smooth`: extra exact type
   names. `boxes` (`{"side": [l, t, r, b]}`, sheet px) overrides a found box. `teed` (a 5x copy of the sheet) and
   `line_map` run the TEED and Depth Anything models (owner Rule 2).
3. Run `python "%USERPROFILE%\.claude\skills\rei\toolkits\faceted-creature-kit\step1.py" <folder>` (about 1 min;
   add `--boxes` to only print the boxes it finds).

**Exit 0:** `step 1 PASSED`; every view `trace exit 0  gate exit 0  checks 0`. **Exit 2:** the call or step1.json
is wrong; the message shows what was expected, with an example. **Exit 1:** a `CHECK` line names the problem; fix
it and run again. Already auto-fixed (shown as `FIXED`): loose or crossing outlines (redrawn on exact edges or
joined to a neighbour) and backdrop walled off between the legs (left out).
| CHECK says | Fix |
|---|---|
| box cuts through the figure / frame line / backdrop-coloured area walled off | correct `boxes` for that view |
| only N% of the body is traced | outline the untraced area it names |
| a covered area traced as one piece over 5% | add that outline's name to `fur` |
| smooth name "x" matches ... only in part | list the exact type name in `smooth` |
| fur area / rename "x" matches no outline | fix the spelling in step1.json |
| a piece falls apart | split that hand outline in two |
| edges / line map / gate failed | open the log the line names |

Output: `<out>/<view>/pieces.json`, `overlay_<view>.png` (picture | tracing), `trace_check.json`, `job.json`;
`<out>/step1_report.json`. **Show the owner** the overlays, the PASSED line and the seconds, then **end your turn**
(no model code yet). The checks cannot judge whether an outline names the right anatomy or a lock split matches the art.
