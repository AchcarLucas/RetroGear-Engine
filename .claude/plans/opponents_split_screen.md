# Plan: AI opponents, always-on split screen and race position

## Context
Phase 1 is a playable 3-lap time trial with no other cars. The next stage in `CLAUDE.md` is "Opponents, car-vs-car collisions, race position". The user wants bots that behave like the ones in Top Gear (1992), using color versions of the current car. The reference also always splits the screen: the player on top and the rival on the bottom, even in single player.

The goal is a 20-car race with the following parts:
- **The field:** 18 bots in shared colors, plus one rival with its own color, an AI driving the second car.
- **The screen:** always split. The top half follows the player and the bottom half follows the rival, each with its own camera, car and HUD.
- **Car contact:** car-vs-car bumps.
- **The HUD:** a live position readout (`1ST`…`20TH`) and colored minimap dots.

All of this has to stay deterministic, so capture scripts and F11 recordings still replay exactly.

## Decisions (user, 2026-12-25)
- **Split screen always on:**
  - 256×224 canvas → two views of 256×112;
  - top: player;
  - bottom: the rival's camera, car and HUD.
- **20 cars:** 18 bots plus 1 rival plus the player. The player starts **20th, on the back row with the rival beside them**.
- **Colors:**
  - bots: blue, yellow, silver (shared);
  - rival: purple (exclusive; my proposal, which the user did not object to);
  - player: stays red.
- **Art:** separate PNG files. Naming: color suffix, `car_straight_<color>` / `car_brake_lights_<color>`, each with a `.pvx` source.

## Behavior target (Top Gear-like mechanics, our own tuning)
- **Lanes:**
  - Bots drive in the **painted lanes**, the same as `RacingRender.render_stribe_track_line`:
    - `n_lines = 2·max(1, int(width))` dashed lines split the full road into `n = n_lines + 1` equal lanes;
    - lane *i* is centered at `x = -1 + (2i+1)/n`.
    - There is never a second lane system, so a bot never drives on a dashed line.
  - So there are 3 lanes from width 0.5 to 1.99 (Green Hills, 1.55: x = -2/3, 0, +2/3), 5 lanes from 2.0 (x = ±0.8, ±0.4, 0) and 7 lanes from 3.0.
  - Bots weave to an adjacent lane (index ±1) from time to time, for any lane count.
  - Rules for other widths are in "AI driver details", step 3.
- **Fixed speeds:**
  - Each bot has a fixed top-speed cap, faster toward the front of the grid.
  - The player can beat all of them with clean driving and nitro.
- **Traffic:**
  - A bot that closes on a slower car ahead changes lane if the lane is clear. Otherwise it follows at that car's speed.
  - Bots steer around solid props on the road (cones, stones).
- **Blocking:** when the player is close behind, a bot may move into the player's lane (a chance per encounter, higher for the rival). Overtaking takes skill.
- **Bumps:**
  - The car behind loses speed.
  - Side contact pushes both cars apart.
  - Both cars throw sparks, and the HUD says `OUCH!`. Bumps are counted apart from prop `hits`.
- **The rival:**
  - It is the strongest car.
  - It uses its 3 nitros on straights.
  - It gets a mild catch-up bonus when far behind the player, so the duel stays alive. The other bots get none.
- **Curves:**
  - Bots ease off a little in curves, which lights their brake lights.
  - Bots counter the centrifugal push exactly, so they hold their lane.
- **After finishing:**
  - Bots cruise on at a cool-down speed, so they never park on the line.
  - The player still brakes to a stop, as today.
- **Fuel:** bots burn fuel with the player's formulas. The rival's gauge is real.

## Architecture
**One car model for everyone.** `PlayerRacing` (speed, x, fuel, nitro, gears, prop hits) also drives the bots. Its name stays as it is, because renaming it would be an unrelated refactor. An AI driver produces the same inputs a player presses. The physics stay identical and fair, the rival's HUD works unchanged, and `CarRender` can draw the rival in its own half.

| New file | Class | Role |
|---|---|---|
| `src/retrogear/racing/racer_racing.py` | `RacerRacing` | One entrant: `car` (`PlayerRacing`), `race` (`RaceRacing`, its own laps and times), `driver` (`DriverRacing` or `None` for the human), `color`, `rival`, `grid_index`. `progress(length)` is the race distance: `(lap-1)*L + z` once the line is started, else `z - L` |
| `src/retrogear/racing/driver_racing.py` | `DriverRacing` | AI driver. `inputs(racer, field, delta_time)` → steer (analog -1..1), accelerate, brake, nitro. Handles lanes, target speed, launch delay, obstacle and traffic look-ahead, blocking, the rival's nitro and catch-up, and the cool-down after the finish |
| `src/retrogear/racing/field_racing.py` | `FieldRacing` | Builds the grid (rows of two on the lanes either side of the center lane at the start slice, so never on a dashed line: Green Hills ±2/3, 5 lanes ±0.4, 7 lanes ±0.29; rows `GRID_ROW_GAP` apart; front row `START_BEHIND_LINE` back; player back-left, rival back-right). Updates the AI racers in a fixed order, resolves car-vs-car contacts, records the finish order and keeps the standings (finished cars by finish order, then by `progress`; ties go by grid order, so the start shows the player 20th) |
| `src/retrogear/render/view_render.py` | `ViewRender` | One half of the screen: a `RacingRender` (camera), a `CarRender` (own car, its color), a `HudRender` (own car and race). `follow()` sets the camera, `update()` scrolls the backdrop and runs the car and HUD timers, `render(surface)` draws road, far props and cars, own car, near props and cars, then the HUD |
| `src/retrogear/render/traffic_render.py` | `TrafficRender` | Other cars seen from a view. Each one is a projected sprite like a prop (`PROP_WORLD_SCALE`, bottom anchored, hill-clipped) with shadow, color frame and brake lights, plus nitro flames scaled by perspective |

**Changed:**
- `settings_racing.py`
  - The view constants:
    - `VIEW_WIDTH` and `VIEW_HEIGHT = RENDER_HEIGHT // 2`;
    - `HORIZON_Y` for a 112-row view (start at 48);
    - `CAR_PERSPECTIVE = 92/105`, kept from phase 1, so the **world scale is unchanged**: `CAR_Z_OFFSET`, `PROP_WORLD_SCALE` and the hit widths, and with them all physics and the existing `expect` values;
    - `CAMERA_HEIGHT` derived from that perspective;
    - `ELEVATION_SCALE` (hills keep their look) and `BACKDROP_SINK` (rows of the strip hidden under the far road, so the hill tops of `landscape_1`, rows 9–63, stay visible).
  - An `opponents` section (initial values, tuned in milestone 6):
    - field and grid: `RACE_CARS=20`, `GRID_ROW_GAP=8` (no fixed grid `x`: it comes from the lanes);
    - speeds: `OPPONENT_SPEED_RANGE=(0.80, 0.93)` (back row to front row), `RIVAL_SPEED=0.95`, `RIVAL_CATCHUP` (gap, bonus), `LAUNCH_DELAY_MAX=0.5`, `CURVE_EASE`, `COOLDOWN_SPEED`;
    - lanes and traffic: `LANE_HOLD=(2,6)` s, `OBSTACLE_LOOKAHEAD`, `TRAFFIC_LOOKAHEAD`, `BLOCK_DISTANCE`, `BLOCK_CHANCE`, `RIVAL_BLOCK_CHANCE`;
    - contacts: `CAR_LENGTH` (slices), `BUMP_SPEED_FACTOR`, `BUMP_PUSH`, `BUMP_COOLDOWN`;
    - colors: `OPPONENT_COLORS=('blue','yellow','silver')`, `RIVAL_COLOR='purple'`.
- `racing_render.py`
  - The view size and horizon come from the settings view, not from `env.RENDER_*`.
  - The elevation is scaled by `ELEVATION_SCALE`.
  - `set_traffic(racers)`.
  - `render_props` merges the cars by depth into its far-to-near slice loop, so props and cars cover each other correctly and use the same near/far split around `CAR_Z_OFFSET`.
  - Cars nearer than `MIN_CAR_DEPTH` are skipped.
  - A small `road_at_depth(depth)` helper (same interpolation as the props).
- `backdrop_render.py`: `BACKDROP_SINK`.
- `car_render.py`
  - Optional `color`.
  - The frame choice becomes a shared static `body_name(car, color)`: it adds `_<color>` and falls back to the red frame when the file is missing (future steering frames work the same way).
- `hud_render.py`
  - Re-laid out for 112 rows. The pieces stay the reference layout: minimap top-left, timer top-center, tacho and speed top-right, fuel on the right edge, nitro and `AUTO:n` bottom-left, `LAP n/3` and the position readout (font scale 2) bottom-right; then the turn arrow, the speech bubble over the car and the countdown.
  - Minimap dots: all cars; the player red 3×3, the rival purple, the others small.
  - `OUCH!` on bumps.
  - When its race has ended, a compact banner in its half (`FINISH 2ND` or `OUT OF FUEL`).
  - `render_results` is drawn over the **full canvas** for the player and adds the finishing position.
- `player_racing.py`: `bumps`, `bump_timer`, `bump(side, speed_limit)` (speed loss, lateral push, sparks). Only the speed changes, never `z`, so a bump can never undo a lap crossing.
- `retrogear_engine.py`
  - Two subsurfaces created once.
  - `restart_race` builds the field and the two `ViewRender`s. `racing_render`, `car_render` and `hud_render` stay as aliases of the player's view.
  - `step`:
    1. the player as today;
    2. then `field.update`;
    3. then the views.
  - A 1-px divider between the halves.
  - `debug_state` and `debug_set` gain new keys (see "Debug and capture tooling").
- Small helpers:
  - `MathTools.hash01(seed, value)` (stateless integer hash → [0,1), the only "randomness", so replays stay exact) and `MathTools.wrap_delta(a, b, length)`;
  - `BitmapFontRender.format_position(n)` (`1ST 2ND 3RD 4TH … 11TH 12TH 13TH … 20TH`);
  - `ColorPalette`: `HUD_RIVAL_DOT`, `HUD_OPPONENT_DOT`, `SPLIT_LINE`;
  - `TrackRacing.lane_centers(width_factor)`, with `RacingRender.render_stribe_track_line` using the same lane count, so lanes are defined once.
  - If profiling shows the scaled-sprite cache clearing every few frames with two views and 20 cars, raise `AssetManager.MAX_SCALED_CACHE`.

## AI driver details (`DriverRacing`)
1. **Before GO:** no input. **Launch:** a per-car delay from `hash01` (0..`LAUNCH_DELAY_MAX`). **After its own finish:** cruise at `COOLDOWN_SPEED`.
2. **Target speed:**
   - start from `cap × MAX_SPEED`;
   - × (1 − `CURVE_EASE`·|curve ahead|);
   - capped so the steer needed to cancel the push stays ≤ 0.8;
   - matched to the car ahead when it is boxed in;
   - plus the rival's catch-up bonus.
   - accelerate below the target, brake above target + margin (brake lights), else coast.
3. **Lane:**
   - **Lane slots:** the painted lanes, from `TrackRacing.lane_centers(width_factor)`. The render uses the same count.
   - **"Lane clear" check:**
     - It uses the real car width in `x`: `2·CAR_HALF_WIDTH_WORLD / (ROAD_HALF_WIDTH_WORLD·width)`, about 0.54/width.
     - The neighbor counts as occupied when a car there would overlap side by side.
     - Below a width of about 0.82, a painted lane is narrower than a car (0.5 → lane 0.67, car about 1.1). There, bots do not pair up in adjacent lanes: they queue and follow until the road widens.
   - **When the lane count changes:** each segment has its own width, so the layout can change at a segment border. There, a bot takes the lane whose center is nearest its `x`.
   - **When a lane ends ahead:** the bot reads the layout at the look-ahead slice. If its lane disappears there, it moves early, like for an obstacle. The car that merges yields to traffic in the target lane.
   - keep the lane;
   - after `LANE_HOLD` (hash), move one lane;
   - switch away from a solid prop within `OBSTACLE_LOOKAHEAD`;
   - overtake a slower car within `TRAFFIC_LOOKAHEAD` when the next lane is clear alongside and ahead;
   - block the human when they are within `BLOCK_DISTANCE` behind (one hash roll per encounter).
4. **Steering:**
   - `steer = clamp(K·(lane_x − x) + feedforward)`;
   - the feedforward cancels `curve·r²·CENTRIFUGAL / (STEER_RATE·steer_factor)`, so lanes hold in curves with analog steering.
5. **Nitro (rival only):** fired on a straight with no curve in the look-ahead, above 80% speed, while nitro is left, spread over the laps.

Contacts in `FieldRacing`:
- **When two cars touch:** they overlap within `CAR_LENGTH` along the track (wrap-aware) and laterally within `2·CAR_HALF_WIDTH_WORLD`.
- **Rear contact:** the car behind is limited to `ahead.speed × BUMP_SPEED_FACTOR`.
- **Side contact:** both cars are pushed apart by `BUMP_PUSH`.
- `BUMP_COOLDOWN` stops a contact from repeating every frame.

## Art: colored cars (pixel-art skill, Pivxel)
- **Files:** 8 PNGs in `assets/car/` plus 8 `.pvx` in `assets/car/raw/`: `car_straight_{blue,yellow,silver,purple}` and `car_brake_lights_{blue,yellow,silver,purple}`. All are 128×72, the same as the originals, which are not modified.
- **Only the 3 body tones change** (`#6e1c1c`, `#ac3131`, `#d44b4b` → dark, mid and light of the new color). The outline, glass, grille, plate, tires, tail lights and brake lights stay identical.
  - **Straight frame:** a plain swap of the 3 tones. I checked that they never touch the lights.
  - **Brake frame:** the colored straight frame plus the 208 pixels where `car_brake_lights` differs from `car_straight`. A blind swap would recolor the lights, because the brake frame uses `#d44b4b` inside them.
- **Draft ramps** (refined in the preview):
  - blue `#1c2c6e/#3150ac/#4b74d4`;
  - yellow `#7a5a10/#c9981c/#f0c83c`;
  - silver: about `#6a6a78/#a0a0ac/#c8c8d4`, with the light tone kept apart from the plate's `#dedede` (no near-duplicate);
  - purple `#4a1c6e/#7a31ac/#a04bd4`.
- **Workflow:**
  1. drafts in the scratchpad;
  2. `lint` and `inspect_sprite.py` (8 colors, binary alpha, same bbox);
  3. a preview sheet of red plus the 4 colors on the road, grass and sky colors, for **user approval**;
  4. only then `save_project` and `export_png` into `assets/car/`;
  5. a pixel diff against the original: only body pixels changed;
  6. README gallery lines.

## Debug and capture tooling
- **`debug_state` adds:** `position`, `bumps`, `traffic`, `rival_gap` (rival progress − player progress), `rival_position`, `rival_x`, `rival_speed`, `rival_lap`, `rival_hits`.
- **`DEBUG_SET_KEYS` adds:**
  - `traffic=<n>` keeps only n of the 18 bots, so 0 leaves the player and the rival;
  - `rival_gap=<slices>` puts the rival that many slices ahead (negative: behind) in the player's lane, at the player's speed;
  - `autopilot=1` makes the player's car drive with a `DriverRacing` (rival skill, no catch-up). It is debug only, for headless full-race balance runs.
- **`capture_frames.py`:** only its header text changes (new settable vars). It already reads the keys from the engine.
- **Existing scripts:**
  - update the crop coordinates to the top half (car `80,64,96,48`, fuel gauge, nitro);
  - add `set traffic=0` and `set rival_gap=-400` where traffic would blur a single-feature test (`launch`, `lap_line`, `straight`, `offroad`, `nitro`…);
  - keep every existing `expect`.
- **New scripts** in `.claude/scripts/capture_scripts/`:
  - `split_screen`: countdown and launch, both HUDs zoomed;
  - `opponents_grid`: grid, launch into the pack, position readout;
  - `opponents_bump`: rear and side bumps; `bumps>=1`, speed drop, sparks;
  - `opponents_avoid`: rival through the cones; `rival_hits==0`; bottom view;
  - `opponents_block`: rival moves toward the player's x;
  - `race_position`: autopilot full race, results with position;
  - `balance`: autopilot 3 laps; prints the finishing position and gap.

## Milestones (each leaves the game runnable and checked by captures)
0. Save this plan as `.claude/plans/opponents_split_screen.md`.
1. **Art:** 4 color variants × 2 frames, drafts, preview, user approval, then files and README gallery.
2. **Split screen:**
   - the view settings, `ViewRender`, the engine with two subsurfaces, and the HUD re-laid out;
   - the bottom view follows a rival that stands on the grid (no driver yet);
   - existing scripts with new crops pass unchanged.
3. **Field and AI driving:** `RacerRacing`, `FieldRacing` grid, `DriverRacing` (speed, lanes, steering, launch, curve ease, cool-down), `TrafficRender` with depth merge and hill clipping, colors. Scripts: `split_screen`, `opponents_grid`.
4. **Traffic and contacts:** overtaking, following, obstacle avoidance, weaving, blocking, the rival's nitro and catch-up, `PlayerRacing.bump`, `OUCH!`. Scripts: `opponents_bump`, `opponents_avoid`, `opponents_block`.
5. **Position:** standings, finish order, position readout, minimap dots, results position, the rival's end banner, the debug keys and autopilot. Script: `race_position`.
6. **Tuning and regression:**
   - balance runs until a clean autopilot finishes 1st–3rd with the rival close, while holding the throttle without steering finishes near the back;
   - FPS check in the real window;
   - refresh the crop examples and sample outputs in `tracks/README.md`, which `/update-docs` does not cover.

## Rules to respect
- Header block, absolute imports, `logging.info`, no `print`, no try/except, keyword args, short English docstrings, type hints on new signatures, `MathTools.clamp_range` (never the 3-argument `clamp`).
- Deterministic: AI only inside `step()`, fixed update order, `hash01` instead of `random`.
- Nearest-neighbor only. No new dependencies. Known quirks are untouched: the duplicate render in `run()`, `menu_render.py`, `glass_color_*`, `objects` and the rest.
- `CLAUDE.md`, `README.md` (except the gallery lines) and `changelog.txt` are left to `/update-docs`, which only the user starts. Commit only when asked.

## Out of scope
Pit stop, manual gearbox, points and championship, car selection (4 cars), more car models, steering-frame art, menus, night and fog, a full 20-car results table, nitro for non-rival bots, sound.

## Verification
- **Headless (each milestone):**
  - `python3 .claude/scripts/capture_frames.py .claude/scripts/capture_scripts --out <scratchpad>/run1 --keep-frames`: exit 0, then read the changed sheets;
  - check the split views, the depth order of cars and props, hill clipping of cars, brake lights, the HUD in both halves, the position readout and the minimap dots.
- **Determinism:**
  - run the folder twice, the second with `--baseline <run1>`: 0.00% changed;
  - `record_replay` and its replay give the same final state.
- **Tour:** `--track green_hills --tour` still renders every segment in both halves.
- **Lane counts:**
  - A throwaway track file in the scratchpad, never in `tracks/`, has segments of width 0.5, 0.8, 1.55, 2.2 and 3.2, then narrows again.
  - Run it with `--track <scratchpad file>.json` and `set autopilot=1`.
  - Check that:
    - the bots sit on lane centers (3, 5, 7), never on a dashed line;
    - they take the nearest lane at each border and merge before a lane ends;
    - they queue instead of pairing up side by side on the 0.5 and 0.8 segments.
- **Balance:** the `balance` and `race_position` scripts print the finishing position and the rival gap, within the tuning goal above.
- **Real game:**
  - `python3 -m src.main`: drive a full race; check the FPS counter with both views and 20 cars, the bumps, overtaking, blocking, the position readout and the results;
  - ENTER restarts, and F11/F12 still work.
- **Art:** `inspect_sprite.py` on the 8 new PNGs (exit 0, 8 colors, binary alpha); every `car_*_<color>` name resolves in `AssetManager`, and no name clashes.
