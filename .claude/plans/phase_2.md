# Plan: phase 2 — a complete game (menus, 4 cars, manual gearbox, 2 players, a desert track with a pit stop)

## Context
Phase 1, the opponents and the split screen are done, but the game opens straight into one race with one car and never leaves it. Phase 2 turns it into a complete game: title → setup → race → results → menu. It also adds the race features still "Not started" in `CLAUDE.md`.

**Decided by the user**
- Focus: the full screen flow. Also 4 cars, manual gearbox, pit stop and 2 local players.
- Cars: the same model in 4 colors, each color with its own numbers. No new car bodies.
- Tracks: the road of `green_hills.json` is not touched (only its curve signs, later, at the user's request). A **new track** has the pit stop, with its own fuel consumption.
- Pit stop: on the road itself, like the reference: a line of barrels on one side of a wide straight, with a two-lane pit lane behind it. A car that drives in there stops by itself, the tank fills gradually, and accelerating leaves. Seen from above, the car comes in slowly and leaves slowly.
- End of race and menus: no big black boxes. "FINISH!" sits between checkered strips over the dimmed race, and the menu panels are translucent.
- Playing it, the user also asked for: a better title screen, more lateral force in sharp curves, tire smoke in strong curves, bots that hold a lane, and close rows of signs on both tracks: along each sharp curve, from just before it to its end, and only before the pit (section 7).
- No drift frames: they were drawn, approved from the sheet and then rejected in the game. A turning car keeps its one turning frame.
- Delivery: everything at once. Only the new art stops for approval.

**Out of scope:** sound, championship, points and password, night, more than one new track, gamepads, new car bodies.

## 1. Screen flow
```
TITLE → PLAYERS (1 / 2) → CAR + GEARBOX (P1, then P2) → TRACK → RACE → RESULTS
RESULTS: race again / change car / title          RACE + ESC: pause (resume / restart / title)
```
- **New `racing/flow_racing.py` (`FlowRacing`)**: current screen, cursor and choices (players, car and gearbox per player, track). The track screen lists `tracks/` by `stage` and says which tracks have a pit. No drawing. It moves only inside `RetroGearEngine.step()`, from key events, so it stays deterministic.
- **`render/menu_render.py` (`MenuRender`, `IEngine`)**: replaces the broken stub. Draws every menu on the full 256×224 canvas with `BitmapFontRender` and `HudRender`-style panels, over the scene of the title, darkened (`SCENE_DIM`). Car screen: the car sprite, its name and bars for speed, grip and economy.
- **New `render/title_render.py` (`TitleRender`)**: the title and the background of every menu. A race driven by the AI runs at sunset (`TITLE_LIGHT`) under a dithered sky with stars and a sliced sun; on top, the logo with a shine sweeping over it and START / QUIT on slanted plates that never move (the chosen one lights up). All drawn by code from the game's own art.
- **New `racing/demo_racing.py` (`DemoRacing`)**: that race. One car to follow, 8 bots and the rival, on its own copy of `red_dunes` (the `.env` track when that file is missing), with no laps to finish, fuel or pit. It is built when a menu is first shown and moves with the simulation steps, so captures replay exactly.
- **Engine**: `step()` runs the flow or the race. `setup_race()` takes the flow's choices. While paused, the race is not stepped.
- **ESC changes**: today it quits at any time. Now it quits on the title, goes back in menus and pauses in a race. Closing the window always quits.
- **ENTER in a race**: opens RESULTS once the race has ended. It no longer restarts mid-race (use pause).
- **New `.env` key `START_SCREEN`** (`title` by default, or `race`). `race` opens directly in the race and keeps ENTER as restart. The capture driver sets `race`, so existing scripts and recordings stay valid.
- Results list the 20 cars. Cars still running are listed in their current order, without a time.
- **No black boxes**: menu panels are translucent (`HUD_PANEL` at `PANEL_ALPHA`) with a 1-px border, and the pause also dims the race behind it. The end-of-race banner and the player's results draw outlined text (`BitmapFontRender.draw_outlined`) between checkered strips; the results dim the whole canvas.

## 2. Four cars
New `racing/car_spec_racing.py` (`CarSpecRacing`: name, color, factors), with the table in `SettingsRacing.CARS`. `PlayerRacing` takes a spec and applies it in `top_speed`, `update_speed`, `update_lateral` and `update_fuel`.

| Car (working name) | Color | Top speed | Acceleration | Grip | Fuel use |
|---|---|---|---|---|---|
| EMBER | red | 1.00 | 1.00 | 1.00 | 1.00 |
| TIDE | blue | 1.02 | 0.94 | 0.88 | 1.12 |
| SOLAR | yellow | 0.985 | 1.15 | 1.12 | 1.04 |
| FROST | silver | 0.985 | 1.00 | 1.00 | 0.80 |

- The red car is exactly today's car. The others were tuned with AI-driven full races so no car wins on every count.
- Bots and the rival keep the balanced spec, so today's race does not change. Bots use the colors no human picked; purple stays the rival's. Two players cannot pick the same car.

## 3. Manual gearbox
- `PlayerRacing` gets `gearbox` (auto / manual) and `gear_up` / `gear_down` inputs. Automatic is unchanged, and the AI always uses it.
- Manual: each gear tops out at its band in `GEAR_SPEED_RATIOS`; too high a gear accelerates weakly, too low a gear brakes the car down to its limit. Well-timed shifts accelerate slightly better than automatic.
- The HUD shows `GEAR:n`; the tachometer follows the chosen gear.

## 4. Pit stop
- **Track format** (optional keys, `FORMAT_VERSION` stays 1): `fuel_use` (multiplier, default 1.0) and `pit` (`at`, `length` of at least `PIT_MIN_LENGTH` 100 slices, `side`). Validated and built by `TrackLibraryRacing`.
- A track without `pit`, like Green Hills, has no pit area and works as today.
- **On the road, like the reference**: the pit needs a road of at least 7 lanes (`width` 3.0 or more, `PIT_MIN_LANES`), with the same lanes from `PIT_LEAD` slices before `at` to its end. A line of `barrel_stack` props (solid) stands on the second lane line from that side, every `PIT_BARREL_GAP` slices; the two outer lanes behind it are the pit lane (`PIT_LANES`). A row of `sign_pit` stands just off the road, every `PIT_SIGN_EVERY` (10) slices from `PIT_SIGN_BEFORE` (240) slices before it to its start, none along it. No new road drawing: the barrels are ordinary props.
- **New `racing/pit_racing.py`**: `PitAreaRacing` (the pit's place on the track: barrier, stop lane, travel lane) and `PitRacing`, one per car. A human's car (`guided`) is taken in as soon as it is behind the barrels, at any speed: it brakes at `BRAKE_DECELERATION` and moves to the outer lane by itself, with contacts off; the AI does both on its own. From there every car takes the same steps: it rolls slowly into its box (`PIT_ROLL_IN_TIME`, 3 s, at 12 km/h), is served, and rolls slowly out (`PIT_ROLL_OUT_TIME`, 2.6 s, at 14 km/h), braking and pulling away only beside the box (`PIT_ROLL_EASE`). Each car is served once per visit: it stays still, fuel rises at `PIT_FUEL_RATE`, and a new press of accelerate (after `PIT_MIN_TIME`, 1 s) leaves; a key held since the way in leaves once the tank is full. The race clock keeps running. An empty car that coasts in is saved. Barrels hit like any solid prop.
- **New `render/pit_render.py` (`PitRender`)**: the half of a car in the pit (a human's or the rival's) shows the stop from above, like the reference, painted in the track's colors: the roadside and kerb on top, the pit lane with the box, the barrel line and the racing lane below. The half cuts to it once the car has braked on the road, and the car (`car_top` in its color) crosses the view with its real roll (`PitRacing.travel`), in and out. The pump stands above the box, two helpers (`pit_crew_<n>`, 2 frames at `CREW_FRAME_TIME` 0.2 s) step up to the car, work while the tank fills and step back, and `FUEL nn%` (then `FULL TANK`) stays under the box. A human also gets `ACCELERATE TO GO` for `MESSAGE_TIME` (1.5 s) when the car is in the box and when the tank is full. The half cuts back to the road when the driver has the car again. The HUD stays on top, and the other half keeps racing.
- **Fewer speech bubbles** (`HudRender`): `OUCH!` never covers another bubble; since the last one, a prop hit may show it again after `OUCH_COOLDOWN` (10 s) and a car bump only after `BUMP_OUCH_COOLDOWN` (60 s, never in the crowd of the start). `OUCH!` and the pit call `PIT!` last `QUICK_SPEECH_TIME` (1 s). `PIT!` is called only when the tank, with `PIT_CALL_MARGIN`, does not last until the next lap's pit or the finish.
- **AI**: `DriverRacing` measures its real fuel use since the start or its last fill (a cruise-speed estimate before `PIT_AI_MEASURE` slices) and plans once per lap: it stops if the tank does not reach the finish, and either does not reach the end of the next lap's pit, or one fill is enough (half of the drivers, by the hash). It drives in the inner pit lane, moves to the outer one `PIT_AI_PULL_IN` slices before its stop (a hashed share of the pit length), and takes what the rest of the race needs (with `PIT_FUEL_MARGIN` on the estimate) times `PIT_FILL_MARGIN`. Racing cars keep off the two lanes beside the barrels from `PIT_LEAD` before the pit; contacts in the pit lane only slow cars down, without a sideways push. On a track without a pit this logic is off.

## 5. New track: `tracks/red_dunes.json` (stage 2, working name "Red Dunes")
- **Desert theme from existing art**: `landscape_2` (not used by any track yet), sand colors for the ground, a warm sky, and `cactus`, `stone`, `cone` and the signs as props. The layout is original, about one minute per lap, 3 laps.
- **Its own character**: longer straights and faster curves than Green Hills, with stones on the road in one stretch.
- **Layout**: it turns only right, plus one short S, so the minimap is a simple loop with no road crossing another. The two dunes stand on straights, never on curves, and ease their slope in and out (0.1, 0.2, 0.1 and 0.12, 0.22, 0.12), so the far road does not stand up and the kerbs do not stretch.
- **Pit** on the left of the main straight (`at` 3200, `length` 180), ending before the starting grid and the line. The straight widens from 3 to 7 lanes at once (`width` 1.55 to 3.2) before it, and narrows back at once after the line, like the reference. Only the drawing eases: the camera and the cars use a width eased over `WIDTH_EASE` slices around a step (`TrackRacing.view_width_factor`), so a car off the center slides instead of jumping; the road edge, the lanes and the physics step at once.
- **One stop needed**: `fuel_use` 1.5 makes a tank last a little over 2 of the 3 laps. It was tuned for a person holding the gas down with 3 nitros: any of the 4 cars finishes with one full refuel, on lap 1 or 2 (TIDE, the thirsty car, is safe only on lap 2), and none finishes without one. FROST, the economical car, can skip the stop only by letting go of the gas at top speed; the slow roll made that worth about 5 s more. The rival and the bots stop once.

## 6. Two players
- The second human takes the rival's grid slot and the bottom half: 18 bots + 2 humans, no AI rival.
- `FieldRacing` receives a list of humans. `field.rival` stays "the car in the bottom half", AI or human. Blocking and catch-up look at the nearest human.
- One `InputRacing` per human, each with its own key map:

| | Drive | Nitro | Gear down / up |
|---|---|---|---|
| 1 player | arrows or WASD | Space | Q / E |
| 2 players, P1 (top) | WASD | Space | Q / E |
| 2 players, P2 (bottom) | arrows | Right Ctrl or M | `,` / `.` |

- With 2 players, each half shows its own end banner, and RESULTS opens when both have ended.

## 8. New art (`pixel-art` skill, Pivxel)
- `props/barrel_stack` (24×58: a white drum on a red drum; catalog `scale` 1.8, solid) for the pit line
- `props/sign_pit` (36×42, like `sign`; catalog `scale` 3.4, solid)
- `hud/title_logo` (original RetroGear lettering) and `hud/menu_cursor`
- the pit seen from above: `car/car_top` in 5 colors (64×32, facing right), `props/pit_pump` (24×32) and the 2-frame `effects/pit_crew_<n>` (16×24)

All drafted in the scratchpad and shown **in one single approval**. Until then the code is tested in a scratch copy with the drafts. Nothing enters `assets/` before that approval. Each asset also gets its raw source and a README gallery line.

## 7. Driving feel, bots and signs (asked for after playing it)
- **Lateral force**: `PlayerRacing.curve_push`. The push keeps `CENTRIFUGAL` up to a curve of `SHARP_CURVE` (0.4) and grows by `SHARP_CENTRIFUGAL` (3.0) above it. At top speed EMBER needs 106% of its steering in the sharpest curve of Green Hills (0.7, was 59%), so it has to enter on the inside or lift. Gentler curves do not change.
- **Tire smoke in strong curves** (the handling does not change): while a car turns into a curve that takes 40% of its steering (`SKID_LOAD`), both rear tires smoke over the usual turning frame, for every car. At top speed that means a curve of 0.45 or more in EMBER. The smoke builds up, trails off and outlasts the turn by a moment (`SKID_HOLD`), so tapping the key does not make it blink. It uses the existing `tire_smoke_<n>`.
- **Bots hold a lane**: each one has a home lane for 20 to 45 s (`HOME_HOLD`) and leaves it only to dodge a prop, to overtake when the next lane really is faster (`OVERTAKE_GAIN`), or to block, at most `BLOCK_MOVES` lanes per encounter; then it goes back when nothing slower is near there. Lane changes in no hurry use half the steering (`LANE_CHANGE_STEER`).
- **Signs**: `curve_signs` defaults are now a close row (`every` 5, `x` 1.5) from 40 slices before the curve to its end (`cover` 1), used by both tracks from a curve of 0.35 on, with a larger `sign` (`scale` 2.6). Sharp segments in a row to the same side are one curve, announced once. They stand where a car on the road cannot touch them.
- **Where the road changes width** (Red Dunes): no cactus stands within 100 slices of the two steps. The cause of their sideways jump is fixed too: a prop, or another car, takes its place from the road width of its own slice, not from a blend with the next one.

## 9. Tools and determinism
- `debug_set` gains `screen`, `players`, `car`, `car_2`, `gearbox`, `gearbox_2`; changing a race choice rebuilds the race. `debug_state` gains `screen`, `paused`, `in_pit`, `pit_stops`, `gearbox`, `skidding` and P2's main values.
- F11 writes the choices as `set` lines at the top of the recording and logs P2 keys as `p2_<action>`. Pausing does not count steps. Old recordings still replay.
- `capture_frames.py`: new actions (`menu_*`, `gear_*`, `p2_*`); the key comes from the engine's active key map. `highlight_gif.py` takes the same actions, so it also reads the recordings of two players.
- Input scripts that need the new track run with the existing `--track red_dunes`. They live in `capture_scripts/red_dunes/`, because running the main folder uses Green Hills.

## Order of work
1. Save this plan as `.claude/plans/phase_2.md`; capture a baseline of all existing scripts.
2. Car specs and gearbox. 3. Several humans, inputs and recorder. 4. Pit data, model, AI and drawing. 5. The new track. 6. Flow, menus, pause and results. 7. Art, then the approval stop. 8. Tuning, `tracks/README.md`, `.env.example`, final run. 9. The requests of section 7.

`CLAUDE.md`, `README.md` text and `changelog.txt` are left to `/update-docs`. No commits unless asked.

## Critical files
- `src/retrogear/engine/retrogear_engine.py`
- `src/retrogear/racing/`: `player_racing.py`, `field_racing.py`, `driver_racing.py`, `input_racing.py`, `input_recorder_racing.py`, `settings_racing.py`, `track_library_racing.py`, `track_racing.py`
- `src/retrogear/render/`: `view_render.py`, `racing_render.py`, `hud_render.py`, `menu_render.py`, `title_render.py`, `car_render.py`, `traffic_render.py`
- `src/manager/env_manager.py`, `.env.example`, `tracks/red_dunes.json` (new), `.claude/scripts/capture_frames.py`

**Reused:** `BitmapFontRender`, `CarRender.colored` and `shadow_name`, `TrackLibraryRacing.list_tracks`, `TrackRacing.lane_centers`, `AssetManager.get_sequence`, `MathTools.clamp_range`.

## Verification
- **No regression:** the 21 existing scripts pass with `START_SCREEN=race`, run in parallel. Their frames must be identical to the baseline, except the end-of-race frames (the new banner and results), and the road of `green_hills.json` must not change.
- **New scripts:** `menu_flow` (title to race to results), `pause`, `car_specs`, `manual_gears`, `two_players`, `curve_smoke`, and on Red Dunes `pit_stop` (driving in at full speed, partial and full fill, slipping in between barrels, a barrel hit, an empty car saved) and `pit_race` (a full AI race).
- **New track:** `--tour` over every segment, then a full race where the rival and every bot stop once and none runs dry.
- **Bots:** count the lane changes of a full race, and the ones undone within 2 s, before and after.
- **Balance:** the autopilot runs a full race with each of the 4 cars on both tracks; lap times are compared in the report.
- **Determinism:** record and replay a 2-player race on Red Dunes with a pit stop; the final states must match.
- **By eye:** contact sheets of every screen, and `python3 -m src.main` for the user to play with two people.
