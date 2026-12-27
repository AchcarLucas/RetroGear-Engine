# RetroGear-Engine

A proof of concept (POC) of a **pseudo-3D scanline racing engine**, in the style of the classic Top Gear, written in Python with pygame. The road, grass, lanes and kerbs are drawn procedurally line by line. Sprites from `assets/` (car, effects, HUD, props, backdrop) are loaded through `AssetManager`. **Playable:** a title screen and menus, 1 or 2 local players, 4 cars, an automatic or manual gearbox, and championships in 7 cups (six of 4 races, and the Solo Cup with a single race; points, a top 5 needed in every race and a top 3 in the cup), with its own song on every track, sound effects and an OPTIONS screen for the volumes. Races have 20 cars over 3 to 6 laps, on 25 tracks (stages 1 to 6: Green Hills, Red Dunes, Mesa Flats, Palm Coast, Night Avenue, Harbor Loop; stages 7 to 22: four groups of 4 variations, each in the order mesa, coast, night, harbor; stages 23 to 25: Clover Vale, Salt Basin and Rolling Surf; Red Dunes and the 5 harbor tracks of stages 6 to 22 have a pit stop), on an always-on split screen (player 1 on top, the rival or player 2 below). Songs and effects are synthesized by our own script from JSON sources. Tracks are JSON files in `tracks/`, and the cups are in `tracks/championships.json`, so a new track or cup needs no code (tutorial and full track table: `tracks/README.md`).

## Reference game: Top Gear (SNES, 1992)
The engine is based on *Top Gear* (Gremlin Graphics / Kemco, 1992; *Top Racer* in Japan). Use it as the reference for **mechanics, camera and feel only**. Everything shipped must be original:
- no names, car or driver designs, logos, track layouts, music, text lines or sprites copied from Top Gear;
- no recreation of a specific screen or track.

`.claude/reference/top_gear_usa.md` studies how the tracks of its first group work (pace, obstacles, light, pit, laps). Use it for how tracks work, never for layouts, art or names.

**How it looks and plays** (from SNES screenshots and the Wikipedia and MoeGamer articles):
- **Camera and road:** a "vanishing point" racer. The camera sits behind the car. You never truly turn: you control speed and horizontal position, and curves push the car toward the outside edge unless you steer.
- **Rendering:** the road is drawn by scanline. It does not use Mode 7 scaling or rotation, except on the title screen. Scenery and cars are scaled sprites with several frames (rear view, and angled frames when the car turns).
- **Road composition:**
  - dark asphalt in alternating light and dark bands
  - white dashed lane lines, with 2 or more lanes
  - red and white kerbs at the edges
  - grass or sand in alternating bands
  - curves, strong hills and dips, and changes of road surface
- **Horizon:** a themed backdrop strip under the sky (desert dunes, green hills, a city skyline at night) identifies each location.
- **Roadside props:** red and white chevron curve signs, bushes, cacti, cones and warning signs, a start/finish gantry. Some obstacles sit on the road and slow the car a lot on collision.
- **Screen layout:** the original SNES resolution is 256×224. The screen is **always split horizontally**: the player on top, and the rival (player 2 or the AI) on the bottom, even in single player.
- **HUD in each half:**
  - top left: track minimap (white outline, colored position dots)
  - top right: curved segmented tachometer (green → yellow → red), red seven-segment speed readout (mph or km/h), lap timer `00'00"00`
  - right edge: vertical fuel gauge from F to E (green → red)
  - bottom left: nitro count `N×3` and transmission `AUTO:n` or `GEAR:n`
  - bottom right: race position (`1ST`…`20TH`)
  - occasionally: a speech bubble from the car, or a turn-warning arrow
- **Race rules:**
  - 20 cars per race (19 opponents plus 1 designated rival)
  - 4 cars to choose from, differing in top speed, grip and fuel use
  - manual or automatic gearbox
  - **3 nitro boosts per race**
  - **fuel runs out**: an empty tank ends the race, so you need pit stops; the pit stop is a separate top-down screen, and refuelling costs time
  - multi-lap races
  - points by finishing position, with a top 5 needed to qualify
  - championship in groups of 4 races per country or region, with a password between groups
- **Night races:** night stages darken the scene and fade the far road into fog or black, with simple headlights (the night race of the first group has neither: a dark palette and a pool of light under each car). There is no weather.

**Where the engine stands against this reference**

| Feature | Status in RetroGear |
|---|---|
| Internal resolution | 256×224 canvas (`RENDER_WIDTH/HEIGHT`), integer upscale centered in the window (decided) |
| Scanline road, curves, hills, hill clipping | Implemented (`SegmentRacing` factors, `RacingRender.project_road` / `lerp_road`) |
| Alternating bands, lane dashes, red and white kerbs | Implemented (`stribe_mod`, `ColorPalette`, `SettingsRacing`) |
| Variable road width and multiple lanes | Implemented (`racing_width_factor`; `RacingRender.render_stribe_track_line` splits the road into equal lanes, two lines per whole unit of width, at least two). The lanes are defined once in `TrackRacing.lane_lines` / `lane_centers`, which the AI drives on. Where the width steps, the camera and the cars use a width eased over `WIDTH_EASE` slices (`TrackRacing.view_width_factor`), and a prop takes the width of its own slice |
| Horizon backdrop | Implemented (`BackdropRender`: its bottom sunk `BACKDROP_SINK` rows under the farthest road row so the hill tops fit in a view, scrolled by curves). Each track file picks its backdrop (`landscape_1` to `landscape_6`: one each for stages 1 to 6; stages 7 to 22 reuse `landscape_3` to `landscape_6` by family, Clover Vale `landscape_1`, Salt Basin `landscape_2` and Rolling Surf `landscape_6`) and its sky: one color, or a `[top, horizon]` pair drawn as dithered bands that follow the horizon (`SkyRender`) |
| Roadside props scaled by perspective | Implemented (`PropRacing` stored in `TrackRacing`, drawn by `RacingRender.render_props` with hill clipping, start gantry, a close row of curve signs along each sharp curve, from just before it to its end, from `curve_signs`). Obstacles on the road are data too: `road_block` on Mesa Flats, Harbor Loop and seven of the later tracks, `stone` on Dry Creek and Salt Basin. `SegmentObjectsRacing` is still an unused placeholder |
| Player car, input, collisions | Implemented (`CarRender`: car, shadow, brake lights, nitro flames, tire smoke, sparks; `InputRacing`; prop collisions in `PlayerRacing`, the car model of every car). Turning cars use one drawing, `car_left_light`, and its own shadow `car_shadow_left` (`CarRender.shadow_name`), both mirrored in code for the right turn (decided: no `car_left_hard` and no drift frames; `CarRender.body_name` falls back to `car_left_light` off the road). The turning frame has priority over the brake lights, which have no turning art. Curves sharper than `SHARP_CURVE` push harder (`PlayerRacing.curve_push`), and a car turning into a strong curve smokes from its rear tires over the turning frame, only while it is drawn turning (`PlayerRacing.skidding`) |
| Car choice | Implemented: 4 cars (`CarSpecRacing`, `SettingsRacing.CARS`: EMBER red, TIDE blue, SOLAR yellow, FROST silver), one body in 4 colors, differing in top speed, acceleration, grip and fuel use. Bots and the rival use the balanced EMBER numbers |
| Opponents, car-vs-car collisions, race position | Implemented (`FieldRacing`: grid, AI steps, car-vs-car bumps, standings; `DriverRacing`: AI that presses the same inputs as a player, on the same `PlayerRacing` physics; `RacerRacing`; `TrafficRender`). 18 bots, the rival and the player, who starts 20th beside the rival; with 2 players the second human takes the rival's slot and the bottom half. AI cars drive only on the painted lanes, and bots hold a home lane (`HOME_HOLD`) except to dodge, overtake or block. Colors: each human the color of their car, the rival purple, bots the other colors (`OPPONENT_COLORS`, `RIVAL_COLOR`). A car out of fuel leaves `FieldRacing.on_road`, so the AI cars drive through it instead of queuing behind it |
| HUD | Implemented in each half (`HudRender`, `BitmapFontRender`): minimap with every car, lap timer, tachometer, speed, fuel gauge, nitro, `AUTO:n` or `GEAR:n`, `LAP n/<laps>`, race position `1ST`…`20TH`, turn arrow, countdown. Big centered messages, one at a time from a queue (`n LAPS LEFT`, `FINAL LAP`, `FUEL LOW`, `PIT` with an arrow to its side), and a callout of the new position on every change. Speech bubbles only for `OUCH!`, a cheer when a nitro fires and a taunt after passing a car, with cooldowns on `OUCH!` and the taunt. At the finish the final position blinks in that half; a lone player's own result (`FINISH!`, lap times) covers the canvas `FINISH_HOLD` seconds later, or at once when out of fuel |
| Music and sound | Implemented. `SoundRacing` reads the race and decides what should sound, `SoundRender` plays it once per frame, and `SoundManager` loads the files by name; without an audio device, or without a file, the game is silent and races the same. One looping song per track (track key `music`, from GO to the finish), `title`, `cup` and `winner`, and three jingles. One engine per car color (a chain of short loops, one per rpm step), effects for the car, race, pit and menus, and an ambience loop per track (theme key `ambience`). Alone, the player's engine is in the center and the rival's is heard only when near; with two players, player 1 is to the left and player 2 to the right. Volumes on the OPTIONS screen (first values in `.env`: `MUSIC_VOLUME`, `EFFECTS_VOLUME`), `F9` mutes |
| Menus | Implemented (`FlowRacing`: TITLE → PLAYERS → CAR + GEARBOX → CUP → CUP TRACKS → RACE → ENDING → RESULTS → STANDINGS → the next CUP TRACKS, or WINNER after the last race of the cup, then the next cup, or ALL CUPS after the last one; a pause on ESC, with RESUME / OPTIONS / QUIT CUP in a cup; and OPTIONS, the two volumes, opened from the title or the pause). `MenuRender` draws them over `TitleRender`, an AI race at sunset from `DemoRacing`, and hands the cup screens to `ChampionshipRender`. The CUP screen shows one cup at a time and wraps around, so any number of cups fits. The menu has no single-track mode: `.env` `START_SCREEN=race` opens straight in a race on `TRACK`, without a cup, and is the only way to drive one track or a home-made one (there the pause also has RESTART and TITLE, and ENTER restarts the race, until the title is opened: `FlowRacing.direct`) |
| End of the race | Implemented: once the humans have ended, ENTER fades the race to black (`SCREEN_ENDING`, which nothing skips) and the other cars finish it out of sight, `ENDING_SPEED` steps at a time. After `ENDING_LIMIT` seconds of race the cars left get an estimated time (`FieldRacing.finish_remaining`). RESULTS then opens with a final place for all 20 cars (`FieldRacing.all_ended`) and a time for each one that did not run dry |
| Speed, gears, fuel, nitro, laps, timer | Implemented (`PlayerRacing`, `RaceRacing`): automatic or manual gearbox, 3 nitros (a push of `NITRO_DURATION`, then the extra speed fades slowly at `NITRO_DECAY`; the AI rides it out too), fuel use per car and per track (`fuel_use`), empty tank ends the race, laps from the track file (`RACE_LAPS` = 3 when it has none) |
| Manual gearbox, pit stop | Implemented. Manual gearbox chosen per player (`GEAR_SPEED_RATIOS`); the AI always drives automatic. Pit stop from the track key `pit` (on the left on Red Dunes, Dockside and Anchor Point; on the right on Harbor Loop, Crane Yard and Lighthouse): on the road, a line of `barrel_stack` on a road of at least `PIT_MIN_LANES` lanes, the two outer lanes behind it being the pit lane (`PitAreaRacing`, one `PitRacing` per car). The car rolls to its box, refuels until its driver accelerates, and its half shows the stop from above (`PitRender`). The AI plans its own stops (`DriverRacing`) |
| Split screen | Implemented, always on (decided): two 256×112 views (`VIEW_WIDTH/HEIGHT`) on canvas subsurfaces, player 1 on top and the rival or player 2 below, with a 1-px divider. Each `ViewRender` has its own camera, car and HUD. The camera flies in to the grid during the countdown (with the label `PLAYER 1`, `PLAYER 2` or `RIVAL`) and stays parked at the line after the finish |
| Points and championship | Implemented, with no password and no saved progress (decided). Cups of 1 to 4 races come from `tracks/championships.json` (`ChampionshipLibraryRacing`), and `ChampionshipRacing` holds the state of one cup: points (`POINTS`, 0 for a dry car), ranking with tie-breaks, and who goes on (`RACE_QUALIFY`, `CUP_QUALIFY`). The same 20 drivers race the whole cup (`DRIVER_NAMES`, `RacerRacing.entry`), and each race shuffles which bot takes which grid slot (`grid_drivers`), so the slots keep their speeds. Outside a cup the grid never changes |
| Night and fog | Partly. Night is implemented as theme keys (Night Avenue, Neon Mile, Midnight Row, Moonlit Coast, Blackout): dark colors, a gray `lane`, and `night: true` for a pool of light under every car in place of its shadow (`CarRender.render_pool`, `TrafficRender.render_pool`). Fog and headlights: not started |

**When evolving the project:**
- Build new features as new modules that follow the existing conventions. Examples:
  - a player or car model in `racing/`
  - `HudRender` and `MenuRender` implementing `IEngine`
  - tuning values in `SettingsRacing`
- Tracks, cups and prop types are data, not code: a track is `tracks/<id>.json`, a cup is one entry in `tracks/championships.json` and a prop type is one entry in `tracks/props.json`. A new track feature becomes a new key in the track format: `TrackLibraryRacing` validates and builds it, and `tracks/README.md` documents it. Unknown keys are only logged, so add keys instead of changing the meaning of old ones, and raise `FORMAT_VERSION` (with a migrate step) only when old files would break.
- Decided: 256×224 internal resolution with integer upscale (phase 1); an always-on split screen, the player on top and the rival below; 20 cars per race (18 bots, the rival and the player), the player starting 20th beside the rival.
- Decided in phase 2 (`.claude/plans/phase_2.md`):
  - the 4 cars are one body in 4 colors, with no new bodies;
  - no drift frames: a turning car keeps its one turning frame and only gets tire smoke;
  - the road of `green_hills.json` is kept, so the pit went on a new track;
  - the pit is on the road, behind a line of barrels, like the reference, and only the stop itself is seen from above;
  - the second player takes the rival's slot and the bottom half;
  - no big black boxes: translucent menu panels and outlined text.
- Decided in phase 2.5 (`.claude/plans/phase_2_5.md`):
  - a track outline never crosses or overlaps itself on the minimap;
  - the roads of `green_hills.json` and `red_dunes.json` are kept;
  - each track file sets its own `laps`: short laps, 3 to 6 per race;
  - night is a dark palette with pools of light, with no fog;
  - big centered messages for laps, fuel, pit and position; speech bubbles only for short lines;
  - a longer nitro with a slow decay;
  - the finish is a parked camera with the final position, and a lone player's results come after a hold (no `FINISH` banner);
  - left out for now: a stretch of road without lane lines, lapped bots, lap records.
- Decided in phase 2.6 (`.claude/plans/phase_2_6.md`, 16 tracks as data only):
  - a variation of a track has its own layout, light and idea, never a re-colored or mirrored copy;
  - night tracks use only `landscape_5`: the mesa, coast and harbor backdrops are drawn lit, so they stay in daylight, dusk or dawn;
  - the pit of a new track goes on the inner side of the lap, so its signs never meet the chevrons of the main curves.
- Decided in phase 2.7 (`.claude/plans/phase_2_7.md`):
  - tire smoke in a curve shows only while the car is drawn turning;
  - the race always ends for every car, with a place for all 20, and nothing skips that step;
  - at most about 3 s from ENTER to RESULTS: what does not fit is estimated (`ENDING_LIMIT` counts race time, so a race always gives the same result).
- Decided in phase 3 (`.claude/plans/phase_3.md`):
  - the menu chooses a cup, not a track; all cups are open from the start, with no password and no saved progress;
  - every track belongs to exactly one cup, and the last race of a cup has a pit stop (the Solo Cup, added later, is an exception: see below);
  - a race below the top 5, or an empty tank, disqualifies (back to the title); the top 3 in total points goes on to the next cup, and points restart there;
  - no second chance: a race of a cup cannot be restarted;
  - two players score alone but go on as a team: one of them qualified is enough;
  - the winner screen shows an original driver, in the color of the winner's car;
  - left out for now: lap records, a single-track mode in the menu, bots that get faster from cup to cup.
- Decided in phase 4 (`.claude/plans/phase_4.md`):
  - fast 16-bit rock and synth, all original, made by our own script, with no new dependency and no downloaded sound;
  - every track has its own song, looping, with its own melody, groove and opening: two songs must not begin alike;
  - volumes last until the game closes; `.env` holds the first values;
  - each song is at most 1 MB, with no limit on `assets/music/` as a whole (changed after phase 4, which had 20 MB in all);
  - Claude cannot hear: it measures (levels, clicks, loop, notes) and says which sounds nobody has listened to yet;
  - left out for now: voices, saved settings, song names on screen, another song on the last lap.
- Decided with the track Rolling Surf (`.claude/plans/track/rolling_surf.md`):
  - a cup has 1 to 4 races, and there can be any number of cups;
  - the Solo Cup is that single race, with no pit stop;
  - nothing stands by its road, not even curve signs: only the start gantry.
- Ask before choosing among options the reference leaves open.
- Make roadside props and backgrounds with the `pixel-art` skill, in the project's own style.
- When the user approves a plan, save its final version as `.claude/plans/<snake_case_name>.md`, or as `.claude/plans/track/<id>.md` for the plan of a track. Keep one file per plan, holding only the latest approved version (no rejected drafts).
- The docs are split by subject (see "Documentation"): put each fact in its page, and keep `README.md` short.

## Stack
- Python 3. No version is pinned.
- Pinned in `requirements.txt`: `pygame==2.6.1`, `loguru==0.7.3`, `python-dotenv==1.2.1`.
- There are **no tests, no linter or formatter config, no CI and no pyproject**. Do not invent them.
- **Art is made in one of two editors:**
  - **Pixelorama v1.1.10** (`.pxo`), used by the user. `sign`, `stone`, `landscape_1` and `landscape_2` still come from it (`landscape_3` to `landscape_6` are from Pivxel).
  - **Pivxel**, a local pixel editor exposed as the `pivxel` MCP server in `.mcp.json` (`http://127.0.0.1:3847/mcp`), which Claude can draw with directly. It saves `.pvx` and cannot open `.pxo`. All other assets come from it, including the current `cactus`, `grass_model_1` and `tree_model_1`.
  - Both source formats live in `assets/<category>/raw/`, and the PNG exports go in `assets/<category>/` (see "Assets and visual identity").

## Commands
```
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python3 -m src.main        # needs a display; closing the window quits (ESC quits on the title, pauses a race)
python3 .claude/scripts/capture_frames.py <script.txt | folder | --inline "..."> --out <folder outside the repo>
python3 .claude/scripts/capture_frames.py --track <id | file.json> --tour --out <folder outside the repo>
python3 .claude/scripts/highlight_gif.py [record_file.txt] [--moments n] [--format gif|mp4|both]
python3 .claude/scripts/render_audio.py [--check] [name ...]
```
- Always run as the module `src.main` from the repo root, never as a single file.
- There is no automated test command. Validate a change by running the app and checking the result visually, or headless with the capture driver (below).
- Assets can be checked with `.claude/skills/pixel-art/scripts/inspect_sprite.py`.

## Dev tools (visual checks without a window)
- **In the game, with `DEBUG_MODE=true`:**
  - `F12` saves the 256×224 canvas as a PNG in `CAPTURE_DIR` (default: the system temp folder, `retrogear_captures`).
  - `F11` starts recording in a race (it restarts the race and shows a blinking `REC`), and pressing it again writes `record_<date>_<time>.txt` to `CAPTURE_DIR`. The file is an input script that starts with the race choices as `set` lines and logs player 2's keys as `p2_<action>`, so it replays exactly. A race of a cup replays outside the cup, with the default bot colors.
- **Headless driver `.claude/scripts/capture_frames.py`:**
  - It runs the real engine with the SDL dummy driver and does not read `.env`. It sets `START_SCREEN=race`, so the race opens directly and old scripts and recordings still run (`set screen=<0..11>` opens the menus, 11 being OPTIONS, `set cup=<1..n>` a cup). It injects real key events, steps at a fixed 1/60 s and writes size-capped contact sheets (`<script>_sheet_n.png`, `<script>_zoom_n.png`) plus one `debug_state()` line per capture. Open the sheets with the Read tool.
  - `--out` must be outside the repository (use the scratchpad). Other options: `--keep-frames`, `--baseline <earlier out>` (share of changed pixels), `--verbose`.
  - `--track <id | file.json>` runs on another track (default `green_hills`; the driver sets `TRACK` itself). `--tour` adds a script that captures the start of every segment. A track file with problems exits with 2 and lists each problem.
  - `--sound` also saves what the game would play as `<script>.wav`: one script, in real time.
  - Input scripts live in `.claude/scripts/capture_scripts/`, one per feature (39 scripts, on Green Hills; `menu_flow`, `results_times` and the `cup_*` scripts go through the menus and race in a cup). Scripts for another track live in a subfolder named after it and run separately with `--track` (`red_dunes/`: `pit_stop`, `pit_race`, `sound_pit`; `night_avenue/`: `night_pool`, `race`; the other stages from 3 on: `race`, plus `pit_stop` on the 5 harbor tracks with a pit). Each `race` script, and `sound_pit` on Red Dunes, also checks that the track plays its own song (`expect music==<stage>`; 0 is the menu music, -1 none), and `sound_events` counts the short sounds. Run the whole folder after a change; a full pass of the main folder takes about 50 s, mostly the scripts that drive full races. The script format is described at the top of `capture_frames.py`. The commands are `hold`, `release`, `tap`, `wait`, `wait_frames`, `wait_until`, `set` and `capture` (with optional `crop=` and `zoom=`), plus `expect` checks. `set` teleports, sets the field (`traffic`, `rival_gap`, `autopilot`, `autopilot_2`), changes a race choice and rebuilds the race (`players`, `car`, `car_2`, `gearbox`, `gearbox_2`), opens a screen (`screen`) or sets up a cup (`cup`, `cup_race=<1..4>` with the earlier races won, `cup_points` for player 1's points). The actions are the race keys (now with `gear_down` / `gear_up`), `p2_<action>` for player 2 and `menu_up/down/left/right/confirm/back`.
  - A script that tests only the player's car starts with `set traffic=0` and `set rival_gap=-1000`, like the existing ones.
  - Exit code: 0 ok, 1 a failed `expect` or a timeout, 2 a script error or a track error.
- **Race highlights `.claude/scripts/highlight_gif.py`:**
  - It finds the best moments of a race, driven by the AI or replayed from an `F11` recording (one or two players), and saves them as GIF or MP4. It is built on `capture_frames.py` and needs `ffmpeg` in the PATH (a system tool, not a Python dependency). `--sound` puts the sound of the game in an MP4.
  - `--out` must be outside the repository (default: `retrogear_captures` in the system temp folder). The other options and the exit codes are described at the top of the script. Only the `preview` and `update-docs` skills replace `preview/preview.gif`.
- **Music and effects `.claude/scripts/render_audio.py`:**
  - It renders `assets/<music|sounds>/raw/<name>.json` to `<name>.ogg` (songs, stereo loops) or `<name>.wav` (effects, mono), in pure Python plus `ffmpeg`. With no name it renders everything, which takes a few minutes.
  - `--check` measures sources and exports: length, loudness, size, clipping, clicks at the loop, notes out of the scale, and melodies or grooves shared by two songs (only when run with no name: with one name it has nothing to compare). It does not compare how two songs begin.
  - The source format is at the top of the script; how to write a song is in `tracks/README.md` ("Songs").
- **Keep the simulation deterministic** so captures and recordings replay exactly:
  - logic only in `RetroGearEngine.step()` with a fixed step and a fixed order (in a race: the humans, then `FieldRacing.update`, then the views, then `SoundRacing`, which only reads the race; in the ending: many race steps per step, without the views; outside it: `FlowRacing` and the menus' `DemoRacing`);
  - input only from key events (no `pygame.key.get_pressed`);
  - no randomness or wall clock inside a step: the only chance (AI choices, speech lines, the grid of a cup) is `MathTools.hash01`, a stateless hash.

## Documentation
Each subject has one home. The README is a short front page (under about 100 lines) that links to the rest from its "Documentation" table.

| File | What goes there |
|---|---|
| `README.md` | What the game is, the GIF, install and run, the race controls, the cups in brief, how to make a track, the "Documentation" table, "How it evolved" |
| `docs/how_to_play.md` | Rules and points, the table of every track, the race and the HUD messages, cars, pit stops, all the keys, the `.env` settings, driving a single track |
| `docs/assets.md` | The galleries (every PNG once), and how to edit an image, a song or an effect |
| `docs/development.md` | Debug keys, the capture and highlight tools, the Claude Code commands, the list of plans |
| `docs/new_track.md` | How to use the `/new-track` skill |
| `tracks/README.md` | The JSON format of tracks, props, songs and cups, and its error messages |
| `preview/README.md` | The museum of past GIFs; entries only when the user asks |
| `changelog.txt` | What changed, by date |

- **In two places on purpose:** the race controls and the tracks of each cup are in `README.md` (brief) and `docs/how_to_play.md` (full). Change both together.
- A new page goes in `docs/`, in snake_case, with a link back to the README and a line in its "Documentation" table.
- `CLAUDE.md`, `README.md`, `docs/` and `changelog.txt` are refreshed with the `update-docs` skill, which only the user starts (`/update-docs`). `tracks/README.md` changes together with the track, prop or format it describes.

## Skills (`.claude/skills/`)
| Skill | Runs | What it does |
|---|---|---|
| `pixel-art` | By Claude, for any art task | Draws and checks sprites in the game's style (small palettes, no anti-aliasing, even sizes) with Pivxel. Drafts go to the scratchpad; `assets/` is written only after the user approves |
| `new-track` | By Claude, when the user asks for a new track, or types `/new-track` | Guides the user from the idea to a finished track: questions, a plan with a map, sprites (with Pivxel), the song and the tests, in a draft copy, with approval stops. `scripts/check_track.py` checks the outline, the race time and the fuel of a track |
| `update-docs` | Only when the user types `/update-docs` | Refreshes `CLAUDE.md`, `README.md` with `docs/`, and `changelog.txt`, one agent for each, and the README GIF when the game changed since the current one. A re-run only redoes what is missing. The changelog stays short, in the layout of the older entries |
| `preview` | Only when the user types `/preview` | Replaces the README GIF (`preview/preview.gif`) with the best moment of a race, using `highlight_gif.py`. Asks first if the current GIF is not committed. Never commits |
| `commit` | Only when the user types `/commit` | Splits the work into small commits (assets, code, tools, skills, docs) as ` - <message>`, with no trailer and no push |
| `pull-request` | Only when the user types `/pull-request` | Writes the pull request title and description in English, from the commits `main` does not have yet. Never creates the pull request or pushes |

## Architecture
```
src/main.py                       entry: load_dotenv → managers → locator ('env', 'logging', 'assets', 'sounds') → engine.run()
src/manager/                      EnvManager (.env → UPPER_CASE attrs), LoggingManager (loguru), LocatorManager (service locator),
                                  AssetManager (indexes PNGs by name from assets/<category>/, lazy loading, sprite sheet frames,
                                  nearest-neighbor scaled cache), SoundManager (indexes music and effects by name, sets the
                                  audio format before pygame starts, cuts the engine loops)
src/utils/singleton_meta.py       SingletonMeta metaclass
src/json/logging/                 loguru config (level/format; no file path → stdout only)
src/retrogear/engine/             RetroGearEngine: pygame init, 256×224 canvas + integer upscale, two view subsurfaces,
                                  setup_race() (FlowRacing + MenuRender; .env TRACK, START_SCREEN), start_race() (track and
                                  key maps from the menu choices or the cup), restart_race() (humans, FieldRacing, top and bottom ViewRender),
                                  update(dt) → fixed step(1/60): menus (flow), race (humans → field → views)
                                  or ending (step_ending: the field finishes behind the black screen);
                                  the sound plays once per frame, after the steps; F9 mutes;
                                  render → canvas; F11/F12, debug_state() / debug_set()
src/retrogear/interface/          IEngine(ABC): event / update / render
src/retrogear/racing/             data model: SegmentRacing → SubSegmentRacing (×DISTANCE_PER_LENGTH), TrackRacing (+ props, pit),
                                  RoadRacing (one projected scanline), SettingsRacing (tuning, CARS, key maps),
                                  Segment{Colors,Objects}Racing, PropRacing, TrackLibraryRacing (loads, validates and builds
                                  tracks/*.json), RaceRacing, PlayerRacing (the car model of every car), CarSpecRacing (one
                                  selectable car), PitAreaRacing / PitRacing (pit_racing.py: the pit on the track, each car's stop),
                                  RacerRacing (one entrant: car, race, driver, color), FieldRacing (grid, AI steps, car-vs-car
                                  bumps, standings), DriverRacing (AI → player inputs, pit plans), InputRacing (key events →
                                  actions, one key map each), InputRecorderRacing (F11), FlowRacing (screens and menu choices,
                                  cups, pause, options and volumes), SoundRacing (what should sound: events, loops, engines,
                                  song), ChampionshipLibraryRacing (loads and validates championships.json),
                                  ChampionshipRacing (one cup: grid drivers, points, ranking), DemoRacing (the AI race
                                  behind the menus)
src/retrogear/render/             ViewRender: one half of the split screen (its own RacingRender camera, CarRender, PitRender, HudRender)
                                  RacingRender: project_road → lerp_road → draw sky/backdrop/road/grass/lanes/kerbs (stribe_mod)
                                  → props and other cars merged by depth (TrafficRender)
                                  SkyRender (one color or a two-color gradient), BackdropRender, CarRender, HudRender,
                                  BitmapFontRender, PitRender (the pit stop from above),
                                  MenuRender (the screens outside the race, the ending and the pause), ChampionshipRender (CUP,
                                  CUP TRACKS, STANDINGS, WINNER, ALL CUPS), TitleRender (title and menu background:
                                  DemoRacing at sunset, logo, START / OPTIONS / QUIT plates),
                                  SoundRender (plays what SoundRacing asks for: channels, volumes, fades, the song)
src/retrogear/utils/              ColorPalette (RGB constants), MathTools (static math helpers), CaptureTools (size-capped PNGs)
tracks/                           track files (<id>.json, schema version 1), by stage: green_hills, red_dunes (pit), five
                                  groups in the order mesa, coast, night, harbor (pit):
                                  3-6 mesa_flats, palm_coast, night_avenue, harbor_loop;
                                  7-10 cactus_bend, coral_bay, neon_mile, dockside;
                                  11-14 dry_creek, lagoon_pass, midnight_row, crane_yard;
                                  15-18 rust_canyon, sunset_shore, moonlit_coast, anchor_point;
                                  19-22 thunder_mesa, palm_heights, blackout, lighthouse;
                                  then 23-25 clover_vale, salt_basin, rolling_surf;
                                  cups championships.json, prop catalog props.json, tutorial README.md
.claude/scripts/                  capture_frames.py (headless capture driver), capture_scripts/*.txt (input scripts;
                                  each <track_id>/ subfolder runs with --track <track_id>),
                                  highlight_gif.py (best race moments as GIF or MP4), render_audio.py (songs and effects)
.claude/plans/                    project plans, one .md per plan, each in its final approved version;
                                  track/<id>.md for the plans of tracks
.claude/reference/                study of the reference game's tracks (top_gear_usa.md)
.claude/skills/                   pixel-art (art workflow), new-track (/new-track: a new track with the user, check_track.py),
                                  update-docs (/update-docs: CLAUDE.md, README.md, docs/, changelog.txt),
                                  preview (/preview: new README gif from a race),
                                  commit (/commit: small commits in the project format, never pushes),
                                  pull-request (/pull-request: pull request title and description)
docs/                             the details behind the README, one page per subject: how_to_play.md, assets.md,
                                  development.md, new_track.md (see "Documentation")
changelog.txt                     dated log of changes, newest first (new dates and entries go on top)
assets/<category>/                PNG exports by category (car, drivers, effects, hud, props, landscapes)
assets/<category>/raw/            editable sources (.pxo / .pvx), same name as the PNG
assets/music/, assets/sounds/     songs (.ogg) and effects (.wav), with their .json sources in raw/
preview/                          README gif (preview.gif, replaced by /preview and /update-docs), and the preview museum: README.md
                                  (page), history/ (past gifs) and history/thumbs/ (light copies shown in the main README);
                                  entries are added only when the user asks
```
- **Import order is critical.** `main.py` registers `'env'`, `'logging'`, `'assets'` and `'sounds'` in the `LocatorManager` **before** it imports the engine, because the domain modules read the locator at import time. For example, `SettingsRacing.MAX_VISIBLE_SLICE_Z` uses `env.RENDER_HEIGHT`, the renderers read `'assets'`, and the sound modules read `'sounds'`. A new module must never be imported before that registration.
- **Each view's camera follows its car.** `RetroGearEngine.follow_camera()` calls `ViewRender.follow()` for both views, which puts the camera `CAR_Z_OFFSET` slices behind the followed car, offset by its lane `x` (-1 left road edge, +1 right road edge) against the eased view width. The followed car stays fixed at the bottom center of its view. The camera leaves its car twice (`ViewRender.free_camera`), and the car is then drawn as traffic: it flies in from `INTRO_DISTANCE` slices behind during the first `INTRO_TIME` seconds of the countdown, and it stops just past the gantry at the finish (`ViewRender.park`), while a `DriverRacing` drives the finished human's car on (`RetroGearEngine.cooldown_drivers`).
- **World scale comes from the car.** `SettingsRacing` derives `CAR_Z_OFFSET`, `PROP_WORLD_SCALE` and the hit widths from the car's screen size and the projection, so props match the car's pixel density at its depth. `CAR_PERSPECTIVE` keeps its phase 1 value (92/105), so the 112-row views changed neither the world scale nor the physics; `CAMERA_HEIGHT` and `ELEVATION_SCALE` fit the projection to a view.
- **Frame order, per view:** road, far props and cars, then the view's own car, then near props and cars (or, while its car is in the pit, `PitRender`'s view from above instead), then the HUD. The engine then draws the 1-px divider, a lone player's own result after `FINISH_HOLD` (with 2 players, a `PRESS ENTER` prompt once both have ended) and the pause menu or the fade of the ending over the full canvas. Outside a race, `MenuRender` draws the whole canvas over `TitleRender`'s scene.

## Code conventions (follow the predominant pattern)
- **Files and classes:**
  - Files are `snake_case` named `<concept>_<domain>.py`, and the class is `<Concept><Domain>`. Examples: `track_racing.py` → `TrackRacing`, `*_manager.py` → `*Manager`, `*_render.py` → `*Render`.
  - Interfaces take an `I` prefix.
  - Classes are declared as `class Name():` with empty parentheses.
- **Constants:** UPPER_CASE class attributes:
  - tuning in `SettingsRacing` (or a new `Settings<Domain>`)
  - colors in `ColorPalette` (track files override the sky, grass, road, kerb and lane colors)
  - prop types (`scale`, `solid`) in `tracks/props.json`
  - environment config in `EnvManager` + `.env.example`
- **Math helpers:** go in `MathTools` as `@staticmethod`, not as ad-hoc inline helpers.
- **Module header** for domain modules in `src/retrogear` that need env or logging:
  ```python
  from src.manager.locator_manager import LocatorManager

  locator = LocatorManager()

  # getting configuration manager
  env = locator.get_locator('env')

  # getting logging manager
  logging = locator.get_locator('logging')
  ```
- **Imports:** absolute (`from src.retrogear...`).
- **Methods:** small and single-purpose. Split rendering into `render_<thing>` methods.
- **Arguments:** prefer keyword arguments in calls that have many parameters.
- **Renderers and systems** implement `IEngine` (`event`, `update(delta_time)`, `render(screen)`), and the engine delegates to them.
- **Data objects** use read-only `@property` (`RoadRacing`) or plain attributes. Use `@classmethod` constructors for derived instances (`from_parent`, `avarage`, `join`).
- **Type hints** are partial. Add them to new signatures without enforcing them elsewhere.
- **Docstrings and comments:**
  - Docstrings are short, in English, with an indented body (`'''` or `"""`).
  - Comments are short and in English. The history shows a deliberate move of comments from Portuguese to English.
- **Errors:** keep handling minimal and defensive, like the existing code:
  - defaults in `get_env`
  - guard clauses (`if x is None: return`)
  - divide-by-zero guards
  - no try/except in `src/retrogear`
- **Logging:** `logging.info(f"...")` through the locator logger. Never use `print`.
- **Commits** (only when asked): a single subject line ` - <short description>`, mostly Portuguese and lowercase, with no body and no trailer (no `Co-Authored-By`). Keep commits small and focused. The `commit` skill (`/commit`), which only the user starts, groups the work into such commits.

## Implementation rules
- Extend the existing architecture. Do not introduce new frameworks, patterns or folders without a reason, and **add no dependencies without asking**.
- Do not refactor, rename or "fix" unrelated code. Known quirks are intentional or pending, so leave them unless asked:
  - **Misspelled names:**
    - `LOGGEING_CONFIG_JSON` is an `.env` key, so renaming it breaks configs.
    - `glass_color_*` (meaning grass), `stribe`, `avarage`, `factor_tupla` and `elevator_accumulator`.
  - **`MathTools.clamp` is defined twice.** The second definition breaks `smoothstep` and `smootherstep`, which are unused. Use `MathTools.clamp_range(value, min, max)` for a 3-argument clamp.
  - **`MathTools` methods without `@staticmethod`:** `ceil`, `discrete_lerp_float` and `factor_tupla`.
  - **Mutable default arguments** in `SegmentRacing` and `SegmentObjectsRacing`.
  - **Repeated work per frame:** `run()` and `render()` both fill the window, draw the FPS text and flip.
  - **Leftover config:** `uvicorn.access` in `LoggingManager`.
  - **Caption mismatch:** `.env.example` and the `EnvManager` default set CAPTION="RetroGame - Engine" (Game, not Gear), but the project name is RetroGear.
  - **Unused code:** `objects` parameters, `avarage`/`join` helpers.
- If you touch a quirk, mention it and ask first.
- Render with nearest-neighbor only. When sprites get loaded, use `pygame.transform.scale` and never `smoothscale`.
- Keep the scanline approach. New road features go through `SegmentRacing` factors, `SegmentColorsRacing` and `SettingsRacing`, and reach the tracks as keys of the track format.
- Track distances are slices (subsegments). `SegmentRacing.racing_length` is slices / `DISTANCE_PER_LENGTH` and may be fractional; count a segment's slices with `TrackRacing.segment_slices`.

## Assets and visual identity
- **Before any art task, use the `pixel-art` skill** (`.claude/skills/pixel-art/`). It holds the measured style reference.
- Summary:
  - Small palettes: 3–8 colors per prop.
  - Binary alpha, no anti-aliasing against transparency.
  - Flat 2–3 tone shading.
  - Checker dithering for transitions, noise for organic texture.
  - Dark outline on hard props, none or selective on organic props.
  - Existing canvases:
    - props: 32×32 (small ground props), 64×128 (tall props, `street_lamp`), 48×128 `tower_model_1`, 64×48 `billboard`, 48×32 `bush_model_1`, 32×24 `road_block`, 24×24 `tumbleweed`, 16×24 `hydrant`, 36×42 (`sign`, `sign_warning`, `sign_pit`), 24×58 `barrel_stack`, 64×64 `gantry_start` (the left half, mirrored in code)
    - landscapes: 1024×64, mirror-tiled (their `.pvx` holds 2 frames of 512×64, because Pivxel stops at 512)
    - car: 128×72 (`car_straight`, `car_left_light`, `car_brake_lights` and their color variants) and 128×16 (`car_shadow`, `car_shadow_left`), drawn at half size (`CAR_SCREEN_SCALE`) for the followed car and scaled by perspective for the others
    - effects: 24×24 (`nitro_flame_<n>`, `spark_<n>`) and 32×24 (`tire_smoke_<n>`), drawn at half size. They are numbered files loaded with `AssetManager.get_sequence`, not sprite sheets
    - pit stop seen from above, at 1×: `car_top` 64×32 (facing right, with color variants), `pit_pump` 24×32, `pit_crew_<n>` 16×24 (2 numbered frames, `get_sequence`)
    - HUD, at 1×: sheets with 48×24 frames (`tacho_sprite`) and 8×40 frames (`fuel_gauge_sprite`), fonts `font_main` 128×24 and `font_speed` 80×14, small pieces from 8×8 (`nitro_icon`, `menu_cursor`) and 16×16 (`trophy_icon`) to 40×32 (`minimap_frame`), and `title_logo` 206×44
    - drivers, at 1×: 96×112 `driver_win_<n>` (2 numbered frames, red, with color variants)
  - New canvases can take any size that fits the content, but **width and height must be even (multiples of 2)**.
- **Naming:** snake_case. Plants and buildings mostly use `<object>_model_<n>` (`tree_model_1`, `palm_model_1`, `tower_model_1`), single objects a bare name (`sign`, `stone`, `road_block`; also `cactus`), and landscapes use `landscape_<n>`. Ask which form to use when it is unclear. Car color variants are separate files with a color suffix, `<frame>_<color>` (`car_straight_blue`, `car_brake_lights_purple`, `car_top_silver`, `driver_win_1_blue`); `CarRender` falls back to the color's straight frame, then to the red one.
- **Folders:** assets are grouped by category, and each category has its own `raw/` folder:
  - `car/`, `drivers/`, `effects/`, `hud/`, `props/` and `landscapes/`.
  - A new asset goes in the category that fits it. When nothing fits, create a new category folder with its own `raw/`.
  - **Names are unique across categories.** `AssetManager` indexes every PNG under `assets/` (outside `raw/`) by file name, and the code loads it by that bare name (`'cone'`, `'tacho_sprite'`). Moving a PNG to another category needs no code change, but two PNGs with the same name would clash.
- Each `assets/<category>/<name>.png` has a matching source with the same name in `assets/<category>/raw/`:
  - `<name>.pxo` from Pixelorama, or `<name>.pvx` from Pivxel. Both formats coexist.
  - Export the PNG to the parent folder of `raw/`.
  - `cactus`, `grass_model_1` and `tree_model_1` have both. Their PNG matches the `.pvx`, and the `.pxo` holds the earlier drawing, so do not export from that `.pxo`: it would bring back the old image.
  - Assets with several states of one object (gauge levels, animation frames) are one horizontal sprite sheet named `<name>_sprite.png` (`tacho_sprite`, `fuel_gauge_sprite`), split in code. See the `pixel-art` skill.
- **Audio:** `assets/music/` and `assets/sounds/` follow the same rule, with a `.json` source in `raw/` and the export from `render_audio.py` in the parent folder. A race song is named after its track, a jingle `jingle_<name>`, an engine `engine_<color>`. Change the source and render it again, never the export.
- List new images in the galleries of `docs/assets.md`.
- If the `pivxel` MCP tools are missing from the session, ask the user to open the Pivxel app and enable the server in `/mcp`. Do not silently switch to another method.
- **Never modify or overwrite existing assets** unless explicitly asked.

## Restrictions
- Do not read or edit git-ignored files (`.env`, `.venv/`, `__pycache__/`).
- Do not delete files. Do not change `.gitignore`.
- Do not invent run or test commands. Only the commands listed above exist.
