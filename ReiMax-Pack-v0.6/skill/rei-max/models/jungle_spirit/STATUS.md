---
type: note
status: active
tags: [rei-max, jungle-spirit, animation]
relatedTo: [rei-max]
---

# Jungle Spirit: status

Approved reference-set model (Forma port: build.js + build_body.js).

## Animation set 2026-12-04 (owner: 'animate ... the same way as the Phoenix and the way they move in real life')
Shared engine `tools/creature_anim/` (engine.py headless Blender, curves.py, finish.py) with `anim/spec.py` here.
Run: `blender.exe -b --factory-startup -P tools/creature_anim/engine.py -- <skill root> jungle_spirit check|full`, then
`python tools/creature_anim/finish.py <skill root> jungle_spirit`. Clips (30 fps): idle, idle_graze (head down to sniff, then up alert), idle_antler_toss (forepaw stamp, elk-style antler shake, tail flick), walk (1.3 s lateral-sequence walk, head dips as each forefoot lands, leaf tail sways with lag down 5 rings).
Every idle starts and ends at the shared rest pose with zero speed (seam gap 0.0000), so they chain in any order;
the walk loops (seam gap 0.0000). Legs are one-piece parts (swing and slide, as the gorilla). GLB made here from build.js + build_body.js (out/jungle_spirit.glb, no stud texture). The walk's toe curl dips claws .006 below the ground (invisible).
Out: `out/anim/jungle_spirit_anims.glb` (one file, all clips), `<clip>_real.gif` / `_half.gif`, `walk_side_real.gif`,
`idle_chain_real.gif`. NOT VERIFIED: Roblox import of the clips, 60 fps MP4.
