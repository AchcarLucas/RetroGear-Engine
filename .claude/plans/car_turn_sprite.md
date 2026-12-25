# Car turning sprite (`car_left_light`)

## Context

The car never seems to turn: `CarRender.body_name` already asks for `car_left_light` when a car steers, and mirrors it for the right, but the art does not exist, so the straight frame is shown. Earlier attempts in one go (script transforms of the straight car) were rejected. This plan draws it in small steps, with the user's approval between them.

Decisions by the user:
- **one drawing only**, a light turn to the left. The right is the same image mirrored by the code. No `car_left_hard`: off the road the code falls back to this one;
- drawn in **Pivxel**. The user opens the app and enables `pivxel` in `/mcp` before the start.

## The drawing (128×72, same 8 colors as `car_straight`)

The camera is behind the car. When the nose points left, we see the rear **and a narrow strip of the left side**, which recedes to the left.

| Part | Target |
|---|---|
| Rear face | Stays flat and level, not skewed. Narrowed from 112 to about 96 px and kept against the right edge (x ≈ 24–119). Only plain columns are removed: the plate, lights and exhausts keep their shapes |
| Right rear tire | Same place and size as now (x 120–126) |
| Left side | New strip, x ≈ 2–24: dark red `#6e1c1c` with an `#ac3131` upper band. Its bottom edge rises toward the nose (y ≈ 62 → 56) |
| Wheels on the left | Two narrow ellipses: the rear one near x 12–23, touching the ground line (y 69); the front one smaller, further left and higher (bottom near y 61) |
| Cabin | Roof and rear window shifted about 4 px left of the rear's center, because they sit further forward, plus a thin dark side window |
| Outline | 2 px black, as in `car_straight` |

The numbers are a starting point; the eye decides at each checkpoint.

## Steps

1. **Block-in (checkpoint 1).** In Pivxel, `import_image` of `car_straight.png` as the base, then build separate layers: rear, side, wheels, cabin. Flat colors only, no detail. Show it enlarged next to the straight car, and at game size (64×36). **The user approves the shape and the side before anything else.**
2. **Details (checkpoint 2).** Add the outline, highlight, checker dithering, wheel rims and side window. Run Pivxel `lint` and `inspect_sprite.py` with the `car_straight` palette.
3. **In-game test (checkpoint 3).** In a temporary copy of the project in the scratchpad, add the draft and capture left turn, straight and right turn with `capture_frames.py`. **The user approves the red car.**
4. **Colors.** Make blue, yellow, silver and purple by swapping only the body reds, with the same color pairs found between `car_straight` and `car_straight_<color>`. Without them only the red car would turn.
5. **Save.** `assets/car/car_left_light.png` and its 4 color variants, each with its `.pvx` in `assets/car/raw/`. No existing asset is changed.
6. **Small code fix.** The exhausts move in the new drawing, so the nitro flames would be out of place. In `src/retrogear/render/car_render.py` and `traffic_render.py`, add exhaust positions measured on the new frame, mirrored when the sprite is mirrored. The straight frame keeps the current values.
7. **Project files.** Add the 5 images to the README gallery, save this plan as `.claude/plans/car_turn_sprite.md` and list it in the README. `CLAUDE.md` and `changelog.txt` are left to `/update-docs`. No commit.

## Out of scope

- Brake lights while turning: the turning frame has priority, so they do not show then, as the code already works. It would need a second set of drawings.
- `car_left_hard`.

## Verification

- `inspect_sprite.py` exits with 0 for the 5 PNGs: 128×72, binary alpha, no color outside the palette of the matching straight car. The bottom padding matches `car_straight`, so the car does not jump when the frame changes.
- New input script `.claude/scripts/capture_scripts/car_turn.txt`: straight, left, right, and each side with nitro. Check by eye that the visible side is on the left when steering left, that the right is its mirror, and that the flames sit on the exhausts.
- Watch the AI cars over consecutive frames in a curve. If they flicker between the two drawings, report it with a proposed fix instead of changing the AI.
- Run the whole `capture_scripts/` folder: every `expect` still passes, since the physics does not change.
- The user plays one race with `python3 -m src.main`.
