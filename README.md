# IronGuard 2 level editor (Meta Quest 3)

An unofficial level editor for the game IronGuard 2 on the Meta Quest 3. It runs in a browser on your computer
and changes the levels of your own copy of the game: roads, build zones, platforms, crates, scenery, gates,
floor, light and waves. It can also make random levels.

Not made by, or connected to, the makers of the game.

## No game data in this project

This project holds only code. It contains nothing from the game: no levels, models, pictures or numbers.
You need your own copy of the game. `setup.py` reads that copy and makes, on your computer, the files the
editor needs. Those files, the game files and everything you build stay out of git (see `.gitignore`).
Do not share them: they belong to the makers of the game.

## What you need

- A Meta Quest 3 with IronGuard 2 installed, version 811 (`main.811.com.XlabDigital.IronGuard2.obb`).
- Developer mode on the headset and `adb` on your computer (in your PATH or in `~/bin`).
- Linux with Python 3 (no extra packages) and a browser.

## Setup (once)

Switch on developer mode, connect the headset by USB and allow USB debugging inside the headset.
The game file on the headset must be the original one, not a changed one. Then run:

```bash
./action.sh setup
```

(the same as `python3 setup.py`; options such as `--obb FILE` can follow it)

It copies two files from the headset with adb and makes the data from them:

| File | Size | What for |
|---|---|---|
| Game file (OBB) | 1.7 GB | Levels, models, floors, light, waves |
| App file (APK) | 120 MB | Names of the game's scripts, a few models, the enemy pictures |

If you already have the files:

```bash
python3 setup.py --obb /path/to/main.811.com.XlabDigital.IronGuard2.obb --apk /path/to/IronGuard2.apk
```

`--mtp` gets the game file over plain file transfer instead of adb (the app file always needs adb).

Setup takes about 15 minutes. It only reads the game files. When it is ready, open `editor.html` in a browser.

Folders made by setup, all kept out of git:

- `game/`: downloaded game files
- `work/`: in-between files and `setup.log`
- `data/`: what the editor loads
- `builds/`: the changed game files you build

## Use

1. Open `editor.html`, change a level, and save: the browser downloads a small changes file (`.json`).
2. Build a game file from it and send it to the headset:

```bash
./action.sh both
```

`action.sh` commands:

| Command | What it does |
|---|---|
| `setup [options]` | Same as `python3 setup.py` |
| `build [changes.json]` | Build a game file (default: the newest saved edit in `~/Downloads`) |
| `upload [name]` | Send a built game file to the headset (default: the newest build) |
| `both [changes.json]` | Build, then upload |
| `restore` | Put the original game file back on the headset |
| `list` | Show the built game files |
| `download` | Copy the game file from the headset to `game/downloads` |
| `finish` | Finish an upload that was sent but could not be put in place |
| `check` | Show the game's folder on the headset and test writing there |

Upload, restore and download go through adb by default; add `--mtp` to use file transfer (MTP) instead.
`finish` and `check` are only for file transfer. Close the game in the headset
before uploading.

The original game file is never changed: a build is always a new file in `builds/`.

## Files

- `editor.html`: the editor (one page, no server needed)
- `setup.py`: makes the editor's data from your copy of the game
- `build.py`: makes a changed game file from a saved edit
- `action.sh`: build, upload, restore
- `tools/`: the readers that `setup.py` runs
- `astc.py`: reads and writes the game's texture format

## Use at your own risk

Keep a copy of your original game file. A changed game file can make the game fail to start; `action.sh restore`
puts the original back.
