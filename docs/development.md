# Development

Debug keys, tools that run the game without a window, Claude Code commands and the history of the project. Back to the [main README](../README.md).

- [Debug keys](#debug-keys)
- [Running the game without a window](#running-the-game-without-a-window)
- [Race highlights](#race-highlights)
- [Claude Code commands](#claude-code-commands)
- [Plans and changelog](#plans-and-changelog)

## Debug keys

They work with `DEBUG_MODE=true`, which is on in `.env.example`.

| Key | Action |
|---|---|
| F12 | Save a screenshot of the 256×224 image to `CAPTURE_DIR` |
| F11 | During a race: start recording the inputs (restarts the race), press again to save `record_<date>_<time>.txt` to `CAPTURE_DIR` |

`CAPTURE_DIR` defaults to the system temp folder (`retrogear_captures`).

## Running the game without a window

`capture_frames.py` plays a recording or an input script, saves contact sheets of the captured frames and the game state, and exits with 1 when a check fails. The script format is described at the top of the file.

**Replay a recording:**

```
python3 .claude/scripts/capture_frames.py <record_file.txt> --out <folder outside the repo>
```

A recording keeps the players, cars and gearboxes of the race. It names its track at the top, but replays on Green Hills unless you pass `--track` (for example `--track red_dunes`). A race recorded in a cup replays as a single race, with the default colors of the bots.

**Run the input scripts.** They are in `.claude/scripts/capture_scripts/`, one per feature: pass a file or the whole folder.

- The main folder runs on Green Hills. The scripts for another track are in a subfolder named after it, such as `capture_scripts/red_dunes/`: run them with `--track red_dunes` (running the main folder does not include them).
- A script can press every key of the game: the race, the gears, the menus and the second player's (`p2_<action>`).
- It can also keep fewer bots, place the rival, or let an AI driver take a player's car (`set traffic`, `set rival_gap`, `set autopilot`, `set autopilot_2`).
- It can pick the race choices (`set players`, `set car`, `set car_2`, `set gearbox`, `set gearbox_2`), open a screen (`set screen`) or prepare a cup (`set cup`, `set cup_race`, `set cup_points`).
- With `--sound`, one script runs in real time and what the game would play is saved as a `.wav`.

**Check a track.** `--track` picks the track, and `--tour` captures the start of every segment:

```
python3 .claude/scripts/capture_frames.py --track <id | file.json> --tour --out <folder outside the repo>
```

## Race highlights

To save the best moments of a race (overtakes, nitro, curves) as a GIF or MP4, also without a window:

```
python3 .claude/scripts/highlight_gif.py [record_file.txt] [--moments n] [--format gif|mp4|both]
```

The AI drives, unless you pass an F11 recording, of one or two players (`--track` picks the track, as above). The files go to `retrogear_captures` in the system temp folder (`--out` picks another folder, outside the repo). It needs `ffmpeg` in the PATH. An MP4 can have the sound of the game too (`--sound`). The other options are described at the top of `highlight_gif.py`.

## Claude Code commands

| Command | What it does |
|---|---|
| `/new-track` | [Guides you through a new track](new_track.md). Also starts when you ask for one in your own words |
| `/update-docs` | Refreshes `CLAUDE.md`, `README.md`, the pages in `docs/` and `changelog.txt` from the changes made since the last changelog entry, and the GIF of the README when the game changed |
| `/preview` | Replaces that GIF with the best moment of a race |
| `/commit` | Splits the current work into small commits in the project's message format. It never pushes |
| `/pull-request` | Writes the title and description of a pull request for you to paste into GitHub. It never creates it |

The last four run only when you type them.

## Plans and changelog

`changelog.txt` at the root of the repository is a dated log of changes.

The project's plans are in `.claude/plans/`, one file per plan, each in its final approved version (earlier drafts are not kept):

- `initial_setup.md` — the initial request (in Portuguese) to analyse the project and set up Claude Code (`CLAUDE.md` and the pixel-art skill), moved here from `.claude/plan.md`
- `claude_code_setup.md` — the approved plan for that setup: `CLAUDE.md`, the pixel-art skill and its references, and the sprite checker script
- `phase_1_sprites.md` — the sprites phase 1 still lacked (car turn frames, start gantry, warning sign, car shadow), and the decision to draw the car at half size in the game
- `phase_1.md` — the phase 1 code plan: the playable time trial, the capture tool, input scripts, record and replay
- `assets_and_track_files.md` — assets sorted into category folders, and tracks loaded from JSON files in `tracks/` (format, prop catalog, validation, tutorial)
- `opponents_split_screen.md` — the race against 19 AI cars (18 bots and a rival), the always-on split screen (you on top, the rival below), car-vs-car bumps, the position readout and the colored car sprites
- `preview_museum.md` — the page in `preview/` that keeps every past README GIF, with the date and commit of each one
- `car_turn_sprite.md` — the turning car sprite (`car_left_light`, mirrored for the right) in the five car colors, and the nitro flames placed on it
- `phase_2.md` — phase 2, a complete game: the title screen and menus, pause and results, four cars, the manual gearbox, two local players, the pit stop and the new Red Dunes track, plus the driving-feel changes asked for after playing it
- `phase_2_5.md` — phase 2.5, four new tracks (Mesa Flats, Palm Coast, Night Avenue and Harbor Loop) with their props and backdrops, and what came with them: night, two-color skies, big messages, a longer nitro, and the start and finish cameras
- `phase_2_6.md` — phase 2.6, 16 more tracks (stages 7 to 22), made only with track files: variations of the four tracks of phase 2.5, each with its own layout, light and idea
- `phase_2_7.md` — phase 2.7, fixes: tire smoke only while the car leans into a curve, results with a place for all 20 cars and a time for every finisher, and cars out of fuel that no longer block the road
- `phase_3.md` — phase 3, championships: six cups of four tracks with points, the standings and winner screens, and two new tracks (Clover Vale and Salt Basin)
- `phase_4.md` — phase 4, music and sound: a song for each of the 24 tracks, engines, effects and ambiences, the OPTIONS screen, and the script that makes them all

The plans of single tracks, made with `/new-track`, are in `.claude/plans/track/`, one file per track, named after its id:

- `track/rolling_surf.md` — Rolling Surf (stage 25), an easy stormy coast with five waves in a row, its song, and the Solo Cup it is raced in

`.claude/reference/` holds the study behind phase 2.5: notes on how the tracks of the original *Top Gear* work. The tracks here are original.
