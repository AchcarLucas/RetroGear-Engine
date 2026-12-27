# RetroGear - Engine

A pseudo-3D racing game and engine in the style of the 16-bit era, written in Python with pygame. The road is drawn line by line, and all the art, music and sound is original.

![A tour of RetroGear: the menus, 11 tracks, a pit stop and the podium](preview/showcase.gif)

- **1 or 2 players** on a split screen, against up to 19 other cars
- **7 cups and 25 tracks:** deserts, coasts, harbors and cities at night
- **4 cars**, automatic or manual gearbox, nitro, fuel and pit stops
- **A song for every track**, all made from text files by a script of the project
- **Tracks are JSON files:** build your own without touching the code

### Getting started

You need Python 3. From the root of the repository:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python3 -m src.main
```

Window size, volumes and the other options are in `.env`: see [Settings](docs/how_to_play.md#settings).

### Controls

| Action | 1 player | 2 players: top (P1) | 2 players: bottom (P2) |
|---|---|---|---|
| Accelerate | ↑ / W | W | ↑ |
| Brake | ↓ / S | S | ↓ |
| Steer | ← → / A D | A D | ← → |
| Nitro (3 per race) | Space | Space | Right Ctrl / M |
| Gear down / up (manual gearbox) | Q / E | Q / E | , / . |

In the menus: arrows or WASD, Enter to confirm, Esc to go back. Esc also pauses the race, and F9 turns the sound off and on. [All the keys](docs/how_to_play.md#controls)

### How a cup works

Pick a cup and race its tracks in order: four of them, or a single one in the Solo Cup. Finish every race in the top 5 without running out of fuel, and the cup in the top 3 on points, to go on to the next one.

| Cup | Tracks (in the cups of four, the last one has a pit stop) |
|---|---|
| Dawn | Clover Vale, Green Hills, Salt Basin, Red Dunes |
| Compass | Mesa Flats, Palm Coast, Night Avenue, Harbor Loop |
| Neon | Cactus Bend, Coral Bay, Neon Mile, Dockside |
| Iron | Dry Creek, Lagoon Pass, Midnight Row, Crane Yard |
| Sunset | Rust Canyon, Sunset Shore, Moonlit Coast, Anchor Point |
| Storm | Thunder Mesa, Palm Heights, Blackout, Lighthouse |
| Solo | Rolling Surf |

### Make your own track

- **By hand:** follow the [track tutorial](tracks/README.md), from a first straight road to songs and cups.
- **With Claude Code:** type `/new-track` and describe the track you want. [How it works](docs/new_track.md)

### Documentation

| Page | Read it for |
|---|---|
| [How to play](docs/how_to_play.md) | Rules, points, every track, the cars, pit stops, all the keys and the settings |
| [Track tutorial](tracks/README.md) | The JSON format of tracks, props, songs and cups |
| [New track with Claude Code](docs/new_track.md) | How to ask for a track, and what happens next |
| [Art, music and sound](docs/assets.md) | The galleries, and how to edit an image or a song |
| [Development](docs/development.md) | Debug keys, running the game without a window, Claude Code commands and the project plans |
| [Preview museum](preview/README.md) | Every past GIF, and what was new in each version |
| [Changelog](changelog.txt) | What changed, by date |

### How it evolved

![A race in RetroGear](preview/preview.gif)

| 1. First preview | 2. Phase 1 | 3. Wider road | 4. Opponents and split screen | 5. Phase 2 | 6. New tracks and night | 7. Cups and sound |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| [![First preview](preview/history/thumbs/01_first_preview.gif)](preview/README.md) | [![Phase 1](preview/history/thumbs/02_phase_1.gif)](preview/README.md) | [![Wider road](preview/history/thumbs/03_wider_road.gif)](preview/README.md) | [![Opponents and split screen](preview/history/thumbs/04_overtakes_nitro.gif)](preview/README.md) | [![Phase 2](preview/history/thumbs/05_red_dunes.gif)](preview/README.md) | [![New tracks and night](preview/history/thumbs/06_night_avenue.gif)](preview/README.md) | [![Cups and sound](preview/history/thumbs/07_cups_and_sound.gif)](preview/README.md) |
| 2026-05-30 | 2026-12-24 | 2026-12-24 | 2026-12-25 | 2026-12-27 | 2026-12-27 | 2026-12-27 |

Click a picture to open the [preview museum](preview/README.md), with the full GIFs and what changed in each version.
