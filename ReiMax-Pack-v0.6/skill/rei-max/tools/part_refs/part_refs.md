---
type: doc
status: active
tags: [rei-max, reference, part-sheets, gridded-crops, tool]
relatedTo: [SKILL.md, rules.md, gpt-part-sheets-prompt.md]
---
# part_refs: measure and review ONE part at a time (owner idea 2026-12-04)

Owner: "making a reference sheet of every limb and the torso helps ... basically cutting them". Whole-body views hide
limbs behind each other and behind the mane; a per-part sheet shows one part, front, side and back, at the same zoom.

- `grid_crop.py name x0 y0 x1 y1 zoom [step]` (run from the model folder, reads `refs/sheet.png`): a zoomed crop with a
  labelled grid in SHEET px. Read edges every 20-25 rows (Gorilla King ring method, anatomy.md).
- `part_sheets.py`: edit the `PARTS` table (part -> front, side, back boxes in sheet px) and run it with
  `python`: writes `trace/parts/<part>.png`, three gridded crops side by side.
- If the sheet cannot be cut cleanly (limbs overlap), or the owner asks, hand them
  [gpt-part-sheets-prompt.md](gpt-part-sheets-prompt.md) for GPT instead of guessing; the owner said "just give me a
  prompt for GPT" (2026-12-04). Build each part against its own sheet, then check it against the same sheet.
