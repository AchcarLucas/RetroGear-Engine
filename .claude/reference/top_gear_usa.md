# Reference notes: the first race group of the reference game (USA)

How the four tracks of the reference game's first group work, studied for phase 2.5 (`.claude/plans/phase_2_5.md`). These notes describe **how** the tracks work: pace, scenery types, obstacles, light, pit and laps. RetroGear's tracks stay original: do not reuse names, layouts, art, music or text from the reference (`CLAUDE.md`, "Reference game").

Times like `01:30` are video times. Distances are converted to RetroGear slices with the speed readout (slices per second = km/h ÷ 4, so 1 slice ≈ 1.11 m).

## 1. Source

- Video: "Top Gear (SNES) - Part 1: USA", channel MetalSmasherGaming, https://youtu.be/Hru6NR6a_NM (12:48). One player, automatic gearbox, red car, km/h, wins all four races.
- Studied on 2026-12-27 from the 240p video stream, with no audio:
  - an overview pass at 1 frame every 5 s (154 frames);
  - each race at 3 frames/s with near-duplicates dropped (1686 sampled, 1292 kept), for the player's top half;
  - the rival's bottom half at 1 frame/s;
  - zoomed HUD crops every 5 s.
- The frames and the per-race working notes stay in the scratchpad. Nothing from the video goes into the repository.

## 2. Race structure as seen

- **Before the group:**
  - name entry;
  - a gearbox choice per player (manual or automatic);
  - a car choice among 4 cars, each with stats: top speed, 0–100 time, tire grip, fuel consumption;
  - an options screen: players, skill level, country, speed unit, play (00:30–00:50).
- **Before each race:** an info screen (00:55, 02:50, 05:30, 08:20) showing:
  - the location;
  - the track outline with the start marked;
  - the lap distance in km, the lap record and the number of laps.
- **Start** (01:04, 03:02, 05:44, 08:33):
  - The view fades in.
  - The camera flies along the road to the back of the grid, with a big label naming the driver of each half (player, computer).
  - The grid holds still for about 4 s.
  - A countdown (3, 2, 1 in small text over the pack, seen in race 3 at 05:48) ends on a big `GO!`.
  - The grid has 20 cars, 3–4 abreast and staggered. The player starts at the back, 20th, beside the rival, 19th.
  - The rival's half shows `GEAR:n`: the computer rival drives a manual gearbox, and it never fires a nitro in the whole group.
- **During the race:**
  - **Position callouts:** a big ordinal in the middle of the view on every change of position. A strong start, with nitro at `GO`, goes from 20th to 1st in 6 to 11 s (01:12–01:17, 03:09–03:15).
  - **Lap messages:** blinking messages at the line: "n laps left", then "final lap" (01:31, 01:45).
  - **Fuel messages:** "fuel low" at about 25 % fuel, and "pits" with an arrow to the pit side before the pit entry when fuel is about 20 % or less (10:19, 10:29).
  - **Speech bubbles:** a short cheer when a nitro fires mid-race (01:27, 03:40, 06:16), and a taunt after an overtake (11:08).
  - **HUD:** no lap counter and no turn arrow. The timer runs for the whole race and never resets per lap. Curves are announced only by the chevron rows by the road.
- **Finish** (02:04, 04:40, 07:28, 11:29):
  - The camera parks on the line.
  - The player's car drives off or disappears, the final position blinks and the other finishers drive past.
  - The other half keeps racing until the rival finishes; then both halves fade out.
- **After each race:**
  - a results table of the top 10, with gaps to the winner and points 20, 15, 12, 10, 8, 6, 4, 3, 2, 1 (02:30);
  - then a ranking of all 20 drivers with cumulative points (02:40).
- **After the group:** a qualification screen for the next country, with a password (12:40).

| Race | Video | Look | Lap | Laps | Player's race time |
|---|---|---|---|---|---|
| 1 | 01:03–02:27 | desert, day | 1.20 km (~1080 slices) | 3 | 53.5 s (~18 s a lap) |
| 2 | 03:02–05:07 | green, palms, day | 2.40 km (~2160 slices) | 3 | 1:33.0 (~31 s a lap) |
| 3 | 05:43–07:57 | city at night | 2.46 km (~2215 slices) | 3 | 1:37.5 (~32 s a lap) |
| 4 | 08:33–12:12 | city and bay, day, wide road | 2.05 km (~1845 slices) | 6 | 2:52.3 (~29 s a lap, with one pit stop) |

For scale: Green Hills is 3250 slices (about 3.6 km) and Red Dunes 3500, about one minute a lap each. The reference laps are much shorter, from about 18 to 32 s, and the whole race lasts from 54 s to 3 minutes.

## 3. The four races

Patterns and proportions only, measured from the line. The detailed time lines stay in the scratchpad.

### Race 1: desert, a very short lap
- **Look** (01:06–02:24):
  - day, with a flat blue sky and a backdrop of large tan dunes;
  - sand ground with light and dark bands;
  - a long **green grass stretch** from about 58 % to 84 % of the lap, with a short sand patch inside it. Both changes are abrupt (01:23.0, 01:27.5).
- **Road:**
  - 4 lanes all the way, dark asphalt, red and white kerbs;
  - an **unmarked stretch** of about 175 slices with no lane lines at all; only the dashes go, the asphalt stays the same (01:20.0–01:22.5).
- **Pace:**
  - Lap of about 1120 slices (18 s).
  - **3 curves, all to one side** (left), about 41 % of the lap: two long curves of about 200 slices (strength 2–3) and one short, sharp curve of about 70 slices.
  - The sharp curve comes **blind**, right after a steep crest, through a dip, and ends just before the line (01:28.7–01:29.8).
  - The rest is flat. The longest straight is about 300 slices.
- **Props:**
  - tall cacti with arms, small yellow bushes, dark-green shrubs;
  - shrubs only on the grass, cacti only on the sand (01:15–01:35);
  - chevron rows on the outside of every curve.
- **Obstacle:**
  - one field per lap of low striped barricades, staggered across all 4 lanes as a slalom, about 115 slices long, always with a free path (01:21.0–01:22.7);
  - it sits on the unmarked stretch, and the vanishing lane lines, about 80 slices before the first barricade, are the only warning;
  - a hit costs an AI car about 25–60 km/h (bottom half, 01:29).
- **Fuel:** about 13 % of the tank per lap, so a full tank lasts about 8 laps. No pit.

### Race 2: green hills with palms
- **Look** (03:02–05:07):
  - day; a pale sky band over **ochre rolling hills** (with a lettered sign on one hill), and deep blue sky above them;
  - the same dark-green grass all lap long.
- **Road:** 3 lanes all the way, no width or surface change.
- **Pace:**
  - Lap of about 2100 slices (31 s).
  - **6 curves, 5 right and 1 left**, about 42 % of the lap.
  - The first half is a zig-zag of three long, strong curves (about 195, 205 and 245 slices). The second half has three short ones (about 115, 60 and 55), split by straights of 140 to 440 slices.
- **Hills:**
  - all in the first 40 % of the lap: a gentle crest after the line, then **two sharp blind crests, each leading straight into a strong curve** (03:11.0, 03:20.7);
  - at each one the backdrop drops out of view and only the upper sky shows;
  - the second half is flat.
- **Props:**
  - rows of tall palms close to the road on both sides, about 20–25 slices apart;
  - round trees set back;
  - big low bushes in clusters, and small stones scattered on the grass;
  - chevron rows on every curve (03:12–03:40).
- **No obstacles and no pit.** Fuel: about 24 % per lap.

### Race 3: a city at night
- **Look** (05:44–07:55): night from start to finish, drawn with a palette and one effect:
  - a sky gradient from black at the top to blue at the horizon;
  - a city skyline strip with lit windows;
  - black-green ground and black asphalt with no visible bands;
  - grey lane dashes, and kerbs in dark red and grey (06:02.7).
- **Light pools:** every car sits in a **pool of light** the shape of its shadow, where the road shows its day colours: grey asphalt, bright red and white kerb, green verge (06:58.0, rival half).
- **No fog and no fade:** the far road is drawn to the horizon (06:02.7, 07:19.0).
- **Unlit sprites:** cars and props keep their day colours; the chevron boards are only darker, and the lamps have no glow.
- **Road:** the lap alternates between 3 lanes and a **very wide road of 6–8 lanes**. Every change happens behind a crest or at a curve exit, so it is never seen happening (06:00.5, 06:09, 06:16.2, 06:19.6).
- **Pace:**
  - Lap of about 2150 slices (32 s).
  - **7 curves, 6 left and 1 right**, about 38 % of the lap, in two kinds: short kinks of about 45 slices and long curves of 130–205 slices.
  - The one right curve is the sharpest, and it is followed at once by a left: an S.
  - One curve tightens at its end (06:14.6).
- **Hills:**
  - the first third of the lap is flat;
  - the second half is a roller-coaster of about 4 crests, a dip and small bumps, on the longest straight (about 570 slices), where the nitro is used (06:16–06:22).
- **Props:**
  - long rows of street lamps whose arms reach over the road;
  - fire hydrants alternating sides just past the kerb, about 25–40 slices apart;
  - low text billboards;
  - clusters of small striped hazard boards off the road, before the road narrows;
  - chevron rows (06:00–06:24).
- **No obstacles on the road and no pit.** Fuel: about 24 % per lap, so the race uses about 72 % of the tank. The rival's half shows "fuel low" near the end (07:46).

### Race 4: a bay city, a wide road and a pit stop
- **Look** (08:33–12:12):
  - day; a sky gradient from deep blue at the top to light azure at the horizon;
  - a backdrop of high-rises over a band of water, with one large landmark structure that slides with the curves;
  - flat green grass all lap long.
- **Road:**
  - **5 lanes** for most of the lap;
  - a **7-lane zone** of about 70 slices before the line, where the grid stands;
  - a **3-lane neck** of about 50 slices right after the line (09:05.7, 09:31.7).
- **Pace:**
  - Lap of about 1800 slices (28 s).
  - **8 curves, 6 left and 2 right**, short (typically about 65 slices) and only about 30 % of the lap.
  - The sharpest is a long left about 90 slices after the line.
  - The player never brakes.
- **Hills:**
  - about **7 crests per lap**, one every 260 slices, 3 of them blind;
  - a climb usually starts at a curve exit, and the crest comes right after it.
- **Props:**
  - dense rows of street lamps with arms over the road;
  - small yellow hydrants;
  - rows of round trees, set back;
  - clusters of tall towers close to the road;
  - warning triangles;
  - checkered pit boards;
  - chevron rows (08:40–09:02).
- **Obstacles:** three fields of low striped blocks per lap, always with a free path (08:48–09:05):
  - a long dense field staggered across all 5 lanes, with no warning;
  - a few blocks in the two right lanes **hidden behind a blind crest**, announced by warning triangles about 150 slices before;
  - a few blocks in the left lanes before the grid zone.

  A hit cost the rival about 140 km/h (11:48).
- **Pit:**
  - On the right, about 20 % into the lap: the outer lane behind a line of barrels on the road, after the checkered boards.
  - The car switches to a top-down view of the pit lane (a black cut in, a fade out), brakes over painted words, stops in a box marked by a striped bar, refuels while it stands still, and drives out.
  - The refuel runs at about 8 % a second, about 11 times the burn rate.
  - The player stood 2.5 s and took about one lap of fuel (14 % → 36 %), so the race ended with the tank about empty.
  - The stop cost about 8 s; the timer keeps running. The rival's stop cost about 13 s and three places (10:33–10:42, rival 10:58–11:08).
- **Fuel:** about 20 % per lap, so a tank lasts about 5 laps and the 6-lap race needs exactly one stop.

## 4. Patterns across the group

- **Lap and race length:** laps of about 1100 to 2200 slices (18–35 s); 3 laps, and 6 on the last track; a race lasts from about 1 to 3 minutes.
- **Curves:**
  - 3 to 8 per lap, 30–42 % of the lap;
  - **almost all to one side** (3 of 3, 5 of 6, 6 of 7, 6 of 8), so the minimap is a clean loop;
  - long curves are about 130–245 slices, kinks 45–65.
  - A good driver takes every curve flat out, or at most lifts in the longest one. The challenge is the line through traffic and obstacles, not braking.
- **Warnings:** every curve has a row of chevrons on its outside, from about 20–55 slices before it to its end, one every 13–45 slices. There is no HUD turn arrow. A warning sign stands before obstacles only when a crest hides them.
- **Hills:**
  - sharp crests, often blind, often right before a strong curve or an obstacle field;
  - tracks keep one half flat and put the hills in the other;
  - at a sharp crest the backdrop drops out of view.
- **Width:** each track has one main width (3, 4 or 5 lanes). Changes are abrupt and hidden behind crests or curve exits. The grid zone may be wider.
- **Ground:** one ground colour per track. The desert track alternates sand and grass in long stretches.
- **Start line:** on a straight, from 25 to 280 slices after the last curve; the grid stands right behind it.
- **Fuel:**
  - about 0.75 % of the tank per second of racing, so a tank lasts about 130–145 s;
  - the first three races fit in one tank (38–72 % used);
  - the 6-lap race needs one stop.
  - In RetroGear terms that is a `fuel_use` of about 1.4–1.5 (a tank lasts about 200 s at 1.0).
- **Field:**
  - the bots run 15–25 % slower than a good player, so the leader laps backmarkers from lap 2 or 3;
  - the AI cars hold lanes and thread the obstacle fields;
  - the rival climbs steadily through the field and finishes 2nd or 3rd.
- **Nitro:** about +80–100 km/h, built up over 4.5–5 s, then a **slow decay over 10–20 s**, which carries the extra speed through the next curves (01:27–01:39, 09:03–09:21).

## 5. Gap table

Cost: S is a small change in one or two modules, M touches several modules or needs tuning, L is a new system.

| # | Feature | Seen in | RetroGear today | Where it would go | Cost |
|---|---|---|---|---|---|
| 1 | Sky as a two-colour gradient (and the upper sky shown at crests) | races 2, 3, 4 | one flat `sky` colour | `theme.sky` also takes a pair (top, horizon); sky fill in `RacingRender`; `TitleRender`'s dithered sky as a model | S |
| 2 | Night palette: dark ground and road, grey dashes, dark kerbs, skyline backdrop | race 3 | possible already with theme colours, except the dash colour (always white) | `theme` colours plus a new optional `lane` colour; new backdrop art | S |
| 3 | Light pool under each car at night (day colours in the shadow's shape) | race 3 | missing | a new `theme.night` flag; `CarRender` and `TrafficRender` draw a lit patch under each car | M |
| 4 | Fog, far-road fade, headlight beams | not in this group | missing | not needed for these tracks | — |
| 5 | A stretch of road with no lane lines | race 1 | missing (always drawn) | a new segment key, e.g. `lane_lines: false`; `RacingRender.render_stribe_track_line` | S |
| 6 | Width changes hidden behind crests; 3/5/7+ lanes; a wide grid zone | races 3, 4 | done (`width`, `WIDTH_EASE`) | data only | — |
| 7 | Ground colour changing along the lap | race 1 | done (segment `colors`) | data only | — |
| 8 | Fields of striped blocks staggered across the lanes | races 1, 4 | done for solid props on the road, and bots dodge props | data, plus one new prop image | — (art) |
| 9 | Blind crests before curves or obstacles | races 1, 2, 4 | done (hills, crest clipping, backdrop tied to the far road) | data only; check the slopes | — |
| 10 | New props: palm, round tree, bush, shrub, street lamp with arm, hydrant, billboard, hazard board, tower, striped block | all | `tree_model_1`, `grass_model_1`, `cactus`, `stone`, `cone`, `sign`, `sign_warning`, `sign_pit`, `barrel_stack` | `pixel-art` skill and `tracks/props.json` | art |
| 11 | New backdrops: ochre hills, night skyline, a city over water | races 2, 3, 4 | `landscape_1` (green hills), `landscape_2` (desert) | 1024×64 strips, `pixel-art` skill | art |
| 12 | Big position callout on every change | all | missing | `HudRender` | S |
| 13 | Blinking "n laps left" / "final lap" at the line | all | `LAP n/N` in the corner | `HudRender` | S |
| 14 | "Fuel low" and "pits →" messages before the pit | race 4 | a `PIT!` bubble and the fuel gauge | `HudRender` (`needs_pit` exists) | S |
| 15 | Speech bubbles: a cheer on nitro, a taunt after an overtake | all | `OUCH!`, `PIT!` | `HudRender.say`, with original short lines | S |
| 16 | Nitro with a longer push and a slow decay | all | 2.5 s at 1.3× top speed, then about 2 s back down | `SettingsRacing` (`NITRO_DURATION`, a separate nitro decay), `PlayerRacing`; re-tune Red Dunes' fuel | M |
| 17 | Pre-race camera fly-in with a label per half | all | the race opens on the grid with a countdown | `ViewRender` / engine start state | M |
| 18 | Finish camera parked on the line | all | the `FINISH!` banner between checkered strips (decided in phase 2) | `ViewRender` | M |
| 19 | Pit on the road with a top-down stop and partial refuel | race 4 | done, in RetroGear's own style (with a crew) | nothing | — |
| 20 | Bots slow enough to be lapped | all | bots run the balanced EMBER car | `SettingsRacing` / `DriverRacing` tuning; changes every track | M |
| 21 | Points, results with gaps, ranking, qualification, password | all | missing | championship (out of phase 2.5) | L |
| 22 | Track info screen: distance, lap record | all | the track menu shows the outline, name, laps and pit | `MenuRender.render_track` (distance only: a lap record needs saving) | S |
