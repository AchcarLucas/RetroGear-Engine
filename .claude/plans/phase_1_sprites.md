# Plan: sprites that are still missing for phase 1

## Context
Before any game code is written, the user asked whether phase 1 still lacks sprites. I compared the 33 PNGs in `assets/` with the original approved list and with the reference described in `CLAUDE.md`. Phase 1 is the playable core: car, car effects, HUD and font, plus the roadside props needed to run a race. No code is written in this step.

## What phase 1 already has (checked, no gap)
| Area | Existing assets | Note |
|---|---|---|
| Car | `car_straight`, `car_brake_lights` (128×72) | one car only. The 20-car field uses palette swaps in code |
| Effects | `nitro_flame_1-3`, `spark_1-3` (24×24), `tire_smoke_1-3` (32×24) | |
| HUD | `font_main`, `font_speed`, `tacho_sprite` (13 frames 48×24), `fuel_gauge_sprite` (11 frames 8×40), `nitro_icon`, `fuel_warning`, `minimap_frame`, `turn_arrow`, `speech_bubble` | `*_off/_on` kept. Minimap dots are drawn by code, the right turn arrow is mirrored |
| Props | `sign` (chevron), `stone`, `tree_model_1`, `grass_model_1`, `cactus`, `cone` | |
| Backdrops | `landscape_1`, `landscape_2` | |

## Gaps found (all approved by the user)
1. **`car_left_light`, `car_left_hard`** (128×72, left side only, the right side is mirrored in code). Steering frames were deferred earlier, and the reference calls for them. Hand-drawn in Pivxel in small steps, showing each attempt. Perspective rule: when the car steers left, the camera behind it sees the car's **left** flank, receding to the left. The earlier script transforms were rejected.
2. **`gantry_start`** (64×64, left half, mirrored in code). Start/finish gantry, needed to count laps. A checker banner without text, so mirroring stays readable. Hard prop with a dark outline.
3. **`sign_warning`** (~36×42, same size as `sign`). Hazard warning sign for obstacles. Original design (no copied symbols), reusing the `sign` palette (`#ac3131`, `#000000`, `#ffffff`, `#dedede`, `#afaeae`) and the yellow `#ffec27` already used by the effects.
4. **`car_shadow`** (128×16). Flattened ellipse with checker dither and binary alpha, drawn under the car. Colors: neutral dark `#343434`/`#444444` (reuse, add no new gray).

Naming follows the user's rule (simple name, `_` for the surname): `car_left_light`, `car_left_hard`, `gantry_start`, `sign_warning`, `car_shadow`.

## Decision on scale (affects the code phase, no new sprite)
The car is 128×72 but a split-screen half at 256×224 is only 256×112. The user chose **runtime reduction by 2×** (`pygame.transform.scale`, nearest neighbor, never `smoothscale`): the player car shows at 64×36 and rivals smaller. No LOD sprites are made. When the code phase starts, the effects (24×24, 32×24) should be reduced by the same factor so the car and its effects keep one pixel density, while the HUD stays at 1×.

## How to execute (after approval)
Follow the `pixel-art` skill (`.claude/skills/pixel-art/SKILL.md`):
1. Study siblings with `.claude/skills/pixel-art/scripts/inspect_sprite.py` (`assets/sign.png`, `assets/car_straight.png`, `assets/cone.png`).
2. Draw each sprite in Pivxel (`create_canvas`, `set_palette`, `draw_map`, `fill_rect`, `preview`, `lint`). Drafts go to the scratchpad `/tmp/claude-1000/s/586264616498/scratchpad/`. Show each draft before writing to `assets/`.
3. For the turn frames, start from `car_straight` (`import_image`), keep the palette, and draw one frame at a time. Check the flank side with the user before the second frame.
4. After approval, write `assets/<name>.png` (`export_png`, scale 1) and `assets/raw/<name>.pvx` (`save_project`). Never overwrite an existing asset.
5. Add the 5 new assets to the README galleries (`README.md`: Objects gallery for the car frames, gantry, sign and shadow).
6. Update the "Assets" table in `.claude/skills/pixel-art/references/project-art-style.md` if the new sprites need measuring. No commit unless the user asks, and the message is a single ` - <short Portuguese subject>` line.

## Verification
- `python3 .claude/skills/pixel-art/scripts/inspect_sprite.py assets/<name>.png --palette assets/car_straight.png assets/sign.png --preview <scratchpad>/check`: exit code 0 (binary alpha, even canvas, palette within the planned colors).
- In Pivxel: `lint` with `check_palette`, and `preview` on an in-game background (road gray, grass green, sky).
- Check by eye: the steering frames against `car_straight` (same wheels, plate, lights, outline), the gantry mirrored (build a mirrored preview in the scratchpad), and the shadow on the road color.
- Round trip: `save_project` then `export_png` reproduces the PNG pixel for pixel.
