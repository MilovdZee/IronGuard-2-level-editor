# IronGuard 2 level editor (Meta Quest 3)

An unofficial level editor for the game IronGuard 2 on the Meta Quest 3. It runs in a browser on your computer
and changes the levels of your own copy of the game: roads, build zones, platforms, crates, scenery, gates,
floor, light and waves. It can also make random levels.

**Homepage:** <https://milovdzee.github.io/IronGuard-2-level-editor/>

This is an unofficial project, not made by the makers of the game. It is published with the permission of
the maker of the game, [Xlab Digital](https://xlabdigital.com/). That permission is for this editor; the game
itself and everything in it stay theirs.

![The editor with a level in 3D: platforms, build zones, roads and scenery can be moved](docs/screenshots/move-tab.jpg)

| Making a random level | Editing the waves |
|---|---|
| ![The Create tab after making a random level with gates](docs/screenshots/create-tab.jpg) | ![The Waves tab with the groups of enemies per wave](docs/screenshots/waves-tab.jpg) |

The screenshots show the editor with levels of the game loaded from the user's own copy.

## What the editor can do

All 30 levels can be changed. A level is shown in 3D with the game's own models, floor and light, and can be
turned; a flat map is there too. Every change can be undone, is remembered by the browser, and is listed on
its own tab, where single changes or a whole level can be put back as the game has it.

| Tab | What you can do |
|---|---|
| **Move** | Move platforms, build zones, hidden crates, the player's start, the hero's start and the points of the ways that evacuation transports drive. A moved player start is turned to look at the middle of the level. Move, turn and delete scenery (buildings, rocks, crystals, containers); signs, smoke and lights go along with their object, and objects keep their height above the ground. Move and turn gates, and add gates to levels that have none. |
| **Roads** | Add, move, turn and delete road tiles, with the tile types the level already has. The route that enemies walk and the road area follow the tiles by themselves. Single route points can still be dragged for fine-tuning. |
| **Areas** | Show and paint the three areas the game uses: where ground enemies can be, where your hero units can walk, and where flying units can fly. |
| **Floor** | Paint the ground with the level's own ground materials, with a very soft, a soft or a hard brush. |
| **Light** | Paint the light on the ground: shadows, highlights and coloured glows. Shadows and lamp glows follow moved objects by themselves. |
| **Waves** | Change the waves: which enemies, from which spawn point, when, how many, and their health, shield and money. Add, copy, move and delete waves and groups. Change the starting money. A list shows every enemy with its picture. |
| **Create** | Make a level anew with one button: road, build zones and platforms, hidden crates, scenery, floor and waves, each part on or off. Choose how long the road is and how hard the waves are. Every level has a number that gives the same level again. Two more buttons make all 30 levels anew in one go, with one number. Or describe what you want, paste the question into any AI chat and paste its answer back. |
| **Changes** | See everything that differs from the game, and put it back. |

What a random level keeps to:

- roads never run through stones, crystals or buildings, and can be longer than the level's own road
- you can set how many entrances of the base the roads should use (**Base entrances** on the Create tab); every
  entrance a road leads to is one enemies really walk to
- levels with gates keep their gates, every gate can really block something, and no road is left that enemies
  would never use
- in a level with gates the side roads are made long where there is room, so a closed gate sends enemies a long
  way round
- at least half of the build zones lie along the road, and none right next to a spawn point
- every stone the player has to blast lies under a build zone next to the road, never under a platform; no other stone gets a build zone
- every base gets a road, also in a level with two or three bases
- a road never ends dead, and a level that has a crossing keeps one, with all four sides in use
- street lights stay with the road: beside it, on straight pieces first, spread evenly, and never on the road itself
- an object that carries a sign is never taken away; it always gets a place
- in a level with gates, of the roads that fit, one that covers more of the level is preferred
- in an evacuation level (9, 18, 27) the ways of the transports are laid on the new road, ending on the base
- every part of the road is walked: a loop only stays when a gate can send enemies over its other half
- with more than one spawn point the ways to the base are about equally long: the longest is at most one and a half
  times the shortest, measured with half of the gates closed
- the hero starts on free ground near the middle of the road, with a way out, and the player starts at the edge of
  the road area, looking at the middle
- where the game's road lay and no road lies now, the floor is filled in with the ground around it
- waves get heavier, with the first one the lightest; enemies that never walk to the base never come alone
- waves are as hard on a long road as on a short one: a longer road gets more enemies in the same time, a shorter
  one fewer. The Waves tab shows the number behind this for every wave: the damage a second your towers must at
  least do to let nobody reach the base

### How hard a random level is

A random level is meant to be about as hard as the level it replaces, whatever road it gets:

- **The same difficulty on any road length.** A long road gives your towers more time to shoot, so the same
  wave would be easier on it. The editor makes up for that: on a longer road a wave gets more enemies in the
  same time, on a shorter road fewer. The measure it uses is the damage a second your towers must at least do
  to let nobody reach the base; the Waves tab shows that number for every wave.
  In a level with gates the road is measured with at least half of the gates closed.
- **The first wave is a gentle start.** It is always the lightest wave of the level, so you have time to set up.
- **It gets harder as you go.** Every next wave is heavier than the ones before, with some chance in it. The
  waves are based on the game's own waves of that level, so later levels stay harder than early ones too.
- **You choose the overall level.** *Waves* on the Create tab makes everything easier, as hard as now, harder or
  much harder.

The difficulty number is a calculation, not a promise, but levels made this way have been played on the headset.
Boss groups are kept as the game has them.

If you set the editor up before 3 January 2027: run the setup again once with `python3 setup.py --only items,data`
(it uses the game file you already have). Without it the editor does not know the hero's start, the timer of
a timer level or the ways of the evacuation transports, and a random level leaves the hero and the player where the game has them.

What it cannot do: add a 31st level (the game's level list is fixed). Not built: making a level larger, and
changing turrets, upgrades and the enemies themselves.

Nearly all of this has been tried in the game on the headset and works: moved and added objects, roads, gates,
floor, light, waves and random levels, including the rules for street lights and for objects with a sign, and a
whole set of 30 random levels. `NOTES.md` keeps the list of what is proven.

In a level with a timer (8, 19 and 24, one long wave) enemies keep coming until the game's own last enemy
would have come in, so the level does not run dry before the time is up.

## No game data in this project

This project holds only code. It contains nothing from the game: no levels, models, pictures or numbers.
You need your own copy of the game. `setup.py` reads that copy and makes, on your computer, the files the
editor needs. Those files, the game files and everything you build stay out of git (see `.gitignore`).
Do not share them: they belong to the makers of the game.

## What you need

- A Meta Quest 3 with IronGuard 2 installed, version 811 (`main.811.com.XlabDigital.IronGuard2.obb`).
- Developer mode on the headset (see below) and `adb` on your computer (in your PATH or in `~/bin`).
- A computer with Python 3.8 or newer (no extra packages) and a browser. Made and used on Linux. The scripts are
  written to run on Mac and Windows too, but nobody has tried that yet.

## Switching on developer mode

Developer mode is free. It is switched on from the Meta Horizon phone app, after your Meta account is registered
as a developer. Meta renames its menus now and then, so the names below may differ slightly.

1. **Register as a developer (once).** Log in at <https://developers.meta.com/horizon> with the same Meta account
   as on the headset and create an "organization"; any name will do. Meta also asks you to verify the account,
   with two-factor authentication or a payment card.
2. **Switch it on in the phone app.** In the Meta Horizon app: Menu, Devices, pick your headset, Headset
   settings, Developer mode. The headset must be on and near the phone.
3. **Restart the headset.**
4. **Connect by USB and allow debugging.** Plug the headset into the computer and put it on: a window asks
   "Allow USB debugging?". Tick "Always allow from this computer" and confirm.
5. **Check from the computer:**

```bash
adb devices
```

The headset should be listed with `device` behind its serial number. `unauthorized` means the window in step 4
is not confirmed yet. An empty list usually means the cable, or that the headset is not in developer mode.
If the Developer mode switch is missing in the app, step 1 is not complete yet.

## Setup (once)

Switch on developer mode and connect the headset by USB (see above). The game file on the headset must be
the original one, not a changed one. Then run:

```bash
python3 action.py setup
```

On Windows, type `python` where this page says `python3`.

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

This is what a setup run looks like (here the two files were already downloaded; the first time it starts with
the downloads):

```text
$ python3 action.py setup
Game file: game/main.811.com.XlabDigital.IronGuard2.obb
[1/17] Waves and balance: done in 1 s
[2/17] Things in each level: done in 80 s
[3/17] Outlines of the scenery: done in 49 s
[4/17] Routes: done in 43 s
[5/17] Areas: done in 43 s
[6/17] Road tiles: done in 42 s
[7/17] Waves for the editor: done in 0 s
[8/17] Room for longer roads: done in 5 s
[9/17] Signs, smoke and lights: done in 5 s
[10/17] Gates: done in 4 s
[11/17] 3D models: done in 349 s
[12/17] Floors: done in 121 s
[13/17] Light and shadow: done in 167 s
[14/17] Sun and lamps: done in 74 s
[15/17] Enemy pictures (slow): done in 23 s
[16/17] Gate model: done in 0 s
[17/17] Level data for the editor: done in 1 s

Ready in 16.8 minutes. Open editor.html in your browser.
```

If a step fails, setup says which one and how to go on from there; the full output is in `work/setup.log`.

Folders made by setup, all kept out of git:

- `game/`: downloaded game files
- `work/`: in-between files and `setup.log`
- `data/`: what the editor loads
- `builds/`: the changed game files you build

## Use

1. Open `editor.html`, change a level, and save: the browser downloads a small changes file (`.json`).
2. Build a game file from it and send it to the headset:

```bash
python3 action.py both
```

`action.py` commands:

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

## Sharing levels

Levels can be shared in the [Discussions](https://github.com/MilovdZee/IronGuard-2-level-editor/discussions) of this project, in the category "Level packs". There are two
ways:

- **A random level:** post the level, the number next to "Make from number", and the Road and Waves settings.
  Someone else fills in the same on the Create tab and gets the same level. A whole set made with "Randomize all
  levels" is shared the same way: one number and the two settings, used with "Make all from number".
- **A level edited by hand:** post the changes file that "Save changes file" gives, packed in a `.zip`. It only
  holds what you changed.

To use someone's changes file, open it with "Open changes file" in the editor to look at it first, or build it
directly. Opening a file replaces the changes the editor holds at that moment (it asks first), so save your own
work before you open another file:

```bash
python3 action.py both the_file.json
```

**Never share a built game file** (`.obb`) or the app file (`.apk`), here or anywhere else. A built game file is
a full copy of the game, and the game belongs to its makers. A level number or a changes file is useless without
your own copy of the game, which is how it should be.

## Files

- `editor.html`: the editor (one page, no server needed)
- `setup.py`: makes the editor's data from your copy of the game
- `build.py`: makes a changed game file from a saved edit
- `action.py`: setup, build, upload, restore
- `tools/`: the readers that `setup.py` runs
- `astc.py`: reads and writes the game's texture format

## Use at your own risk

Keep a copy of your original game file. A changed game file can make the game fail to start; `python3 action.py restore`
puts the original back.

## Licence

Copyright (C) 2026-2027 MilovdZee

The code of this project is free software under the GNU General Public License, version 3: you may use, change
and share it, and whoever shares a changed version has to share its source under the same licence. It comes
without any warranty. The full text is in [LICENSE](LICENSE).

The licence covers the code and texts of this project only. The game, and what the screenshots show of it,
belong to Xlab Digital.
