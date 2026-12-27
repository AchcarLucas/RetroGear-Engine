---
name: new-track
description: Guide the user through a new RetroGear-Engine race track, from the idea to a track ready to drive - ask how they want it (place, light, pace, scenery, sprites, song, name, cup), show how to describe it, propose a plan with a map, build tracks/<id>.json, draw missing sprites with the Pivxel MCP, compose the song, test it like a player and hand it over. Use when the user types /new-track or asks to create, design or get help with a new track, map, circuit or stage. Not for tuning one value of an existing track.
argument-hint: "[optional: describe the track you want, or 'surprise me']"
---

# Create a new track, together with the user

You lead, the user decides. Ask, explain what each choice does to the race, propose, and stop for approval at the points marked **STOP**. Talk in the user's language. Files, notes and the plan are in English.

**Sources of truth. Read them, never guess and never copy their rules here:**

| For | Read |
|---|---|
| The JSON format, props, themes, songs, cups, error messages | `tracks/README.md`, before writing any track |
| A good example | `tracks/clover_vale.json` (no pit), `tracks/harbor_loop.json` (pit, obstacles) |
| Sprites and backdrops | the `pixel-art` skill, before any art |
| Song format and instruments | the top of `.claude/scripts/render_audio.py` and its `PRESETS` |

**Always:**
- Everything is original: no layout, name, art or tune from Top Gear or any other game or record. If the user asks for a copy, offer the same mood instead.
- A track is data. If an idea needs a new road feature or any change in `src/`, say so and ask first.
- Do not change existing tracks, assets or songs. `.env` is off limits.
- Nothing is written to the project before the user approves it: drafts live in the scratchpad (step 4).
- No commits.

## 1. Tell the user how to ask

If the message already describes a track, take what it says, skip the questions it answers, and go to step 2 for the rest. If it says "surprise me" (or the like), choose everything yourself and go to step 3.

Otherwise, open with a short guide like this one, in the user's language:

> You can describe the track in your own words, or just answer my questions. Anything you leave out, I choose.
> - **Place and time of day:** "a canyon at sunset", "a harbor on a gray morning"
> - **Pace:** short or long lap, fast and flowing or full of tight curves, easy or hard
> - **One idea of its own:** "a very long straight for the nitro", "blind crests before every curve"
> - **What stands by the road, and on it:** palms, towers, stones to dodge
> - **Song:** a mood or a style, not the name of a real song: "calm, with a guitar", "fast and dark, electronic"
> - **Name:** yours, or I suggest some
>
> Example: *"A coast at dawn, medium lap, wide and easy, with one tight S at the end. Palms and a new sprite: a beach hut. A light, happy song. You pick the name."*

Then ask right away. Do not wait for the user to come back with a perfect description.

## 2. Ask

Use `AskUserQuestion`, in at most three rounds, and only for what is still open. Every option says what it means **in the race**. The user can always type their own answer. Adapt the options to what was already said.

**Round 1: the race**

| Question | Options to offer |
|---|---|
| Place | green hills or farmland; desert or mesas; coast or harbor; city at night |
| Light | the 3 or 4 that suit the place: morning, noon, sunset, overcast or storm, night |
| Pace | short laps (about 20 to 25 s, 4 to 6 laps); medium (30 to 37 s, 3 or 4 laps); long (50 to 60 s, 3 laps) |
| Its own idea | 3 ideas that fit the place and that no current track has as its main one (see the table in `tracks/README.md`) |

**Round 2: what it looks and sounds like**

Check first whether Pivxel answers (step 5), so the option about new sprites tells the truth.

| Question | Options to offer |
|---|---|
| Difficulty | easy (wide, soft curves, clear road); medium; hard (narrow, sharp curves, blind crests, obstacles) |
| Scenery and obstacles (several answers) | the groups of `tracks/props.json` that suit the place, by what they look like, such as "palms and bushes" or "road blocks on the road"; and **new sprites (needs the Pivxel MCP)** |
| Song | 3 or 4 styles that suit the place, such as fast rock with guitars, electronic, calm and melodic, dark and tense. Say in the question that they can also reuse a song of the game or have none |
| Pit stop | none; a pit on the main straight, with one stop needed |

If they want new sprites, ask which ones, and whether the car crashes into them or drives through.

**Round 3: name and place in the game**

| Question | Options to offer |
|---|---|
| Name | 3 suggestions of yours; their own through the free answer |
| Where it goes | **a new cup of its own** (recommended for a single track: a cup can have 1 to 4 races, and the other cups stay as they are); **in place of a track of a cup** (that one leaves the menu, but its file stays); **outside the cups** (played directly, not in the menu) |

- **Name:** two short words in English like the others, at most 13 characters, only what the font has: A to Z without accents, digits, spaces. The `id` is the name in snake_case. Check that no track, song or image uses it.
- **Cups:** each track belongs to one cup, and the last race of a cup has a pit stop. Keep both, or tell the user which one their choice breaks. A new cup needs a name of at most 13 characters, in capitals. There is no limit of cups, and a new one goes at the end of the list, so the numbers of the others stay the same for the capture scripts; if it becomes the last cup, `cup_final.txt` and the wrap in `menu_flow.txt` need the new number.

## 3. Propose the plan

Turn the answers into numbers, and draft the road in the scratchpad.

**Starting points, taken from the current tracks:**

| Choice | Numbers |
|---|---|
| Lap | 60 slices a second at top speed: short 1150 to 1500 slices, medium 1750 to 2200, long 3200 to 3500 |
| Race | 90 to 205 s in all |
| Width | 1.55 (3 lanes) is the usual, 2.2 (5 lanes) easier; 3.2 (7 lanes) for the pit or a nitro straight |
| Curves | 5 to 9 a lap, most to one side: soft 0.4, strong 0.5, very sharp 0.6 to 0.65. 45 to 90 slices is short, 150 to 220 long |
| Hills | eased in and out: 10 slices at ±0.08 to ±0.14, 20 at ±0.25 to ±0.45, 10 eased again. Every climb has its drop |
| Fuel | without a pit, 50 to 80 % of a tank a race; with one, about 1.45 tanks. `check_track.py` prints the tanks: adjust `fuel_use` |

**Habits of the project (each one came from a mistake or a choice of the user):**
- The outline never crosses or touches itself. Prefer round, open shapes.
- No hill on a curve, and a crest hides something: a curve, a width step, an obstacle field with a `sign_warning` before it.
- Obstacles always leave a free lane that can be reached from the row before.
- No scenery within 100 slices of a width step, except lamps and hydrants at the kerb.
- Night uses only `landscape_5`: the other backdrops are drawn lit.
- The pit goes on the inner side of the lap and ends 90 slices before the line.
- The track has its own layout, light and idea. It is never a recolored or mirrored copy of another one.

**Check the layout and draw its map:**

```
.venv/bin/python3 .claude/skills/new-track/scripts/check_track.py <file.json> --map <scratchpad>/map
```

Fix every `PROBLEM`. For a `NOTE`, fix it or have a reason. The loader accepts only songs and images that exist, so until step 4 the draft uses an existing song and existing props. Look at the map with the Read tool.

**STOP: show the plan and ask for approval.** One screen, in the user's language:
- name, place, light, laps, seconds a lap and a race, difficulty, pit;
- the lap told as a drive, in 4 to 6 lines ("after the start, a long right; then a blind crest...");
- the absolute path of the map picture: yellow is the start, blue the crests, green the pit;
- props used, and new sprites to draw;
- the song: speed, mood, main instruments;
- where it goes in the game, and what that changes.

After approval, save the plan as `.claude/plans/track/<id>.md`, in English and short.

## 4. Build it in a draft copy

New sprites and songs only load from `assets/`, so work in a copy of the project. The files then have their final paths, and the project stays clean.

```
rsync -a --exclude .git --exclude .venv --exclude .env --exclude __pycache__ ./ <scratchpad>/draft/
```

From here on, run the tools **from inside the draft**, with the Python of the project (`<repo>/.venv/bin/python3`, absolute and in quotes) and every `--out` outside the draft too.

Write `tracks/<id>.json` like `clover_vale.json`: one segment per line, a `note` on each part of the lap, `stage` one above the highest, and `"music": "<id>"` once the song exists.

## 5. New sprites (only if the plan has them)

**Pivxel is needed.** Load `mcp__pivxel__get_canvas_state` (with ToolSearch if it is deferred) and call it. If the tool is missing or gives an error, tell the user, before anything else:

> To draw new sprites I need the **Pivxel MCP**. Open the Pivxel app, turn on the `pivxel` server in `/mcp`, and tell me when it is ready. If you have a drawing open there, save it first.

Then offer the choices: wait for Pivxel, go on with the sprites that exist, or have the user draw them in Pixelorama from your description. Never switch to another way of drawing on your own, and go on with the road meanwhile.

With Pivxel, follow the `pixel-art` skill. For each new prop, in the draft: the PNG in `assets/props/`, the `.pvx` in `assets/props/raw/`, and its line in `tracks/props.json`. A new backdrop is 1024×64 and mirrored.

**STOP: show each new sprite in the game**, beside the car, not only as a sheet. If something looks bad, first offer to simplify it or take it out.

## 6. The song (unless they reuse one, or want none)

1. **Write** `assets/music/raw/<id>.json` with its own melody, groove and **opening**. The check does not compare how songs begin, so read the first bars of the songs closest in style.
2. **Render and check:**
   ```
   python3 .claude/scripts/render_audio.py <id>
   python3 .claude/scripts/render_audio.py --check
   ```
   Run the check **without a name**: with one name, it does not compare the song with the others. A song is at most 1 MB, which the check enforces; the folder has no limit.
3. You cannot hear. Say so, and say that nobody has listened to the song yet.

## 7. Test it like a player

Write `.claude/scripts/capture_scripts/<id>/race.txt`, modelled on `clover_vale/`. With a pit, model `race.txt` and `pit_stop.txt` on `harbor_loop/`. `expect music==` takes the stage of the track.

Run the layout check first. The others are independent, so run them at the same time, in one tool call:

| Check | How | What must be true |
|---|---|---|
| Layout | `check_track.py <id> --gas <scratchpad>/gas` | no `PROBLEM`. It also writes the script of the fuel check |
| Look | `capture_frames.py --track <id> --tour --verbose --out ...` | no `unknown key`. In the sheets: readable road and kerbs, no props on the road by mistake, none jumping at width steps |
| AI race | `capture_frames.py <the folder of its scripts> --track <id> --out ...` | exit 0: all 20 cars finish, none runs dry, no hits; with a pit, every car stops, at most twice |
| Fuel of a person | without a pit: `capture_frames.py <scratchpad>/gas/<id>_gas.txt --track <id> --out ...` (gas held down, 3 nitros; the AI lifts and saves fuel). With a pit: `check_track.py` says between 1 and 2 tanks, and `pit_stop.txt` goes in at full speed | exit 0: it finishes with fuel left. Hits only count here if there are no obstacles in the middle of the road |
| Sharp curves | the sharpest one, with `set car=2` (TIDE, the least grip) | hard, but it can be done by lifting |

When you write a script of your own, remember that the grid is **behind** the line: `z` starts near the end of the lap, so wait for `z<100` before the first `wait_until z>=...`.

Fix, then run again what the fix touches. If a check still fails, say so.

**STOP: show the track in motion.**

```
python3 .claude/scripts/highlight_gif.py --track <id> --format both --sound --out <folder outside the draft>
```

Give the absolute paths of the GIF, the MP4 (with the song) and the `.ogg`, and the command to drive the draft:

```
cd "<draft>" && START_SCREEN=race TRACK=<id> "<repo>/.venv/bin/python3" -m src.main
```

Ask about the road, the look and the song, each on its own. Change what they ask and show it again.

## 8. Put it in the project

Only after approval. If the project changed since the copy, merge by hand instead of copying over `props.json`, `championships.json` or a doc. From the draft, bring only:

- `tracks/<id>.json`;
- `assets/music/<id>.ogg` and `raw/<id>.json`;
- each new sprite, its `raw/` source, its line in `tracks/props.json`, and its line in the gallery of `docs/assets.md`;
- `.claude/scripts/capture_scripts/<id>/`;
- `tracks/README.md`: the track table, the number of tracks, the two sample messages that list the ids, and the prop table if there are new props;
- `tracks/championships.json`, only if the user chose a cup.

Then, in the project:
1. Run the scripts of the track again.
2. If a cup or an existing prop line changed, also run the whole `capture_scripts/` folder, and look at the cup screens (`set screen=3`, `set cup=<n>`).
3. `git status --short` lists only the files above and the plan.

## 9. Hand it over

In the user's language, briefly:
- what the track is, and how to drive it: `START_SCREEN=race TRACK=<id> python3 -m src.main`, or through its cup;
- the files created and changed;
- what was tested, and what was not. If the user has not listened to the song, say so;
- next steps, which only they start: `/update-docs`, then `/commit`. `/preview --track <id>` puts the track in the README GIF.
