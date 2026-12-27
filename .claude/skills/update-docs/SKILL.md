---
name: update-docs
description: Update the RetroGear-Engine docs after a round of work. CLAUDE.md (only where it is stale), README.md with its pages in docs/, and changelog.txt are refreshed from what changed since the last changelog update, keeping each file's current structure, with one agent per file running in parallel. The README GIF (preview/preview.gif) is regenerated too when the game changed since the current one. Runs only when the user types /update-docs; text after the command adds context, such as what to focus on or leave out.
disable-model-invocation: true
argument-hint: "[optional: what to focus on or leave out, preview, no preview]"
---

# Update the project docs

Refreshes the project docs, and the README GIF when the game changed, in one command:

| File | What it gets |
|---|---|
| `CLAUDE.md` | Updated **only where it is stale or missing something** |
| `README.md` and `docs/*.md` | Updated, **keeping their current structure**: the README is a short front page, and the details are in `docs/` |
| `changelog.txt` | New entries for the changes made so far, **short and simple**, keeping its current structure |
| `preview/preview.gif` | A new GIF of the best moment of a race, **only if the game changed** since the current one (step 2, no agent) |

One agent per row that needs work (the README and `docs/` share one), launched in parallel: all three on a first run, only the files still missing or stale on a re-run (see step 3). Text the user typed after `/update-docs` is extra context for every agent, for example "focus on the HUD" or "leave out the sprite work".

## 1. Collect the facts (main session, read-only)

Agents start without this conversation, so gather everything they need first.

1. **Commits since the changelog was last updated:**
   - `git log --oneline -1 -- changelog.txt` gives the last commit that touched it;
   - `git log --oneline <that hash>..HEAD`, then `git show --stat <hash>` for each commit listed.
2. **Work not committed yet:**
   - `git status --short` lists staged, unstaged and untracked files;
   - `git diff --cached --stat` and `git diff --stat` show the size of each change.
3. **Entries already written:** `git diff -- changelog.txt` shows changelog lines not committed yet, so they are not repeated. If the user rejected them, the changelog agent replaces them instead; the committed entries never change.
4. **What git does not show, taken from this conversation:**
   - what an earlier `/update-docs` pass already changed that is not committed yet, and what the user asked to redo;
   - decisions the user made;
   - renames;
   - tuned values;
   - what was verified, and how;
   - what was left out on purpose;
   - quirks from the `CLAUDE.md` list that were touched.
5. **Plans:**
   - If a plan was approved in this conversation and is missing from `.claude/plans/`, save its final version there first, as the `CLAUDE.md` rule says: `<snake_case_name>.md`, latest approved version only.
   - Then run `ls .claude/plans`.

Write a **fact list**: one line per change, with paths and commit hashes. Every agent gets the same list.

## 2. Refresh the README GIF (main session, no agent)

Do this before the agents start, so the changelog can mention the new GIF.

1. **Is it stale?** `git log -1 --format=%h -- preview/preview.gif` gives the commit of the current GIF. List what changed since then in the game itself:
   - `git diff --stat <that hash> -- src assets tracks ':!assets/*/raw' ':!*.md'`;
   - `git status --short -- src assets tracks` for new files.

   If nothing there changes how a race looks or plays, skip this step and say so in the report. The user's hint wins: "preview" forces it, "no preview" skips it.
2. **Not committed?** If `git status --short preview/preview.gif` prints anything, keep that GIF and say so: it may be a take the user picked.
3. **Generate:** `.venv/bin/python3 .claude/scripts/highlight_gif.py`. It prints the path of the GIF and the moment (time, positions, nitro).
4. **Replace:** copy that GIF over `preview/preview.gif`. Do not open the images.
5. **Fact list:** add one line for the new GIF, with the moment.

If the script fails, keep the current GIF, report the message and go on with the docs.

## 3. Launch the agents in parallel

Launch one agent per file that still needs work, all in **one message**:
- **First run:** all three: `CLAUDE.md`, `README.md` with `docs/`, and `changelog.txt`.
- **Re-run:** when an earlier pass already refreshed some files and their edits are not committed yet, launch agents only for the files still missing or stale. For example, when the user asks for a different changelog, launch only the `changelog.txt` agent.
- **Before skipping a file**, check that nothing changed since that pass touches what the file describes. A `grep` of the file is enough.
- **Report** the skipped files, and why.

Each prompt holds:
- the fact list;
- the user's extra context, if any;
- the shared rules below, copied in full;
- that file's task from the table further down, with its section: "Where each change goes" for `README.md` and `docs/`, "Changelog format" for `changelog.txt`.

### Shared rules (copy into every prompt)

- **Read first:** read `CLAUDE.md` and follow its "Restrictions" section.
- **Your file only:** edit only your own file (for the README agent, `README.md` and `docs/*.md`). Other agents may be editing the other docs at the same time.
- **Files you must not open:**
  - git-ignored files (`.env`, `.venv/`, `__pycache__/`);
  - `.claude/settings.local.json`;
  - `.claude/plans/initial_setup.md`, the user's own request; the user asked that Claude not read it. Its one-line description, if you need it: the user's initial request, in Portuguese, to analyse the project and set up Claude Code.
- **Git and files:**
  - Do not delete files and do not change `.gitignore`.
  - Do not run any git command that changes state: no `add`, `commit`, `stash`, `reset`, `checkout`, `restore` or `mv`. Read-only git is fine.
  - The staging area must stay exactly as the user left it.
- **Structure and facts:**
  - Keep your file's current structure: the same sections in the same order, the same headings, the same tone (short, plain English).
  - Change only what is stale or missing.
  - Do not invent commands or conventions, and check every fact in the repo.
- **Privacy:** never write the user's email or other personal details.
- **Report back:**
  - each edit with a one-line reason;
  - anything you considered and left out.
  
  Do not paste the whole file.

### Task per file

| File | Task |
|---|---|
| `CLAUDE.md` | Edit only if something is stale or missing. Areas to check: the reference status table, the architecture block, the commands, Dev tools, the asset notes, the "Documentation" table, the skills table, and rules the user stated. Keep it concise: detailed reference material belongs in the skills. Keep the quirk list, and update a quirk only if the code around it really changed. Do not add commands: only the ones that exist may be listed. |
| `README.md` and `docs/*.md` | Put each change in the page it belongs to, as "Where each change goes" below says. Copy that section into the prompt. |
| `changelog.txt` | Add this run's entries as "Changelog format" below says: short and simple, newest first. Never rewrite or reorder the old entries. |

### Where each change goes (copy into the `README.md` and `docs/` prompt)

The docs are split by subject, as the "Documentation" section of `CLAUDE.md` says. The README is a front page: a newcomer should read it in two minutes.

| What changed | Where it goes | In the README too? |
|---|---|---|
| Rules, points, the race, HUD messages, cars, pit stops | `docs/how_to_play.md` | Only if a line of the README is now wrong |
| A key | `docs/how_to_play.md`, "Controls" | Only the race controls, and the line about Enter, Esc and F9 |
| A track or a cup | `docs/how_to_play.md`, the table of tracks, and "Fuel and pit stops" if it has a pit | The table of cups, and the counts in the list at the top |
| An `.env` option | `docs/how_to_play.md`, "Settings" (debug options: `docs/development.md`) | No |
| An image, a song or an effect | `docs/assets.md` | No |
| A tool, a debug key, a Claude Code command, a plan | `docs/development.md` | No |
| The `/new-track` skill | `docs/new_track.md` | No |
| Install or launch steps | `README.md`, "Getting started" | Yes, only there |
| A subject with no page | A new `docs/<snake_case>.md`, with a link back to the README | One line in "Documentation" |

- **The README stays short:** under about 100 lines, with no galleries, long tables or option lists. If it grows, move the detail to its page and leave a link.
- **Structure:** keep the sections of every page in their order, with their headings (`###` in the README, `##` and `###` in `docs/`). A page with a list of its sections at the top keeps that list up to date.
- **Links:** `docs/` is one folder down, so its paths start with `../` (`../assets/props/cone.png`, `../tracks/README.md`). Every link and `#section` must exist.
- **Galleries (`docs/assets.md`):** every PNG in `assets/<category>/`, never the `raw/` folders, appears exactly once, and every image listed exists.
- **Plans (`docs/development.md`):** "Plans and changelog" lists exactly the files in `.claude/plans/`.
- **Commands** may only come from the `CLAUDE.md` "Commands" list, or be a script of a skill.
- **Not yours:** `tracks/README.md` and `preview/README.md`. If one looks stale, say so in the report.

### Changelog format (copy into the `changelog.txt` prompt)

The changelog is a simple log: a reader should see at a glance what changed and where. The details live in the diffs, the plans and `CLAUDE.md`.

- **Structure:** keep the `## Changelog` title and the `### YYYY-MM-DD` sections.
- **Order:**
  - newest first, oldest last;
  - today's section (`date +%F`) sits right below `## Changelog`; create it there if it is missing;
  - new entries go at the top of that section, the most recent first;
  - never rewrite or reorder the old entries, even long ones.
- **One entry per change:** a feature, a fix, an asset set, a tool, a plan or the doc refresh. Never one entry per file.
- **Entry form:** the same layout as the older sections:
  - a title line, `- <path or file group>` or `- <topic> (<paths>)`;
  - one or two lines under it, indented by 2 spaces, saying what changed;
  - optional `  * ` sub-bullets, one per file or part, one or two lines each; each ends with `;`, the last with `.`;
  - a blank line between entries, and lines wrapped at about 80 columns.
- **Keep it short:** a few lines per entry. A sub-bullet says what changed, not how.
- **Leave out:**
  - tuning values, measurements and timings;
  - test and capture results, and how something was checked;
  - class, method and constant names;
  - the reasons behind design choices.
- **Doc refresh:** the `CLAUDE.md`, `README.md` and `docs/` edits not committed yet get one entry, even when an earlier pass made them, such as `- CLAUDE.md, README.md and docs/: <topic>` with one sub-bullet per file.
- **Checking:** compare each entry with the fact list and the diffs. A simple entry holds nothing to measure, so do not run the game or the capture driver.

Example:

```
### 2026-12-25

- CLAUDE.md and README.md: opponents and split screen
  Refreshed with /update-docs:
  * CLAUDE.md: summary, status table, architecture and dev tools;
  * README.md: the split screen and the race against 19 cars.

- Race against 19 AI cars on an always-on split screen (src/)
  18 bots and a purple rival; the player starts 20th, beside the rival.
  * split screen: two halves, each with its own camera, car and HUD;
  * AI cars: painted lanes, overtaking, blocking and the rival's nitro.

- .claude/plans/opponents_split_screen.md
  The approved plan: opponents, split screen, bumps and race position.
```

## 4. Check and report (main session)

1. **Diffs:** read `git diff -- CLAUDE.md README.md docs changelog.txt`, and any new page in `docs/` (`git status --short docs`).
2. **Changelog:** check two things, and fix small mismatches yourself:
   - this run's entries follow "Changelog format": the layout of the older sections, short, with no tuning values, measurements or test results;
   - the doc-refresh entry matches the `CLAUDE.md`, `README.md` and `docs/` edits not committed yet.
3. **Gallery:** check the galleries of `docs/assets.md` against every PNG under `assets/` outside the `raw/` folders: `find assets -name '*.png' -not -path '*/raw/*'`.
4. **The split:** `wc -l README.md` is under about 100, new details are in the right page, and the links work.
5. **Nothing else changed:** run `git status --short`. Besides what was already there before the run, only `CLAUDE.md`, `README.md`, `docs/*.md`, `changelog.txt`, and `preview/preview.gif` if step 2 replaced it, may be modified.
6. **Report to the user** in the user's language:
   - one line per file with what changed;
   - the GIF: replaced (with the moment), or kept and why;
   - the files skipped in step 3, and why;
   - anything an agent was unsure about, or left out on purpose.
   
   Do not commit. Commits happen only when the user asks, using the `CLAUDE.md` commit format.
