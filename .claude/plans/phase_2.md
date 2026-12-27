# Plan: phase 2 — a complete game (menus, 4 cars, manual gearbox, 2 players, a desert track with a pit stop)

## Context
Phase 1, the opponents and the split screen are done, but the game opens straight into one race with one car and never leaves it. Phase 2 turns it into a complete game: title → setup → race → results → menu. It also adds the race features still "Not started" in `CLAUDE.md`.

**Decided by the user**
- Focus: the full screen flow. Also 4 cars, manual gearbox, pit stop and 2 local players.
- Cars: the same model in 4 colors, each color with its own numbers. No new car bodies.
- Tracks: `green_hills.json` is not touched. A **new track** has the pit stop, with its own fuel consumption.
- Pit stop: the car stops by itself, the tank fills gradually, and accelerating leaves the box.
- Delivery: everything at once. Only the new art stops for approval.

**Out of scope:** sound, championship, points and password, night, more than one new track, gamepads, new car bodies.

## 1. Screen flow
```
TITLE → PLAYERS (1 / 2) → CAR + GEARBOX (P1, then P2) → TRACK → RACE → RESULTS
RESULTS: race again / change car / title          RACE + ESC: pause (resume / restart / title)
```
- **New `racing/flow_racing.py` (`FlowRacing`)**: current screen, cursor and choices (players, car and gearbox per player, track). The track screen lists `tracks/` by `stage` and says which tracks have a pit. No drawing. It moves only inside `RetroGearEngine.step()`, from key events, so it stays deterministic.
- **`render/menu_render.py` (`MenuRender`, `IEngine`)**: replaces the broken stub. Draws every menu on the full 256×224 canvas with `BitmapFontRender` and `HudRender`-style panels, over a landscape strip. Car screen: the car sprite, its name and bars for speed, grip and economy.
- **Engine**: `step()` runs the flow or the race. `setup_race()` takes the flow's choices. While paused, the race is not stepped.
- **ESC changes**: today it quits at any time. Now it quits on the title, goes back in menus and pauses in a race. Closing the window always quits.
- **ENTER in a race**: opens RESULTS once the race has ended. It no longer restarts mid-race (use pause).
- **New `.env` key `START_SCREEN`** (`title` by default, or `race`). `race` opens directly in the race and keeps ENTER as restart. The capture driver sets `race`, so existing scripts and recordings stay valid.
- Results list the 20 cars. Cars still running are listed in their current order, without a time.

## 2. Four cars
New `racing/car_spec_racing.py` (`CarSpecRacing`: name, color, factors), with the table in `SettingsRacing.CARS`. `PlayerRacing` takes a spec and applies it in `top_speed`, `update_speed`, `update_lateral` and `update_fuel`.

| Car (working name) | Color | Top speed | Acceleration | Grip | Fuel use |
|---|---|---|---|---|---|
| EMBER | red | 1.00 | 1.00 | 1.00 | 1.00 |
| TIDE | blue | 1.04 | 0.95 | 0.90 | 1.15 |
| SOLAR | yellow | 0.97 | 1.10 | 1.10 | 1.05 |
| FROST | silver | 0.98 | 1.00 | 1.00 | 0.80 |

- The red car is exactly today's car. Starting values; tuned with AI-driven full races so no car wins on every count.
- Bots and the rival keep the balanced spec, so today's race does not change. Bots use the colors no human picked; purple stays the rival's. Two players cannot pick the same car.

## 3. Manual gearbox
- `PlayerRacing` gets `gearbox` (auto / manual) and `gear_up` / `gear_down` inputs. Automatic is unchanged, and the AI always uses it.
- Manual: each gear tops out at its band in `GEAR_SPEED_RATIOS`; too high a gear accelerates weakly, too low a gear brakes the car down to its limit. Well-timed shifts accelerate slightly better than automatic.
- The HUD shows `GEAR:n`; the tachometer follows the chosen gear.

## 4. Pit stop
- **Track format** (optional keys, `FORMAT_VERSION` stays 1): `fuel_use` (multiplier, default 1.0) and `pit` (`at`, `length`, `side`). Validated and built by `TrackLibraryRacing`; rows skip props inside the pit area.
- A track without `pit`, like Green Hills, has no pit area and works as today.
- **On the road**: `RacingRender.render_pit_lane` draws a paved strip beside the road, with a new sign before it.
- **New `racing/pit_racing.py` (`PitRacing`)**, one per car: enter → service → leave. Driving onto the strip hands control over; the car rolls to the box, fuel rises, and accelerate (or a full tank) leaves. It rejoins on the edge lane at low speed. The race clock keeps running, contacts are off, and an empty car that coasts in is saved.
- **New `render/pit_render.py` (`PitRender`)**: the top-down screen, shown only in that car's half. The other half keeps racing.
- **AI**: `DriverRacing` estimates the fuel needed to finish; if short, it steers into the pit and takes what it needs plus a margin. On a track without a pit this logic is off.

## 5. New track: `tracks/red_dunes.json` (stage 2, working name "Red Dunes")
- **Desert theme from existing art**: `landscape_2` (not used by any track yet), sand colors for the ground, a warm sky, and `cactus`, `stone`, `cone` and the signs as props. The layout is original, about one minute per lap, 3 laps.
- **Its own character**: longer straights and faster curves than Green Hills, with stones on the road in one stretch.
- **Pit** on the right of the last straight, ending before the starting grid and the line.
- **One stop needed**: `fuel_use` is set so a tank lasts about 2 of the 3 laps. Everyone stops once, the rival and the bots included. FROST, the economical car, can take less fuel.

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

## 7. New art (`pixel-art` skill, Pivxel)
- `car/car_top` in 5 colors (64×32, from above), for the pit screen
- `props/sign_pit`, `props/pit_pump` and a 2-frame `effects/pit_crew_<n>`
- `hud/title_logo` (original RetroGear lettering) and `hud/menu_cursor`

All drafted in the scratchpad and shown **in one single approval**. Until then the code is tested in a scratch copy with the drafts. Nothing enters `assets/` before that approval. Each asset also gets its raw source and a README gallery line.

## 8. Tools and determinism
- `debug_set` gains `screen`, `players`, `car`, `car_2`, `gearbox`, `gearbox_2`; changing a race choice rebuilds the race. `debug_state` gains `screen`, `paused`, `in_pit`, `pit_stops`, `gearbox` and P2's main values.
- F11 writes the choices as `set` lines at the top of the recording and logs P2 keys as `p2_<action>`. Pausing does not count steps. Old recordings still replay.
- `capture_frames.py`: new actions (`menu_*`, `gear_*`, `p2_*`); the key comes from the engine's active key map. `highlight_gif.py` only needs checking.
- Input scripts that need the new track run with the existing `--track red_dunes`. They live in `capture_scripts/red_dunes/`, because running the main folder uses Green Hills.

## Order of work
1. Save this plan as `.claude/plans/phase_2.md`; capture a baseline of all existing scripts.
2. Car specs and gearbox. 3. Several humans, inputs and recorder. 4. Pit data, model, AI and drawing. 5. The new track. 6. Flow, menus, pause and results. 7. Art, then the approval stop. 8. Tuning, `tracks/README.md`, `.env.example`, final run.

`CLAUDE.md`, `README.md` text and `changelog.txt` are left to `/update-docs`. No commits unless asked.

## Critical files
- `src/retrogear/engine/retrogear_engine.py`
- `src/retrogear/racing/`: `player_racing.py`, `field_racing.py`, `driver_racing.py`, `input_racing.py`, `input_recorder_racing.py`, `settings_racing.py`, `track_library_racing.py`, `track_racing.py`
- `src/retrogear/render/`: `view_render.py`, `racing_render.py`, `hud_render.py`, `menu_render.py`
- `src/manager/env_manager.py`, `.env.example`, `tracks/red_dunes.json` (new), `.claude/scripts/capture_frames.py`

**Reused:** `BitmapFontRender`, `HudRender.render_panel`, `CarRender.colored` and `shadow_name`, `TrackLibraryRacing.list_tracks`, `TrackRacing.lane_centers`, `AssetManager.get_sequence`, `MathTools.clamp_range`.

## Verification
- **No regression:** the 21 existing scripts pass with `START_SCREEN=race`, run in parallel. Their frames must be identical to the baseline, and `green_hills.json` must show no diff.
- **New scripts:** `menu_flow` (title to race to results), `pause`, `car_specs`, `manual_gears`, `two_players`, and on Red Dunes `pit_stop` (partial and full fill).
- **New track:** `--tour` over every segment, then a full race where the rival and every bot stop once and none runs dry.
- **Balance:** the autopilot runs a full race with each of the 4 cars on both tracks; lap times are compared in the report.
- **Determinism:** record and replay a 2-player race on Red Dunes with a pit stop; the final states must match.
- **By eye:** contact sheets of every screen, and `python3 -m src.main` for the user to play with two people.
