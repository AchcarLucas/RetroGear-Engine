# Building a track

A RetroGear track is one JSON file. You describe the road piece by piece, place the scenery and pick the colors, and the game draws it. You do not touch the Python code.

This tutorial is for level designers and contributors who know basic JSON. It starts with the ideas behind the format, builds a first track step by step, and then lists every key, the prop catalog, themes, testing and the common errors.

All commands run from the repository root, with the project's virtual environment active (see the main `README.md`).

## What a track file is

Each track is one file in this folder, `tracks/<id>.json`. `TrackLibraryRacing.load` (`src/retrogear/racing/track_library_racing.py`) reads it, checks it and builds the track. A file with problems never starts a race: you get a list of every problem instead.

| File | What it is |
|---|---|
| `green_hills.json` | Green Hills, stage 1, the track the game ships with. A good example to read. |
| `red_dunes.json` | Red Dunes, stage 2: a desert track with a pit stop on a seven-lane main straight. |
| `mesa_flats.json` | Mesa Flats, stage 3: a short lap on dry plains, with a slalom of road blocks. |
| `palm_coast.json` | Palm Coast, stage 4: a green coast with rows of palms and blind crests. |
| `night_avenue.json` | Night Avenue, stage 5: a city at night, on a road that changes width. |
| `harbor_loop.json` | Harbor Loop, stage 6: six short laps of a harbor city, with a pit stop and three fields of road blocks. |
| `cactus_bend.json` | Cactus Bend, stage 7: dry plains in the morning, one very long bend between cacti. |
| `coral_bay.json` | Coral Bay, stage 8: white sand and palms, flowing and almost flat. |
| `neon_mile.json` | Neon Mile, stage 9: a violet night, with a 700-slice, seven-lane straight. |
| `dockside.json` | Dockside, stage 10: overcast docks on short straights, with a pit stop on the left. |
| `dry_creek.json` | Dry Creek, stage 11: orange plains, dips through green creek beds and stones on the road. |
| `lagoon_pass.json` | Lagoon Pass, stage 12: grass and sand take turns, on three and five lanes. |
| `midnight_row.json` | Midnight Row, stage 13: a cold night on three narrow lanes, with ten curves. |
| `crane_yard.json` | Crane Yard, stage 14: three dense fields of road blocks, with a pit stop on the right. |
| `rust_canyon.json` | Rust Canyon, stage 15: a red canyon at sunset, between rows of stones. |
| `sunset_shore.json` | Sunset Shore, stage 16: the coast at sunset, over long rolling hills. |
| `moonlit_coast.json` | Moonlit Coast, stage 17: the night colors on a palm coast. |
| `anchor_point.json` | Anchor Point, stage 18: the harbor at dawn, a crest on almost every straight, with a pit stop on the left. |
| `thunder_mesa.json` | Thunder Mesa, stage 19: dark plains before a storm, two slaloms and two very sharp lefts. |
| `palm_heights.json` | Palm Heights, stage 20: three blind crests, each just before a strong right. |
| `blackout.json` | Blackout, stage 21: the darkest night, with road blocks and a seven-lane stretch. |
| `lighthouse.json` | Lighthouse, stage 22: the end of the Storm Cup, the longest race, with a pit stop on the right. |
| `clover_vale.json` | Clover Vale, stage 23: green farmland in the early morning, the easy opener of the first cup. |
| `salt_basin.json` | Salt Basin, stage 24: a pale salt plain at dawn, with long sweeping lefts and a few stones. |
| `rolling_surf.json` | Rolling Surf, stage 25: a harbor coast in a storm, with an empty roadside and a roller coaster of five waves, each one higher than the last. The easy race of the Solo Cup. |
| `championships.json` | The cups of the menu, and the tracks of each one. See [Cups](#cups). |
| `props.json` | The prop catalog: every object a track can place (trees, signs, cones...), shared by all tracks. |
| `README.md` | This tutorial. |

The menu offers **cups** of 1 to 4 tracks. To drive a single track, like one you are building, set `START_SCREEN=race` in `.env`: the game then opens straight in a race on the track named by `TRACK` (default `green_hills`).

JSON has no comments. Instead, every object in a track file accepts a `note` key with free text.

## Concepts

### Slices: the unit of distance

The road is drawn as a stack of rows, one row per **slice**. Every distance in a track file counts slices: segment lengths, prop positions and row spacing.

- At top speed (240 km/h) the car covers 60 slices per second.
- Green Hills is 3250 slices long, about one minute per lap.
- The capture tool prints the car's position as `z`, in slices from the start line.
- Distances wrap around the lap: 40 slices before the start line is 40 slices before the end of the lap.

### Lane position `x`

`x` is a position across the road, measured from its center:

```
 -2.5     -1.3   -1        0        +1   +1.3     +2.5
 trees    grass   |<------ road ------>|   grass    trees
               left edge  center  right edge
```

- `0` is the center, `-1` the left edge and `+1` the right edge. Beyond ±1 is the grass.
- `x` follows the road width: on a wider segment, `x = 1` is still the edge.
- Roadside props usually sit between about ±1.3 and ±2.5. Obstacles on the road use values inside ±1.
- The car can move between -1.9 and +1.9. Off the road (beyond ±1) its top speed drops to 40%.

### Segments

A track is a list of **segments**, driven in order and looped. A segment is a stretch of road with a length and its own width, curve and hill.

### Props

A **prop** is one object by the road: a tree, a sign, a cone. You list props inside the segment where they stand, with a position `at` (slices from the start of that segment) and an `x`. The prop catalog `tracks/props.json` says how big each type is and whether the car crashes into it.

### Rows

A **row** repeats one prop along the track every so many slices: a line of trees, tufts of grass. One line of JSON can place a hundred props.

### Curve signs

With `curve_signs` on, the game lines every sharp curve with a close row of red and white chevron signs by itself, on its outside: from just before the curve to its end.

### Theme

The **theme** sets the look: the backdrop strip at the horizon, the sky color, and the colors of the grass, road and kerbs.

## Your first track, step by step

Work in a new file, `tracks/my_track.json`. After each step, save the file and look at it with the tour command from "Run it" at the end of this section.

### Step 1: the smallest track

```json
{
  "version": 1,
  "segments": [
    { "length": 600 }
  ]
}
```

Only two keys are required: `version` (always 1 for now) and `segments`. This is a straight loop of 600 slices, 10 seconds a lap. It uses the defaults: 3 laps, green grass, a plain sky and no props. The minimap stays empty, because it is drawn from the curves.

### Step 2: a name, laps, curves and hills

```json
{
  "version": 1,
  "id": "my_track",
  "name": "My Track",
  "laps": 2,
  "segments": [
    { "length": 300, "note": "start straight" },
    { "length": 200, "curve": 0.5 },
    { "length": 150, "curve": -0.25, "hill": 0.4 },
    { "length": 150, "curve": 0.25, "hill": -0.4 },
    { "length": 200, "curve": 0.5 },
    { "length": 200, "note": "last straight" }
  ]
}
```

- `id` is the file name without `.json`. `name` is shown in the log.
- `laps` makes the race 2 laps instead of 3.
- `curve`: a positive value bends right, a negative one bends left.
- `hill`: a positive value climbs, a negative one drops. Segments 3 and 4 climb and drop by the same amount over the same length, and bend a little left and then right: an S over the top of a hill.
- Both right curves turn the same amount (0.5 × 200 slices), so the minimap draws an oval.
- The lap is 1200 slices, 20 seconds at top speed.

### Step 3: backdrop, start gantry and curve signs

Add these three lines after `"laps": 2,`:

```json
  "theme": { "backdrop": "landscape_1" },
  "start": { "gantry": "gantry_start" },
  "curve_signs": true,
```

- `landscape_1` is the green hills strip on the horizon.
- `gantry_start` puts the start/finish gantry over the line (slice 0).
- `curve_signs: true` lines both right curves with chevrons, from just before each one to its end, since their curve (0.5) is above the default threshold (0.35).

### Step 4: props and rows

Here is the complete file:

```json
{
  "version": 1,
  "id": "my_track",
  "name": "My Track",
  "laps": 2,
  "theme": { "backdrop": "landscape_1" },
  "start": { "gantry": "gantry_start" },
  "curve_signs": true,
  "segments": [
    { "length": 300, "note": "start straight" },
    { "length": 200, "curve": 0.5 },
    { "length": 150, "curve": -0.25, "hill": 0.4 },
    { "length": 150, "curve": 0.25, "hill": -0.4 },
    { "length": 200, "curve": 0.5 },
    { "length": 200, "note": "last straight",
      "props": [
        { "sprite": "sign_warning", "at": 20, "x": 1.45 },
        { "sprite": "cone", "at": 90, "x": -0.4 },
        { "sprite": "cone", "at": 130, "x": 0.4 }
      ] }
  ],
  "rows": [
    { "sprite": "tree_model_1", "every": 40, "x": [1.8, -1.8, 2.4, -2.4] },
    { "sprite": "grass_model_1", "every": 35, "x": [-1.3, 1.3] }
  ]
}
```

- The last segment has three props: a warning sign on the right at slice 20 of the segment, then two cones on the road at slices 90 and 130.
- The first row puts a tree every 40 slices, taking the four `x` values in turn: right, left, far right, far left, and again.
- The second row puts a tuft of grass every 35 slices, on alternating sides.

### Run it

1. **Look at every segment.** This saves one picture at the start of each segment:

   ```
   python3 .claude/scripts/capture_frames.py --track my_track --tour --out /tmp/retrogear/tour
   ```

   The output ends with `[tour] OK (270 steps, 4.50s simulated)` and the exit code is 0. Open `/tmp/retrogear/tour/tour_sheet_1.png` (8 pictures per sheet). `--out` must be a folder outside the repository.

2. **Drive it to the finish.** This holds the accelerator until the race ends, then checks the lap count:

   ```
   python3 .claude/scripts/capture_frames.py --track my_track --inline "hold accelerate; wait_until state==2 timeout=200; expect lap==2; capture finish" --out /tmp/retrogear/finish
   ```

   ```
     [inline] line 3: expect lap==2 -> PASS (lap=2)
     ...
     [inline] OK (6327 steps, 105.45s simulated)
   ```

   Nobody steers, so the curves push the car onto the grass, into the trees and the signs, and the race takes about 105 seconds instead of a little over 40. The 19 other cars finish well before it. That is fine for this check: it proves the laps count and the race ends. Change `lap==2` to your number of laps.

3. **Play it.** Set `TRACK=my_track` and `START_SCREEN=race` in `.env`, then start the game:

   ```
   python3 -m src.main
   ```

## Reference

**Value types used in the tables:**
- **whole number:** `300`. Not `300.5`, and not `"300"` in quotes.
- **number:** `0.5`, `-0.25` or `1`, without quotes.
- **text:** in quotes, like `"My Track"`.
- **flag:** `true` or `false`, without quotes.
- **color:** `"#rrggbb"`, six hex digits after `#`, like `"#87ceeb"`. Names (`"red"`) and short forms (`"#fff"`) are rejected.
- **color pair:** a list of exactly two colors, the two bands that alternate along the road, like `["#007d00", "#006400"]`.

### Top level

| Key | Required | Value | Default | Meaning |
|---|---|---|---|---|
| `version` | yes | whole number | none | File format version. Must be `1`. |
| `id` | no | text | none | The track's id. Keep it equal to the file name: `TRACK=my_track` loads `tracks/my_track.json` by file name, not by this key. |
| `name` | no | text | the `id`, else `untitled` | Name shown in the menus and in the log. |
| `stage` | no | whole number ≥ 1 | none | Stage number, only used to sort the tracks. The cups have their own order, in `championships.json`. |
| `laps` | no | whole number ≥ 1 | 3 | Laps per race. |
| `theme` | no | object | engine colors, no backdrop | Look of the track. See `theme`. |
| `start` | no | object | no gantry | `{ "gantry": "gantry_start" }` puts the start/finish gantry on slice 0. |
| `curve_signs` | no | object, `true` or `false` | `false` | Automatic chevron signs on sharp curves. See `curve_signs`. |
| `segments` | yes | list of segments | none | The road, in driving order. At least one segment. |
| `rows` | no | list of rows | none | Repeating scenery. See `rows`. |
| `fuel_use` | no | number ≥ 0 | 1.0 | Fuel consumption multiplier. At 1.0 a tank lasts about 200 seconds of full throttle, more than a race on Green Hills. Red Dunes uses 1.5: a tank lasts a little over two of its three laps, so everyone has to stop once. |
| `pit` | no | object | no pit | Pit lane on the road, behind a line of barrels. See `pit`. |
| `music` | no | song name, or `null` | `"green_hills"` | Song of the race, from GO to the finish: a file in `assets/music/`, without folder or `.ogg`. `null` is a race with no music. See [Songs](#songs) |
| `note` | no | text | none | Free text. Allowed in every object of the file. |

### `theme`

| Key | Value | Default |
|---|---|---|
| `backdrop` | image name, or `null` | none: sky only |
| `sky` | color, or a `[top, horizon]` pair | `"#87ceeb"` |
| `night` | flag | `false` |
| `grass` | color pair | `["#007d00", "#006400"]` |
| `road` | color pair | `["#284646", "#435753"]` |
| `kerb` | color pair | `["#d2d2d2", "#d20000"]` |
| `lane` | color | `"#ffffff"` |
| `ambience` | sound name, or `null` | none |

All keys are optional. A missing color takes the default shown.

### `start`

| Key | Value | Meaning |
|---|---|---|
| `gantry` | image name | Gantry over the start/finish line. The image is the left half; the game mirrors it to span the road. The only one today is `gantry_start`. |

Leave `start` out (or leave it empty) for no gantry.

### `pit`

A pit lane on the road itself, where cars stop to refuel, for example `{ "at": 3200, "length": 180, "side": "left" }`.

| Key | Required | Value | Default | Meaning |
|---|---|---|---|---|
| `at` | yes | whole number ≥ 0 | none | First slice of the pit, counted from the start of the lap. |
| `length` | yes | whole number ≥ 100 | none | Length in slices. |
| `side` | no | `"left"` or `"right"` | `"right"` | Side of the road. |

- **How it works.** A line of `barrel_stack` props, one every 5 slices, runs along the second lane line from that edge, from `at` to the end. The two outer lanes behind it are the pit. A player's car that gets behind the barrels is taken in at any speed: it brakes and moves over to the outer lane by itself, and is refuelled until the driver accelerates again (or, with the key held all along, until the tank is full). Meanwhile its half of the screen shows the stop from above, painted in the track's own colors: the car rolls slowly into its box, the crew works while the tank fills, and the car pulls away slowly. The slow way in and out takes about 5.6 seconds, besides the time to fill the tank. The barrels are solid: a driver gets behind them before they start, or slips between two of them at low speed. The AI stops in the outer lane and drives in and out on the inner one, so it can pass the cars being served.
- **The road needs at least 7 lanes** (`width` 3.0 or more) from 60 slices before `at` to the end, with the same number of lanes all along. Red Dunes widens at once, from 1.55 to 3.2 (three lanes to seven), like the reference game, and narrows back at once after the line.
- The AI cars that are not going in keep off the two pit lanes and the lane beside the barrels from 60 slices before `at`.
- The game also puts a row of `sign_pit` just off the road on that side (at `x` ±1.2), one every 10 slices, from 240 slices before `at` to the start of the pit. There are none along the pit. The signs and the barrels are placed only when those types are in `tracks/props.json`.
- The pit must end before the lap does. End it at least 90 slices before the line, so it does not sit beside the starting grid.
- Put it on a straight, after a stretch long enough to see it coming.
- Keep segment props out of the pit lane, and rows and segment props away from its row of signs.
- A track with a high `fuel_use` and no `pit` is a race nobody can finish. The AI plans its own stops from `fuel_use`, the laps and the length of the lap.

### `curve_signs`

`true` or `{}` turns the signs on with the defaults below. `false`, or no `curve_signs` key, turns them off. An object changes only the keys it names.

Sharp segments that follow one another to the same side count as one curve: only the first one gets signs before it.

| Key | Value | Default | Meaning |
|---|---|---|---|
| `sprite` | prop name | `"sign"` | Prop type used for the signs. |
| `min_curve` | number ≥ 0 | 0.35 | Only segments with a curve of at least this much, left or right, get signs. |
| `x` | number | 1.5 | Distance from the center. The signs stand on the outside of the curve: on the left for a right curve, on the right for a left curve, always pointing into the turn. |
| `before` | whole number ≥ 0 | 40 | The first sign stands this many slices before the curve starts. |
| `cover` | number ≥ 0 | 1 | The signs go on into the curve, up to this fraction of its length. With 1 they line the whole curve; with 0 they end where the curve starts. |
| `every` | whole number ≥ 1 | 5 | Slices between two signs. A small number makes a close row. |

### `segments[]`

| Key | Required | Value | Default | Meaning |
|---|---|---|---|---|
| `length` | yes | whole number ≥ 1 | none | Length in slices. |
| `width` | no | number ≥ 0.5 | 1.0 | Road width. The whole part sets the lane lines: from 0.5 to 1.99 there are 2 dashed lines (3 lanes), from 2.0 there are 4, from 3.0 there are 6 (5 and 7 lanes). The lines always split the road into lanes of equal width. Green Hills uses 1.55. A new width starts at once where the segment starts: the road edge steps out or in. The camera and the cars ease over 24 slices around the step (`WIDTH_EASE`), so a car off the center slides into its lane instead of jumping. |
| `curve` | no | number | 0 | Positive bends right, negative bends left. Green Hills uses 0.25 to 0.7. From 0.45 on, the HUD also shows a turn arrow before the curve. |
| `hill` | no | number | 0 | Positive climbs, negative drops. Green Hills uses ±0.3 to ±0.5; Red Dunes eases its dunes in with ±0.1 to ±0.22. |
| `props` | no | list of props | none | Props placed in this segment. See below. |
| `colors` | no | object | the theme | `grass`, `road` and `kerb` color pairs for this segment only. See "Themes". |
| `curve_signs` | no | flag | `true` | `false` keeps the automatic chevrons off this segment. |
| `note` | no | text | none | Shown in brackets in error messages, which helps find the segment. |

### Segment `props[]`

| Key | Required | Value | Meaning |
|---|---|---|---|
| `sprite` | yes | prop name | A name from `tracks/props.json`. |
| `at` | yes | whole number | Slices from the start of its segment, from 0 to `length` - 1. |
| `x` | yes | number | Lane position. |
| `flip` | no | flag | `true` mirrors the image. Default `false`. |
| `note` | no | text | Free text. |

Because `at` counts from the start of its own segment, a prop moves along with its segment when you change the length of an earlier one.

### `rows[]`

| Key | Required | Value | Default | Meaning |
|---|---|---|---|---|
| `sprite` | yes | prop name | none | A name from `tracks/props.json`. |
| `every` | yes | whole number ≥ 1 | none | Slices between two props. |
| `x` | yes | number, or list of numbers | none | With a list, the 1st prop takes the 1st value, the 2nd prop the 2nd value, and so on, starting over at the end of the list. |
| `from` | no | whole number ≥ 0 | 0 | Slice of the first prop, from the start line. |
| `to` | no | whole number | the lap length | The row stops before this slice. It must be bigger than `from` and at most the lap length. |
| `flip` | no | flag | `false` | Mirrors every prop of the row. |
| `note` | no | text | none | Shown in brackets in error messages. |

Props go at `from`, `from + every`, `from + 2 × every`, and so on, as long as the position is below `to`. Green Hills, for example, has a tree row `"from": 40, "to": 3230, "every": 30, "x": [1.7, -2.1, 2.5, -1.7, 2.1, -2.5]`.

## Props

### The catalog

`tracks/props.json` lists every prop type a track can use. All tracks share it.

```json
{
  "version": 1,
  "props": {
    "tree_model_1":  { "scale": 2.4, "solid": true },
    "grass_model_1": { "scale": 1.4, "solid": false }
  }
}
```

- `scale` (number ≥ 0.1) multiplies the size of the image on the road. A prop level with the car is drawn at half its pixel size at `scale` 1.0 (the car itself is drawn at half size), and at its own pixel size at `scale` 2.0.
- `solid` (flag): `true` means the car crashes into it, losing most of its speed in a shower of sparks. `false` means the car drives through it, like grass.
- The hit width comes from the visible pixels of the image (70% of their width), so transparent margins do not count.

The prop types today:

| Name | Canvas | `scale` | `solid` | Use |
|---|---|---|---|---|
| `tree_model_1` | 64×128 | 2.4 | yes | Roadside trees. |
| `grass_model_1` | 32×32 | 1.4 | no | Grass tufts near the edge. |
| `sign` | 36×42 | 2.6 | yes | Chevron curve sign. The image points left; use `"flip": true` to point right. |
| `sign_warning` | 36×42 | 2.2 | yes | Warning sign before obstacles. |
| `cone` | 32×32 | 1.8 | yes | Obstacle on the road. |
| `stone` | 32×32 | 1.8 | yes | Obstacle on the road or by it. |
| `cactus` | 64×128 | 2.0 | yes | Desert scenery. |
| `sign_pit` | 36×42 | 3.4 | yes | Signs before a pit. The game places them by itself, from the track's `pit`. |
| `barrel_stack` | 24×58 | 1.8 | yes | The barrel line between the road and the pit lane. The game places it by itself, from the track's `pit`. |
| `palm_model_1` | 64×128 | 2.6 | yes | Tall palms, in rows along the road. |
| `bush_model_1` | 48×32 | 1.6 | no | Big low bushes, in clusters. |
| `tumbleweed` | 24×24 | 1.2 | no | Small dry bush for sand. |
| `street_lamp` | 64×128 | 2.8 | no | Lamp rows at the road edge. The arm reaches to the right, over the road; use `"flip": true` on the right side. |
| `hydrant` | 16×24 | 1.0 | yes | Small hydrants just past the kerb. |
| `billboard` | 64×48 | 2.2 | yes | Low board beside the road. |
| `road_block` | 32×24 | 1.6 | yes | Striped barrier: obstacle fields on the road, or clusters off it. |
| `tower_model_1` | 48×128 | 3.0 | yes | Tall buildings, in clusters. |

### Adding a new prop

A new prop needs one image and one line in the catalog. No code changes.

1. **Draw the image** with the project's `pixel-art` skill (`.claude/skills/pixel-art/`), so it matches the style of the other props. It explains palettes, outlines and canvas sizes. Two layout rules matter on the road:
   - The game stands the prop on its lowest visible pixel, so empty rows below the drawing do no harm.
   - The game centers the canvas on `x`, so center the object horizontally in its canvas.
2. **Save the files:**
   - the PNG in `assets/props/<name>.png`;
   - its editable source, with the same name, in `assets/props/raw/` (`<name>.pvx` from Pivxel or `<name>.pxo` from Pixelorama).

   **The name must be unique across every folder of `assets/`.** The game finds images by file name alone, so two `barrel.png` files in different folders clash: the game keeps one of them and only writes `asset name used twice` in the log.
3. **Add one line** to `tracks/props.json`, inside `props`:

   ```json
       "barrel":        { "scale": 1.8, "solid": true }
   ```

   Mind the commas: every entry but the last ends with `,`.
4. **Use it** in a track, like any other prop:

   ```json
   { "sprite": "barrel", "at": 60, "x": 0.5 }
   ```

5. **Test it** with `--tour`, or with the "look at one place" command from "Testing", and adjust `scale` until it looks right next to the car.
6. List the new image in the galleries of [`docs/assets.md`](../docs/assets.md).

## Themes

### Backdrop

`theme.backdrop` names the strip drawn at the horizon. It is repeated sideways, sits on the farthest visible road row, and scrolls when the road curves. Six strips exist, all 1024×64 in `assets/landscapes/`:

| Name | Look |
|---|---|
| `landscape_1` | green hills |
| `landscape_2` | desert dunes |
| `landscape_3` | red mesas and buttes |
| `landscape_4` | golden hills across the sea |
| `landscape_5` | city skyline at night, with lit windows |
| `landscape_6` | harbor city by day, with cranes and a lighthouse |

Leave `backdrop` out, or set it to `null`, for a plain sky.

### Colors

`sky` is one color, or a `[top, horizon]` pair such as `["#3f8fd8", "#d4ecf8"]`. A pair fades from one color to the other in dithered bands. The bands follow the horizon, so the top color shows more over a crest.

`grass`, `road` and `kerb` are each a pair: the two colors alternate in bands along the road, which gives the feeling of speed. Pick two close shades for grass and road, and two contrasting ones for kerbs. `lane` is the color of the dashed lane lines, one for the whole track.

### Night

`"night": true` draws a pool of light under every car, in place of its shadow. It does not darken anything by itself: pick dark colors for the sky, grass, road and kerbs, and a gray `lane`. The light is added to the road, so it only shows on a dark one.

```json
"theme": {
  "backdrop": "landscape_5",
  "sky": ["#05070f", "#1c2c5c"],
  "night": true,
  "grass": ["#0e1712", "#0b130e"],
  "road": ["#1a1c22", "#202229"],
  "kerb": ["#46464e", "#5a1a1a"],
  "lane": "#8a8f9c"
}
```

### Ambience

`"ambience": "sea"` plays a background loop during the race, low under the music: a file in `assets/sounds/`, without folder or `.wav`. There are `birds`, `wind`, `sea`, `night` and `storm`.

### Example: a desert track

```json
{
  "version": 1,
  "id": "dune_run",
  "name": "Dune Run",
  "stage": 2,
  "laps": 2,
  "note": "Desert example from tracks/README.md.",

  "theme": {
    "backdrop": "landscape_2",
    "sky": "#a8d8f0",
    "grass": ["#e2a272", "#d6945f"],
    "road": ["#505050", "#5c5c5c"],
    "kerb": ["#e8e8e8", "#c02020"]
  },

  "start": { "gantry": "gantry_start" },

  "curve_signs": { "every": 10 },

  "segments": [
    { "length": 300, "note": "start straight" },
    { "length": 250, "curve": 0.45 },
    { "length": 200, "hill": 0.3, "note": "dirt stretch",
      "colors": { "road": ["#8a6040", "#966a48"], "kerb": ["#8a6040", "#966a48"] } },
    { "length": 200, "hill": -0.3 },
    { "length": 250, "curve": 0.45 },
    { "length": 150, "curve": -0.4, "curve_signs": false, "note": "no signs on this bend" },
    { "length": 150, "curve": 0.3 },
    { "length": 200, "note": "last straight" }
  ],

  "rows": [
    { "sprite": "cactus", "every": 45, "x": [-1.9, 2.3, -2.4, 1.8] },
    { "sprite": "stone", "from": 300, "to": 700, "every": 60, "x": [2.0, -2.0] }
  ]
}
```

- Sand replaces the grass, with a pale sky behind the orange dunes.
- `"curve_signs": { "every": 10 }` keeps every default but spaces the signs 10 slices apart, twice the default.
- The left bend (segment 6) is sharp enough for signs, but `"curve_signs": false` leaves it bare. Without that line the track would get 19 more signs.
- The stone row only covers slices 300 to 699, the first curve and the start of the dirt stretch.

### Per-segment colors

A segment's `colors` object overrides the theme on that segment only. It takes the same `grass`, `road` and `kerb` pairs, and any pair it leaves out comes from the theme. In the desert example, segment 3 turns the road and kerbs brown for a dirt stretch:

```json
{ "length": 200, "hill": 0.3, "note": "dirt stretch",
  "colors": { "road": ["#8a6040", "#966a48"], "kerb": ["#8a6040", "#966a48"] } }
```

## Songs

A song is a text file, `assets/music/raw/<name>.json`, that `.claude/scripts/render_audio.py` turns into `assets/music/<name>.ogg`. It needs `ffmpeg` in the PATH, and nothing else. The songs of the 25 tracks are named after their track.

A whole song, small but complete:

```json
{
  "title": "My Song",
  "bpm": 150,
  "key": "E",
  "scale": "minor",
  "voices": {
    "lead": { "preset": "guitar_lead", "level": -19.5 },
    "chords": { "preset": "guitar_rhythm", "level": -24.0 },
    "bass": { "preset": "pick_bass", "level": -20.5 },
    "drums": { "preset": "rock_kit", "level": -18.0 }
  },
  "patterns": {
    "lead": {
      "a1": "E5/4 G5/4 B5/6 A5/2",
      "a2": "G5/4 E5/4 ~C5/8",
      "a3": "D5/4 F#5/4 A5/6 G5/2",
      "a4": "F#5/8 -/2 D5/2 F#5/4"
    },
    "chords": { "drive": "X-xxX-xxX-xxX-xx", "ring": "X---------------" },
    "bass": { "main": "R/2 R/2 O/2 R/2 F/2 R/2 O/2 F/2" },
    "drums": {
      "main": { "kick": "X.....x.X.....x.", "snare": "....X.......X...", "hat": "x.x.x.x.x.x.x.x." },
      "fill": { "kick": "X.....x.X.......", "snare": "....X...x.x.XXXX" }
    }
  },
  "sections": {
    "theme": { "harmony": "Em | C | D | Bm", "lead": "a1 a2 a3 a4", "chords": "drive", "bass": "main", "drums": "main main main fill" },
    "rest": { "harmony": "C | D | Em | Em", "chords": "ring", "bass": "main", "drums": "main main main fill" }
  },
  "order": ["theme", "theme", "rest", "theme", "theme", "rest", "theme", "theme", "rest", "rest"]
}
```

- **Time** is counted in sixteenths, 16 to a bar. `E5/4` is a note of one beat, `-/2` a rest, and `~C5/8` slides up or down from the note before. Every pattern lasts a whole number of bars.
- **A section** is its `harmony` (chords split by `|`, one per bar; `A:8 B:8` puts two in a bar) and what each voice plays. A voice repeats its patterns until the section ends.
- **The bass** can follow the chords: `R` root, `T` third, `F` fifth, `S` seventh, `O` octave. An arpeggio uses `1` to `8`, the chord tones going up.
- **Chords** have one character per sixteenth: `X` open, `x` muted, `-` hold, `.` rest. **Drums** have `X` accent, `x` normal, `o` soft, `.` nothing.
- **A note out of the scale** needs a `!` after it (`A#4!/4`), and so does such a chord. Without it the check reports a wrong note.
- `level` is the loudness of a voice, and `pan` its side, from -1 (left) to 1 (right). The other keys, all the instruments and the drums are at the top of the script and in its `PRESETS`.

Render it, check it, and use it in a track with `"music": "my_song"`:

```
python3 .claude/scripts/render_audio.py my_song
python3 .claude/scripts/render_audio.py --check
```

- **Loop:** the end joins the beginning by itself, so do not write a fade or a final chord.
- **`--check`** asks for 60 to 90 seconds, at most 1 MB, the right loudness, no wrong notes, no click where the song loops, and no melody or groove already used by another song. Run it with no name, as above: `--check my_song` is quicker, but it does not compare your song with the others.
- **Write your own melody.** Songs copied from Top Gear, or from any other game or record, do not go in the project.
- An ambience or an effect is `assets/sounds/raw/<name>.json`, made with the same script. The easiest start is a copy of one that is close.

## Cups

`championships.json` holds the cups of the menu, in the order they are played:

```json
{
  "version": 1,
  "championships": [
    { "id": "dawn_cup", "name": "DAWN CUP", "tracks": ["clover_vale", "green_hills", "salt_basin", "red_dunes"] }
  ]
}
```

| Key | Required | Type | Meaning |
|---|---|---|---|
| `id` | yes | text | Name of the cup in messages. Two cups cannot share one. |
| `name` | yes | text, up to 13 characters | Name on the screens. Write it in capitals, like the other texts of the game. |
| `tracks` | yes | list of 1 to 4 track ids | The races, in order. An id is the file name without `.json`. |
| `note` | no | text | Free text. |

To put your track in the game, swap it for one of the ids of a cup, or add a cup of your own. A cup can have a single race, so one track is enough:

```json
{ "id": "my_cup", "name": "MY CUP", "tracks": ["my_track"] }
```

You can add as many cups as you like: the menu shows one at a time, in the order of the list.

How a cup is played:
- Finish a race in the **top 5** or the cup ends there. An empty tank has no finish, so it ends the cup too. A race cannot be restarted.
- The first ten score 20, 15, 12, 10, 8, 6, 4, 3, 2 and 1 points. A car that ran out of fuel scores nothing.
- After the last race, the **top 3 in points** go on to the next cup. In a cup of one race, that is the top 3 of the race. Points start from zero in every cup.
- With two players, one of them in the top 5 (and on the podium of the cup) is enough for both.

The first 6 cups of the game have 4 races each, and their last race always has a pit stop. The seventh, the Solo Cup, is a single race without one. Each track belongs to one cup. All of this is a choice, not a rule of the format.

A cup file with problems stops the game when the cup menu opens, with the list of all of them:

```
ValueError: <repo>/tracks/championships.json: 2 problem(s), nothing was loaded:
  - cup 1: there is no track 'clover_vail' in tracks/
  - cup 2: 'tracks' must be a list of 1 to 4 track ids
```

## Testing

### In the game

Set `TRACK` and `START_SCREEN=race` in `.env`, then run `python3 -m src.main` (it needs a display; closing the window quits). The game skips the menus and opens on the track. Without `START_SCREEN=race` the menus open, and they only have the tracks of the cups. `TRACK` takes either:
- an id from this folder: `TRACK=my_track` loads `tracks/my_track.json`;
- a path to a `.json` file, absolute or relative to the folder you run from (the repository root): `TRACK=tracks/my_track.json`.

If the track has problems, the game stops before the race starts. The window may open and close right away. The terminal then lists each problem and ends with:

```
ValueError: <repo>/tracks/my_track.json: 12 problem(s), nothing was loaded:
  - track: 'laps' must be at least 1, got 0
  ...
```

(`<repo>` stands for the repository folder in all messages in this file.)

### Without a window: the capture driver

`.claude/scripts/capture_frames.py` runs the real game without a window, plays an input script and saves the pictures as contact sheets. It does not read `.env`. Pick the track with `--track`.

**A picture of every segment:**

```
python3 .claude/scripts/capture_frames.py --track my_track --tour --out /tmp/retrogear/tour
```

```
track: my_track
== tour
  [tour] capture 01 seg01: step=270 state=1 lap=1 ... z=3.735 camera_z=0.0 ...
  ...
  [tour] tour_sheet_1.png 774x476
  [tour] OK (270 steps, 4.50s simulated)
```

Each picture is labelled `seg01`, `seg02` and so on, taken with the camera at the start of that segment. A sheet holds 8 pictures: `tour_sheet_1.png`, `tour_sheet_2.png`, and so on. Props in the middle of a segment may be too far away to see there.

**Drive to the finish:** see step 2 of "Run it" above.

**Look at one place.** `set camera_z=<slice>` moves the camera to a slice, and `capture` takes a picture. `crop=x,y,w,h zoom=N` enlarges part of the 256×224 picture. The picture is split in two: rows 0 to 111 are the player's view, rows 112 to 223 the rival's. `set camera_z` moves the player, so crop the top half. Props are clear only within about 20 slices of the camera, so aim a little before them. The cones of `my_track` are at slices 1090 and 1130 (the last segment starts at 1000):

```
python3 .claude/scripts/capture_frames.py --track my_track --inline "wait 4.5; set camera_z=1080; capture cones; capture cones_zoom crop=64,44,128,48 zoom=3" --out /tmp/retrogear/spot
```

This writes `inline_sheet_1.png` (full pictures) and `inline_zoom_1.png` (zoomed crops). `wait 4.5` lets the countdown finish first.

**See ignored keys and the track summary** with `--verbose`:

```
python3 .claude/scripts/capture_frames.py --track tracks/my_track.json --tour --verbose --out /tmp/retrogear/tour
```

```
INFO: track My Track (my_track.json): 6 segments, 1200 slices, 165 props, 2 laps
```

The summary line is a quick check: lap length in slices, number of props and laps.

**Driver options:**

| Option | Meaning |
|---|---|
| `--track <id or path>` | Track to run. Default `green_hills`. |
| `--tour` | One capture at the start of every segment. |
| `--inline "cmd; cmd"` | An input script written on the command line, `;` between commands. |
| `--out <folder>` | Where the pictures go. Must be outside the repository. |
| `--verbose` | Show the game's log, with the "unknown key ... ignored" lines. |
| `--keep-frames` | Also save every capture as its own PNG. |
| `--baseline <earlier out>` | Compare with an earlier run made with `--keep-frames`, as a share of changed pixels per picture. |

**Script commands:** `hold <action>`, `release <action>`, `tap <action>`, `wait <seconds>`, `wait_frames <n>`, `wait_until <var><op><number> [timeout=<s>]`, `set <var>=<number>` (`z`, `camera_z`, `x`, `speed`, `fuel`, `nitro`, `lap`, and for the other cars `traffic`, `rival_gap`, `autopilot`, or the race choices `players`, `car`, `gearbox`), `capture <label>` and `expect <var><op><number>`. The actions are `accelerate`, `brake`, `left`, `right`, `nitro`, `gear_up`, `gear_down` and `restart`. `state==2` means the race is finished. The full format is described at the top of `capture_frames.py`.

**Exit codes:** 0 when everything passed, 1 when an `expect` failed or a `wait_until` timed out, 2 for a script error or a track error.

## Common errors

The loader checks the whole file before anything starts and lists **every** problem at once, each with its place:
- segments, props and rows are counted from 1: `segment 4, prop 2`;
- a segment's or row's `note` is shown in brackets: `segment 4 (last straight)`.

Fix them all and run again. With the capture driver the list starts with `TRACK ERROR:` and the exit code is 2. For example:

```
TRACK ERROR: <repo>/tracks/my_track.json: 12 problem(s), nothing was loaded:
  - track: 'laps' must be at least 1, got 0
  - theme: 'backdrop' "landscape_9" is not an image in assets/
  - theme: 'sky' must be a color like "#87ceeb", or two (top, horizon), got "skyblue"
  - theme: 'grass' must be two colors like ["#007d00", "#006400"], got ["#007d00"]
  - segment 2: 'length' must be a whole number, got 200.5
  - segment 2: 'curve' must be a number, got "0.5"
  - segment 3: 'width' must be at least 0.5, got 0.3
  - segment 4 (last straight), prop 1: unknown sprite "cones" (tracks/props.json has: barrel_stack, billboard, bush_model_1, cactus, cone, grass_model_1, hydrant, palm_model_1, road_block, sign, sign_pit, sign_warning, stone, street_lamp, tower_model_1, tree_model_1, tumbleweed)
  - segment 4 (last straight), prop 2: 'at' is 200, past the end of its segment (length 200, so 'at' goes from 0 to 199)
  - segment 4 (last straight), prop 3: 'x' is missing
  - segment 4 (last straight), prop 4: 'flip' must be true or false, got "yes"
  - row 2: 'from' (500) must be smaller than 'to' (400)
```

### Messages and fixes

| Message (part) | Fix |
|---|---|
| `'version' is missing or not a whole number (this engine reads version 1)` | Add `"version": 1`, a number without quotes. |
| `'version' 99 is newer than this engine reads (1); update the engine` | The file was written for a newer engine. Update the engine. |
| `'segments' is missing or empty: a track needs at least one segment` | Add at least one segment with a `length`. |
| `'length' must be a whole number, got 200.5` | Lengths, `at`, `every`, `from` and `to` are whole slices. |
| `'length' must be at least 1, got 0` | Give the segment a length, or remove it. |
| `'curve' must be a number, got "0.5"` | Remove the quotes around numbers. |
| `'width' must be at least 0.5, got 0.3` | The narrowest road is 0.5. |
| `unknown sprite "cones" (tracks/props.json has: ...)` | Use a name from the list (here `cone`), or add the prop to the catalog. |
| `'at' is 200, past the end of its segment (length 200, so 'at' goes from 0 to 199)` | `at` counts from the start of its segment. Move the prop to the next segment, at `at - length`. |
| `'x' is missing` | Props and rows need an `x`. |
| `'flip' must be true or false, got "yes"` | Write `true` or `false`, without quotes. |
| `row 1 (trees): 'to' is 600, past the end of the lap (500 slices)` | Lower `to`, or leave it out to run to the end of the lap. |
| `'from' (500) must be smaller than 'to' (400)` | Swap them, or fix one of them. |
| `'every' must be at least 1, got 0` | Use 1 or more. |
| `'x' must be a number or a list of numbers, got []` | Give at least one number. |
| `'backdrop' "landscape_9" is not an image in assets/` | Use an existing image name (`landscape_1` to `landscape_6`), without folder or `.png`. |
| `track: 'music' "my_song" is not a song in assets/music/` | Use the name of a song that exists, or `null`. |
| `theme: 'ambience' "river" is not a sound in assets/sounds/` | Use the name of a sound that exists, or leave the key out. |
| `start: 'gantry' "gate" is not an image in assets/` | Use `gantry_start`. |
| `'sky' must be a color like "#87ceeb", or two (top, horizon), got "skyblue"` | Colors are `"#rrggbb"` with six hex digits. |
| `'grass' must be two colors like ["#007d00", "#006400"], got ["#007d00"]` | Give exactly two colors. Also check for a missing digit, as in `"#43575"`. |
| `pit: it must end before the lap does ('at' + 'length' = 3600, the lap is 3500 slices)` | Move `at` back or shorten the pit. |
| `pit: 'length' must be at least 100, got 10` | A shorter pit has no room to brake and stop. |
| `pit: the road needs at least 7 lanes ('width' 3.0 or more) from 60 slices before 'at' to the end of the pit; segment 14 has 3 ('width' 1.55)` | Widen the road there, or move the pit. |
| `pit: 'side' must be "left" or "right", got "up"` | Use one of the two. |
| `'curve_signs' must be an object { ... }, true or false` | At the top level, use `true`, `false` or an object. |
| `segment 2: 'curve_signs' must be true or false` | In a segment, only `true` or `false`. |
| `'laps' must be at least 1, got 0` | Use 1 or more (same for `stage`). |
| `'id' must be text in quotes` | `"id": "my_track"`, not a number. |

### Broken JSON

A syntax mistake stops the loader before any check, with the position where JSON gave up:

```
TRACK ERROR: broken JSON in <repo>/tracks/my_track.json: Expecting value: line 13 column 3 (char 366)
```

This one is a comma after the last segment, just before the `]` on line 13. A missing comma between two segments looks like this, pointing at the start of the second one:

```
TRACK ERROR: broken JSON in <repo>/tracks/my_track.json: Expecting ',' delimiter: line 8 column 5 (char 141)
```

The mistake is usually at the end of the line before the one named. Look for a missing or extra comma, a missing quote or bracket, or a comment (JSON has none: use `note`). The same message names `tracks/props.json` when the catalog is the broken file.

### Track not found

```
TRACK ERROR: track not found: <repo>/tracks/my_trak.json (tracks in <repo>/tracks: anchor_point, blackout, cactus_bend, clover_vale, coral_bay, crane_yard, dockside, dry_creek, green_hills, harbor_loop, lagoon_pass, lighthouse, mesa_flats, midnight_row, moonlit_coast, my_track, neon_mile, night_avenue, palm_coast, palm_heights, red_dunes, rolling_surf, rust_canyon, salt_basin, sunset_shore, thunder_mesa)
```

The id has a typo. The list in brackets shows the ids that exist. A value ending in `.json` is read as a path from the folder you run in, so write the id without `.json`, or the path with its folder:

```
TRACK ERROR: track not found: my_track.json (tracks in <repo>/tracks: anchor_point, blackout, cactus_bend, clover_vale, coral_bay, crane_yard, dockside, dry_creek, green_hills, harbor_loop, lagoon_pass, lighthouse, mesa_flats, midnight_row, moonlit_coast, my_track, neon_mile, night_avenue, palm_coast, palm_heights, red_dunes, rolling_surf, rust_canyon, salt_basin, sunset_shore, thunder_mesa)
```

The game shows the same message as a `ValueError`.

### A key with a typo is ignored, not rejected

An unknown key does not stop the track. It is only logged, so `"curv": 0.5` gives a straight segment and no error. Run with `--verbose` and look for lines like:

```
INFO: segment 2: unknown key 'curv' ignored
```

The game prints the same lines in its terminal log.

### Catalog errors

Problems in `tracks/props.json` stop every track:

```
TRACK ERROR: <repo>/tracks/props.json: 4 problem(s), nothing was loaded:
  - prop type 'barrel': no image named 'barrel.png' in assets/
  - prop type 'bush': no image named 'bush.png' in assets/
  - prop type 'bush': 'scale' must be at least 0.1, got 0
  - prop type 'bush': 'solid' must be true or false
```

Each catalog name must match a PNG under `assets/`, outside the `raw/` folders, without `.png`.

### `--out` inside the repository

```
ERROR: --out must be outside the repository: <repo>/captures
```

Use a folder outside the repository, like `/tmp/retrogear/tour`.

## Tips

- **Start from Green Hills.** `green_hills.json` shows every feature on a real lap. Copy it under a new name and change it piece by piece.
- **Name your segments.** A `note` on a segment or row shows up in error messages and makes long files easy to read.
- **The minimap comes from the curves.** It adds up every curve times its length and scales the total to one full turn. So:
  - a circuit whose curves mostly turn one way draws a closed loop, like the oval of `my_track`;
  - if left and right curves cancel out, there is no outline at all, and if they nearly cancel, the outline is a tangle;
  - today the loop is always drawn turning clockwise, so a circuit that turns mostly left looks like its mirror image;
  - **the outline must never cross or overlap itself**: look at the minimap in the first capture of a tour. The safe way is to turn mostly one way and keep curves the other way short: Red Dunes turns only right, plus one short S.
- **Curve strength.** The car drifts to the outside of every curve unless the player steers.
  - Green Hills stays between 0.25 and 0.7.
  - With `curve_signs` on, curves from 0.35 get chevrons (the default `min_curve`). From 0.45 the HUD also shows a turn arrow.
  - The push grows faster above 0.4 (`SHARP_CURVE`), so a sharp curve is felt. At top speed, full steering holds the line up to a curve of about 0.65 (0.55 in TIDE, the car with the least grip, 0.8 in SOLAR). Above that the player has to enter on the inside, let go of the gas or brake.
  - A nitro takes the car to 1.3 times its top speed, and that extra speed fades over about 15 seconds. The push grows with the square of the speed, so a curve of about 0.5 soon after a long straight already asks for a lift.
- **Hills.**
  - Stay around ±0.3 to ±0.5. At 1.0 a climb looks like a wall.
  - Hills do not need to add up to zero, since only the stretch in front of the camera is drawn. Pairing a climb with a drop of the same size and length looks most natural (Green Hills: +0.5 for 150 slices, then -0.5 for 150).
  - A crest hides what lies behind it. That makes a good surprise, but put a warning sign before obstacles past a crest.
  - A climb is drawn by raising each row ahead, so on a steep or long climb the far road stands up and its kerbs stretch. For a smooth dune, ease the slope in and out with short steps, as Red Dunes does: 30 slices at 0.1, 90 at 0.2, 30 at 0.1, then the same down.
  - Keep hills off curves. A curve on a climb fans the outer kerb out sideways.
- **Give warning.** Props are clear only within about 20 slices, a third of a second at top speed. Green Hills puts a `sign_warning` 60 slices or more before its cones and stones.
- **Keep scenery away from a change of width.** `x` is measured in road widths, so a prop at `x` 1.8 stands about twice as far from the center on a road of 3.2 as on one of 1.55. Red Dunes has no cactus within 100 slices of the two places where its road changes width: its rows of cacti stop before them and start again after them (`from` and `to`).
- **Fuel limits the race length.** A full tank lasts about 200 seconds of full throttle, about 12,000 slices at `fuel_use` 1.0. Without a `pit`, keep laps × lap length well below that: Green Hills is 3 × 3250 = 9750. A nitro doubles the use for its 4.5 seconds. Slow driving on the grass burns more fuel per slice.
- **Solid props near the road get hit.** The car reaches ±1.9, so solid props within about ±2 can be hit by a car on the grass, as with the trees at ±1.7 in Green Hills. Put scenery that should never be hit farther out, or use a non-solid type.
- **Props on the same slice.** Props are added in this order: gantry, curve signs, rows, then segment props. On the same slice, the later ones are drawn on top.
- **Signs by hand.** The `sign` image points left. For a sign pointing right, add `"flip": true`.

## Format versions

- `version` is the version of the file format, and **1** is the only one so far. It is required in the track files, `tracks/props.json` and `tracks/championships.json`.
- A file with a higher version than the engine knows is rejected: `'version' 99 is newer than this engine reads (1); update the engine`.
- Unknown keys are not errors. They are logged as ignored and the rest of the file loads. So a file written for a later engine, with keys this one does not know yet, still loads here without the new features:

  ```json
  {
    "version": 1,
    "rivals": 19,
    "segments": [
      { "length": 300, "surface": "gravel" }
    ]
  }
  ```

  ```
  INFO: track: unknown key 'rivals' ignored
  INFO: segment 1: unknown key 'surface' ignored
  ```

- New stages will add keys this way, without breaking the tracks that exist. If a later change has to alter the meaning of existing keys, the version goes up, and the loader gets a step that converts older files, so version 1 tracks keep loading.
- Do not raise `version` yourself: it follows the engine.
