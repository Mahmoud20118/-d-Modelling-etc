# REI Fast Generator

A zero-bloat, recipe-driven local Python generator for low-poly faceted animals, built directly on `faceted-creature-kit/kit.py`.

## Why it's fast and cheap on uses
Instead of having an AI write hundreds of lines of raw Blender code from scratch across 10+ turns, Claude/Rei inspects your reference and outputs one compact JSON recipe (~25 lines). `run.py` builds the full faceted animal locally in headless Blender in ~2 seconds, with:
- Octagonal faceted torso + neck + 4 legs unioned into one clean surface (`kit.union`)
- Standing owner rules baked in: long continuous lower jaw, 2-section stepped toes + claws, protruding eyes clear of skull, surface-rooted fur locks (`kit.on_surface` + `kit.leaf`)
- Baked Roblox square-stud textures (`kit.stud_uvs`) and flat shading (`kit.clean_up`)
- Direct `.glb` + `.blend` export AND automatic `model.py` emission for `quick.py` / `studio.py` QA

## Usage

```powershell
# Instant local generation (~2s)
python run.py recipes\frost_wolf.json --out out\frost_wolf

# Generate + run faceted-creature-kit quick.py 4-view render & QA gate
python run.py recipes\frost_wolf.json --out out\frost_wolf --check
```

## Available Archetypes
`feline`, `canine`, `fox`, `bear`, `chibi_pet`

## Expanding ("Training") the Generator
When a new reference needs a part that isn't in `modules/` yet (e.g., wings, antlers, mane spikes, armour plates):
1. Add one reusable builder function in `modules/` using `kit.py` primitives.
2. Wire its recipe key into `engine.py`.
3. Every future animal can use it for zero extra token cost.
