# IronGuard 2 level editor: rules for AI assistants

Before working on this project, read in this order and keep all three up to date:

1. this file: the rules
2. `DEVELOPMENT.md`: what the project is, how every part works, how to test
3. `NOTES.md`: every decision of the user with its reason and date, what is proven on the headset, what is not

Everything needed to continue is in this repository. Do not rely on memory of earlier sessions, on files outside
this folder, or on a machine-specific setup; when something new is learned or decided, write it into these files.

## HARD RULE 1: nothing from the game goes into git

The game belongs to its makers. This repository holds only code and text.

- Never commit or publish anything made from the game: levels, models, textures, pictures, sounds, wave or
  balance numbers, copies of the OBB or APK or parts of them, or built game files.
- The folders `game/`, `work/`, `data/` and `builds/` hold such things. They are in `.gitignore` and must stay there.
  Never use `git add -f` on them and never weaken `.gitignore`.
- Never paste game data into code, tests, examples, notes or commit messages. Names of scripts, objects and
  enemies, as the code needs them to find things, are fine; tables of values are not.
- Before every commit, look at `git status` and the diff: no file from those folders, no long lists of numbers,
  no encoded blobs.
- One exception, asked for by the user: screenshots of the editor for the README, in `docs/screenshots/`. They
  show the editor at work, a few at most, as JPEG at screen size. No other pictures, and never raw game pictures.
- `docs/index.html` is the project's homepage (GitHub Pages). When the README changes in features, setup or the
  permission text, change the homepage too.
- If a feature seems to need shipped game data: stop, explain why, and ask the user.

## HARD RULE 2: the original game files are read-only

The user's original OBB and APK (in `game/`, or wherever `work/config.json`, `--obb` or `--apk` point) are
only ever read.

- Never change, overwrite, patch, repack, sign, move, rename or delete them, and never write into their folder.
- Never run a tool on them that may write to its input (`zip`, `apksigner`, `zipalign`, a zip library in write
  or append mode), and never link to them as a working copy.
- A build is always a new file in `builds/<name>/`. Installing on the headset uses that file.
- A general request such as "clean up" or "fix it" is never permission to touch an original.
- If a task seems impossible without touching an original: stop, explain why, and ask.

## HARD RULE 3: no private details

Never write the user's name, e-mail address, home folder, device serial numbers or machine-specific paths into
any file of this repository. Use relative paths and placeholders.

## How the project is built up

- `editor.html`: the whole editor, one page, no build step and no libraries. It loads `data/levels.js` and the
  files in `data/models/`. Edit it directly; it is the source.
- `setup.py`: gets the OBB and the APK from the headset with adb and runs the readers in `tools/` (`--list`
  shows the steps, `--only` runs some again). In-between files go to `work/`, results to `data/`.
- `tools/cfg.py`: all paths. Every reader imports its paths from there; no reader has a fixed path.
- `build.py`: makes a changed game file from a changes file saved by the editor (`--dry` writes nothing).
- `action.py`: setup, build, upload, restore, download. adb by default, `--mtp` for file transfer (Linux only).
  Plain Python so it also runs on Mac and Windows: no shell commands, paths with `os.path`, text files as UTF-8.
- Python: standard library only. No packages, no network access.

## How to work

- Use plain language in replies and in the README; the user is not a game-modding specialist.
- After changing `editor.html`: test it in a browser with real data (run setup first), on several levels, and
  run `python3 build.py <saved changes> --dry` for what the change produces.
- After changing a reader in `tools/`: run its step again with `setup.py --only <step>` and compare the result
  with the result from before the change.
- Say plainly what was tested and what was not. "Tested on the headset" may only be written when the user did.
  The user tests on the headset in batches; do not ask for a headset test after every change.
- Record in `NOTES.md`, in the same session: decisions of the user (also rejected ideas and why), facts proven
  on the headset, facts known only from the files, and open questions. Correct outdated entries instead of
  adding contradicting ones.
