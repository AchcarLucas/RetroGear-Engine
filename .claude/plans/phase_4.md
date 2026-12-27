# Plan: phase 4 — music and sound

## Context
The game is silent: there is no sound code and no audio file. The user wants music, sound effects and the rest of the audio, and **every track must have its own background music**.

Decided with the user:
- **Style:** fast 16-bit rock/synth, with bass and drums up front, in the mood of 90s racing games.
- **24 different songs**, one composed for each track, delivered in batches of 4 (one cup at a time) so the user can listen and correct the course early.
- **Engines:** alone, the player's engine in the center and the rival's low, only when it is near. With two players, player 1 to the left and player 2 to the right.
- **Volume:** an OPTIONS screen on the title and in the pause, plus a mute key. The setting lasts until the game closes; `.env` holds the first value.

Everything is synthesized by our own script, so there is no new Python dependency and no download. All tunes are original: nothing copied or imitated from Top Gear or any other game (project rule).

**Main risk:** Claude cannot hear. Levels, clicks, loops and wrong notes can be measured, but only the user can say if something sounds good. That is why the plan stops for listening at several points.

Checked before planning: at the measured speed, pure Python renders a 75 s song with 6 voices in about 9 s; `ffmpeg` has the Vorbis encoder; `pygame.mixer` queues sounds without numpy; and SDL's `disk` driver opens, so what the game would play can be saved to a file.

## 1. How the sounds are made
Same idea as the art: an editable source in `raw/`, an exported file next to it.

| Folder | Source (`raw/`) | Export |
|---|---|---|
| `assets/music/` | `<name>.json`: tempo, instruments, patterns of notes, song order | `<name>.ogg`, stereo, 32 kHz, at most about 0.8 MB |
| `assets/sounds/` | `<name>.json`: waves, noise, pitch and volume envelopes | `<name>.wav`, mono, 32 kHz |

- New tool `.claude/scripts/render_audio.py`: renders one source or all of them (in parallel), and `--check` measures the result (see Verification). Song voices: lead, second lead or echo, chords, bass, drums (kick, snare, hats, toms), one free voice.
- Songs last 60 to 90 s with at least two themes and a break, because a race lasts 100 to 230 s. The tail of the last note is mixed into the start, so the loop has no gap.
- Total budget for `assets/music/`: 20 MB.

## 2. The songs
**24 race songs**, file name = track id. Tempo (BPM), scale and lead sound follow the place and its light:

| Cup | 1st race | 2nd | 3rd | 4th (pit) |
|---|---|---|---|---|
| Dawn | **Clover Vale**: 138, bright, light guitar-like lead | **Green Hills**: 150, major, the "main theme" of the game | **Salt Basin**: 144, wide and airy, long notes | **Red Dunes**: 152, desert scale, galloping bass |
| Compass | **Mesa Flats**: 156, dry blues-rock riff | **Palm Coast**: 146, sunny, syncopated chords | **Night Avenue**: 140, minor, pulsing synth bass | **Harbor Loop**: 160, mechanical drums, short riff |
| Neon | **Cactus Bend**: 148, slide-like lead over one long groove | **Coral Bay**: 142, relaxed, marimba-like voice | **Neon Mile**: 164, arpeggios, the most electronic | **Dockside**: 154, heavy, low riff, metal hits |
| Iron | **Dry Creek**: 158, shuffle rhythm | **Lagoon Pass**: 144, two moods taking turns, like its grass and sand | **Midnight Row**: 150, cold, sparse, tense | **Crane Yard**: 166, dense drums, call and answer |
| Sunset | **Rust Canyon**: 150, dramatic, minor | **Sunset Shore**: 140, warm, melodic | **Moonlit Coast**: 136, dreamy, soft lead | **Anchor Point**: 156, hopeful, rising chords |
| Storm | **Thunder Mesa**: 168, dark, tom rolls | **Palm Heights**: 158, climbing melody | **Blackout**: 162, the darkest, chromatic bass | **Lighthouse**: 172, the finale, quotes our own Green Hills theme |

**Other music:** `title` (title and menus), `cup` (cup tracks and standings), `winner` (winner and all cups), and short jingles: `jingle_finish`, `jingle_qualified`, `jingle_out` (disqualified or out of fuel).

**New track key:** `"music": "<name>"` in `tracks/<id>.json`. Without it, a home-made track plays the Green Hills song; `null` means no music. A name with no file is an error, listed like the others.

## 3. The effects
| Group | Sounds |
|---|---|
| Engine | `engine_<color>` for the 4 cars, one tone each: a sheet of 24 short loops, one per rpm step, split in code like a sprite sheet. Softer with the gas off |
| Car | gear change, nitro (start and burn), tire squeal (while `skidding`), grass rumble, brake, prop hit, car bump, engine dying (empty tank) |
| Race | countdown beeps and GO, final lap sting, place won, place lost, low fuel alarm, pit call, a whoosh when a car passes close |
| Pit | refuelling loop, tank full |
| Menus | move, confirm, back, locked car, points counting on RESULTS |
| Ambience (loops, low under the music) | `birds` (green hills), `wind` (deserts and mesas), `sea` (coasts and harbors), `night` (crickets and far city), `storm` (Thunder Mesa) |

New theme key `"ambience": "<name>"`; without it, none.

## 4. When things play
- Countdown: engines, ambience and beeps only. **The song starts at GO** and loops until the finish.
- Finish: the song fades and `jingle_finish` plays; an empty tank plays the engine dying and `jingle_out`. With two players the song goes on until both have ended.
- The fade to black also fades every sound. RESULTS plays `jingle_qualified` or `jingle_out`, then the `cup` music.
- Pause: the song pauses and the loops stop; resuming goes on from the same point.
- The title's demo race makes no engine sound.
- The rival, alone against the player, is heard only within a set distance, louder when closer.
- At most one hit, bump or place sound per car at a time. The music drops a little under the jingles and the GO.

## 5. Code
- `src/manager/sound_manager.py`, `SoundManager`: indexes and loads the audio files by name, like `AssetManager` (`src/manager/asset_manager.py`); registered in the locator as `'sounds'`, in `src/main.py` and in `boot()` of `capture_frames.py`. Without an audio device everything stays silent and the game runs as today.
- `src/retrogear/racing/sound_racing.py`, `SoundRacing`: decides **what** should sound. After each step it reads the state and compares counters that already exist (`hits`, `bumps`, `nitro_left`, `gear`, `lap`, `race.state`, `pit.stops`, position), as `HudRender.update()` does for its messages. It never writes to the race, so replays and captures do not change.
- `src/retrogear/render/sound_render.py`, `SoundRender`: plays it, once per frame in `RetroGearEngine.update()`. Fixed channels for each engine, squeal, grass, ambience and pit; the rest share a pool. The engine changes pitch by queuing the next loop when the current one ends, so there is no gap.
- `flow_racing.py`: `SCREEN_OPTIONS = 11`; title START / OPTIONS / QUIT, pause RESUME / RESTART / OPTIONS / TITLE and, in a cup, RESUME / OPTIONS / QUIT CUP. `confirm()` and `confirm_pause()` compare option names and no longer positions. ESC on OPTIONS goes back where it came from.
- `menu_render.py`: the OPTIONS screen, two bars (MUSIC and EFFECTS, 0 to 10, left and right) with a test sound on every change; a taller pause panel. `title_render.py` draws the third plate with no new art.
- `settings_racing.py`: volumes, distances, fades, and `F9` as the mute key (`M` is already player 2's nitro).
- `env_manager.py` and `.env.example`: `MUSIC_VOLUME=7` and `EFFECTS_VOLUME=8` (0 = off).
- `track_library_racing.py`: the keys `music` and `ambience`, with validation. The 24 track files get both.

**Capture tools:** `debug_state()` gains `music` (stage of the song playing, 0 for menu music, -1 for none), `sound_events` and `muted`, for `expect`. New option `--sound` in `capture_frames.py`: it runs a script in real time and saves what the game would play as a `.wav`. `highlight_gif.py --format mp4` can then include it, so the user can judge sound and image together.

## 6. Order of work and stops
1. **Sample, then stop.** The render tool, two songs (Green Hills and Night Avenue) and 8 effects (engine, nitro, gear, squeal, hit, countdown, menu, sea), in the scratchpad only. The user listens and corrects the style.
2. Code: loading, engine, effects, music by track, OPTIONS. The game works with the sounds that exist; while the phase is being built, a missing file is silence.
3. The remaining effects, ambiences, menu music and jingles. **Stop** to listen in the game.
4. The songs, one cup at a time, **with a stop after each**: Dawn, Compass, Neon, Iron, Sunset, Storm.
5. Final mix of all levels, capture scripts, `tracks/README.md` (the two keys and how to write a song), full run.

Only approved files enter `assets/`. The approval given in advance for the art of phases 2.7 and 3 does not apply here.

On approval, this plan is saved as `.claude/plans/phase_4.md`. `CLAUDE.md`, `README.md` and `changelog.txt` are left to `/update-docs`. No commits unless asked.

**Left out:** voices, saved settings, song names on screen, a different song on the last lap, separate outputs per player, MCP audio tools (`bfxr-mcp` can be added later if the user wants to edit effects by hand).

## Verification
Independent runs go in parallel (at most 6 of the 8 cores), with output in the scratchpad.
- **Files (`render_audio.py --check`):** no clipping, all songs at the same loudness (within 1 dB, `ffmpeg` `ebur128`), no jump at the loop point, length and size inside the limits, sources and exports in step. For the notes: everything in the song's scale except marked notes, and no harsh clash between melody and chord on the strong beats.
- **Different songs:** no two of the 24 share a melody or a drum and bass pattern, except the planned quote in Lighthouse.
- **Engine:** record a full acceleration through the gears with `--sound`: the pitch rises and drops with the gears, with no gaps or clicks.
- **Events:** new capture scripts `sound_race`, `sound_menu` and `sound_pit` check that each event fires once, at the right moment, and that every track plays its own song.
- **No regression:** all capture scripts pass and the race frames match today's (`--baseline`); only the title, the pause and OPTIONS may change. A race gives exactly the same result with and without sound.
- **No audio device:** the game starts and runs silent.
- **Speed:** step and frame times before and after, and no stutter when a song loads.
- **By ear:** the user, at each stop, with the files, a video with sound and `python3 -m src.main`.
