# Create a new track with Claude Code

Back to the [main README](../README.md).

The `/new-track` skill helps you make a track, from the idea to a race you can drive. You say what you want, and Claude asks for the rest, draws the layout, builds the track file, makes the song and tests it. You do not need to know the JSON format. To write a track by hand instead, follow the tutorial in [`tracks/README.md`](../tracks/README.md), which the skill also uses as its rules.

In Claude Code, from the project folder, type one of these (or just ask for a new track in your own words, in any language):

```
/new-track
/new-track a coast at dawn, medium lap, wide and easy, with one tight S at the end
/new-track surprise me
```

## How to describe the track

Say as much or as little as you like. Claude asks about what is missing, and you can always answer "you choose":

| Tell it | For example |
|---|---|
| Place and time of day | "a canyon at sunset", "a city at night" |
| Pace and difficulty | "short laps, full of tight curves", "long and flowing, easy" |
| One idea of its own | "a very long straight for the nitro", "blind crests before every curve" |
| Scenery and obstacles | "palms and bushes", "stones on the road to dodge" |
| New sprites, if any | "a beach hut by the road" |
| Song | a mood or a style, not a real song: "calm, with a guitar", "fast and dark, electronic" |
| Name | yours (up to 13 characters, no accents), or let Claude suggest some |
| Where it goes | in a new cup of its own (a cup has 1 to 4 tracks), in place of a track of a cup, or outside the cups |

## What happens next

Claude works in a copy of the project, and stops for your approval along the way:

1. **Questions**, in up to three short rounds.
2. **The plan**, with a map of the lap. *You approve it*, and it is saved in `.claude/plans/track/<id>.md`.
3. **New sprites**, only if you asked for them, shown in the game. *You approve them.*
4. **The road and the song**, tested in full races without a window.
5. **The track in motion**: a GIF, a video with the song, and a command to drive it. *You approve it or ask for changes.*
6. **The files go into the project.** Nothing is committed.

## What it needs

- `ffmpeg` in the PATH, for the song and the video, and `rsync`, for the copy.
- **The Pivxel MCP, only for new sprites:** open the Pivxel app and enable the `pivxel` server in `/mcp`. Without it, the track can use the sprites that already exist.
- Your ears: Claude cannot hear, so listen to the song before you approve it.

## Driving and checking the track

To drive the finished track without changing `.env`:

```
START_SCREEN=race TRACK=<id> python3 -m src.main
```

The skill has a tool of its own, which you can also run on a track you wrote by hand. It checks that the outline never crosses itself, estimates the race time and the fuel, and draws a map of the lap:

```
python3 .claude/skills/new-track/scripts/check_track.py <id | file.json> --map <folder outside the repo>
```
