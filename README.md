# RetroGear - Engine

### Preview
![My GIF](preview/preview.gif)

#### How it evolved

| 1. First preview | 2. Phase 1 | 3. Wider road | 4. Opponents and split screen |
| :---: | :---: | :---: | :---: |
| [![First preview](preview/history/thumbs/01_first_preview.gif)](preview/README.md) | [![Phase 1](preview/history/thumbs/02_phase_1.gif)](preview/README.md) | [![Wider road](preview/history/thumbs/03_wider_road.gif)](preview/README.md) | [![Opponents and split screen](preview/history/thumbs/04_overtakes_nitro.gif)](preview/README.md) |
| 2026-05-30 | 2026-12-24 | 2026-12-24 | 2026-12-25 |

Click a picture to open the [preview museum](preview/README.md), with the full GIFs and what changed in each version.

### Pixel Art Assets
This project includes the following pixel art assets:

- `assets/<category>/*.png` — final image used in the game. The categories are `car`, `effects`, `hud`, `props` and `landscapes`.
- `assets/<category>/raw/*.pxo` — editable RAW file for Pixelorama
- `assets/<category>/raw/*.pvx` — editable RAW file for Pivxel

#### Objects Pixel Art Gallery

![Sign Pixel Art](assets/props/sign.png)
![Stone Pixel Art](assets/props/stone.png)
![Cone Pixel Art](assets/props/cone.png)
![Tree Model 1 Pixel Art](assets/props/tree_model_1.png)
![Grass Model 1 Pixel Art](assets/props/grass_model_1.png)
![Cactus Pixel Art](assets/props/cactus.png)
![Car Straight Pixel Art](assets/car/car_straight.png)
![Car Brake Lights Pixel Art](assets/car/car_brake_lights.png)
![Car Left Light Pixel Art](assets/car/car_left_light.png)
![Car Shadow Pixel Art](assets/car/car_shadow.png)
![Car Shadow Left Pixel Art](assets/car/car_shadow_left.png)
![Car Straight Blue Pixel Art](assets/car/car_straight_blue.png)
![Car Brake Lights Blue Pixel Art](assets/car/car_brake_lights_blue.png)
![Car Left Light Blue Pixel Art](assets/car/car_left_light_blue.png)
![Car Straight Yellow Pixel Art](assets/car/car_straight_yellow.png)
![Car Brake Lights Yellow Pixel Art](assets/car/car_brake_lights_yellow.png)
![Car Left Light Yellow Pixel Art](assets/car/car_left_light_yellow.png)
![Car Straight Silver Pixel Art](assets/car/car_straight_silver.png)
![Car Brake Lights Silver Pixel Art](assets/car/car_brake_lights_silver.png)
![Car Left Light Silver Pixel Art](assets/car/car_left_light_silver.png)
![Car Straight Purple Pixel Art](assets/car/car_straight_purple.png)
![Car Brake Lights Purple Pixel Art](assets/car/car_brake_lights_purple.png)
![Car Left Light Purple Pixel Art](assets/car/car_left_light_purple.png)
![Sign Warning Pixel Art](assets/props/sign_warning.png)
![Gantry Start Pixel Art](assets/props/gantry_start.png)

#### Effects Pixel Art Gallery

![Nitro Flame 1 Pixel Art](assets/effects/nitro_flame_1.png)
![Nitro Flame 2 Pixel Art](assets/effects/nitro_flame_2.png)
![Nitro Flame 3 Pixel Art](assets/effects/nitro_flame_3.png)
![Spark 1 Pixel Art](assets/effects/spark_1.png)
![Spark 2 Pixel Art](assets/effects/spark_2.png)
![Spark 3 Pixel Art](assets/effects/spark_3.png)
![Tire Smoke 1 Pixel Art](assets/effects/tire_smoke_1.png)
![Tire Smoke 2 Pixel Art](assets/effects/tire_smoke_2.png)
![Tire Smoke 3 Pixel Art](assets/effects/tire_smoke_3.png)

#### HUD Pixel Art Gallery

![Font Main Pixel Art](assets/hud/font_main.png)
![Font Speed Pixel Art](assets/hud/font_speed.png)
![Tacho Off Pixel Art](assets/hud/tacho_off.png)
![Tacho On Pixel Art](assets/hud/tacho_on.png)
![Fuel Gauge Off Pixel Art](assets/hud/fuel_gauge_off.png)
![Fuel Gauge On Pixel Art](assets/hud/fuel_gauge_on.png)
![Tacho Sprite Pixel Art](assets/hud/tacho_sprite.png)
![Fuel Gauge Sprite Pixel Art](assets/hud/fuel_gauge_sprite.png)
![Nitro Icon Pixel Art](assets/hud/nitro_icon.png)
![Fuel Warning Pixel Art](assets/hud/fuel_warning.png)
![Minimap Frame Pixel Art](assets/hud/minimap_frame.png)
![Turn Arrow Pixel Art](assets/hud/turn_arrow.png)
![Speech Bubble Pixel Art](assets/hud/speech_bubble.png)

#### Landscape Pixel Art Gallery

![Landscape Model 1 Pixel Art](assets/landscapes/landscape_1.png)
![Landscape Model 2 Pixel Art](assets/landscapes/landscape_2.png)

- Recommended software: Pixelorama v1.1.10 (`.pxo`) or Pivxel (`.pvx`)
- Editable RAW files are available in the `raw/` folder of each category (`assets/<category>/raw/`), with the same name as the image they export
- Edit the RAW files directly with their editor and export the final images (`.png`) to the parent folder of `raw` (`assets/<category>`). A `.pxo` remembers its last export folder, so check it in Pixelorama before exporting
- The game finds images by file name, so every image name must be unique across categories
- `cactus`, `grass_model_1` and `tree_model_1` have both formats: the `.pvx` matches the current image, and the `.pxo` holds the earlier drawing
- Assets with several states (gauge levels, animation frames) are a single horizontal sprite sheet named `<name>_sprite.png`, split into frames in code

### Configuration and Installation

1) Create the venv

```
python3 -m venv .venv
```

2) Activate the venv

```
source .venv/bin/activate
```

3) Install requirements

```
pip install -r requirements.txt
```

4) Copy example settings

```
cp .env.example .env
```

### Run RetroGear - Engine

```
python3 -m src.main
```

or
```
.venv/bin/python3 -m src.main
```

The game draws at 256×224 (`RENDER_WIDTH` × `RENDER_HEIGHT`) and scales it by a whole number to fit the window (`SCREEN_WIDTH` × `SCREEN_HEIGHT`), both set in `.env`. The picture is always split in two 256×112 halves, each with its own HUD: the top half follows your car and the bottom half follows your rival.

The track comes from `TRACK` in `.env`: a track id from the `tracks/` folder (default `green_hills`, the file `tracks/green_hills.json`) or the path to a `.json` file. Tracks are plain JSON files, so you can build your own without touching the code: see the tutorial in [`tracks/README.md`](tracks/README.md). If a track file has mistakes, the game lists every problem in the terminal and does not start the race.

### Controls

| Key | Action |
|---|---|
| ↑ / W | Accelerate |
| ↓ / S | Brake |
| ← → / A D | Steer |
| Space | Nitro (3 per race) |
| Enter | Restart the race |
| Esc | Quit |

You race 19 other cars (each track file sets its laps, 3 on Green Hills): 18 bots and your rival, the purple car. You start 20th, on the back row beside the rival, and your position shows at the bottom right of your half. Curves push the car to the outside, the grass slows it down, and cones and stones on the road cost a lot of speed. Running into a car from behind slows you down, and side contacts push both cars apart. An empty tank ends the race.

### Debug tools (`DEBUG_MODE=true`)

Debug mode is on in `.env.example`.

| Key | Action |
|---|---|
| F12 | Save a screenshot of the 256×224 image to `CAPTURE_DIR` |
| F11 | Start recording your inputs (restarts the race), press again to save `record_<date>_<time>.txt` to `CAPTURE_DIR` |

`CAPTURE_DIR` defaults to the system temp folder (`retrogear_captures`). A recording can be replayed without a window:

```
python3 .claude/scripts/capture_frames.py <record_file.txt> --out <folder outside the repo>
```

The same command runs the input scripts in `.claude/scripts/capture_scripts/`, one per feature (pass a file or the whole folder). It saves contact sheets of the captured frames and the game state, and exits with 1 when a check fails. Scripts can also keep fewer bots, place the rival, or let an AI driver take your car (`set traffic`, `set rival_gap`, `set autopilot`). The script format is described at the top of `capture_frames.py`.

To check a track without playing it, `--track` picks the track and `--tour` captures the start of every segment:

```
python3 .claude/scripts/capture_frames.py --track <id | file.json> --tour --out <folder outside the repo>
```

To save the best moments of a race (overtakes, nitro, curves) as a GIF or MP4, also without a window:

```
python3 .claude/scripts/highlight_gif.py [record_file.txt] [--moments n] [--format gif|mp4|both]
```

The AI drives, unless you pass an F11 recording. The files go to `retrogear_captures` in the system temp folder (`--out` picks another folder, outside the repo). It needs `ffmpeg` in the PATH. The other options are described at the top of `highlight_gif.py`.

### Plans and changelog

The project's plans are in `.claude/plans/`, one file per plan, each in its final approved version (earlier drafts are not kept):

- `initial_setup.md` — the initial request (in Portuguese) to analyse the project and set up Claude Code (`CLAUDE.md` and the pixel-art skill), moved here from `.claude/plan.md`
- `claude_code_setup.md` — the approved plan for that setup: `CLAUDE.md`, the pixel-art skill and its references, and the sprite checker script
- `phase_1_sprites.md` — the sprites phase 1 still lacked (car turn frames, start gantry, warning sign, car shadow), and the decision to draw the car at half size in the game
- `phase_1.md` — the phase 1 code plan: the playable time trial, the capture tool, input scripts, record and replay
- `assets_and_track_files.md` — assets sorted into category folders, and tracks loaded from JSON files in `tracks/` (format, prop catalog, validation, tutorial)
- `opponents_split_screen.md` — the race against 19 AI cars (18 bots and a rival), the always-on split screen (you on top, the rival below), car-vs-car bumps, the position readout and the colored car sprites
- `preview_museum.md` — the page in `preview/` that keeps every past README GIF, with the date and commit of each one
- `car_turn_sprite.md` — the turning car sprite (`car_left_light`, mirrored for the right) in the five car colors, and the nitro flames placed on it

`changelog.txt` at the repo root is a dated log of changes. In Claude Code, `/update-docs` refreshes `CLAUDE.md`, `README.md` and `changelog.txt` from the changes made since the last changelog entry (and the GIF at the top of this page when the game changed), `/commit` splits the current work into small commits in the project's message format (it never pushes), `/pull-request` writes the title and description of a pull request for you to paste into GitHub (it never creates it), and `/preview` replaces that GIF with the best moment of a race. They run only when you type them.
