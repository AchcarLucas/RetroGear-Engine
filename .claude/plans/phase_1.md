# Plan: phase 1 code — a playable time-trial race

## Context
All phase-1 art now exists in `assets/` (car, effects, HUD, props, 2 backdrops). The engine still only draws a demo: `RacingRender.update()` auto-drives (`SPEED_TEST`, `camera_offset = 300*sin(t)`), draws at 1280×720, and ignores props, HUD and the car. Goal: a **playable single-player lap race** (steer, accelerate, brake, nitro, fuel, laps, timer, props, HUD) that uses the sprites. No automated tests exist and none will be invented.

## Decisions (user)
- **256×224 internal resolution**, integer upscale to the window. The window stays `SCREEN_WIDTH/HEIGHT` from `.env` (1280×720 → ×3 = 768×672, centered, black bars). `.env` is git-ignored, so new keys get code defaults.
- **Single full-screen view** now. The renderer stays size-independent so split screen can use subsurfaces later.
- **Scope: time trial** (player alone, 3 laps). Rival AI, position (`1ST`) and car-vs-car collisions are the next stage.
- Car shows at **64×36** (2× reduction by `pygame.transform.scale`, never `smoothscale`); effects at 12×12/16×12; HUD at 1×.

## Web references (only the two URLs the user approved)
- Wikipedia (Top Gear): confirms 3 nitros, fuel running out ends the race, obstacles slow the car a lot. It gives **no** numbers (cars per race, laps, speeds, fuel). Those are our tuning.
- extentofthejam.com/pseudo: confirms accumulated-curve projection, painter's order, and **cropping a sprite at the crest of a nearer hill**. It has **no** physics, collisions or AI, so the player model below is ours.

## Architecture (new modules follow the repo conventions)
| New file | Class | Role |
|---|---|---|
| `src/manager/asset_manager.py` | `AssetManager` | Loads `assets/*.png` lazily (after `set_mode`), caches, slices sheets by frame width, caches scaled copies. Registered as `'assets'` in `main.py` after env/logging |
| `src/retrogear/racing/input_racing.py` | `InputRacing` | Held-key state built from `KEYDOWN`/`KEYUP` events (no `get_pressed` polling) → steer, accelerate, brake, nitro (edge), restart. Clears held keys on window focus loss |
| `src/retrogear/racing/input_recorder_racing.py` | `InputRecorderRacing` | F11 record: logs action keys and F12 marks with exact step counts into an input script (see "Record and replay") |
| `src/retrogear/racing/player_racing.py` | `PlayerRacing` | Speed, lane position, centrifugal push, off-road, fuel, nitro, collision response |
| `src/retrogear/racing/race_racing.py` | `RaceRacing` | State: countdown → racing → finished / out of fuel; laps, lap and total time |
| `src/retrogear/racing/prop_racing.py` | `PropRacing` | One roadside object: sprite, world `z`, lane `x`, `solid`, hit half-width |
| `src/retrogear/racing/track_library_racing.py` | `TrackLibraryRacing` | Stage 1 segments, props, gantry, theme (green hills, `landscape_1`) |
| `src/retrogear/render/bitmap_font_render.py` | `BitmapFontRender` | `font_main` (8×8 cells, layout from `fx` notes) and `font_speed` (8×14 digits) |
| `src/retrogear/render/backdrop_render.py` | `BackdropRender` | Horizon strip, parallax from curves, flush on the farthest road row |
| `src/retrogear/render/car_render.py` | `CarRender` | Player car, shadow, brake lights, nitro flame, sparks, tire smoke |
| `src/retrogear/utils/capture_tools.py` | `CaptureTools` | Saves a pygame surface as PNG, builds **size-capped** contact sheets (many frames in one small image), crops/zooms a region, compares a frame with a baseline, refuses to write inside the repo |
| `.claude/scripts/capture_frames.py` | (script) | Headless driver: runs the real engine, injects keyboard events from an **input script** and saves frames for me to read (see "Visual feedback" and "Input scripts" below) |
| `.claude/scripts/capture_scripts/*.txt` | (data) | One input script per feature/scenario, versioned with the repo |

Changed: `racing_render.py` (view size from `env.RENDER_*`, slices exposed, prop pass, camera set from outside, lap logic removed), `track_racing.py` (props), `settings_racing.py` (constants), `env_manager.py` + `.env.example` (`RENDER_WIDTH=256`, `RENDER_HEIGHT=224`, `CAPTURE_DIR`), `retrogear_engine.py` (canvas, fixed-step `update`/`step`, F12 capture, F11 record, `debug_state()`/`debug_set()`), `main.py`, `hud_render.py`, `math_tools.py` (new helpers only).

## Visual feedback: capture tooling (so I can see the game)
I cannot watch a window, so the plan builds two small pieces on top of pygame, available from milestone 1 and extended at every milestone:
1. **In the game (for the user too):** `F12` saves one PNG of the **internal 256×224 canvas** (exact pixels, ~tens of KB). The upscaled window frame is not saved by default, because it only adds pixels without adding information. Active only when `DEBUG_MODE=true` (that flag exists but is unused today). The folder is `CAPTURE_DIR` from `.env` (new key); the default is the system temp folder (`retrogear_captures`), so the repo and `.gitignore` are never touched.
2. **Headless driver `.claude/scripts/capture_frames.py`** (same place and spirit as the existing `.claude/skills/pixel-art/scripts/inspect_sprite.py`):
   - Sets `SDL_VIDEODRIVER=dummy` (and the audio driver to `dummy`), registers `env` and `logging` in the `LocatorManager` in the same order as `main.py`, then builds the real `RetroGearEngine`. It does **not** load `.env`: it sets the needed variables itself (window size, `RENDER_WIDTH/HEIGHT`, `FPS`, `DEBUG_MODE=true`) before creating `EnvManager`, so results do not depend on the user's local `.env` (which is git-ignored and which I never read).
   - Steps `engine.step(1/60)` and `engine.render()` with a **fixed time step** (deterministic, no wall clock). Input is injected as **real pygame key events** through `engine.event(...)`, so the same code path as the player's keyboard is exercised (no special "scripted mode" in `InputRacing`).
   - The sequence of inputs, waits and captures comes from an **input script** (next section). Script files, in `.claude/scripts/capture_scripts/`, are added as each feature lands: `demo` (milestone 1), `launch`, `straight`, `curve_push`, `offroad`, `prop_hit`, `hill_crest`, `nitro`, `low_fuel`, `lap_line`, `finish`, `out_of_fuel`.
   - Usage (`--out` is required, and the script refuses any path inside the repo, same safety as `inspect_sprite.py`):
     - one script: `python3 .claude/scripts/capture_frames.py <file.txt> --out <scratchpad folder>`
     - a whole folder (**one process**, pygame initialized once, a full regression pass in one command): `python3 .claude/scripts/capture_frames.py .claude/scripts/capture_scripts --out <scratchpad folder>`
     - a throwaway sequence, with no file: `python3 .claude/scripts/capture_frames.py --inline "hold accelerate; wait 3; capture a" --out <scratchpad folder>`
   - Output: by default **one contact sheet per script** (up to 8 labeled frames; more captures make a second sheet) that I open with the Read tool, plus a text file with one `engine.debug_state()` line per capture (speed, lane `x`, fuel, nitro, lap, race state, `camera_z`), so I can check numbers as well as pixels. Individual frame PNGs are written only with `--keep-frames`.
   - **Size budget (no giant images), enforced inside `CaptureTools`:**
     - Captures are always the internal 256×224 canvas, never the upscaled window.
     - Hard caps as UPPER_CASE class constants of `CaptureTools` (`MAX_SIDE`, `MAX_PIXELS`): longest side ≤ 1024 px and total ≤ 1,000,000 px per image. The sheet layout (4 columns × 2 rows of 256×224 at ×1 = 1024×448) is chosen automatically; if a requested scale or column count would break the cap, `CaptureTools` lowers it to the largest integer scale that fits (guard clause plus a `logging.info` line, no exception).
     - To look closely at something small (a HUD gauge, a prop edge, the car), a `capture` line can carry `crop=x,y,w,h zoom=N`: it crops first and then upscales the crop (for example 64×48 at ×6 = 384×288), instead of enlarging the whole frame.
     - Sheets are PNG (lossless, small for pixel art); only frames from the capture points are rendered.
   - **Speed and reading budget:**
     - Between `capture` lines the driver calls only `step()` (animations are driven by the step time inside the simulation, so skipping `render()` loses nothing); `render()` runs at each `capture`, so even a whole-folder pass takes seconds. `set` teleports skip the long drives.
     - `--baseline <previous out folder>` compares each capture with the same one from an earlier run (`CaptureTools.diff_ratio`, share of changed pixels, printed per capture). After a small change I open only the sheets that changed.
     - Scripts are short (a handful of captures each, ≤ 8) so each one fits in one sheet.
   - It reuses the game code only (no copy of the logic), so what I see is what the player sees. It is a developer tool, and `CLAUDE.md` will document it (see milestone 6). No other run or test command is added.

### Input scripts (how I inject inputs)
Your idea (a file of timed inputs passed on the command line) is a good fit, and I keep it as the core. Compared with the alternative I had before (scenarios written as Python code inside the driver), a data file is better: I can write or change a test without touching code, you can read and edit it, and a full pass is just "every file in the folder". Four improvements on the plain "at second N press key" version:
- **Waits on conditions, not only on time.** Fixed times break whenever tuning changes (speed, lap length), so `wait_until` waits for a state value (`camera_z`, `lap`, `speed`...) with a timeout.
- **Teleport (`set`)** to reach late-game states without driving three minutes (finish line, empty tank, a curve), for speed.
- **`expect` checks** print PASS or FAIL and make the exit code non-zero, so a script is also a repeatable test.
- **Real key events** (see above), so input handling is tested too.

One command per line, `#` starts a comment, sequential (each line runs after the previous one). Time is **simulated seconds** at 60 steps per second, never wall clock. Example:
```
# drive the first curve and look at the push
set fuel=1.0
hold accelerate
wait_until speed>=40 timeout=15
wait_until camera_z>=600 timeout=40
capture before_curve
hold right
wait 1.5
capture in_curve crop=96,96,64,64 zoom=6
release right
expect x<1.0
tap nitro
wait 2
capture nitro
```
| Command | Meaning |
|---|---|
| `hold <action>` / `release <action>` | KEYDOWN / KEYUP of the key mapped to the action (`accelerate`, `brake`, `left`, `right`, `nitro`, `restart`) |
| `tap <action> [frames]` | press, wait (default 3 frames), release |
| `wait <seconds>` / `wait_frames <n>` | advance the simulation (`wait_frames` is exact, and is what the recorder writes) |
| `wait_until <var><op><number> [timeout=<s>]` | advance until true (`>= <= > < ==`); on timeout the script stops with FAIL and the last state |
| `set <var>=<number>` | teleport/prepare: `camera_z`, `x`, `speed`, `fuel`, `nitro`, `lap` (a whitelist in `engine.debug_set`, honored only when `DEBUG_MODE=true`) |
| `capture <label> [crop=x,y,w,h] [zoom=N]` | render and store a labeled frame (goes into the contact sheet) |
| `expect <var><op><number>` | assertion on the state |

State variables (from `engine.debug_state()`): `speed`, `speed_kmh`, `x`, `fuel`, `nitro` (left), `nitro_active`, `lap`, `state`, `camera_z`, `offroad`, `hits`, `time`.
Errors are reported with the line number (exit code 2 for a script error, 1 for a failed `expect` or timeout), a global limit of 600 simulated seconds guards against runaway scripts, and held keys are released at the end of every script.

### Record and replay (in scope, requested by the user)
A bug you hit while playing can be reproduced exactly:
- **F11 in the game** (only with `DEBUG_MODE=true`) toggles recording. Starting it **restarts the race** (known start state) and shows a small blinking `REC` in the HUD. Stopping it writes `record_<date>_<time>.txt` to `CAPTURE_DIR` and logs the path. The file uses the same input-script format: `hold`/`release` for the action keys, `capture` for each F12 press, and `wait_frames <n>` between them (exact, no float rounding). ESC and non-game keys are not recorded.
- **Replay** is just running that file: `python3 .claude/scripts/capture_frames.py <record_file.txt> --out <scratchpad folder>`. I can add `capture`, `expect` or crop/zoom lines to it by hand.
- **Determinism needs a fixed simulation step in the real game too.** `RetroGearEngine.update(delta_time)` becomes an accumulator that runs `step(1/60)` zero or more times (with a cap on steps per frame), and rendering still runs once per frame. This also makes the physics independent of the frame rate. The existing `run()` loop is not touched; the headless driver calls `step(1/60)` directly.
- New file `src/retrogear/racing/input_recorder_racing.py` (`InputRecorderRacing`: `start`, `stop`, `log_key`, step counter, writes the file). New script command `wait_frames <n>`.

## Key design points
- **Camera = player.** Player lane `x` is normalized (-1 left edge … +1 right edge). Renderer offset is `camera_offset = -x * (RENDER_WIDTH*ROAD_WIDTH_PERSPECTIVE) * width_factor` of the player's slice (positive offset moves the road right, so the camera is left of center). The car sprite stays fixed at the bottom center.
- **Physics** (all `SettingsRacing` constants, `delta_time` based): acceleration fading near top speed, brake, coast friction; steering scales with speed; centrifugal push `x -= curve_factor * (speed/MAX)^2 * K * dt` (a positive curve factor bends right, so the push is left); off-road (`|x| > 1`) caps speed and decelerates; `|x|` clamped at ~2. Start values: `MAX_SPEED≈60` subsegments/s, nitro ×1.3 for ~2 s, then tune by playing.
- **Gears:** automatic only, `AUTO:n` derived from speed bands (display). Manual comes later.
- **Fuel:** consumption ∝ speed, nitro costs extra; tank sized so 3 laps are finishable with margin (there is no pit stop in phase 1). Empty ends the race (`OUT OF FUEL`). `fuel_warning` blinks below 20%.
- **Props are NOT stored in `SegmentObjectsRacing`.** That class is an unused placeholder with a mutable default list, and every subsegment of a segment shares the parent's `objects` (10 copies per prop). Props live in `TrackRacing` as a list sorted by `z` (`append_prop`, `get_props(start, count)` with lap wrap). The quirk itself is left untouched.
- **Props in the road's own slice.** A prop at world index `j` is drawn on slice `k = j - floor(camera_z)`, exactly where the road geometry is sampled, so it stays glued to the road (it steps with the stripes). Bottom-center anchored at `RoadRacing.center_road + x * road_width/2`, scale from road width (`PROP_REF_ROAD_WIDTH`), drawn far to near after the road.
- **Hill clipping:** per slice, `clip_y = min(relative_z of nearer slices)`. Blit only the rows above `min(base_y, clip_y)`, skip if the top is below it.
- **Gantry** (`gantry_start`, left half 64×64): drawn at the lap line as the sprite plus its flipped copy, spanning the road width. Crossing `z = 0` counts a lap (moved out of `RacingRender.update`).
- **Collisions:** for each subsegment passed since the last frame (no tunneling), a solid prop with `|x_player - x_prop| < hit width` → speed ×0.3, sparks (`spark_1-3`), brief invulnerability. Obstacles on the road: `cone`, `stone`; roadside solids: `tree_model_1`, `cactus`, `sign`, `sign_warning`; `grass_model_1` is decoration.
- **Steering frames:** `car_left_light/hard` are not drawn yet. `CarRender` picks the frame by name and falls back to `car_straight`, so the art drops in later with no code change.
- **HUD (256×224):** top-left minimap (path integrated once from segment curve factors, player dot), top-right `tacho_sprite` frame `round(ratio*12)` + `font_speed` digits + `00'00"00` timer, right edge `fuel_gauge_sprite` frame `round(fuel*10)`, bottom-left `nitro_icon` + `N×3` + `AUTO:n`, bottom-right `LAP n/3`, `turn_arrow` (flipped for right) when the upcoming curve is sharp, `speech_bubble` for short messages (≤5 characters per line; check the bubble's inner width first), countdown and results text from `font_main`. Any text is original wording.

## Milestones (each leaves the game runnable and checkable)
1. **Foundations + capture tooling:** env keys, `AssetManager`, internal canvas + integer upscale, `CaptureTools`, F12, `debug_state()`, `capture_frames.py` with the input-script parser and a `demo` script. Retune `DEPTH_FACTOR`/`CAMERA_HEIGHT`/curve scale for 256×224 (old demo still drives), checking each change through captures.
2. **Driving:** fixed-step `update`/`step`, `InputRacing` (key events), `InputRecorderRacing` (F11) with replay check, `PlayerRacing`, camera from player, `CarRender` (car, shadow, brake lights), `BackdropRender`. Scripts: `launch`, `straight`, `curve_push`, `offroad`.
3. **Track and props:** `TrackLibraryRacing` stage 1 (~3000 subsegments, ≈60–70 s per lap, curves, hills, props, gantry), prop projection with hill clipping, collisions + sparks. Scripts: `prop_hit`, `hill_crest`.
4. **HUD:** `BitmapFontRender`, `HudRender` (replaces the broken stub `hud_render.py`; `menu_render.py` is left alone). Capture each HUD element against its sprite.
5. **Race rules:** `RaceRacing`, laps, timer, fuel, nitro (+ flame, tire smoke), finish and out-of-fuel screens, restart key. Scripts: `nitro`, `low_fuel`, `lap_line`, `finish`, `out_of_fuel`.
6. **Docs and tuning:** play-test tuning pass; update the status table and a short "Dev tools" note (F12 and `capture_frames.py`) in `CLAUDE.md`, and the controls in `README.md`.

## Rules to respect
- Header block (locator/env/logging) in domain modules; never import the engine before `main.py` registers env and logging. `AssetManager` is created after that registration.
- `logging.info`, never `print`; no try/except; keyword args; short English docstrings; type hints on new signatures.
- New math in `MathTools` as `@staticmethod` (e.g. `approach`, `clamp_range`). **Do not call `MathTools.clamp` with 3 arguments**: its second definition is the 2-argument symmetric one, which breaks 3-argument use.
- Do not "fix" listed quirks. `RetroGearEngine.render()` is rewritten for the canvas and `update()` gets the fixed-step accumulator; the duplicate fill/flip/FPS text in `run()` stays as is, and I'll mention it.
- Nearest-neighbor only (`pygame.transform.scale`). No new dependencies. Commit only when asked (single ` - <assunto>` line).

## Out of scope (next stages)
Rival AI + position, split screen, pit stop (top-down), menus/title, night and fog, manual gearbox, second track (`landscape_2`, desert), recolor of rival cars, the car turn frames (art).

## Verification
- Run the app: `python3 -m src.main` (needs a display). Check: car stays centered, road/props scale, curves push the car outward, off-road slows, nitro/fuel/lap HUD updates, ESC quits.
- Headless check by me with the capture tooling above: after each milestone run the matching input scripts (or the whole folder) with `--out` in the scratchpad, open only the contact sheets that changed with the Read tool, and compare the printed `debug_state()` lines and `expect` results with what the frames show. Checks: car centered and fixed, road/props scale, curve push direction, off-road slowdown, prop cropping behind a crest, HUD frames (tacho, fuel gauge, timer, minimap), lap counted exactly once at the gantry, fuel and nitro counts.
- Verify the tool itself: the same script run twice must produce identical frames (`--baseline` reports 0% changed), `--out` inside the repo must be refused, and no output image may exceed 1024 px on its longest side or 1,000,000 pixels (checked with the image sizes printed by the script, and by asking for an oversized `zoom=` on purpose to see it clamped). Also check the parser on purpose-made bad scripts: an unknown command or action (exit 2 with the line number), a `wait_until` that times out (exit 1), a failing `expect` (exit 1), and that keys still held at the end are released.
- Record/replay: with the headless driver, post F11, a short input sequence with an F12, and F11 again; read the written file; replay it twice. The two replays must give identical frames and an identical final `debug_state()`, and it must match the state at the moment recording stopped. Also check that the file only holds action keys, `capture` and `wait_frames` lines.
- Asset use: `inspect_sprite.py` is unchanged; just confirm every `AssetManager` name resolves to an existing PNG.
