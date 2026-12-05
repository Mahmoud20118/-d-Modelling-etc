---
type: doc
status: active
tags: [rei-max, reference-set, gorilla-king, hydra, jungle-spirit]
relatedTo: [SKILL.md, anatomy.md]
---

# Reference set

The three approved models. Every Rei Max change is judged against these. Original builds are in Blender and are kept for reference only; Rei Max rebuilds in Forma. Not in the set: Tiger, Sabretooth, Verdant Elk models A-H (owner: bad or unresolved).

## Gorilla King (dark blue, yellow crown, gold arm bands)

- Original build: `%USERPROFILE%\Documents\Codex\2026-11-14\say-hi-1000-times\work\build_gorilla.py` and `outputs\Gorilla King Game Library\` (`.glb`, `.blend`, Hero and Views `.png`).
- Later re-creation: `%USERPROFILE%\.claude\skills\rei-test\toolkits\rei-generator\library\crowned_gorilla\gorilla.py`.
- Reference: `%USERPROFILE%\Documents\ChatGPT_100_Creatures_Pack\style_anchors\04_anchor_Gorilla_King.png`.
- Why it is good: crouching posture with heavy shoulders, readable crown, clean arm bands. Took about 12 correction rounds at the gray stage (nose, cape-back fur, copy-paste fur, cheeks, crouch).

## Hydra (five-headed grey dragon with wings)

- Project: `%USERPROFILE%\Documents\Hydra Dragon Model\` (start with `HANDOFF.md`); build scripts in `model_v2\` and `backup\stage2_approved_20261128\`; references in `refs\`.
- Finals: `delivery_stage4_smooth\Hydra_Dragon_Smooth.glb`.
- Why it is good: the clearest explicit approvals (stages 2, 3, 4). About 414 parts; distinct heads, ridged horns, zigzag legs. Rigging stages are out of scope for Rei Max.

## Jungle Spirit (Forest Guardian; green leafy deer-lion with antlers)

- Build scripts (8 files): `%USERPROFILE%\.claude\skills\rei-test\toolkits\faceted-creature-kit\examples\jungle_spirit\` (`model.py`, `spirit_common.py`, `spirit_body.py`, `spirit_head.py`, `spirit_antlers.py`, `spirit_mane.py`, `spirit_armour.py`, `spirit_foliage.py`).
- **Forma port (rei-max):** `models/jungle_spirit/build.js`: head, mane, antlers, vines, crystals (163 parts, 4,216 triangles). Body, legs, paws and armour (`spirit_body.py`, `spirit_armour.py`, `spirit_foliage.py`) are still to port.
- Outputs: `%USERPROFILE%\Documents\Codex\2026-11-26\mo\outputs\Jungle_Spirit\`; process notes `%USERPROFILE%\Documents\Creatures\Verdant Elk\APPROVED_PROCESS.md`.
- Why it is good: notched three-tone leaf fur in named layers, 6-sided ridged zigzag legs, small paws. "Looks good" came after the paws were shrunk.

## Forma ports (rei-max, 2026-12-03, not yet owner-reviewed)

| Model | Folder | Parts | Triangles | Notes |
|---|---|---|---|---|
| Jungle Spirit | `models/jungle_spirit/` (`build.js`, `build_body.js`) | 429 | 9,436 (over budget) | needs trimming |
| Gorilla King | `models/gorilla_king/` (`build.js`, `build_body.js`, `STATUS.md`) | 136 | 3,972 | about 3,000 triangles free |
| Hydra | `models/hydra/` (`build_01..06`, `STATUS.md`) | 481 | 6,576 | red coloured stage-4 look; grey shape-stage look not built |

Each folder's `STATUS.md` (or script header) lists known gaps. Run order: scripts in numeric or `build.js` then `build_body.js` order, one `forma_code` call each.

## Using the set

When testing a skill change, build one of these from its reference sheet in a fresh session and compare to the approved model. Prefer the `rei-test` copies of code (frozen 29 Nov); the live `rei` kit was edited on 12-01.
