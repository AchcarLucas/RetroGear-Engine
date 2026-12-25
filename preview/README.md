# Preview museum

How RetroGear - Engine looked over time: every GIF that has been at the top of the [main README](../README.md), newest first.

### 4. Opponents, split screen and nitro

2026-12-25 · commit [`4276f55`](https://github.com/AchcarLucas/RetroGear-Engine/commit/4276f55)

- 19 AI cars on the track, with overtakes and the race position on screen
- Always-on split screen: the player on top, the purple rival below
- First GIF made by a script (`highlight_gif.py`), with no screen recording

![Opponents, split screen and nitro](history/04_overtakes_nitro.gif)

### 3. Wider road

2026-12-24 · commit [`9ac2c13`](https://github.com/AchcarLucas/RetroGear-Engine/commit/9ac2c13)

- A wider road with lanes of equal width, and a lower camera
- Tracks now come from JSON files

![Wider road](history/03_wider_road.gif)

### 2. Phase 1: the first playable race

2026-12-24 · commit [`c226b90`](https://github.com/AchcarLucas/RetroGear-Engine/commit/c226b90)

- The player's car, with nitro, fuel and an automatic gearbox
- The HUD: minimap, lap timer, tachometer, speed and fuel gauge
- Green hills on the horizon, trees and curve signs by the road

![Phase 1: the first playable race](history/02_phase_1.gif)

### 1. The first preview

2026-05-30 · commit [`4b7cf82`](https://github.com/AchcarLucas/RetroGear-Engine/commit/4b7cf82)

- Only the road: curves, hills, lane lines and kerbs, drawn line by line
- No car, no HUD and no scenery yet

![The first preview](history/01_first_preview.gif)

*This GIF has about 21 MB, so it can take a while to load.*

### Adding an entry

Entries are added by hand, when a new preview is worth keeping:

1. Copy `preview/preview.gif` to `preview/history/<nn>_<name>.gif`, with the next number.
2. Add a section at the top of this page: title, date, commit, what was new and the GIF.
3. Make a light copy (256×224, about 4 seconds) with the same name in `preview/history/thumbs/`, and add a column with it to "How it evolved" in the main README:

```
ffmpeg -ss 2 -t 4 -i preview/history/<file>.gif -filter_complex "scale=256:224:flags=neighbor,fps=10,split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=none" preview/history/thumbs/<file>.gif
```
