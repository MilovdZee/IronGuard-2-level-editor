# How the editor works, for whoever continues it

Read `CLAUDE.md` first (the rules), then this file (how things work), then `NOTES.md` (why things are as they are:
every decision of the user with its date, what was proven on the headset and what was not).

## What this project is

The user owns the game IronGuard 2 on a Meta Quest 3 and wanted to change its levels. The game has no editor and
its Unity project cannot be rebuilt, so this project changes levels by rewriting a **copy** of the game's data
file (the OBB) byte by byte, and offers a browser page to make those changes by hand or by a random generator.

The chain is:

1. `setup.py` reads the user's own game files and writes what the editor needs into `data/`.
2. `editor.html` shows a level and records what the user changes. "Save" downloads a small changes file (JSON).
3. `build.py` applies a changes file to a copy of the OBB and writes `builds/<name>/main.811...obb`.
4. `action.py upload` puts that file on the headset; `action.py restore` puts the original back.

Why it is built this way (details and dates in `NOTES.md`):

- **No Unity, no libraries.** Unity can only view the game, not put a project back. Everything is plain Python
  (standard library) and one HTML page, so it runs anywhere and nothing has to be installed.
- **The editor never reads the game file.** Only `setup.py` and `build.py` do, and both only read it.
- **No game data in git.** The game belongs to its makers; the user may share code only.
- **adb for getting and sending files.** The APK can only be fetched with adb, so developer mode is needed
  anyway; file transfer (MTP) stays as an option (`--mtp`) because it was proven to work without developer mode.

## The game's files

- Game `com.XlabDigital.IronGuard2`, version code 811, Unity 2023.2.17f1, IL2CPP.
- The OBB is a zip. `assets/bin/Data/levelN` (N = 4..33) are the scenes of game levels 1..30 (level n is
  `level<n+3>`). Big files are cut in pieces of 1 MB: `levelN.split0`, `.split1`, ... A level file that grows
  must still fit in its pieces; `tools/cap_export.py` measures the room (used for longer roads).
- `sharedassetsN.assets` hold meshes, materials and textures of a level; waves and balance are small text
  assets with hex names (`tools/export_text.py` finds them by content).
- The APK holds `globalgamemanagers.assets`: the names of all scripts (a scene only stores an id), a few models
  used by levels (hidden crate, barrel) and the enemy models. `setup.py` copies that one file to
  `work/ig2/ggm.assets`.
- Textures are ASTC; `astc.py` decodes and encodes them (floor paint map, baked light).
- Routes: each level has a pre-calculated route file (A* Pathfinding Project graph cache, a zip inside an
  asset). The game follows that file, not the scene, so `build.py` rewrites it when route points change.

## setup.py and tools/

`setup.py --list` shows the steps; `--only a,b` runs some again. Each step runs readers from `tools/` as
separate processes. All paths come from `tools/cfg.py` (`IG2_WORK`, `IG2_DATA`, `IG2_OBB` override them).

| Step | Reader | Writes (in `work/ed/` unless noted) |
|---|---|---|
| text | `export_text.py` | `work/export/`: waves per level, balance, `sources.json` |
| items | `extract.py`, `flag.py` | `lN.json` things in a level (platforms, zones, crates, spawns, road, player, hero start, transport way points); `fN.json` platform manager |
| shapes | `shapes.py` | `sN.json` outlines for the flat map |
| routes | `routes_all.py` | `rN.json` route points and links, `hN` header of the route file |
| areas | `areas.py` | `aN.json` road, hero and air areas (grids of open and closed cells) |
| tiles | `tiles.py` | `tN.json` which route points belong to which road tile |
| waves | `waves_export.py` | `wN.json`, `enemies.json` |
| room | `cap_export.py` | `cap.json` bytes free per level and cost per added tile type |
| decor | `decor_export.py` (`signs2.py`) | `decor.json` loose signs, smoke, lights |
| gates | `gates_export.py` | `gates.json` road blockers |
| models | `model.py` | `data/models/level_NN.js` |
| floors | `floor_export.py` (`floor2.py`) | `data/models/floor_NN.js`, `ground_*.js`, `gN.json` |
| lights | `light_export.py` | `data/models/light_NN.js`, `hN.json` |
| lamps | `sun1.py`, `lamps1.py` | sun direction and lamps, added to `hN.json` |
| enemies | `enemy_render.py` | `data/models/enemies.js` (pictures drawn from the models; slow) |
| gate | `gate_export.py` | `gate.json` the gate model, taken from level 12 |
| data | `mkdata.py` | `data/levels.js` (`window.IG2DATA = {levels, enemies, gate, gyaw}`) |

`scene.py` and `unity.py` are the shared readers of Unity's serialized files (objects by path id, game
objects, transforms, scripts). `floor2.py` runs the first part of `model.py` to reuse its loaders.

`tools/dev/` holds scripts that were used to investigate the game files and to verify builds. They are not
part of setup; read them as worked examples of how to look something up.

## Data the editor loads

- `data/levels.js`: `IG2DATA.levels[n]` = `{type, pm, items, shapes, links, rf, areas, tiles, floor, light,
  waves, cap}`. An item is `{id, kind, name, x, y, z, path?, ni?}`; `id` is the transform's id in the scene
  file, `kind` is one of `platform zone crate spawn road player node decor`.
- `data/models/level_NN.js`: `IGM(n, base64, objs, units)`. The base64 is raw-deflated binary: header
  (vertex count, three index counts, scale), positions as 16-bit integers (times `sc` = metres), normals,
  colours, indices. `objs[i]` = `[name, group, ?, back flag, first index, index count, materials, unit index]`.
  `units[u]` = `[transform id, name, x, y, z]`: one movable thing (an entry of a `_Geometry` group, a road tile,
  a road blocker, a blast stone). Unit index -1 = part of no unit = locked in the editor.
- `floor_NN.js` `IGF(...)`: the floor's paint map (which of four ground materials, per cell); `ground_*.js`
  `IGT(...)`: the ground pictures; `light_NN.js` `IGL(...)`: the baked light; `enemies.js` `IGE(...)`.

## editor.html

One page, one script, about 1,000 long lines, no build step. Lines are long on purpose: one line is one piece.

State (all saved in the browser's localStorage by `persist()`; `KEY` is the storage key):

| Variable | Holds |
|---|---|
| `mods[l][id]` | new place of an item (platform, zone, crate, route point) |
| `smods[l][unit id]` | moved scenery `{d:[dx,dy,dz], n, f, a?}`; a negative key = an added road tile `{src, rot, ...}` |
| `sdel[l][unit id]` | deleted object `{n, f}` |
| `gmods[l]` | added gates `[{x, z, rot}]` |
| `amods[l][area]` | painted area cells |
| `fmods[l]`, `lmods[l]` | painted floor and light, as runs |
| `wmods[l]`, `mmods[l]` | changed waves (whole list) and starting money |

Parts, in file order: areas (`areaBits`, `autoArea`), placing and undo (`setPos`, `pushS`, `restoreS`), gates
(`addGate`, `gateUI`), road tiles (`addTile`, `rotTile`, `turnUnit`), route points that follow tiles
(`autoRoute`), scenery (`setScen`, `setAng`), the 3D view (`initGL`, `loadModel`, `drawGL`, `pickAt`), the
flat map and `render`, `warnings`, the right column (`side`), waves (`wavesUI`), floor and light painting,
shadows and glows that follow objects (`unitShadow`, `lampGlow`, `lightAuto`), `changes()` (builds the changes
file), then the Create tab.

The Create tab (between the comments `MAKE-BEGIN` and `MAKE-END`): `ginfo(l)` describes the level's road;
`gscen(l)` builds the obstacle map (10 cm grid from the real triangles: fixed things, movable scenery, stones,
ground height) and is cached in `models[l]._gs`; `genRoad` plans a road, `gatePlan` and `roadUse` place gates
and find road that is never on a shortest way; `genZones`, `applyCrates`, `applyScenery`, `applyAreas`,
`genWaves` do the rest; `makeLevel(l, design, ...)` turns a "design" into ordinary changes in one undo step;
`doRandom(seed)` is the random button; `aiPrompt` and `aiApply` are the copy-and-paste route to an AI.
  `doAll(seed)` does the same for every level in turn (the two "all levels" buttons).
Every ticked part is made anew from the original level; unticked parts keep what is there.

Rules the random generator follows are listed in `README.md` and, with their reasons and test results, in
`NOTES.md` (stones, build zones, spawn points, gates, waves, corruptors, blast stones).

## The changes file and build.py

`changes()` writes `{format:1, game:'IronGuard2 811', name, changes:[...], levels:{n:{...}}}`.
Kinds in `changes`: `platform`, `zone`, `crate` and other items (move), `node` (route point), `scenery` (move
and turn a unit), `tile` (added road tile, a copy of `src`), `gate` (added road blocker), `remove`.
Per level: `route`, `points`, `areas`, `floor`, `light`, `waves`, `money`, `randomPlatforms`.

`build.py`: class `Scene` edits one scene file in memory (`move`, `shift_scenery`, `turn`, `add_tile`,
`add_gate`, `remove_unit`, `rebuild`); then `paint_area`, `move_route_points`, `grow_route`, `paint_floor`,
`paint_light`, `write_waves`, `set_money`; `pack` and `zip_without_extras` write the new OBB. Things to know:

- Scenery of a level is merged into big combined meshes. Moving an object means shifting its points inside
  the combined mesh (and its bounds) and moving its transform. "Removing" moves it 50 m down.
- Added tiles and gates are copies of existing objects; the file grows and must fit its 1 MB pieces.
- `--dry` does everything in memory and writes nothing; `--check` re-reads the result.
- The OBB's size may change; the game accepts that (proven on the headset).

## Testing

There are no automatic tests in the repository. What was done for every change, and should be done again:

1. Run `python3 setup.py` once so `data/` exists.
2. Serve the folder (`python3 -m http.server 8765 --bind 127.0.0.1`) and open `editor.html`; or open the file
   directly. In the browser console everything is reachable as globals.
3. For the Create tab, run it over all levels from the console. For each level: `loadModel(l)` and wait for
   `models[l].ready`; then `lv=l; $('level').value=l; syncCopies(l)` (needed before `gscen(l)`);
   set `$('glen').value` (road length 1 to 3); `doRandom(seed)`. Wrap the global `applyRoad` to capture the
   planned road. Check the result against the model's raw triangles, not against the planner's own grid.
   Reset between runs with `mods[l]={}; smods[l]={}; sdel[l]={}` and `delete amods[l]` (same for `wmods`,
   `mmods`, `gmods`), and call `persist()` at the end.
4. Save a changes file (`JSON.stringify(changes())`) and run `python3 build.py file.json --dry`.
5. After changing a reader: run its step again and compare the output with the output from before.
6. Only the user can test on the headset. Keep the list "Known from the files, not tested on the headset" in
   `NOTES.md` current.

## Things that went wrong before

- A variable named like a path name (`W`, `ROOT`) in a reader shadowed the imported one; the shared names are
  therefore imported as `IGW`, `IGROOT`, ...
- Low stones (22 cm) were invisible to a planner that only looked above 25 cm; stones now count from 6 cm.
- The green, red and mint stones are not scenery but game objects that block a build zone until blasted.
- Overwriting an existing file over MTP fails on the headset and can leave an empty file; `action.py --mtp`
  sends under a temporary name and renames.
- The storage name of the headset over MTP is in the headset's language: never put it in code.
- A script that sees "level 4" in a file name is looking at game level 1.
