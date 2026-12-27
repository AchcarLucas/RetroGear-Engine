# How to play

The rules, the cups, the cars and every key. Back to the [main README](../README.md).

- [Controls](#controls)
- [From the title to the podium](#from-the-title-to-the-podium)
- [Cups and tracks](#cups-and-tracks)
- [The race](#the-race)
- [Cars and gearbox](#cars-and-gearbox)
- [Fuel and pit stops](#fuel-and-pit-stops)
- [Settings](#settings)
- [Driving a single track](#driving-a-single-track)

## Controls

| Action | 1 player | 2 players: top (P1) | 2 players: bottom (P2) |
|---|---|---|---|
| Accelerate | ↑ / W | W | ↑ |
| Brake | ↓ / S | S | ↓ |
| Steer | ← → / A D | A D | ← → |
| Nitro (3 per race) | Space | Space | Right Ctrl / M |
| Gear down / up (manual gearbox) | Q / E | Q / E | , / . |

| Key | Action |
|---|---|
| Arrows / WASD | Move in the menus (on the car screen: left and right pick the car, up and down switch the gearbox) |
| Enter / Space | Confirm in the menus |
| Esc | Back in the menus, quit on the title, pause during a race (resume, options or quit the cup; with `START_SCREEN=race`: resume, restart, options or title). Between two races of a cup, the tracks screen asks before quitting |
| Enter / Space | Go on to the results once the race is over (with two players, once both are done) |
| Enter | With `START_SCREEN=race`: restart the race, until you go to the title |
| ← → | On the OPTIONS screen: change the volume |
| F9 | Sound off and on, at any time |

Closing the window always quits.

## From the title to the podium

The game opens on the title screen, with an AI race at sunset behind the menus. From there you pick 1 or 2 players, a car and a gearbox for each player, and then a cup. The cup screen shows one cup at a time, with the outlines of its tracks, their laps and which ones have a pit stop: the arrows change the cup, and after the last one comes the first again. The game then shows the tracks of the cup you picked, and you race them in order:

1. **Race.** When it is over, press Enter: the picture fades to black for up to about three seconds while the other cars finish.
2. **Results.** All 20 cars, with their times and the points they earned.
3. **Standings.** The points of the cup so far. Then the tracks come back, with the next race marked.
4. **Winner.** After the last race of the cup, the driver who won the cup lifts the trophy, and you go on to the next cup if you placed well enough. After the last cup, a final screen shows your place in each cup you played.

## Cups and tracks

- **Each race:** finish in the top 5, or you are disqualified and go back to the title. An empty tank disqualifies you too, and a race in a cup cannot be restarted.
- **Points:** the first ten get 20, 15, 12, 10, 8, 6, 4, 3, 2 and 1. A car that ran out of fuel gets none.
- **The cup:** finish in the top 3 on points to go on to the next cup. Points start from zero in every cup.
- **Two players:** each one scores alone, but you go on as a team, so it is enough if one of you qualifies.

You can start with any of the seven cups. Progress is not saved. There are 25 tracks, each in one cup. The first six cups have four races, and the last of the four has a pit stop. The Solo Cup is a single race with no pit stop, under the same rules.

| Cup | Race | Track | Laps | What to expect |
|---|---|---|---|---|
| Dawn | 1 | Clover Vale | 3 | Green farmland in the early morning, with soft hills: the easy opener |
| | 2 | Green Hills | 3 | Green hills, with trees by the road |
| | 3 | Salt Basin | 3 | A pale salt plain at dawn, with long sweeping lefts and a few stones on the road |
| | 4 | Red Dunes | 3 | A desert, with a pit stop |
| Compass | 1 | Mesa Flats | 5 | Dry plains, with a slalom between road blocks |
| | 2 | Palm Coast | 3 | A green coast with palms, and blind crests right before curves |
| | 3 | Night Avenue | 3 | A city at night, on a road that changes width, with a pool of light under every car |
| | 4 | Harbor Loop | 6 | A harbor city by day, with road blocks and a pit stop |
| Neon | 1 | Cactus Bend | 4 | Dry plains in the morning, with one very long bend between cacti |
| | 2 | Coral Bay | 3 | White sand and palms, flowing and almost flat: the easy one |
| | 3 | Neon Mile | 3 | A violet night, with a long seven-lane straight made for the nitro |
| | 4 | Dockside | 6 | Docks under a gray sky, with short straights, road blocks and a pit stop |
| Iron | 1 | Dry Creek | 5 | Orange plains, with dips through green creek beds and stones on the road |
| | 2 | Lagoon Pass | 3 | An early morning coast, where grass and sand take turns and the road changes width |
| | 3 | Midnight Row | 4 | A cold blue night, with ten curves on three narrow lanes |
| | 4 | Crane Yard | 5 | A container yard in a yellow haze, with dense fields of road blocks and a pit stop |
| Sunset | 1 | Rust Canyon | 4 | A red canyon at sunset, between rows of stones |
| | 2 | Sunset Shore | 3 | The coast at sunset, over long rolling hills |
| | 3 | Moonlit Coast | 3 | A palm coast at night |
| | 4 | Anchor Point | 5 | The harbor at dawn, with a crest on almost every straight and a pit stop |
| Storm | 1 | Thunder Mesa | 5 | Dark plains before a storm, with two slaloms and two very sharp lefts |
| | 2 | Palm Heights | 3 | Green heights, with three blind crests right before strong curves |
| | 3 | Blackout | 4 | The darkest night, with road blocks and a seven-lane stretch |
| | 4 | Lighthouse | 6 | The longest race: blind crests, road blocks and a pit stop |
| Solo | 1 | Rolling Surf | 5 | A harbor coast in a storm, with five waves in a row, each one higher than the last: an easy one, on five lanes with soft curves |

## The race

**The screen** is always split in two halves, each with its own HUD: the top half follows your car, and the bottom half follows your rival, or the second player in a two-player race.

**The other cars.** You race 19 of them: 18 bots and your rival, the purple car. They are the same drivers in every race of a cup, and the bots have names. You start 20th, on the back row beside the rival, and your position shows at the bottom right of your half. With two players, the second player takes the rival's place on the grid and in the bottom half.

**Driving:**

- Curves push the car to the outside, harder in sharp curves, and the rear tires smoke while a car turns into a strong curve.
- The grass slows the car down, and cones, stones and road blocks on the road cost a lot of speed.
- Running into a car from behind slows you down, and side contacts push both cars apart.
- A nitro pushes the car above its top speed, and the extra speed then fades slowly. You have 3 per race.
- An empty tank ends your race.

**What you see.** At the start, the camera flies in to the grid while each half shows whose it is. During the race, big messages in the middle of each half call out position changes, the laps left, low fuel and the pit, and the cars have short speech bubbles, for example when they hit something, fire a nitro or pass another car. At the finish, the camera stays at the line while your car drives on, and your final position blinks. With one player, your lap times follow a few seconds later.

**Sound.** Every track has its own song, which starts at GO. Without an audio device the game runs silent.

## Cars and gearbox

The four cars are the same body in four colors:

| Car | Color | Character |
|---|---|---|
| EMBER | red | balanced |
| TIDE | blue | the fastest, with the least grip and the highest fuel use |
| SOLAR | yellow | the best acceleration and grip |
| FROST | silver | the most economical |

You keep your car for the whole cup, two players cannot take the same one, and the bots and the rival drive the balanced one.

Each player also picks an automatic or a manual gearbox. With the manual one you shift with the gear keys, and the HUD shows `GEAR:n` instead of `AUTO:n`.

## Fuel and pit stops

Six tracks need a pit stop, because a full tank does not last the race: it runs out after about two thirds of it, or a little over two of the three laps on Red Dunes. One full refuel is enough. The other tracks have no pit, and one tank is enough.

- **Where:** on the main straight, where the road has 7 lanes. The pit lane is behind a line of barrels, with pit signs before it.
- **Which side:** left on Red Dunes, Dockside and Anchor Point; right on Harbor Loop, Crane Yard and Lighthouse. When you need to stop, `PIT` and an arrow show the side.
- **How:** drive behind the barrels, and the car brakes and stops in its box by itself, while your half of the screen shows the stop from above.
- **Leaving:** the tank fills while the race clock keeps running. Press accelerate again to leave (held down, the car leaves when the tank is full).

The AI cars plan their own stops.

## Settings

The game reads them from `.env` when it opens (`.env.example` has every key):

| Key | Meaning |
|---|---|
| `SCREEN_WIDTH`, `SCREEN_HEIGHT` | Size of the window. The game draws at 256×224 (`RENDER_WIDTH` × `RENDER_HEIGHT`) and scales it by a whole number to fit |
| `MUSIC_VOLUME`, `EFFECTS_VOLUME` | Volumes the game opens with, from 0 to 10. The OPTIONS screen, on the title and in the pause, changes them until the game closes |
| `START_SCREEN` | `title` (default) opens the menus, `race` goes straight into a race |
| `TRACK` | The track of `START_SCREEN=race` |
| `DEBUG_MODE`, `CAPTURE_DIR` | Screenshots and recordings: see [Development](development.md#debug-keys) |

## Driving a single track

To drive a track without a cup, set `START_SCREEN=race`. The game then skips the menus and goes straight into a race on `TRACK`: a track id from the `tracks/` folder (default `green_hills`, the file `tracks/green_hills.json`) or the path to a `.json` file. You can also set both for one run only, without changing `.env`:

```
START_SCREEN=race TRACK=red_dunes python3 -m src.main
```

If the `TRACK` file has mistakes, the game lists every problem in the terminal and does not start. To make your own tracks and cups, see the [track tutorial](../tracks/README.md).
