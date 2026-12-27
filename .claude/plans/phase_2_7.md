# Plan: phase 2.7 — adjustments and fixes

## Context
Two problems the user found while playing:
1. **Curve smoke without turning.** Tire smoke keeps coming out after the steering key is released. It must show only while the car is drawn leaning into the curve. Cause: `PlayerRacing.update_skid` keeps it alive for `SKID_HOLD` = 0.6 s after the last turning step, a choice made in phase 2 so that tapping the key would not make it blink.
2. **Results without times.** The RESULTS screen stops the race, so cars still on the track show `-` forever.
3. **A dry car can block the road** (found while measuring this plan). On Blackout, with the player stopped without fuel, the other 19 cars queued behind that car for good and none finished.

Decided with the user:
- After the finish, ENTER fades the race to black, the rest of the race is simulated fast behind the black screen, and RESULTS opens already complete, as in the reference game.
- **At most about 3 s from ENTER to RESULTS**, in every case. What does not fit is estimated.
- **The race always ends for every car.** A points system will come later and needs everyone's final place and time, so nothing can skip this step.

## 1. Smoke only while the car leans
`src/retrogear/racing/player_racing.py`
- `update_skid`: the smoke ends at once when the car is off the road (as today), when `turn == 0`, or when it leans against the curve (`side != 0 and turn != side`).
- `skidding`: also requires `turn != 0`, so the pit branch of `update`, which does not call `update_skid`, follows the same rule.

`src/retrogear/racing/settings_racing.py`
- `SKID_HOLD` 0.6 → 0.33, the life of one puff (`CarRender.SKID_TIME`). It now only lets the last puffs fade when the curve itself ends and the car is still leaning. Update its comment.

Consequences:
- It applies to every car, because `CarRender` and `TrafficRender` both read `car.skidding`.
- Tapping the key through a curve now makes the smoke stop and start with the leaning frame.
- Handling does not change. Smoke from braking, launching and the grass is separate and stays.

## 2. Fade to black, finish the race, open RESULTS
Flow: `FINISH!` screen → ENTER → fade (0.4 s, race frozen) → black screen while the others finish → RESULTS with all the times.

`src/retrogear/racing/settings_racing.py`
- `ENDING_FADE = 0.4`: seconds of the fade.
- `ENDING_SPEED = 20`: race steps per simulation step behind the black screen.
- `ENDING_LIMIT = 45.0`: race seconds simulated exactly; the cars still running after that get an estimated time. It counts race time, not clock time, so a race always gives the same result.

`src/retrogear/racing/flow_racing.py`
- New screen `SCREEN_ENDING = 6`, so the other numbers (used by `set screen=`) do not change.
- While it is on, `update` drops the menu keys, ENTER and ESC included.

`src/retrogear/racing/field_racing.py`
- New property `all_ended`: every racer has finished or run dry. From then on `standings` is final: the place of all 20 cars, and `race.total_time` of each finisher. This is what a points system will read.
- New `finish_remaining()`: estimates the cars still running after `ENDING_LIMIT`. Time so far + distance left / the car's own average pace + one pit stop if its tank does not reach the finish (`DriverRacing.fuel_per_slice`, `PIT_FUEL_RATE` and the roll-in and roll-out times). They join `finish_order` by that time, so they always come after the cars that really crossed the line. A stuck car also gets its time here.
- New `on_road` list, used instead of `racers` for the AI steps, the contacts and the traffic checks of `DriverRacing` (`car_ahead`, `lane_pace`, `lane_clear`):
  - in a race, it leaves out the cars that ran dry, so they no longer block anyone (fix 3);
  - behind the black screen, it also leaves out the cars that have finished, which makes each step cheaper.

`src/retrogear/engine/retrogear_engine.py`
- ENTER after the race goes to `SCREEN_ENDING` instead of `SCREEN_RESULTS`.
- Extract `step_cars(delta_time)` from `step_race`: the humans (`step_human`), then `field_racing.update`, in the same order. `step_race` calls it.
- New `step_ending(delta_time)`: counts the fade, then runs up to `ENDING_SPEED` calls of `step_cars`. It opens `SCREEN_RESULTS` when `all_ended`; at `ENDING_LIMIT` it calls `finish_remaining()` first.
- `render_canvas`: during the fade it draws the race with the darkness over it, as the pause does; after it, only the black screen.

`src/retrogear/render/menu_render.py`
- New `render_ending`: the growing darkness, then black with a small `CARS STILL RACING` and the count of cars in (`14/20`). The demo race behind the menus is neither stepped nor drawn here.
- `render_results` does not change. It simply always gets a finished race.

What stays the same:
- Same physics, AI, pit stops and fixed step in the simulated part. The only difference from waiting at the line is that finished cars are off the road.
- The 4 s parked camera and the `FINISH!` screen with the player's own laps.
- With `START_SCREEN=race` there is no RESULTS screen, so nothing changes there.

Three limits to know about:
- A car that ran dry stays visible where it stopped, but the others drive through it. In practice only player 2 can see that, when player 1 is out of fuel (or the other way round).
- A car that runs dry has a final place (by distance, after the finishers) but no time, because an empty tank ends its race. It keeps showing `NO FUEL`.
- Leaving through the pause menu (RESTART or TITLE) still abandons the race, with no results.

Measured (about 0.6–1.1 ms per race step on this computer):

| Player's race | Race left for the others | How the times come |
|---|---|---|
| Finishes 6th or 7th | 18–30 s | all exact, about 1–2 s of black screen |
| Wins | 28–54 s | exact; at most the last few cars are estimated, close to the line |
| Runs dry at the start | 135–270 s | mostly estimated, about 3 s |

Quality of the estimate in that last, worst case, against the full simulation of 5 tracks: the first draft put at most 2 of the 19 cars out of place, by one position, with times 2 to 7 s too short on races of 175 to 280 s. The error is nearly the same for every car because the draft used top speed as the pace. Using each car's measured pace should reduce it.

A slower computer takes longer than 3 s: the limit is in race time, to keep the result deterministic.

## 3. Capture scripts
- `.claude/scripts/capture_scripts/curve_smoke.txt`: it now expects `skidding==0` right after the key is released and `skidding==1` when it is pressed again. The other checks stay.
- New `.claude/scripts/capture_scripts/results_times.txt`, from the menus like a player:
  - autopilot to the finish, ENTER, a capture in the middle of the fade and one on the black screen, where ENTER and ESC do nothing (`screen==6`);
  - `wait_until screen==5 timeout=5`, then `expect finished_cars>=20` at once, and a capture of the table;
  - AGAIN opens a fresh race (`state==0`, `finished_cars==0`).
- `menu_flow.txt`: waits for `screen==5` after ENTER instead of expecting it at once.
- `.claude/scripts/capture_frames.py`: only if its help text lists the screens.

## Out of scope
- `CLAUDE.md`, `README.md` and `changelog.txt` are left to `/update-docs`. No commits unless asked.
- No new art, no track changes, no change to the results layout.

On approval, this plan is saved as `.claude/plans/phase_2_7.md`.

## Verification
Before editing, run the scripts once to keep a baseline. Independent runs go in parallel, using at most 6 of the 8 cores, with `--out` in the scratchpad.
- **Smoke:** `curve_smoke` and `car_turn` pass. In the sheets there is no smoke on a straight-drawn car, for the player and for traffic. Also a check like a player: gas held through the sharp curve of Green Hills without steering gives no smoke at any step.
- **Same times:** a throwaway script runs the same race twice, waiting at the line and through the black screen, on Green Hills and Lighthouse. The order must match, and the cars that finish inside `ENDING_LIMIT` must be within a few tenths of a second.
- **Estimate:** the player dry at the start and at mid-race, on tracks with and without a pit, against the full simulation: no car more than one place off, times within about 3 s.
- **Everyone ends:** on all 22 tracks, RESULTS opens with `all_ended`, 20 different places and a time for every car that did not run dry. Also with the player dry at the start.
- **Dry car on the road:** on Blackout with the player dry, the 19 others finish the race even when nobody presses ENTER.
- **Results:** open the sheets of `results_times`: the fade, the black screen, and a table with 20 times in increasing order from its first frame. Repeat with 2 players.
- **Speed:** measure the time from ENTER to RESULTS with a full field, on the longest track (Lighthouse), winning and running dry at the start: at most about 3 s.
- **No regression:** the main script folder and every track subfolder pass. Against the baseline (`--baseline`), only frames with curve smoke, the fade or the RESULTS table change.
- **By eye:** the user plays with `python3 -m src.main`.
