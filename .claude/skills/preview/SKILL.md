---
name: preview
description: Replace the README GIF (preview/preview.gif) with the best moment of a RetroGear-Engine race, without recording the screen, with .claude/scripts/highlight_gif.py. The AI drives, or the user's own F11 recording is replayed. Runs only when the user types /preview; text after the command is a hint, such as the length, an exact moment, a recording file, several moments to choose from, or mp4.
disable-model-invocation: true
argument-hint: "[optional: seconds, start, recording file, moments, mp4]"
---

# Replace the README preview GIF

The goal is a new `preview/preview.gif`, the GIF shown in `README.md`. The script does all the work: it simulates the race, scores every moment and renders the best ones. Keep the token cost low: one command, no agents, and do not open the images or read the script.

## 1. Run

From the repo root:

```
.venv/bin/python3 .claude/scripts/highlight_gif.py
```

It saves the best moment as a GIF. Turn the user's hint into options:

| Hint | Option |
|---|---|
| several moments to choose from | `--moments <n>` (best first) |
| length | `--seconds <s>` (default 8) |
| an exact moment | `--start <s>`, in simulated seconds, countdown included (without `--moments`) |
| video, or to edit elsewhere | `--format mp4` or `--format both` |
| smaller or larger file | `--fps 10/20/30`, `--scale <n>` (defaults 20 and 2) |
| another track | `--track <id or file.json>` |
| the user's own race | the `record_*.txt` file as the first argument |
| where to save | `--out <folder>`, outside the repository |

A recording comes from the game with `DEBUG_MODE=true`: `F11` starts it (the race restarts) and `F11` again saves it in `CAPTURE_DIR` (default: `retrogear_captures` in the system temp folder). It replays exactly only on the same track and game code.

If the script fails, report its message. Do not install anything.

## 2. Replace the GIF

1. `git status --short preview/preview.gif`: if it prints anything, the current GIF is not committed and would be lost, so ask before replacing it.
2. Copy the new GIF over `preview/preview.gif`. `README.md` needs no change.

Exceptions:
- several moments: list them and wait for the user to pick one, then copy it;
- MP4 only: there is no GIF to copy, so just report the file.

Do not commit.

## 3. Report

In the user's language, briefly: the moment line the script printed (time, positions, nitro), the new size, and that `preview/preview.gif` was replaced and not committed. For files left in the output folder (several moments, MP4), give the absolute paths and say the default folder is temporary.
