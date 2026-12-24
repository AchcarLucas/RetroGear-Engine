---
name: update-docs
description: Update the RetroGear-Engine docs after a round of work. CLAUDE.md (only where it is stale), README.md and changelog.txt are refreshed from what changed since the last changelog update, keeping each file's current structure, with one agent per file running in parallel. Runs only when the user types /update-docs; text after the command adds context, such as what to focus on or leave out.
disable-model-invocation: true
argument-hint: "[optional: what to focus on or leave out]"
---

# Update the project docs

Refreshes the three project docs in one command:

| File | What it gets |
|---|---|
| `CLAUDE.md` | Updated **only where it is stale or missing something** |
| `README.md` | Updated, **keeping its current structure** |
| `changelog.txt` | New entries for the changes made so far, **keeping its current structure** |

One agent per file, launched in parallel. Text the user typed after `/update-docs` is extra context for every agent, for example "focus on the HUD" or "leave out the sprite work".

## 1. Collect the facts (main session, read-only)

Agents start without this conversation, so gather everything they need first.

1. **Commits since the changelog was last updated:**
   - `git log --oneline -1 -- changelog.txt` gives the last commit that touched it;
   - `git log --oneline <that hash>..HEAD`, then `git show --stat <hash>` for each commit listed.
2. **Work not committed yet:**
   - `git status --short` lists staged, unstaged and untracked files;
   - `git diff --cached --stat` and `git diff --stat` show the size of each change.
3. **Entries already written:** `git diff -- changelog.txt` shows changelog lines not committed yet, so they are not repeated.
4. **What git does not show, taken from this conversation:**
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

## 2. Launch three agents in parallel

Send **one message with three Agent calls**, one per file. Each prompt holds:
- the fact list;
- the user's extra context, if any;
- the shared rules below, copied in full;
- that file's task from the table further down.

### Shared rules (copy into every prompt)

- **Read first:** read `CLAUDE.md` and follow its "Restrictions" section.
- **Your file only:** edit only your own file. Two other agents are editing the other two files at the same time.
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
| `CLAUDE.md` | Edit only if something is stale or missing. Areas to check: the reference status table, the architecture block, the commands, Dev tools, the asset notes, and rules the user stated. Keep it concise: detailed reference material belongs in the skills. Keep the quirk list, and update a quirk only if the code around it really changed. Do not add commands: only the ones that exist may be listed. |
| `README.md` | Keep the sections in their order, the headings (`###` sections, `####` gallery groups), the galleries and the install steps. Put new content in the section where it belongs, or in a new `###` section at the end. Every PNG under `assets/` (`assets/<category>/*.png`, never the `raw/` folders) must appear in the gallery exactly once, with its category path, and every gallery image must exist. Commands may only come from the `CLAUDE.md` "Commands" list. The "Plans and changelog" section must list exactly the files in `.claude/plans/`. |
| `changelog.txt` | Keep the structure: the `## Changelog` title, `### YYYY-MM-DD` sections, and entries of the form `- <path or file group>` with a description indented by 2 spaces, wrapped at about 80 columns, with optional `  * ` sub-bullets. **Newest first, oldest last:** today's date section (`date +%F`) sits right below `## Changelog` (create it there if it is missing), and new entries go at the top of that section, the most recent first. Never rewrite or reorder the old entries. Group related files into one entry. Also record, in general terms, the `CLAUDE.md` and `README.md` edits the other two agents make in this run. |

## 3. Check and report (main session)

1. **Diffs:** read `git diff -- CLAUDE.md README.md changelog.txt`.
2. **Changelog vs. real edits:** compare this run's changelog entry with what the other two agents actually changed. Fix small mismatches yourself.
3. **Gallery:** check the README gallery against every PNG under `assets/` outside the `raw/` folders: `find assets -name '*.png' -not -path '*/raw/*'`.
4. **Nothing else changed:** run `git status --short`. Besides what was already there before the run, only these three files may be modified.
5. **Report to the user** in the user's language:
   - one line per file with what changed;
   - anything an agent was unsure about, or left out on purpose.
   
   Do not commit. Commits happen only when the user asks, using the `CLAUDE.md` commit format.
