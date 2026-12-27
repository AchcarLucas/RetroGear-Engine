# Plan: phase 2.6 — 16 new tracks, variations of the 4 from phase 2.5

## Context
Phase 2.5 added 4 tracks: Mesa Flats, Palm Coast, Night Avenue and Harbor Loop (stages 3–6). The user wants **16 more tracks based on those 4**, as variations, with names and details left to me, and asked to **focus only on the new tracks**.

So this phase is **data only**: 16 files in `tracks/`, using the existing format, props and backdrops.
- No engine code, no new art, no new track keys, no change to the 6 existing tracks.
- "Variation" means the same family (scenery, backdrop, props, kind of road) with **its own layout, its own light and one idea of its own**. No re-coloured or mirrored copies.

## The 16 tracks
Four groups of 4 races, stages 7–22, each with one track per family in the order of phase 2.5, so the harbor with the pit always closes a group. Difficulty grows from group to group.

| Stage | Name (`id` in snake_case) | Family | Laps × lap | Light and colours | Its own idea |
|---|---|---|---|---|---|
| 7 | Cactus Bend | mesa | 4 × 1350 | clear morning, pale sand | one very long opening bend between dense cacti; a light slalom |
| 8 | Coral Bay | palm | 3 × 1930 | noon, turquoise sky, **white sand** instead of grass | flowing curves, almost flat: the easy one |
| 9 | Neon Mile | night | 3 × 2095 | violet to magenta sky | a 700-slice, seven-lane straight with 3 soft crests: the nitro track |
| 10 | Dockside | harbor, **pit left** | 6 × 1650 | grey-blue overcast | short straights, two small block fields |
| 11 | Dry Creek | mesa | 5 × 1250 | hot noon, orange ground | dips through dry creek beds (green `colors`), stones on the road |
| 12 | Lagoon Pass | palm | 3 × 2100 | early morning, soft green | sand and grass alternate; five lanes on the straights, three in the curves |
| 13 | Midnight Row | night | 4 × 1750 | near black, cold blue | three lanes all lap and 10 curves: the narrow one |
| 14 | Crane Yard | harbor, **pit right** | 5 × 1900 | dusty yellow haze, concrete-grey ground | three dense block fields between towers |
| 15 | Rust Canyon | mesa | 4 × 1600 | **sunset**, red ground | three-lane canyon with rows of stones at the kerb, opening to five lanes |
| 16 | Sunset Shore | palm | 3 × 2150 | **sunset**, orange to pink sky | long rolling hills on a 360-slice straight |
| 17 | Moonlit Coast | night, **with palms** | 3 × 2200 | moonlight blue ground and sky | the night palette on a palm coast: palms, bushes, few lamps |
| 18 | Anchor Point | harbor, **pit left** | 5 × 2000 | dawn, pink horizon | many short crests, one hiding blocks |
| 19 | Thunder Mesa | mesa | 5 × 1500 | storm, slate sky, dark sand | two slaloms and two very sharp lefts, one behind a crest |
| 20 | Palm Heights | palm | 3 × 2200 | deep blue sky, dark green | three blind crests, each before a strong curve |
| 21 | Blackout | night | 4 × 1950 | the darkest, dark red kerbs | block fields at night; width steps behind crests |
| 22 | Lighthouse | harbor, **pit right** | 6 × 2045 | clear late afternoon, golden horizon | the finale: a bit of everything, the longest race |

Races last about 1:30 to 3:25 at top speed, plus the stop in the harbors. Names are at most 13 characters, so they fit the track menu at double size.

### Layouts (already checked)
`S` straight, `R`/`L` curve, slices `@` strength. Hills, dips and width steps go **inside** the straights, without changing lengths. I ran all 16 through the same math as `HudRender.build_minimap_points`: **no outline crosses itself**, and the closest two stretches come is 6.1 px of the 31×22 px minimap (the 6 current tracks: 1.5 to 9.1).

| Track | Sequence |
|---|---|
| Cactus Bend | S140 R220@.40 S120 R70@.55 S200 L50@.35 S80 R160@.45 S90 R60@.6 S160 |
| Coral Bay | S160 R150@.40 S90 R150@.45 S260 L70@.4 S90 R180@.5 S150 R60@.5 S70 R90@.45 S410 |
| Neon Mile | S200 L160@.5 S100 L60@.45 S700 L170@.5 S120 R45@.45 S90 L150@.45 S300 |
| Dockside | S110 L65@.5 S130 L80@.5 S160 L60@.45 S60 R50@.4 S120 L110@.55 S200 L70@.5 S70 L60@.4 S305 |
| Dry Creek | S150 L120@.5 S100 L70@.6 S230 R40@.4 S60 L150@.5 S90 L80@.4 S160 |
| Lagoon Pass | S120 R60@.5 S80 R70@.5 S200 L80@.5 R200@.5 S290 R90@.6 S100 L60@.45 S60 R170@.5 S300 R80@.4 S140 |
| Midnight Row | S120 R50@.55 S90 R60@.5 S110 L45@.5 S70 R110@.5 S180 R50@.6 S80 R60@.45 S130 L45@.45 S60 R120@.5 S150 R55@.5 S165 |
| Crane Yard | S100 R60@.5 S180 R120@.5 S90 R55@.45 S260 L60@.45 S50 R140@.55 S180 R60@.5 S60 R65@.45 S420 |
| Rust Canyon | S160 R90@.6 S140 R180@.45 S160 L60@.5 R140@.5 S230 R70@.6 S100 R90@.4 S180 |
| Sunset Shore | S180 L200@.45 S240 L60@.5 S120 R80@.45 S100 L220@.5 S360 L130@.45 S90 L60@.5 S310 |
| Moonlit Coast | S150 L70@.5 S90 L160@.45 S330 R60@.5 L170@.5 S180 L50@.55 S260 L190@.5 S60 R50@.4 S160 L60@.45 S160 |
| Anchor Point | S110 L150@.45 S120 R60@.5 S70 L120@.55 S240 L60@.5 S100 L60@.5 S180 L90@.5 S80 R45@.4 S60 L80@.45 S375 |
| Thunder Mesa | S120 L70@.65 S170 L60@.5 S220 R50@.45 S70 L180@.5 S200 L80@.65 S80 L60@.45 S140 |
| Palm Heights | S130 R160@.5 S170 R80@.6 S190 L70@.5 S150 R200@.55 S330 R70@.55 S140 L50@.45 S60 R170@.55 S230 |
| Blackout | S140 R60@.6 S160 R150@.5 S200 L60@.65 R130@.5 S290 R60@.5 S120 R160@.5 S110 L45@.45 S50 R70@.5 S145 |
| Lighthouse | S120 R60@.55 S140 R70@.5 S200 L55@.5 S80 R130@.6 S250 R60@.5 S90 L50@.45 S60 R110@.55 S130 R60@.5 S380 |

These are starting points: a length or strength may change in tuning, and the outline check runs again after every change.

### Rules for every track
Taken from `tracks/README.md` and the current tracks:
- **Family base:** road width, kerbs, `curve_signs` and prop rows start from the matching phase 2.5 file; only the palette changes with the light.
- **Backdrops:** mesa `landscape_3`, palm `landscape_4`, night `landscape_5`, harbor `landscape_6`. Harbors and mesas stay in daylight or dusk, because their backdrops are drawn lit; if a palette clashes with its backdrop, the palette changes.
- **Hills:** eased in and out (±0.08–0.14, then ±0.25–0.45), never on a curve.
- **Obstacles:** always a free lane that can be reached from the previous row; a `sign_warning` before any field behind a crest.
- **Width steps:** behind a crest or at a curve exit, with no scenery within 100 slices, except the lamps and hydrants at the kerb that Night Avenue already uses.
- **Pit:** seven lanes from 60 slices before it to its end, ending 90 slices before the line, on the **inner** side of the lap, so its signs never meet the chevrons of the main curves.
- **Fuel (starting `fuel_use`, tuned by driving):**
  - no pit: 50–80 % of a tank per race, so about 1.1 to 1.5;
  - harbors: exactly one stop, so about 1.85 (Dockside), 1.9 (Crane Yard), 1.8 (Anchor Point) and 1.5 (Lighthouse).
- **Originality:** no sequence repeats a run from `.claude/reference/top_gear_usa.md`, and no names come from the reference game.

## Files
- **New:** `tracks/<id>.json` × 16, formatted like `tracks/mesa_flats.json` (one segment per line, with notes).
- **New:** `.claude/scripts/capture_scripts/<id>/race.txt` × 16, plus `pit_stop.txt` for the 4 harbors, modelled on `harbor_loop/`.
- **Changed:** `tracks/README.md`: the track table and the two sample messages that list the ids.
- **On approval:** this plan is saved as `.claude/plans/phase_2_6.md`.
- **Not touched:** `src/`, `assets/`, `tracks/props.json`, the 6 current tracks. `CLAUDE.md`, `README.md` and `changelog.txt` are left to `/update-docs`. No commits unless asked.

The track menu needs no change: it lists every file in `tracks/` by stage. It shows one track at a time, so 22 tracks means more presses of left/right (it wraps around). A faster menu would be a separate request.

## Order of work
1. Draft the 16 files in the scratchpad with a throwaway generator (eased crests, rows that skip width steps) and run them by path (`--track <file.json>`).
2. Work group by group (7–10, 11–14, 15–18, 19–22): tour, fix the look, drive, tune fuel and obstacles.
3. Copy the finished files to `tracks/`, add the capture scripts, update `tracks/README.md`.
4. Hand over one contact sheet of the 16 tracks and one GIF per group (`highlight_gif.py`), so the look can be judged in motion.

## Verification
- **Outline:** the crossing and clearance check on the 16 final files, plus the 16 minimaps seen in the track menu.
- **Look:** `capture_frames.py --track <id> --tour --verbose` on each: no unknown keys, no stretched kerbs, no props jumping at width steps, readable road and kerbs in every palette (above all the sunset, storm and night ones).
- **AI race on each** (`race.txt`): all 20 cars finish, none runs dry, the autopilot has no hits; on the harbors every car stops, at most twice.
- **Like a player, on each:** a full race with the gas held down, steering and the 3 nitros:
  - no pit: it finishes with fuel left;
  - harbors: it runs dry without a stop and finishes with one full refuel; the car is taken into the pit at full speed.
- **Curves:** the sharpest ones (0.6–0.65) with TIDE, the car with the least grip: hard, but passable by lifting.
- **No regression:** `git status` shows only the files above; the main script folder still passes (`menu_flow` opens the longer track list).
- **By eye:** the user plays them with `python3 -m src.main`.
