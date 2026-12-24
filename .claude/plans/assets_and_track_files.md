# Plan: organized assets folder and tracks loaded from files

## Context
Two requests from the user.

1. **Organize `assets/`.** Today it holds 35 PNGs in one flat folder, with every source file (`.pxo` / `.pvx`) together in `assets/raw/`. The code names assets in many places, so a move must not break the game.
2. **Build tracks from an external file, without touching code.** Today stage 1 lives in code: `TrackLibraryRacing.GREEN_HILLS_SEGMENTS` and the `add_trees`, `add_grass`, `add_obstacles` and `add_chevrons` functions. The prop types live in `SettingsRacing.PROP_TYPES`.
   - The format must also survive future stages: new themes, new props, rivals, pit stops, night.
   - Create a folder for the track files, with a `README.md` tutorial written once the solution is finished.

**What exploration found**
- Every image goes through `AssetManager.path(name)`, which returns `assets/<name>.png` (`src/manager/asset_manager.py`).
- The code uses only bare names (`'cone'`, `'tacho_sprite'`, `get_sequence('spark')`, `car_left_light`, ...). No Python file contains a path.
- Paths appear in other places:
  - the README galleries;
  - `CLAUDE.md`;
  - the pixel-art skill (`SKILL.md`, `references/project-art-style.md`, the usage text of `inspect_sprite.py`);
  - the `update-docs` and `commit` skills.
- The `.claude/plans/*.md` files and the old changelog entries are history and stay as they are.

## Decisions (user)
- **Raw sources:** a `raw/` folder inside each category, for example `assets/props/raw/cone.pvx`, which exports to `assets/props/cone.png`. The README rule "export to the parent folder of `raw`" still holds.
- **Placing props:** each segment holds its own list of props, positioned from the segment start. Repeating scenery (rows of trees and grass) goes in a separate track-wide list.

## Part 1: organize `assets/`

| Folder | Files (each with its sources in `<folder>/raw/`) |
|---|---|
| `assets/car/` | `car_straight`, `car_brake_lights`, `car_shadow` (and later `car_left_light`, `car_left_hard`) |
| `assets/effects/` | `nitro_flame_1-3`, `spark_1-3`, `tire_smoke_1-3` |
| `assets/hud/` | `font_main`, `font_speed`, `tacho_sprite`, `tacho_off`, `tacho_on`, `fuel_gauge_sprite`, `fuel_gauge_off`, `fuel_gauge_on`, `nitro_icon`, `fuel_warning`, `minimap_frame`, `turn_arrow`, `speech_bubble` |
| `assets/props/` | `sign`, `sign_warning`, `stone`, `cone`, `tree_model_1`, `grass_model_1`, `cactus`, `gantry_start` |
| `assets/landscapes/` | `landscape_1`, `landscape_2` |

**Moving the files.** Use plain `mv`, with no git commands; the user commits later with `/commit`, which stages each old path together with its new one so git records a rename. File names stay the same and nothing is deleted.

**Code change: only `AssetManager`.**
- At start-up it indexes every `assets/**/*.png` outside `raw/` folders, mapping name to path.
- `path()` and `exists()` read that index, so every bare name in the code keeps working. That covers `CarRender`, `HudRender`, `BitmapFontRender`, `BackdropRender`, the props and `get_sequence`.
- The track files (Part 2) also use bare names, so a later move never touches code or tracks.
- **Duplicate names:** a name found twice is logged (`logging.info`), and the first path in sorted order wins.

**Docs and skills that hold paths.** Agent A updates them, while I change `AssetManager`:
- `README.md`: gallery paths and the raw notes. The gallery groups stay as they are.
- `CLAUDE.md`:
  - the Assets section: `assets/<category>/<name>.png` with `assets/<category>/raw/<name>.<pxo|pvx>`, plus the list of categories;
  - the architecture line;
  - the `AssetManager` description.
- Pixel-art skill:
  - `SKILL.md` and `references/project-art-style.md`: where new assets and sources go;
  - `scripts/inspect_sprite.py`: only the usage examples. Its "refuse previews inside assets/" check already works with subfolders.
- `update-docs` skill: the gallery check uses `assets/**/*.png` without `raw/`.
- `commit` skill: "PNG together with its source in `<category>/raw/`".

**Pixelorama note for the user.** Each `.pxo` stores its own export folder, and those are already inconsistent today. After the move, set the export folder again in Pixelorama when re-exporting. The `.pxo` files themselves are not edited.

## Part 2: tracks from files

### Format: JSON
| Option | Verdict |
|---|---|
| **JSON** (chosen) | In the standard library, already used by the project (`src/json/logging/`), easy for a future track editor to write, clear errors with line and column. Drawback: no comments. A `"note"` key is allowed anywhere for that. |
| TOML | Has comments, but `tomllib` needs Python 3.11 or newer, and the project does not pin a version. |
| TXT DSL | Compact, but needs its own parser and error reporting, so more code to maintain. |
| YAML | Needs PyYAML, a new dependency. |

### Folder `tracks/` (repo root)
- `tracks/green_hills.json`: stage 1, reproducing the current track exactly.
- `tracks/props.json`: catalog of prop types (`sprite`: `scale`, `solid`). It replaces `SettingsRacing.PROP_TYPES`, so a new prop needs only its PNG and one line here.
- `tracks/README.md`: the tutorial, written last (Agent B).

### Schema, version 1
**Unit:** every distance is in **slices**, one road slice each. That is the `z` that the capture tool prints, about 1 m. Green Hills is 3250 slices long.

```json
{
  "version": 1,
  "id": "green_hills", "name": "Green Hills", "stage": 1, "laps": 3,
  "theme": { "backdrop": "landscape_1", "sky": "#87ceeb",
             "grass": ["#..", "#.."], "road": ["#..", "#.."], "kerb": ["#..", "#.."] },
  "start": { "gantry": "gantry_start" },
  "curve_signs": { "sprite": "sign", "min_curve": 0.35, "x": 1.4, "before": 40, "cover": 0.6, "every": 25 },
  "segments": [
    { "length": 300, "width": 1.35, "curve": 0.0, "hill": 0.0 },
    { "length": 200, "width": 1.35, "curve": 0.0, "hill": 0.0, "note": "cones before the sharp right curve",
      "props": [ { "sprite": "sign_warning", "at": 30, "x": 1.45 },
                 { "sprite": "cone", "at": 100, "x": -0.45 } ] }
  ],
  "rows": [
    { "sprite": "tree_model_1", "from": 40, "to": 3230, "every": 30, "x": [1.7, -2.1, 2.5, -1.7, 2.1, -2.5] },
    { "sprite": "grass_model_1", "from": 20, "to": 3240, "every": 35, "x": [-1.3, 1.3] }
  ]
}
```

**Segments**
- Keys: `length` (slices), `width` (1.0 is the base road, the lanes are `int(width)`), `curve` (positive bends right), `hill` (positive climbs).
- Optional: `props`, `colors` (overrides the theme on that segment), `curve_signs: false` (no automatic chevrons there), `note`.

**Props inside a segment**
- `sprite` (from the catalog).
- `at`: slices from the segment start. If a segment before it changes length, the prop moves with its own segment.
- `x`: -1 is the left road edge and +1 the right edge; beyond those is off the road.
- `flip`: optional.

**Rows (track-wide scenery)**
- `sprite`, `every`.
- `x`: a list that repeats in order, so sides and distances alternate.
- `from` and `to`: slices from the start line. By default they cover the whole lap.
- `flip`: optional.

**`curve_signs`.** The current automatic chevron rule, now driven by data.

**Theme**
- All keys are optional; missing colors come from `ColorPalette`.
- The sky color replaces the fixed `ColorPalette.SKY` in `RacingRender.render`.
- `laps` replaces `SettingsRacing.RACE_LAPS` for that track. The setting stays as the default.

### Code
- **`TrackLibraryRacing`** (`src/retrogear/racing/track_library_racing.py`) becomes the loader of the track library. The file and class are kept, since deleting files is not allowed.
  - New: `load(track: str)`, which takes an id from `tracks/` or a path to a `.json` file, plus `load_catalog()`, `validate(data) -> list[str]` and `build(data) -> TrackRacing`.
  - Kept and reused: `make_prop` (now reading the catalog), `make_gantry`, `segment_starts`, `add_chevrons` (parameters from `curve_signs`).
  - Removed: `GREEN_HILLS_SEGMENTS`, `add_trees`, `add_grass`, `add_obstacles` and `make_green_hills`. Their data moves to the JSON.
  - Props are added in the same order as today: gantry, chevrons, rows, segment props. That keeps drawing order identical when two props share a slice.
- **`TrackRacing`:** new fields `name`, `laps`, `sky`. `SegmentColorsRacing` is built from the theme and from each segment's `colors`.
- **`SettingsRacing`:** `PROP_TYPES` is removed (now in `tracks/props.json`).
- **`EnvManager` and `.env.example`:** new key `TRACK=green_hills`, defaulting to the same value.
- **`RetroGearEngine`:**
  - `setup_race()` calls `TrackLibraryRacing.load(env.TRACK)`;
  - `restart_race()` builds `RaceRacing(laps=track.laps)`;
  - `RacingRender` uses `track.sky`.
- **Errors**, following the `CLAUDE.md` rules (no try/except in `src/retrogear`):
  - `validate()` collects every problem with its location, for example `segment 5, props[2]: unknown sprite 'cones'`, and returns the list.
  - `load()` logs each problem, then raises one `ValueError` naming the file, so a broken track never starts.
  - Broken JSON raises the standard `json` error, which already gives line and column.
  - Unknown keys are only logged as "ignored", so files written for a later version still load.
- **Capture driver** (`.claude/scripts/capture_frames.py`):
  - `--track <id|path>` runs a script on any track; the default stays `green_hills`, so the 13 existing scripts are unchanged;
  - `--tour` captures the start of every segment, as contact sheets of the whole track for the author.

### Ready for stages 2, 3 and later
- **`version`.** A newer version is rejected with a clear message. When a format change breaks old files, the loader gets a `migrate_v1_to_v2` step, so old tracks keep working.
- **Unknown keys are ignored with a log line.** A later stage can add keys such as rival count, start grid, pit lane, road surface or night/fog without breaking the files that exist.
- **Shared prop catalog.** A desert stage only needs `cactus` and `landscape_2` named in its JSON; both exist and are unused today.
- **Bare asset names**, together with the Part 1 index, mean folders can be reorganized later without touching the tracks.
- **`id` and `stage`** are in every file for the future menu and championship order. For now the game runs the track in `.env` `TRACK`.
- **Determinism.** Rows are generated without randomness, so captures and F11 recordings stay exact. A future "scatter" option must carry a `seed` in the file.

## Order of work and agents
1. **Baseline, before any change.**
   - Run all 13 capture scripts with `--keep-frames` into the scratchpad (`base/`).
   - With a scratch script, dump the current track: segments, then every prop with sprite, z, x, flip, scale, solid and hit width, in insertion order. This is `track_old.txt`.
2. **Part 1.**
   - I move the files and add the `AssetManager` index.
   - **Agent A** (general-purpose), in parallel: updates the paths in the docs and skills listed above. It edits only those files, runs no git commands that change state, and leaves history files alone.
   - Check against the baseline, then review Agent A's diff.
3. **Part 2.** I write the loader, `tracks/props.json` and `tracks/green_hills.json`, plus the engine, env and driver changes.
   - The JSON is written by hand from the current code: the segments, rows for trees, wood and grass, and the segment props for signs, cones and stones.
4. **Verify** (next section).
5. **Agent B** (general-purpose): writes `tracks/README.md` in English, like the other docs, once the code is finished. It covers:
   - concepts: slices, `x`, segments, rows;
   - a step-by-step first track;
   - the prop catalog and how to add a new prop;
   - themes;
   - how to test with `--track` and `--tour`, and with `.env` `TRACK`;
   - a list of common errors.
   
   It must check every example it shows by running the driver on a scratch track outside the repo.
6. **Pointers.** I add to `README.md` and `CLAUDE.md`: the `tracks/` folder, the `TRACK` key, and the `--track` and `--tour` options. For the changelog, the user can run `/update-docs` afterwards.
7. **After approval, before starting:** save this plan as `.claude/plans/assets_and_track_files.md`, latest version only. No commit unless the user asks; `/commit` exists for that.

## Critical files
`src/manager/asset_manager.py`, `src/retrogear/racing/track_library_racing.py`, `src/retrogear/racing/track_racing.py`, `src/retrogear/racing/settings_racing.py`, `src/retrogear/engine/retrogear_engine.py`, `src/retrogear/render/racing_render.py`, `src/manager/env_manager.py`, `.env.example`, `.claude/scripts/capture_frames.py`, new `tracks/` (`green_hills.json`, `props.json`, `README.md`), plus the docs and skills from Part 1.

## Verification
- **Same game:** after Part 1, and again after Part 2, all 13 scripts run with `--baseline base` must report **0.00% changed**, and all `expect` checks must pass.
- **Same track:**
  - the props dump from the JSON track must be identical to `track_old.txt`: same segments, and same props in the same order;
  - the log must still say 17 segments, 3250 slices and 278 props.
- **Asset index:** it finds 35 names with no duplicates. Every name the code uses resolves to a file: car frames, sequences, HUD, props, backdrop.
- **Real entry point:** `SDL_VIDEODRIVER=dummy timeout -s INT 4 python3 -m src.main` reaches "race started".
- **A second track with no code change:** a scratch desert track outside the repo uses `landscape_2`, `cactus`, sand colors, 2 laps and a few cones. It runs with `--track <path>` and `--tour`, renders correctly, and a finish script ends after 2 laps.
- **Error checks:** scratch files with these mistakes must each give one clear message naming the file and location, and nothing starts:
  - an unknown sprite;
  - a missing `length`;
  - `at` outside the segment;
  - a bad hex color;
  - `version: 99`;
  - broken JSON.
  
  An unknown extra key must only log "ignored".
- **Conventions:** `grep` finds no `print` and no `smoothscale` in `src`, and no `try` in `src/retrogear`. The README gallery matches `assets/**/*.png` without `raw/`.
- **Tutorial:** I read `tracks/README.md`, then repeat its first example myself.
