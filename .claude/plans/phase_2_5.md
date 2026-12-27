# Plan: phase 2.5 — a group of 4 new tracks, studied from a reference video

## Context
RetroGear has two tracks (Green Hills, stage 1; Red Dunes, stage 2). The user wants new tracks, objects and mechanics based on how the reference game's tracks work, as shown in the video **"Top Gear (SNES) - Part 1: USA"** (https://youtu.be/Hru6NR6a_NM), the first group of 4 races. Everything shipped stays original: no names, layouts, art, music or text from the reference (CLAUDE.md, "Reference game"). The video is used for **how** the tracks work, not for **what** they are.

This is a new plan, **phase 2.5**, separate from phase 2. It has two stages: stage A, the study (done), and stage B, the tracks (below).

**Stage A, done (2026-12-27).** The video was downloaded at 240p into the scratchpad and cut to 1292 unique frames, and 4 agents analysed one race each. The result is in `.claude/reference/top_gear_usa.md`:
- the race structure;
- one section per race;
- the patterns across the group;
- a gap table of 22 items.

Main findings:
- Laps are short, 18–35 s.
- Curves turn almost all to one side, and a good driver takes them flat out.
- Hills are sharp, blind crests, often right before a curve or an obstacle field.
- Obstacle fields of striped blocks always leave a free path.
- A tank lasts about 130–145 s of racing; only the 6-lap race needs a stop.
- The night race is a dark palette with a pool of light under each car, with no fog and no headlights.
- Big messages appear in the middle of the view: position changes, laps left, fuel low, pits.
- The nitro pushes for about 5 s and decays slowly.
- A camera flies to the grid at the start and parks on the line at the finish.

**Decided by the user**
- **4 new tracks** (stages 3–6), with short laps like the reference and races of 1.5 to 3 minutes. Only the fourth has a pit, with one stop needed:

  | Track | id | Stage | Theme | Laps |
  |---|---|---|---|---|
  | Mesa Flats | `mesa_flats` | 3 | dry plains with mesas | about 5 |
  | Palm Coast | `palm_coast` | 4 | green coast with palms | about 3 |
  | Night Avenue | `night_avenue` | 5 | city at night | about 3 |
  | Harbor Loop | `harbor_loop` | 6 | harbor city by day, with the pit | about 6 |

- **Engine features in scope:**
  - a two-colour sky gradient;
  - night with light pools (grey lane dashes);
  - centred messages;
  - new speech bubbles;
  - a longer nitro with a slow decay;
  - camera fly-in at the start and a camera parked on the line at the finish (this replaces the `FINISH` banner of phase 2).
- **Left out:**
  - the stretch without lane lines;
  - a slower field (so bots get lapped);
  - the info screen's distance and lap record;
  - championship, points and password;
  - fog.
- **Art first:** all new art is drawn and approved, shown in the game, before any code changes.
- **Names:** mixed, as today. `_model_<n>` for plants and buildings (`palm_model_1`, `bush_model_1`, `tower_model_1`), bare names for single objects (`tumbleweed`, `street_lamp`, `hydrant`, `billboard`, `road_block`). The backdrops are `landscape_3` to `landscape_6`.

## B1. Art (first, one approval stop)
`pixel-art` skill, drawn with Pivxel in the project's style: even sizes, small palettes, binary alpha. Drafts go to the scratchpad; nothing enters `assets/` before approval.

| Asset | Canvas (approx.) | Catalog `scale` / `solid` | Use |
|---|---|---|---|
| `props/palm_model_1` | 64×128 | ~2.6 / yes | rows of tall palms close to the road (Palm Coast) |
| `props/bush_model_1` | 48×32 | ~1.6 / no | big low bushes in clusters (Palm Coast; the grass stretch of Mesa Flats) |
| `props/tumbleweed` | 24×24 | ~1.2 / no | small dry yellow-brown bush (Mesa Flats) |
| `props/street_lamp` | 64×128, pole at the centre, arm to one side | ~2.8 / **no** | long rows at the road edge, the arm over the road; flipped on the other side. Not solid, because the arm would give it a hit width over the road |
| `props/hydrant` | 16×24 | ~1.0 / yes | small yellow hydrants just past the kerb |
| `props/billboard` | 64×48 | ~2.2 / yes | low boards with original abstract graphics, no real slogans (Night Avenue) |
| `props/road_block` | 32×24 | ~1.6 / yes | low yellow and black striped barrier: obstacle fields on the road, and clusters off the road |
| `props/tower_model_1` | 48×128 | ~3.0 / yes | tall towers in clusters close to the road (Harbor Loop) |
| `landscapes/landscape_3` | 1024×64 | — | flat-topped mesas and buttes |
| `landscapes/landscape_4` | 1024×64 | — | golden rolling hills by a sea line |
| `landscapes/landscape_5` | 1024×64 | — | night skyline with lit windows and rooftop lights, on a dark sky |
| `landscapes/landscape_6` | 1024×64 | — | harbor skyline over water, with an original landmark (a lighthouse and harbor cranes), not the video's bridge |

Reused: `tree_model_1` (round tree), `cactus`, `stone`, `sign`, `sign_warning`, `sign_pit`, `barrel_stack`, `gantry_start`.

**Showing it in the game before approval:**
- The 4 track files are first drafted as data, with the existing format (no new keys), in a scratch copy of the repository that holds the drafts in its `assets/`.
- Night Avenue is drafted with dark colours only, since the light pools come with the code.
- One contact sheet of the art, plus one GIF per track (a `--tour` sheet and `highlight_gif.py` on the copy), shown in **one single approval**.
- After approval: the PNGs and `raw/*.pvx` go into `assets/`, with `tracks/props.json` entries and README gallery lines.

## B2. The 4 tracks (data)
Original layouts that keep each race's pace, with a different order, lengths and curve directions. The rules of `tracks/README.md` apply:
- curves mostly to one side;
- hills eased in and out and kept off curves;
- no scenery within 100 slices of a width step;
- a warning sign before an obstacle hidden by a crest.

Numbers are starting points for tuning.

| | Mesa Flats | Palm Coast | Night Avenue | Harbor Loop |
|---|---|---|---|---|
| Lap / laps / race | ~1150 slices / 5 / ~1:40 | ~2100 / 3 / ~1:45 | ~2200 / 3 / ~1:50 | ~1750 / 6 / ~3:00 with the stop |
| Width | 5 lanes (`width` ~2.2) | 3 lanes (1.55) | steps between 3 lanes (1.55) and 7 (3.2), each step behind a crest or at a curve exit | 5 lanes (~2.2); a 7-lane stretch (3.2) for the pit; a short 3-lane neck after the line |
| Curves | 3, all right: two long (~180–220 slices, 0.45–0.5) and one short sharp one (~80, ~0.7) right after a crest | 6, 5 left and 1 right: a flat first half with three short curves and the longest straight (~400); a second half with a zig-zag of three long strong curves (0.5–0.6, ~180–240) | 7, 6 right and 1 left: three short kinks (~45), four long curves (130–200); the left is the sharpest (~0.65), in an S | 8 short (~65, 0.4–0.6), 6 right and 2 left; the sharpest is a long right early in the lap |
| Hills | one eased crest before the sharp curve; flat elsewhere | a flat first half; two blind crests, each just before a strong curve | a flat first third; a roller-coaster of about 4 crests and a dip on the longest straight (~550) | about 7 short crests per lap, 3 of them blind |
| Look | day: sand with one long grass stretch (segment `colors`); light sky; `landscape_3` | day: green; pale to deep blue sky; `landscape_4` | night (see B3): near-black ground and road, dark kerbs, grey dashes, black to blue sky; `landscape_5` | day: green; deep blue to azure sky; `landscape_6` |
| Props | `cactus`, `tumbleweed`; `bush_model_1` on the grass | `palm_model_1` rows (about every 22 slices), `tree_model_1` set back, `bush_model_1` clusters, scattered `stone` | `street_lamp` rows, `hydrant` alternating sides, `billboard`, `road_block` clusters off the road before a narrowing | `street_lamp`, `hydrant`, `tree_model_1`, `tower_model_1` clusters |
| On the road | one staggered `road_block` slalom (~110 slices, always a free path), with a `sign_warning` about 80 slices before | none | none | three `road_block` fields: a dense staggered one across 5 lanes; a small one behind a blind crest with a `sign_warning` about 150 slices before; a small one in two lanes |
| Fuel / pit | no pit, `fuel_use` ~1.0 (about half a tank) | no pit, ~1.3 (about 70 %) | no pit, ~1.3 (about 70 %) | pit on the right on the 7-lane stretch; `fuel_use` tuned so a tank lasts about 4.5–5 laps: exactly one stop |

The roads of `green_hills.json` and `red_dunes.json` are not touched. The title demo keeps Red Dunes.

## B3. Engine features (after the art approval)
**Sky gradient and night** (new optional theme keys, `FORMAT_VERSION` stays 1; validated in `TrackLibraryRacing.validate_theme`, built in `build`, documented in `tracks/README.md`):
- **`theme.sky` takes a colour or a pair `[top, horizon]`.**
  - A pair draws flat bands dithered into each other.
  - The bottom of the gradient follows the horizon (the farthest road row, `BackdropRender.horizon_y`), so a crest shows more of the upper colour, as in the reference. Above the gradient, the top colour.
  - New `render/sky_render.py` (`SkyRender`, `IEngine`) builds the strip once and blits it. `RacingRender.render` calls it in place of `screen.fill(sky)`, after the horizon is known.
  - The 2×2 dither of `TitleRender.dithered` moves to `MathTools.dithered` (static), and both use it; the title must stay pixel-identical.
- **`theme.lane`:** the lane dash colour (default white). It becomes `SegmentColorsRacing.lane_color` (a new argument with a default), used by `RacingRender.render_stribe_track_line`.
- **`theme.night: true`:**
  - `CarRender.render_shadow` and `TrafficRender.render_shadow` draw a **light pool** in place of the shadow.
  - The pool is built once from the shadow image's alpha, premultiplied by `NIGHT_POOL_COLOR`, made `NIGHT_POOL_SCALE` wider and a little longer, cached with `assets.get_scaled(..., surface=...)` (as `MenuRender.track_outline` does), and blitted with `BLEND_RGB_ADD`. The dark road and kerb under each car then show near their day colours.
  - Cars and props keep their day colours. No fog.
  - If the pool looks wrong in play, it is simplified first (memory "simple fix first").

**Centred messages and speech** (`HudRender`; outlined text with `BitmapFontRender.draw_outlined`):
- **Position callout:** a big ordinal in the middle of the view on every change of position while racing (`CALLOUT_TIME` ~0.6 s), from `field_racing.position_of`.
- **At the line:** "n LAPS LEFT", then "FINAL LAP", blinking for ~1.5 s. "FINAL LAP" replaces the `LAST!` bubble.
- **Fuel:** "FUEL LOW" blinking once below `FUEL_WARNING`, replacing the `FUEL!` bubble.
- **Pit:** "PIT" plus the `turn_arrow` toward the pit side when `needs_pit()` and the pit is near (`PIT_CALL_DISTANCE`), replacing the `PIT!` bubble.
- **Layout:** two rows, the callout row and the message row, below the turn arrow and the countdown.
- **Speech bubbles:** a cheer when a nitro fires during the race (not at `GO`), and a taunt after overtaking a car (with a cooldown, `TAUNT_COOLDOWN`). The lines are original, at most 6 characters to fit the 44-px bubble (7 px per glyph), for example "BOOST!" / "ZOOM!" and "BYE!" / "LATER!", picked with `MathTools.hash01`. The `OUCH!` rules stay; one bubble never covers another.

**Nitro** (`PlayerRacing.update_speed`, `SettingsRacing`):
- `NITRO_DURATION` goes from 2.5 to about 4.5 s.
- After the push, the surplus over top speed decays at a new `NITRO_DECAY` (gone in about 15 s) instead of `OVERSPEED_DECELERATION`.
- Braking, leaving the road and the pit keep today's rules. Fuel use during the push is unchanged (`NITRO_FUEL_FACTOR`).
- **Re-tuning:**
  - Red Dunes' `fuel_use` only (the road unchanged), so its phase 2 rule still holds: with the gas held down and 3 nitros, one full refuel finishes and none runs dry;
  - check the curve push at nitro speed;
  - check the AI's nitro use (`RIVAL_NITRO_*` in `DriverRacing`).

**Cameras** (`ViewRender`, `RetroGearEngine`):
- **Fly-in:**
  - During the first `INTRO_TIME` (~1.2 s) of the countdown, each view's camera eases in from `INTRO_DISTANCE` (~150) slices behind its car.
  - The followed car is drawn as traffic at its depth until the camera arrives (`set_traffic` takes the whole field), then as today.
  - A big label names the half: "PLAYER 1", "PLAYER 2" or "RIVAL".
  - `COUNTDOWN_TIME` is unchanged, so every script keeps its timing.
  - The title's demo race (`DemoRacing` in `TitleRender`) keeps today's camera: no fly-in.
- **Finish:**
  - When a racer finishes, its view parks the camera where it crossed the line, stops drawing the fixed car and draws it as traffic driving away. Its final position blinks big in the middle, in place of the `FINISH` banner.
  - A finished human's car is driven on by a `DriverRacing`, as the debug autopilot does (deterministic).
  - A lone player's results dim over the canvas after `FINISH_HOLD` (~4 s), not at once; two players keep `PRESS ENTER`.
  - `OUT OF FUEL` is unchanged.

## Order of work
1. **Baseline:** run every existing script (the main folder and `red_dunes/`) with `--keep-frames`.
2. **Art and draft tracks** in the scratchpad and a scratch copy; sheets and in-game GIFs; **one approval stop**. Then the assets, `raw/`, `tracks/props.json` and README galleries.
3. **The 4 track files** in `tracks/` with the existing format; `--tour` on each.
4. **Engine features:**
   - sky gradient, lane colour and night pools, after which the tracks get their themes;
   - messages and speech;
   - nitro and re-tuning;
   - cameras.
5. **Tuning and scripts:** tune laps, fuel and obstacle fields; capture scripts; `tracks/README.md` (the new keys, tracks, props and backdrops).

`CLAUDE.md`, `README.md` text and `changelog.txt` are left to `/update-docs`. No commits unless asked. On approval this plan replaces `.claude/plans/phase_2_5.md`.

## Critical files
- **New:**
  - `tracks/mesa_flats.json`, `palm_coast.json`, `night_avenue.json`, `harbor_loop.json`;
  - `src/retrogear/render/sky_render.py`;
  - the art in `assets/props/` and `assets/landscapes/` (with `raw/`);
  - `.claude/scripts/capture_scripts/<track_id>/*.txt`.
- **Changed:**
  - `src/retrogear/racing/`: `track_library_racing.py`, `track_racing.py` (night, sky pair), `segment_colors_racing.py`, `player_racing.py`, `settings_racing.py`, `driver_racing.py` (tuning only);
  - `src/retrogear/render/`: `racing_render.py`, `car_render.py`, `traffic_render.py`, `hud_render.py`, `view_render.py`, `title_render.py` (dither moved only);
  - `src/retrogear/engine/retrogear_engine.py` (finish driver, results delay);
  - `src/retrogear/utils/math_tools.py`;
  - `tracks/props.json`, `tracks/README.md`, `tracks/red_dunes.json` (`fuel_use` only).
- **Reused:** `TrackLibraryRacing` (rows, `curve_signs`, `pit`), `PitAreaRacing` / `PitRacing`, `DriverRacing`, `BackdropRender.horizon_y`, `assets.get_scaled(surface=...)`, `BitmapFontRender.draw_outlined`, `HudRender.needs_pit` / `blink` / `say`, `FieldRacing.position_of`, `MathTools.hash01`.

## Verification
- **Art:** `inspect_sprite.py` on every asset (even sizes, binary alpha, palette); the sheet and in-game GIFs approved by the user.
- **Tracks:**
  - `capture_frames.py --track <id> --tour` on each: no stretched kerbs, no props jumping at width steps, a clean minimap loop.
  - **A full race on each track the way a person plays** (gas held down, the 3 nitros, some crashes): the laps count, the race ends, fuel lasts as planned. On Harbor Loop the car must drive into the pit at full speed, refuel, and finish only with a stop.
  - A full AI race on each track: every car finishes, and on Harbor Loop everyone stops once and none runs dry.
  - Originality: each new track's curve sequence is compared with the time lines of stage A; no run of a reference layout is repeated.
- **Features:**
  - new scripts in the main folder: `hud_messages` (callouts, laps left, fuel low, pit), `nitro_decay` (speed over time after a nitro), `intro_camera` and `finish_camera`;
  - `night_avenue/night_pool` (zoom on the pools);
  - a sky gradient capture at a crest.
- **No regression:**
  - every existing script passes.
  - Frames match the baseline, except the expected changes, each named in the report:
    - countdown frames (fly-in);
    - finish frames (parked camera);
    - speed after a nitro;
    - the `FUEL!` / `LAST!` / `PIT!` bubbles that became messages.
  - The title's sky, sun and logo stay identical after the dither move. The demo race behind them may change only through the nitro.
  - Red Dunes still needs exactly one full refuel with the gas held down.
- **Determinism:** record and replay a 2-player race on Harbor Loop with a pit stop; the final states must match.
- **By eye:** the track menu shows the 6 tracks; `python3 -m src.main` so the user can play each new track.
