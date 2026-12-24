# RetroGear - Engine

### Preview
![My GIF](preview/preview.gif)

### Pixel Art Assets
This project includes the following pixel art assets:

- `assets/*.png` — final image used in the game.
- `assets/raw/*.pxo` — editable RAW file for Pixelorama

#### Objects Pixel Art Gallery


![Sign Pixel Art](assets/sign.png)
![Stone Pixel Art](assets/stone.png)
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

- Recommended software: Pixelorama v1.1.10
- Editable RAW files are available in `assets/raw/*.pxo`
- Edit the `.pxo` files directly with Pixelorama and export the final images (`.png`) to the parent folder of `raw` (`assets`)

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