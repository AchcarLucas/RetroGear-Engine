# Art, music and sound

Every image, song and effect of the game, and how to change one. Back to the [main README](../README.md).

- [Pixel art](#pixel-art)
- [Galleries](#galleries)
- [Music and sound](#music-and-sound)

## Pixel art

- `assets/<category>/*.png`: the final image used in the game. The categories are `car`, `effects`, `hud`, `props`, `landscapes` and `drivers`.
- `assets/<category>/raw/*.pxo`: the editable file for Pixelorama.
- `assets/<category>/raw/*.pvx`: the editable file for Pivxel.

To edit an image:

- Recommended software: Pixelorama v1.1.10 (`.pxo`) or Pivxel (`.pvx`)
- Editable RAW files are available in the `raw/` folder of each category (`assets/<category>/raw/`), with the same name as the image they export
- Edit the RAW files directly with their editor and export the final images (`.png`) to the parent folder of `raw` (`assets/<category>`). A `.pxo` remembers its last export folder, so check it in Pixelorama before exporting
- The game finds images by file name, so every image name must be unique across categories
- `cactus`, `grass_model_1` and `tree_model_1` have both formats: the `.pvx` matches the current image, and the `.pxo` holds the earlier drawing
- Assets with several states (gauge levels, animation frames) are a single horizontal sprite sheet named `<name>_sprite.png`, split into frames in code. The effects and the driver of the winner screen use one numbered file per frame instead (`<name>_<n>.png`)

## Galleries

### Objects Pixel Art Gallery

![Sign Pixel Art](../assets/props/sign.png)
![Stone Pixel Art](../assets/props/stone.png)
![Cone Pixel Art](../assets/props/cone.png)
![Tree Model 1 Pixel Art](../assets/props/tree_model_1.png)
![Grass Model 1 Pixel Art](../assets/props/grass_model_1.png)
![Cactus Pixel Art](../assets/props/cactus.png)
![Car Straight Pixel Art](../assets/car/car_straight.png)
![Car Brake Lights Pixel Art](../assets/car/car_brake_lights.png)
![Car Left Light Pixel Art](../assets/car/car_left_light.png)
![Car Shadow Pixel Art](../assets/car/car_shadow.png)
![Car Shadow Left Pixel Art](../assets/car/car_shadow_left.png)
![Car Straight Blue Pixel Art](../assets/car/car_straight_blue.png)
![Car Brake Lights Blue Pixel Art](../assets/car/car_brake_lights_blue.png)
![Car Left Light Blue Pixel Art](../assets/car/car_left_light_blue.png)
![Car Straight Yellow Pixel Art](../assets/car/car_straight_yellow.png)
![Car Brake Lights Yellow Pixel Art](../assets/car/car_brake_lights_yellow.png)
![Car Left Light Yellow Pixel Art](../assets/car/car_left_light_yellow.png)
![Car Straight Silver Pixel Art](../assets/car/car_straight_silver.png)
![Car Brake Lights Silver Pixel Art](../assets/car/car_brake_lights_silver.png)
![Car Left Light Silver Pixel Art](../assets/car/car_left_light_silver.png)
![Car Straight Purple Pixel Art](../assets/car/car_straight_purple.png)
![Car Brake Lights Purple Pixel Art](../assets/car/car_brake_lights_purple.png)
![Car Left Light Purple Pixel Art](../assets/car/car_left_light_purple.png)
![Car Top Pixel Art](../assets/car/car_top.png)
![Car Top Blue Pixel Art](../assets/car/car_top_blue.png)
![Car Top Yellow Pixel Art](../assets/car/car_top_yellow.png)
![Car Top Silver Pixel Art](../assets/car/car_top_silver.png)
![Car Top Purple Pixel Art](../assets/car/car_top_purple.png)
![Sign Warning Pixel Art](../assets/props/sign_warning.png)
![Gantry Start Pixel Art](../assets/props/gantry_start.png)
![Sign Pit Pixel Art](../assets/props/sign_pit.png)
![Barrel Stack Pixel Art](../assets/props/barrel_stack.png)
![Pit Pump Pixel Art](../assets/props/pit_pump.png)
![Palm Model 1 Pixel Art](../assets/props/palm_model_1.png)
![Bush Model 1 Pixel Art](../assets/props/bush_model_1.png)
![Tumbleweed Pixel Art](../assets/props/tumbleweed.png)
![Street Lamp Pixel Art](../assets/props/street_lamp.png)
![Hydrant Pixel Art](../assets/props/hydrant.png)
![Billboard Pixel Art](../assets/props/billboard.png)
![Road Block Pixel Art](../assets/props/road_block.png)
![Tower Model 1 Pixel Art](../assets/props/tower_model_1.png)

### Effects Pixel Art Gallery

![Nitro Flame 1 Pixel Art](../assets/effects/nitro_flame_1.png)
![Nitro Flame 2 Pixel Art](../assets/effects/nitro_flame_2.png)
![Nitro Flame 3 Pixel Art](../assets/effects/nitro_flame_3.png)
![Spark 1 Pixel Art](../assets/effects/spark_1.png)
![Spark 2 Pixel Art](../assets/effects/spark_2.png)
![Spark 3 Pixel Art](../assets/effects/spark_3.png)
![Tire Smoke 1 Pixel Art](../assets/effects/tire_smoke_1.png)
![Tire Smoke 2 Pixel Art](../assets/effects/tire_smoke_2.png)
![Tire Smoke 3 Pixel Art](../assets/effects/tire_smoke_3.png)
![Pit Crew 1 Pixel Art](../assets/effects/pit_crew_1.png)
![Pit Crew 2 Pixel Art](../assets/effects/pit_crew_2.png)

### HUD Pixel Art Gallery

![Font Main Pixel Art](../assets/hud/font_main.png)
![Font Speed Pixel Art](../assets/hud/font_speed.png)
![Tacho Off Pixel Art](../assets/hud/tacho_off.png)
![Tacho On Pixel Art](../assets/hud/tacho_on.png)
![Fuel Gauge Off Pixel Art](../assets/hud/fuel_gauge_off.png)
![Fuel Gauge On Pixel Art](../assets/hud/fuel_gauge_on.png)
![Tacho Sprite Pixel Art](../assets/hud/tacho_sprite.png)
![Fuel Gauge Sprite Pixel Art](../assets/hud/fuel_gauge_sprite.png)
![Nitro Icon Pixel Art](../assets/hud/nitro_icon.png)
![Fuel Warning Pixel Art](../assets/hud/fuel_warning.png)
![Minimap Frame Pixel Art](../assets/hud/minimap_frame.png)
![Turn Arrow Pixel Art](../assets/hud/turn_arrow.png)
![Speech Bubble Pixel Art](../assets/hud/speech_bubble.png)
![Title Logo Pixel Art](../assets/hud/title_logo.png)
![Menu Cursor Pixel Art](../assets/hud/menu_cursor.png)
![Trophy Icon Pixel Art](../assets/hud/trophy_icon.png)

### Landscape Pixel Art Gallery

![Landscape Model 1 Pixel Art](../assets/landscapes/landscape_1.png)
![Landscape Model 2 Pixel Art](../assets/landscapes/landscape_2.png)
![Landscape Model 3 Pixel Art](../assets/landscapes/landscape_3.png)
![Landscape Model 4 Pixel Art](../assets/landscapes/landscape_4.png)
![Landscape Model 5 Pixel Art](../assets/landscapes/landscape_5.png)
![Landscape Model 6 Pixel Art](../assets/landscapes/landscape_6.png)

### Driver Pixel Art Gallery

![Driver Win 1 Pixel Art](../assets/drivers/driver_win_1.png)
![Driver Win 1 Blue Pixel Art](../assets/drivers/driver_win_1_blue.png)
![Driver Win 1 Yellow Pixel Art](../assets/drivers/driver_win_1_yellow.png)
![Driver Win 1 Silver Pixel Art](../assets/drivers/driver_win_1_silver.png)
![Driver Win 1 Purple Pixel Art](../assets/drivers/driver_win_1_purple.png)
![Driver Win 2 Pixel Art](../assets/drivers/driver_win_2.png)
![Driver Win 2 Blue Pixel Art](../assets/drivers/driver_win_2_blue.png)
![Driver Win 2 Yellow Pixel Art](../assets/drivers/driver_win_2_yellow.png)
![Driver Win 2 Silver Pixel Art](../assets/drivers/driver_win_2_silver.png)
![Driver Win 2 Purple Pixel Art](../assets/drivers/driver_win_2_purple.png)

## Music and sound

Every song and effect is original and made by a script in this project, from a text file with its notes or its waves:

- `assets/music/*.ogg` — one looping song per track, named after the track, plus the music of the menus, the cup and the winner, and three short jingles
- `assets/sounds/*.wav` — the engines, the effects of the car, the race, the pit and the menus, and the background of each place (birds, wind, sea, night and storm)
- `assets/music/raw/*.json` and `assets/sounds/raw/*.json` — the editable source of each one, with the same name

After changing a source, render it again and check it (needs `ffmpeg` in the PATH; with no name, it does all of them):

```
python3 .claude/scripts/render_audio.py [name ...]
python3 .claude/scripts/render_audio.py --check [name ...]
```

How to write a song for your own track is in [`tracks/README.md`](../tracks/README.md#songs).
