# RetroGear - Engine

### Preview
![My GIF](preview/preview.gif)

### Pixel Art Assets
This project includes the following pixel art assets:

- `assets/*.png` — final image used in the game.
- `assets/raw/*.pxo` — editable RAW file for Pixelorama
- `assets/raw/*.pvx` — editable RAW file for Pivxel

#### Objects Pixel Art Gallery

![Sign Pixel Art](assets/sign.png)
![Stone Pixel Art](assets/stone.png)
![Cone Pixel Art](assets/cone.png)
![Tree Model 1 Pixel Art](assets/tree_model_1.png)
![Grass Model 1 Pixel Art](assets/grass_model_1.png)
![Cactus Pixel Art](assets/cactus.png)
![Car Straight Pixel Art](assets/car_straight.png)
![Car Brake Lights Pixel Art](assets/car_brake_lights.png)
![Car Shadow Pixel Art](assets/car_shadow.png)
![Sign Warning Pixel Art](assets/sign_warning.png)
![Gantry Start Pixel Art](assets/gantry_start.png)

#### Effects Pixel Art Gallery

![Nitro Flame 1 Pixel Art](assets/nitro_flame_1.png)
![Nitro Flame 2 Pixel Art](assets/nitro_flame_2.png)
![Nitro Flame 3 Pixel Art](assets/nitro_flame_3.png)
![Spark 1 Pixel Art](assets/spark_1.png)
![Spark 2 Pixel Art](assets/spark_2.png)
![Spark 3 Pixel Art](assets/spark_3.png)
![Tire Smoke 1 Pixel Art](assets/tire_smoke_1.png)
![Tire Smoke 2 Pixel Art](assets/tire_smoke_2.png)
![Tire Smoke 3 Pixel Art](assets/tire_smoke_3.png)

#### HUD Pixel Art Gallery

![Font Main Pixel Art](assets/font_main.png)
![Font Speed Pixel Art](assets/font_speed.png)
![Tacho Off Pixel Art](assets/tacho_off.png)
![Tacho On Pixel Art](assets/tacho_on.png)
![Fuel Gauge Off Pixel Art](assets/fuel_gauge_off.png)
![Fuel Gauge On Pixel Art](assets/fuel_gauge_on.png)
![Tacho Sprite Pixel Art](assets/tacho_sprite.png)
![Fuel Gauge Sprite Pixel Art](assets/fuel_gauge_sprite.png)
![Nitro Icon Pixel Art](assets/nitro_icon.png)
![Fuel Warning Pixel Art](assets/fuel_warning.png)
![Minimap Frame Pixel Art](assets/minimap_frame.png)
![Turn Arrow Pixel Art](assets/turn_arrow.png)
![Speech Bubble Pixel Art](assets/speech_bubble.png)

#### Landscape Pixel Art Gallery

![Landscape Model 1 Pixel Art](assets/landscape_1.png)
![Landscape Model 2 Pixel Art](assets/landscape_2.png)

- Recommended software: Pixelorama v1.1.10 (`.pxo`) or Pivxel (`.pvx`)
- Editable RAW files are available in `assets/raw/`, with the same name as the image they export
- Edit the RAW files directly with their editor and export the final images (`.png`) to the parent folder of `raw` (`assets`)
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

The game draws at 256×224 (`RENDER_WIDTH` × `RENDER_HEIGHT`) and scales it by a whole number to fit the window (`SCREEN_WIDTH` × `SCREEN_HEIGHT`), both set in `.env`.

### Controls

| Key | Action |
|---|---|
| ↑ / W | Accelerate |
| ↓ / S | Brake |
| ← → / A D | Steer |
| Space | Nitro (3 per race) |
| Enter | Restart the race |
| Esc | Quit |

Phase 1 is a 3-lap time trial: curves push the car to the outside, the grass slows it down, and cones and stones on the road cost a lot of speed. An empty tank ends the race.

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

The same command runs the input scripts in `.claude/scripts/capture_scripts/`, one per feature (pass a file or the whole folder). It saves contact sheets of the captured frames and the game state, and exits with 1 when a check fails. The script format is described at the top of `capture_frames.py`.

### Plans and changelog

The project's plans are in `.claude/plans/`, one file per plan, each in its final approved version (earlier drafts are not kept):

- `initial_setup.md` — the initial request (in Portuguese) to analyse the project and set up Claude Code (`CLAUDE.md` and the pixel-art skill), moved here from `.claude/plan.md`
- `claude_code_setup.md` — the approved plan for that setup: `CLAUDE.md`, the pixel-art skill and its references, and the sprite checker script
- `phase_1_sprites.md` — the sprites phase 1 still lacked (car turn frames, start gantry, warning sign, car shadow), and the decision to draw the car at half size in the game
- `phase_1.md` — the phase 1 code plan: the playable time trial, the capture tool, input scripts, record and replay

`changelog.txt` at the repo root is a dated log of changes. In Claude Code, `/update-docs` refreshes `CLAUDE.md`, `README.md` and `changelog.txt` from the changes made since the last changelog entry.
