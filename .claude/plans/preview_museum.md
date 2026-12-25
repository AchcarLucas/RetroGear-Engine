# Preview museum: every past README GIF on one GitHub page

## Context

`preview/preview.gif` is overwritten each time the game evolves, so earlier versions can only be found by digging through commits. The user wants a "museum" inside GitHub that shows how the project evolved.

Decisions by the user:
- a **Markdown page** (`preview/README.md`), which GitHub renders when the `preview/` folder is opened;
- the old GIFs kept as **copies in `preview/history/`**;
- added after the approval: a "How it evolved" row in the main `README.md`, with light animated thumbnails from `preview/history/thumbs/` that link to the museum;
- new entries are added **manually**, when the user asks. `/preview` and `/update-docs` do not change.

## What exists

Four versions, all reachable from `main`:

| # | Date | Commit | Size | New file in `preview/history/` | Theme (from the commit) |
|---|---|---|---|---|---|
| 1 | 2026-05-30 | `4b7cf82` | 21.6 MB | `01_first_preview.gif` | first preview in the README |
| 2 | 2026-12-24 | `c226b90` | 5.0 MB | `02_phase_1.gif` | phase 1, playable race |
| 3 | 2026-12-24 | `9ac2c13` | 4.5 MB | `03_wider_road.gif` | wider road |
| 4 | 2026-12-25 | `4276f55` | 1.3 MB | `04_overtakes_nitro.gif` | AI opponents, split screen, nitro |

The copies are byte-identical to blobs git already stores, so the repository history barely grows. Only a checkout grows, by about 32 MB.

## Steps

1. **Extract the GIFs** with `git show <commit>:preview/preview.gif > preview/history/<file>`. Version 4 is archived too: when `preview.gif` is replaced later, the museum stays correct without an edit.
2. **Look at one frame of each GIF** (a small sheet in the scratchpad), so the captions describe what is really shown.
3. **Create `preview/README.md`**, in short, plain English like the other docs:
   - title, one intro sentence and a link back to the main README;
   - one section per version, **newest first**: title, date, commit link, two or three bullets on what was new, and the GIF by relative path (`history/<file>`);
   - commit links are relative (`../../../commit/<hash>`) if that resolves from GitHub's folder view and file view; otherwise full URLs taken from the `origin` remote;
   - a last section, "Adding an entry": copy the GIF to `history/<nn>_<name>.gif` and add a section at the top.
4. **`README.md`:** one line under the Preview GIF, linking to `preview/README.md`. Also add the new plan to "Plans and changelog", which must list every file in `.claude/plans/`.
5. **`CLAUDE.md`:** update the `preview/` line of the architecture block to mention `history/` and the museum page, and that entries are added only when the user asks.
6. **Save this plan** as `.claude/plans/preview_museum.md`, as `CLAUDE.md` requires.

Not touched: `preview/preview.gif`, the skills, `src/`, `assets/`. `changelog.txt` is left to the next `/update-docs`. No commit or push: the user runs `/commit`.

## Verification

- `git hash-object preview/history/*.gif` equals the blob of each source commit: `0a7a04e`, `048555a`, `2a9342c`, `85dd012`.
- Every image and file link in `preview/README.md` and the new `README.md` link point to files that exist.
- `git status --short` lists only the files above.
- After the push, the user opens the `preview/` folder on GitHub and checks that the four GIFs play and the commit links open. Claude cannot check this before the push.
