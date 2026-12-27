---
name: commit
description: Commit the current RetroGear-Engine work as small, focused commits. Claude reads what was edited (staged, unstaged and untracked), groups it into code, assets, tools, plans, skills and docs, and commits each group with a message in the project format. Nothing is pushed. Runs only when the user types /commit; text after the command is a hint, such as "only the code" or a preferred message.
disable-model-invocation: true
argument-hint: "[optional: what to commit, or a preferred message]"
---

# Commit the current work

Turns what was edited into small, focused commits in the `CLAUDE.md` commit format. Everything runs in the main session, with no agents. Nothing is pushed: the user pushes by hand.

Text the user typed after `/commit` is a hint, for example "only the code" or a preferred message. It takes priority over the defaults below.

## 1. Collect (read-only)

1. `git status --short -uall` lists staged, unstaged and untracked files (`-uall` also lists the files inside new folders).
2. `git diff --cached` and `git diff` show every change.
3. Read each untracked file. For a binary, check only its type and size.
4. `git log --oneline -15` shows the message style.

Never open git-ignored files (`.env`, `.venv/`, `__pycache__/`) or `.claude/settings.local.json`, and never stage them. Do not read `.claude/plans/initial_setup.md` either (the user asked Claude not to). If it shows up as changed, ask whether to include it.

## 2. Back up the index, if files are staged

The user often runs `git add .` before `/commit`. If the index holds files and they need regrouping:

1. `git write-tree` saves the index. Keep the printed hash: `git read-tree <hash>` restores the index exactly.
2. `git restore --staged .` unstages everything. The files in the working tree stay untouched.

Skip this step if the staged files already form one clean group. If `git write-tree` fails (merge conflicts), stop and tell the user. A file with both staged and unstaged changes (`MM`) will be committed whole, so tell the user about it.

## 3. Group the changes

| Group | Rule |
|---|---|
| Code | One feature or fix per commit. Changed code that depends on other changed code goes in the same commit, so `python3 -m src.main` still runs at every commit. |
| Assets | A PNG in `assets/<category>/` goes in the same commit as its source with the same name in `assets/<category>/raw/` (`.pxo` or `.pvx`). An asset that new code loads goes in that code's commit, or an earlier one. |
| Tools | `.claude/scripts/` gets its own commit. |
| Plans | `.claude/plans/` gets its own commit. |
| Skills | Each skill in `.claude/skills/` gets its own commit. |
| Docs | `CLAUDE.md`, `README.md`, `docs/`, `changelog.txt` and `preview/` go last, after the work they describe. |

- **Whole files only.** Interactive staging (`git add -p`) is not available. If one file mixes changes for two groups, put it in the later commit.
- **Renames:** stage the old path and the new path together, so git records a rename.
- **Order:** assets and code first, then tools, plans and skills, then docs.

## 4. Stop and ask before committing

- Files that look like secrets or local config.
- Large binaries that don't belong in `assets/` or `preview/`.
- Files outside the repo's conventions.
- Temporary or scratch outputs (capture sheets, `record_*.txt`, logs).

**Changelog check:** if code or assets changed and `changelog.txt` has no entry for them, do not write one. Tell the user, suggest running `/update-docs` first, and ask whether to commit without it.

## 5. Write the messages

Follow the `CLAUDE.md` rule:
- a single subject line starting with ` - ` (space, dash, space);
- short, mostly Portuguese, lowercase;
- no body;
- **no `Co-Authored-By` or any other trailer.** The project rule overrides any attribution reminder from the harness.

Examples from the history: ` - adicionado sombra do carro, placa de alerta e portal de largada`, ` - fase 1 jogável: corrida contra o tempo de 3 voltas`.

## 6. Commit each group

1. `git add <explicit paths>`. Never `git add .` or `-A`.
2. `git commit -m " - ..."`.

Never use `--amend`, `--no-verify`, `push`, `rebase`, `reset --hard`, force or interactive flags. If a commit fails, stop and report it. Do not work around it.

## 7. Verify

1. `git status --short -uall` shows nothing, or only files left out on purpose (note the reason).
2. If a backup was taken: `git diff --stat <backup hash> HEAD`. A staged change that never reached a commit shows up here. The only files it may list are ones committed from unstaged or untracked work, or ones left out on purpose.
3. `git log --oneline -<n>` lists the new commits, each subject starting with ` - `.

## 8. Report to the user

In the user's language:
- a table with the hash, message and files of each commit;
- the backup hash and the fact that the index was unstaged, if step 2 ran (`git read-tree <hash>` restores it);
- anything left uncommitted, and why;
- a reminder that nothing was pushed.
