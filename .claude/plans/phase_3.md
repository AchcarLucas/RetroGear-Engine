# Plan: phase 3 — championships

## Context
Today the menu picks one track, and after the race there is nothing more to play for. The user wants a **championship mode**: cups of 4 races with points, a choice of cup at the start (in place of the password of the reference game), a winner screen, and moving on to the next cup.

**Runs after phase 2.7** (`.claude/plans/phase_2_7.md`, approved, not built yet). It needs what 2.7 adds: every car ends the race, `FieldRacing.all_ended`, final `standings` and `SCREEN_ENDING`.

Decided with the user:
- The menu chooses a **cup, not a track**. All cups are open from the start: no password, no saved progress.
- 6 cups of 4 tracks. The first one gets **2 new tracks**, so all 24 tracks belong to exactly one cup.
- **Each race: finish in the top 5, or you are disqualified** and the cup ends there, back to the title.
- **The cup: 1st, 2nd or 3rd in total points** goes on to the next cup; below that, back to the title. Points restart in every cup.
- **No second chance**: a race cannot be restarted. An empty tank has no finish, so it disqualifies.
- The winner screen shows an original driver celebrating, in the color of the winning car. The reference picture is only an idea of the moment: no wreath, bottle, checkered logo wall, pose or text copied from it.

## 1. The cups
New file `tracks/championships.json` (`version`, then a list of `id`, `name`, `tracks`):

| # | Cup | Races (the last one always has a pit stop) |
|---|---|---|
| 1 | DAWN CUP | **Clover Vale** (new), Green Hills, **Salt Basin** (new), Red Dunes |
| 2 | COMPASS CUP | Mesa Flats, Palm Coast, Night Avenue, Harbor Loop |
| 3 | NEON CUP | Cactus Bend, Coral Bay, Neon Mile, Dockside |
| 4 | IRON CUP | Dry Creek, Lagoon Pass, Midnight Row, Crane Yard |
| 5 | SUNSET CUP | Rust Canyon, Sunset Shore, Moonlit Coast, Anchor Point |
| 6 | STORM CUP | Thunder Mesa, Palm Heights, Blackout, Lighthouse |

**The 2 new tracks** are data only, with the art that exists. Both outlines were checked with the minimap math: no crossing, and at least 7.9 px between two stretches (six current tracks measured: 0.8 to 8.4).

| Track | Stage | Idea | Laps × lap | Sequence (`S` straight, `R`/`L` curve, slices @ strength) |
|---|---|---|---|---|
| Clover Vale | 23 | green farmland in the early morning (`landscape_1`), three to five lanes, soft hills: the easy opener | 3 × 1980 | S130 R140@.45 S150 L50@.40 S140 R180@.50 S290 R120@.55 S50 L50@.45 S170 R130@.45 S380 |
| Salt Basin | 24 | pale salt ground at dawn (`landscape_2`), wide road, long sweeping curves, a few stones | 3 × 2210 | S170 L170@.40 S190 L110@.50 S130 R50@.40 S250 L230@.45 S160 R50@.45 S140 L170@.50 S390 |

They follow the rules of phase 2.6 (eased hills outside curves, a free lane past every obstacle, `fuel_use` for 50–80 % of a tank). `stage` is only a sort key, so no existing file is renumbered.

## 2. Points and rivals
- **Points:** 20, 15, 12, 10, 8, 6, 4, 3, 2, 1 for the first ten. A bot out of fuel gets 0, whatever its place.
- **Tie:** more wins, then more second places and so on, then the better place in the last race.
- **Same 20 drivers all cup long:** 18 bots with a name and a color, the rival (or player 2) and the player. Names, all original: ECHO, FLINT, JUNO, ONYX, TALON, SABLE, ROOK, BRISK, CORSO, MARLO, NIMBUS, ODESSA, PIXEL, RAVEN, VEX, ZEPHYR, DASH, KESTREL.
- **Who is fast changes per race.** Today bot 1 is always the fastest, so the same bots would take the same points four times. Each race now shuffles which driver takes which grid slot: its strength in this cup, plus or minus 6 places, drawn with `MathTools.hash01`. The slots keep their speeds and habits, so **racing and balance do not change**, only who sits in each car. The player still starts 20th beside the rival.

Simulated with that spread (1500 cups per row, assuming the bots finish in slot order):

| Player's places | On the podium (goes on) | Wins the cup |
|---|---|---|
| 2nd in all four | 100 % | 3 % |
| 3rd in all four | 99 % | 0 % |
| 2nd, 3rd, 4th, 5th | 96 % | 0 % |
| one win, three 5th places | 92 % | 0 % |
| 4th in all four | 69 % | 0 % |
| 5th in all four | 8 % | 0 % |

So 5th place keeps the player alive in a race, but the podium takes at least a good result or two.

## 3. Flow
```
TITLE → PLAYERS → CAR + GEARBOX → CUP → CUP TRACKS → RACE → (2.7: fade, ENDING) → RESULTS

RESULTS     below 5th → DISQUALIFIED → TITLE
            top 5     → STANDINGS
STANDINGS   races 1 to 3 → CUP TRACKS (next race)
            race 4       → WINNER
WINNER      4th or lower in the cup → TITLE
            1st, 2nd or 3rd         → CUP TRACKS of the next cup
            1st, 2nd or 3rd in the last cup → ALL CUPS → TITLE
```
| Screen | What it shows |
|---|---|
| **CUP** (takes the place of TRACK, same number 3) | the 6 cups in a list; under it, the 4 tracks of the chosen cup |
| **CUP TRACKS** (7) | 4 cards: outline, name, laps, length in km, number of curves, `PIT`, `NIGHT`. It comes back before each race as `RACE 2/4`, with the next card lit and the player's place on the ones already raced |
| **RESULTS** (5) | as today, with driver names and a points column. A line under 5th place, and `QUALIFIED` or `DISQUALIFIED: TOP 5 NEEDED` at the bottom, in place of AGAIN / CARS / TITLE. Only ENTER |
| **STANDINGS** (8) | the 20 drivers: points of each race and the total, with a line under 3rd place |
| **WINNER** (9) | the driver celebrating in the winner's color, with confetti; the winner's name, the player's place and points, and `NEXT: <cup>` or `TOP 3 NEEDED` |
| **ALL CUPS** (10) | the final celebration: champion of all, with the player's place in each cup raced since the title |

- The winner screen always shows who **won** the cup (1st), even when the player goes on in 2nd or 3rd. A disqualified player does not see it, because the cup stops before its end.
- **Two players:** each scores alone and they go on as a team: one of them in the top 5 is enough in a race, and one on the podium is enough in the cup.
- **Car and gearbox** are chosen once and kept until the title.
- **Pause in a cup:** RESUME / QUIT CUP. ESC on CUP TRACKS goes back to CUP before race 1, and opens the same panel after it.
- **`START_SCREEN=race`** still opens `.env` `TRACK` directly, without a cup, and keeps its pause menu with RESTART. This is now the only way to drive a single track or a home-made one.

To know: the user can start at the last cup and see ALL CUPS after winning only that one, and 3rd place there is enough. This follows the rules as asked; the list of cups raced on that screen makes it clear.

## 4. Code
New modules in `src/retrogear/racing/`:
- `championship_library_racing.py`, `ChampionshipLibraryRacing`: reads and validates `championships.json` (exactly 4 known tracks per cup, unique ids, names of at most 13 characters) and lists every problem, like `TrackLibraryRacing`.
- `championship_racing.py`, `ChampionshipRacing`: the state of one cup, with no drawing. It holds the race number and the points and places of the 20 entries. Methods: `grid_drivers()` (who takes each slot), `score(field)` (called once per race, when RESULTS opens), `ranking()`, `race_passed()` (a human in the top 5 of the race), `finished`, `cup_passed()` (a human on the podium).

New renderer in `src/retrogear/render/`:
- `championship_render.py`, `ChampionshipRender`: CUP, CUP TRACKS, STANDINGS, WINNER and ALL CUPS. `MenuRender` hands these screens over to it and shares its panels, headings and `track_outline`.

Changed:
- `settings_racing.py`: `POINTS`, `RACE_QUALIFY = 5`, `CUP_QUALIFY = 3`, `CUP_FORM = 6`, `DRIVER_NAMES`.
- `racer_racing.py`: `entry` (who it is during the cup, equal to `grid_index` outside one) and `name`.
- `field_racing.py`: `FieldRacing(..., drivers=None)`. Without `drivers`, the grid and colors are exactly today's.
- `flow_racing.py`: the new screens, an explicit "back" for each screen in place of `screen - 1`, and the current `ChampionshipRacing`. `RESULTS_OPTIONS` goes away.
- `retrogear_engine.py`: `start_race()` takes the track and drivers from the cup; scoring when 2.7's ending opens RESULTS; debug keys `cup`, `cup_race`, `cup_points` for `set`, and `cup`, `cup_race`, `points`, `cup_place` in `debug_state()`.
- `track_library_racing.py`: `list_tracks()` leaves out `championships.json`; `track_info()` also gives length, curves and night.
- `tracks/README.md`: the 2 tracks, and how to write a cup.

## 5. Art (with the `pixel-art` skill)
| Asset | Size | Notes |
|---|---|---|
| `driver_win_<n>` (2 frames) | about 96×112 | original driver with a closed helmet, raising a trophy; suit in red, blue, yellow, silver and purple (`driver_win_<n>_<color>`), in a new folder `assets/drivers/` |
| `trophy_icon` | 16×16 | for STANDINGS and ALL CUPS, in `assets/hud/` |

Confetti and backgrounds are drawn by code over the scene the menus already use. Drafts go to the scratchpad, and **I stop for the user's approval** before anything enters `assets/`.

## Order of work
1. Phase 2.7, finished and checked.
2. The 2 new tracks.
3. Cup data, points, drivers and grid.
4. Flow and screens, with a plain placeholder for the driver.
5. Art, then the approval stop.
6. Capture scripts, `tracks/README.md`, final run.

On approval, this plan is saved as `.claude/plans/phase_3.md`. `CLAUDE.md`, `README.md` and `changelog.txt` are left to `/update-docs`. No commits unless asked.

**Left out:** saved progress, passwords, lap records, single-track mode in the menu, bots getting faster from cup to cup, sound.

## Verification
Independent runs go in parallel (at most 6 of the 8 cores), with `--out` in the scratchpad.
- **New tracks:** outline check on the final files, `--tour`, an AI race where all 20 cars finish, and a drive like a player with the gas held down.
- **Points:** a throwaway script checks the totals of a whole cup against the finishing orders, plus ties, a bot with an empty tank inside the top 10 and two players.
- **Whole cups:** the autopilot drives all 6 cups. Every race gives 20 places, points restart in each cup, and the same cup played twice gives the same table.
- **Every way out:** 5th and 6th place in a race, an empty tank, 3rd and 4th in the cup, quitting from the pause, the last cup, and two players with only one of them qualified.
- **New scripts:** `cup_flow` (title to race 2, like a player), `cup_winner`, `cup_disqualified`, `cup_failed`, `cup_final`, and `race` for the 2 tracks. `menu_flow` is rewritten for the new screens. The help of `capture_frames.py` gets the new `set` keys.
- **No regression:** every race script passes, and its frames match the ones from after 2.7, because outside a cup the grid is unchanged.
- **By eye:** contact sheets of the 6 screens (names fit, tables line up), then the user plays a cup with `python3 -m src.main`.
