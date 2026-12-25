---
name: pr-description
description: Write the title and description of a GitHub pull request for the current RetroGear-Engine branch, from the commits the base branch does not have yet. Claude only writes the text for the user to paste into GitHub. It never creates the pull request, never pushes and changes no file. Runs only when the user types /pr-description; text after the command is a hint, such as the base branch or what to stress.
disable-model-invocation: true
argument-hint: "[optional: base branch, or what to stress]"
---

# Write a pull request title and description

Writes the text of a GitHub pull request for the current branch. Everything runs in the main session, with no agents. Claude never opens the pull request, never pushes and changes no file: the user pastes the text into GitHub.

Text the user typed after `/pr-description` is a hint, for example "base develop" or "stress the AI". It takes priority over the defaults below.

## 1. Collect (read-only)

1. **Base branch:** `main`, unless the hint names another one.
   - `git fetch -q origin` refreshes it.
   - If the fetch fails, use the local branch and say so in the report.
2. **Commits in the pull request:** `git log --oneline origin/<base>..HEAD`, then `git show --stat <hash>` for each commit listed.
3. **Size:** `git diff --stat origin/<base>...HEAD`.
4. **Push state:** `git status -sb`. If the branch is ahead of its remote, or has no remote, GitHub does not have those commits yet: tell the user.
5. **Work not committed:** `git status --short`. It is not part of the pull request, so only mention it in the report.
6. **Context:**
   - the `changelog.txt` entries for those commits;
   - the plans in `.claude/plans/` that those commits add or follow;
   - from this conversation: the user's decisions, what was verified and how, and what is still open.
7. **Style of the earlier pull requests:** their titles and bodies are in the merge commits, `git log origin/<base> --merges -5 --format='%s%n%b'`. The `gh` CLI is not installed; do not install it.

Never open git-ignored files (`.env`, `.venv/`, `__pycache__/`), `.claude/settings.local.json` or `.claude/plans/initial_setup.md`.

## 2. Write

- **Language:** English, like the earlier pull requests. The reply around it is in the user's language.
- **Title:**
  - one line of about 70 characters at most, naming the main changes;
  - in the style of the earlier titles, for example `Tracks from JSON files, assets in category folders, wider road`;
  - no trailing period and no commit-style ` - ` prefix.
- **Description:** Markdown, with these sections in this order. Drop a section that has nothing to say.
  - `## Summary`: two or three sentences on what the branch does for the game or the project, and the plan it implements, if any.
  - `## What changed`: grouped by area with a bold label, such as `**Gameplay (src/)**`, `**Art (assets/car/)**`, `**Tools (.claude/scripts/)**` and `**Docs**`. Use short bullets, and name the main modules or files so a reviewer knows where to look.
  - `## Testing`: only checks that were really run, with their results, for example the capture scripts, `--baseline`, the replay, `--tour` and the real game. Never claim a check that did not run.
  - `## Still open`: what is left to do, and known limits, such as a check only the user can run.
- **Keep it short:** a reviewer should read it in a minute or two.
- **Facts only:** check each one in the commits, the diffs or the conversation.
- **Privacy:** never write the user's email or other personal details.
- **Attribution:** if the session gives an attribution line for pull requests, end the description with it, and tell the user they can remove it.

## 3. Report

In the user's language:
- one line naming the audience: the reviewers of the pull request;
- the title in a code block, and the description in a fenced `markdown` code block, so both can be copied as they are;
- the base branch and the commits it covers (the first and the last hash);
- anything that needs attention before opening it: commits not pushed, work not committed, checks still open.

Do not create the pull request and do not push.
