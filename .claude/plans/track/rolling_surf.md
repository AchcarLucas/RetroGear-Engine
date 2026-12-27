# Track: Rolling Surf

A stormy harbor coast whose main idea is a roller coaster: five waves in a row, each one higher than the last. The easy one of the stormy tracks.

## The race
- Stage 25, `tracks/rolling_surf.json`, 1500 slices: 5 laps of about 25 s, about 2 minutes in all.
- Five lanes (`width` 2.2) all along, no obstacles, no pit: a tank lasts the race with the gas held down.
- The lap:
  1. a short start straight and a soft right;
  2. a single low swell;
  3. a short left, the only one, then a long right;
  4. the coaster: five waves on a straight, from `hill` 0.25 to 0.6;
  5. a flat stretch, to see the next curve;
  6. two soft rights and the straight to the line.
- No hill on a curve, and the outline never crosses itself.

## The look
- Nothing by the road or on it (the user's choice): no scenery, no curve signs. Only the start gantry stays. The HUD arrow warns of the two strongest curves.
- Backdrop `landscape_6` (harbor and sea) under a dark gray sky, `storm` ambience. The golden hills of `landscape_4` looked too sunny.
- No new sprites.

## The song
- `rolling_surf`: melodic and epic, about 152 bpm in G minor. Brass and guitar carry a melody that climbs in waves over rock bass and drums.

## In the game
- A cup of its own with one race, `SOLO CUP`, the last of the list (7 of 7). ALL CUPS now comes after it.
- The capture scripts that count 6 cups (`cup_final.txt`, the wrap in `menu_flow.txt`) take the new number.
- A one-race cup without a pit stop is an exception to the habit of the other cups, chosen by the user.
