# Rei Max — community pack (v0.6, 2026-12-05)

Rei Max is a Claude Code skill that builds low-poly, faceted, stud-textured creatures (bosses, pets, mounts)
from a multi-view reference sheet, using a modified **Forma** (headless 3D modeller, no Blender needed for modeling).
Animation and Roblox export use headless Blender.

## What's in the download

| Zip | What | Needed? |
|-----|------|---------|
| `ReiMax-1-Core.zip` | the skill (rules, stages, tools, kits, trace tools, fur/armour tools, REI Fast Generator, creature build scripts), the Forma MCP server, this installer | **yes** |
| `ReiMax-2-AIModels.zip` | TEED edge model (fine-tuned on 145 Rei creature traces), Depth Anything V2 Small, DINOv2 Small (ONNX, CPU) | **yes** for tracing |
| `ReiMax-3-Forma.zip` | the modified Forma fork: prebuilt `forma-mcp.exe` + full source (GPL) | **yes** |
| `ReiMax-4-ExampleRenders.zip` | renders, GLBs, animation GIFs and clips of the example creatures (Gorilla King, Hydra, Jungle Spirit, Ash Phoenix…) | optional |

Unzip **all of them into the same folder** (they share the `ReiMax-Pack-v0.6` folder), then install.

## Requirements (Windows)

- [Claude Code](https://claude.com/claude-code)
- [Node.js](https://nodejs.org) LTS
- [Python](https://python.org) 3.11+ (tick "Add to PATH")
- Optional: [Blender](https://blender.org) 4.x+ for animation (S5) and Roblox export (S6). Set `REI_BLENDER` to `blender.exe` if it's not on PATH.
- If `forma-mcp.exe` won't start, install the Microsoft Visual C++ Redistributable (x64).

## Install

```powershell
cd ReiMax-Pack-v0.6
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

It puts things here (anything already there is backed up, not deleted):

| Part | Goes to |
|------|---------|
| skill | `%USERPROFILE%\.claude\skills\rei-max` |
| AI models | `%USERPROFILE%\rei-briefs\models` |
| Forma | `%USERPROFILE%\ReiMax\forma` |
| MCP server | `%USERPROFILE%\.claude\mcp\forma-code-mode` (registered as `forma-code-mode`) |
| Roblox export folder | `%USERPROFILE%\Documents\RoReiExport` |

Forma somewhere else? Set `FORMA_MCP_BIN` to the path of `forma-mcp.exe`. Keep the AI models in `rei-briefsmodels`: several tools expect them there.

## Check it works

Restart Claude Code, then in a chat: *"run forma.inspect('creature')"*. It must list `hull`, `skin`, `leaf` and `studs`.
Then: *"use rei-max to build a creature from this reference sheet"* and attach a multi-view sheet.

## Good to know

- The skill stops after every stage (trace → gray shape → coverings → colour → animate → Roblox) for your review.
- The rules and taste files were written for the original author's style. Edit `rules.md`, `taste.md` and
  `reference-set.md` to make it yours.
- A few notes mention a "Lure a Pet Vault", a "pet-study" benchmark and 60 library pets for the REI Fast Generator (`library/pets`). Those are **not** in this pack. The skill and the generator's own hero creatures work without them.
- Uploading to Roblox (S6) needs a Roblox Studio MCP connection of your own.
- Some old example folders (`saber_head/oldmethod`, `bloom_elk_lion/src`) point at source files that aren't included. They're for reference only.

## Licences

- Forma fork: GNU GPL. Full source in `forma/source`, notes in `forma/UPSTREAM.txt`.
- TEED: MIT (base weights from github.com/xavysp/TEED, fine-tuned). Depth Anything V2 Small and DINOv2 Small: Apache 2.0 (see each `SOURCE.txt`).
