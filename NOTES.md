# IronGuard 2 modding: decisions and what is known

> These notes were written while the editor was built. Older entries use the folder names of that time:
> `IronGuard2/editor/` is now the root of this repository, `IronGuard2/editor/models/` is `data/models/`,
> `IronGuard2_OBB/` and `IronGuard2_backup.apk` are the user's original game files (see `work/config.json`),
> `IronGuard2_mod/` is `builds/`, and "the scratchpad" was a temporary work folder that no longer exists.

Kept by Claude for the user. Read together with `CLAUDE.md` (the rule about the originals comes first).
Update this file when something is decided, proven or disproven. Mark what was tested on the headset.

## Decisions by the user

- The editor shows the real floor and has basic floor painting, on its own Floor tab (asked 2026-12-31).

- Route points are not edited by hand for adding or deleting (2026-12-31): they come and go with the road
  tiles and always sit on the tile's centre line. Dragging single points stays possible for fine-tuning.
- Links between route points must follow the 25 cm rule automatically (2026-12-31).
- Road tiles: only the tile types a level already has are offered for adding; they can be turned in quarter
  turns (2026-12-31).
- The right column has tabs (2026-12-31): Move, Road tiles, Areas. It is 400 px wide.

- Headset tests are batched (2026-12-31): the user wants to continue building the editor and test several
  things in one go. Do not build a test file and ask for a headset test after every feature; keep a list of
  what is untested (see "Known from the files, not tested on the headset") and mark it in the editor.

- **Originals are never touched.** See `CLAUDE.md`. The deny rules in `.claude/settings.json` did not work
  in the desktop app; the user chose to rely on `CLAUDE.md` and to make the files read-only on the NAS themself.
- **Exports go to `IronGuard2/`**, modified game files to `IronGuard2_mod/<name>/`. `edit-1.json` and
  `IronGuard2_mod/my_map_edit/` are the user's own; leave them alone.
- **Unity is not used for editing.** It can only view; a rebuilt project cannot be put back into the game.
- **Own editor** in the browser (`IronGuard2/editor/editor.html`), plus `IronGuard2/action.sh`
  (`build`, `upload`, `both`, `restore`, `list`) one folder above the editor. The build shows a progress meter.
- **The user runs adb and tests on the headset themself.** Claude prepares builds and reports what it could
  not test.
- **Editor view:** 3D with the game's own models at a fixed tilt, rotatable, with a flat map as alternative.
  Outlines of scenery were rejected as not telling enough.
- **Platforms, crates and build zones are drawn as their real models.**
- **Road, hero and air areas are shown as layers** in the editor (off by default, asked 2026-12-31). View only.
- **Scenery can be moved** in the editor (asked 2026-12-31): click an object, then drag it, use the arrow keys or
  type the distance. An object is everything under one entry of a `_Geometry` group (a building, a pile of
  crystals with all its crystals). Terrain and far backdrop stay locked. Changes file: `kind: "scenery"`.
  The build shifts the object's points inside its combined model (and the boxes around them) and moves its
  transform, so colliders follow. Dry run in memory: all 7,787 movable objects of the 30 levels pass.
  PROVEN on the headset (2026-12-31, user: "Both moved"): `IronGuard2_mod/scenery_test/`, level 1,
  Building_Industrial_05 moved 2.45 m and 3.45 m and PileOfCrystals_5 raised 0.5 m. So the game accepts
  shifted points inside a combined model; the same method should work for road tiles and road-blocker
  models (not built, not tested).
  Baked ground shadows and the hero and air areas do not move with the object.
- **Moved objects keep their height above the ground** (asked 2026-12-31: "make sure they are on the same level
  as before moving. To prevent floating objects"). The editor makes a ground-height map (top of the terrain per
  10 cm cell, from the real triangles). The ground under an object is the middle value of nine points under it.
  A moved object goes up or down by the difference in ground height; an object that stood on something else
  (more than 20 cm above the ground, such as a container on a container) is put on the ground when it moves
  more than half a metre. Holds for the Create tab and for dragging, arrow keys and the X/Z boxes in the Move
  tab; a height typed by the user stays on top. Road tiles are left alone. In the Create tab also: cells with
  uneven ground (bumps over 8 cm or pits over 10 cm) are closed for roads, build zones and crates (the game
  itself has 5 of 1,280 tiles and 10 of 1,171 zones there), scenery is not put in pits (lava) or on bumps over
  60 cm inside the map, lava and water objects are never moved, hidden crates get the ground height of their
  spot, and signs follow their object's height. Tested in the browser on 60 randomized levels (no warnings,
  all roads connected) and with 4 dry-run builds. Not tested on the headset.
- **Objects can be turned** (asked 2026-12-31: "rotating objects would also be nice. That then also allows gates
  to be rotated"). Scenery and road blockers get a "Turned" box with 15-degree buttons in the Move tab (any
  whole angle can be typed); road tiles keep their quarter turns. Changes file: `turn` (degrees) on a `scenery`
  change. The build turns the object's points and normals inside the combined model around the vertical line
  through the object's own place, gives the turned parts a new box, and turns the object's own position record
  (so colliders and logic below it turn along). Shadows on the ground, glows and the hero and air areas do not
  turn. Test build `IronGuard2_mod/turn_test/` (`IronGuard2/turn_test.json`): level 17, first road blocker
  turned 90 degrees, Building_Industrial_03 moved and turned 45 degrees; compared with the original
  (`tools/verify_turn.py`): only the combined model and the two position records differ. NOT tested on the
  headset: whether a turned blocker still blocks is unknown.
- **Gates (road blockers) can be added to any level** (asked 2026-12-31: "Please add functionality to add
  gates"). Editor: Roads tab, "Add a gate"; each added gate has X, Z, "Turn 90°" and Delete. In the 3D view the gate's real
  model is drawn (asked by the user 2026-12-31) inside a red outline; the flat map without models shows a red
  bar. The model (747 points, two posts beside the road) is taken from the editor's level 12 model by
  `tools/gate_export.py` into `ed/gate.json` and built into the editor, so it works in levels without gates. Turn 0 = the bar lies along x and
  closes a road that runs along z. Kept in `gmods[level] = [{x,z,rot}]`; changes file: `kind: "gate"`, `to`,
  `rot` (quarter turns). The Create tab removes added gates, as it removes the level's own.
  Build (`add_gate`): every gate is a copy of the first `PathBlocker` of level 12. Facts found
  (`tools/gate_dump.py`, `gate_cmp.py`): a gate is 45 objects, the same structure in all gates of levels 12, 13,
  17 and 29; they refer only to each other (118 references), to their parent `Pathfinding`, to one part of the
  level's combined model, and to other files: scripts in `globalgamemanagers.assets`, two objects in
  `sharedassets4.assets`, one in file `7c99d1171a04c804f88233000f64357e`, materials in `sharedassets15.assets`,
  a built-in model in `unity default resources`. The build renumbers all of that, makes the combined-model part
  a model of its own, switches the copied renderers to "no baked light", and adds what the level lacks to its
  header: script types (8 in level 1) and files (2 in level 1). For that `Scene.grown` now writes the header
  tables anew; with nothing added it reproduces all 30 level files byte for byte.
  Test build `IronGuard2_mod/gate_test/` (`IronGuard2/gate_test.json`): level 1, one gate at (4, -2) across the
  road. Checked with `tools/verify_gate.py`: of the old objects only `Pathfinding` changed (one child more), the
  old header tables are kept, and the new gate has the same structure, scripts and files as the one in level 12.
  Moving an added gate works like an existing gate (asked 2026-12-31): click it on the map (any tab except
  Floor, Light and area painting), drag it, arrow keys, Selected box with X, Z, Height, "Turned" in degrees with
  15-degree buttons, Delete. Now kept as `{x,z,y,a}` (a = degrees; older saves with `rot` still open); changes
  file `to` with height and `turn` in degrees (`rot` still accepted by the build). Added gates are drawn on top
  of the route points, otherwise a click took the route point under the gate. Tested in the browser and with a
  dry-run build (30 degrees, 0.2 m up); a gate at another angle than a quarter turn or raised is not tested on
  the headset.
  Decision by the user (2026-12-31): "Gates always need to be in a multiple of 90 degrees. So no need for finer
  angles". Gates, added ones and the level's own, now turn only in quarter turns (two 90-degree buttons, no
  angle field); a gate angle in an opened file is rounded to a quarter turn. Other scenery keeps 15-degree
  steps and a free angle. This replaces the "Turned in degrees" for gates described just above.
  PROVEN on the headset (user, 2026-12-31, build `gate_test`): "Adding the blocker works and I tested it in
  the headset". Not asked or reported: what the game does when a gate closes the only road.
- **Road tiles and road blockers can be moved the same way** (asked 2026-12-31): a tile is one child of
  `RoadRoot`, a blocker is one `PathBlocker` with its model, colliders and logic. Dry run passes for all 1,313
  road tiles and 31 blockers (7 of the 38 blockers have no visible merged model and cannot be picked).
  A moved tile does not take the route points or the road area with it. PROVEN on the headset that both show
  at their new place (2026-12-31, user: "Both moved"):
  `IronGuard2_mod/road_blocker_test/` (level 1: road tile at -1, 0 raised 0.3 m; level 17: first blocker
  moved 0.5 m along the road, from x -3 to -2.5). PROVEN on the headset: the user wrote
  (2026-12-31) "I tested the moving of road blocks in level 17 and that works perfectly. In the headset the
  path is indeed blocked when the blocker is moved" (an earlier "it blocked" had been withdrawn).
- **Waves tab** (asked 2026-12-31, "add the wave editor"). Each level's waves are one text file of its own
  in the game file (`assets/bin/Data/<id>`, a small Unity file holding one text named `Streams_level_N`;
  ids in `IronGuard2/sources.json`); starting money is in the balance file (`GameBalance`, same kind of file).
  A line ("group") = streamId, wave, enemyId, spawnerId, isSubStream, startTime, period, amount, health,
  shield, reward. Times are shown in seconds (the file has ms; that Start/Every mean "after the wave begins"
  and "between two enemies" is read from the numbers, NOT confirmed). spawnerId 1..4 is a spawn point; with
  isSubStream it is the streamId of a carrier group (only Pyramid, Dropship, Splitter, Boss_01, Boss_02
  carry others in the game's data).
  Editor: change any field, add/remove a group, add/copy/delete/move a wave, starting money; picking another
  enemy fills in its usual health, shield and money; new groups get numbers from 9001 (my choice, to stay
  clear of the game's own numbers, which run on across levels). Changes file: `levels.N.waves = {file, len,
  streams}` (the level's whole list) and `levels.N.money = {file, from, to}`.
  Build (`write_waves`, `set_money`): the waves text is written compactly and filled up with spaces to its
  old length, so the file keeps its size (the proven money test also kept the size); only when the list is
  about 1.5 times longer than the game's does the file grow, and the build then says so (NOT proven).
  Money: the number is replaced and spaces are added or taken away, same length. Checks: known enemy,
  whole numbers, wave numbers 1..n without gaps, every wave has a group from a spawn point, spawn point
  used in that level, carrier exists.
  Tested: `tools/waves_test.py` on all 30 levels (same list gives the same content, changed list, grown
  file, money 0..9999999, bad lists refused); browser on levels 1 and 10 (every button, undo, save/reopen);
  dry-run build with waves and money of levels 1 and 10. Starting money alone is proven on the headset
  (earlier test); changed waves, an extra wave and a grown file are NOT.
  Not known: whether the game takes the number of waves only from this file.
- **Edited waves PROVEN on the headset** (user, 2026-12-31: "I tested the edited wave on the headset and that
  also works fine"). The test changed existing lines and added a line (a new group, numbered from 9001) inside a wave;
  both work (user, same day). Still NOT tested:
  more or fewer waves than the level had, and a waves file that grows.
- **Wave lines are shown ordered by start time** (asked 2026-12-31). Only the view: the order in the game's
  file is kept, so an unchanged level still gives exactly the same file. `Add a group` copies the
  latest-starting line.
- **Enemy list with pictures** on the Waves tab (asked 2026-12-31; then "put color in the pictures" and
  "make the images 50% larger"): `tools/enemy_render.py` -> `models/enemies.js` (160 px pictures, shown at
  70 px; each figure on its own line). Each wave line also shows the enemy's picture, very small (28 px;
  asked 2026-12-31: "only very small so the lines don't get very high"; a line is now 30 px high). The pictures are drawn by my own small renderer from the game's real
  3D models and colour textures. All 20 enemies have a model ("prefab") with its texture in the APP file
  `assets/bin/Data/globalgamemanagers.assets` (read from a copy; the script expects it as `ig2/ggm.assets`
  next to it). Scuttler uses the Splitter's ball part, Pyramid the `Alien_Portal` model. Walkers (Spider,
  Devastator, Annihilator, Splitter, Boss_01) are drawn in their rest pose. The shield bubble is left out.
  Replaced: the game's own 256 px icons (`tools/enemy_export.py`), which are white outlines and exist for
  only 15 enemies.
- **The right column's left edge can be dragged** (asked 2026-12-31); width remembered, default 520 px.
- **Build-zone warning fixed** (reported 2026-12-31: "buildzone 26 is on a road tile but I moved the build
  zone outside the road tiles"): it compared with the tiles' original places. It now looks in the road
  area as it is now (follows moved, deleted, added tiles), around the zone's middle (15 cm).
- **Areas tab shows one area at a time** (asked 2026-12-31): picking an area in the dropdown switches that
  area's layer on and the other two area layers off. The boxes under Show can still switch others back on.
  `Off` hides all three (the user reported "The 'Off' does not work": it left the areas on screen), and so
  does leaving the Areas tab.
- **Road tiles already in the level can be turned** (asked 2026-12-31, "Turn existing tiles"). No new
  build step: `Turn 90°` on an existing tile deletes it and adds a turned copy of it at the same place
  (`kind: remove` plus `kind: tile` with `src` = the deleted tile), as one undo step; both are proven on the
  headset separately. A tile that was moved first keeps its new place. After that it is an added tile
  (name "... (turned)"): turn further, move, delete. Route points, road area and shadows follow as for any
  deleted and added tile. Tested in the browser on level 1 (corner tile turned twice, undo, moved then
  turned) and a dry-run build of two such tiles. This combination NOT on the headset.
- **Road, hero and air cells can be painted open or closed** in the editor (asked 2026-12-31): section
  "Paint areas" (area, open/close, brush size). Changes file: `levels.N.areas.<name> = {w, d, open, close}`
  (cell index = row * w + column) plus `levels.N.route`. The build flips bit 0 of the cell's flags and bit 8
  of its grid flags, and recalculates the links to the eight neighbours (bits 0-7) for the changed cells and
  the cells around them. Link rule checked against the game's own data in level 1: exact for road and air
  (air may cut corners, road may not); the hero grid keeps some stale links, so only links that involve a
  changed cell are touched. Dry run passes for all 30 levels (a closed and an opened square in each area).
  The new route file must fit in the space of the old one: about 2-5 kB to spare in the dry run, so very
  large repaints may be refused by the build. NOT proven on the headset.
- Untested build waiting for the next headset round: `IronGuard2_mod/area_test/` (level 1: a closed strip of
  48 road cells right across the road, 1.2 m after spawn 1, at x -4.6..-4.3, z 4.83..5.18). It answers whether
  ground enemies need the road area: if they stop or act differently there, they do.
- **Road tiles can be added, turned and deleted; any scenery object can be deleted** (asked 2026-12-31).
  PROVEN on the headset for moved, turned and deleted tiles: the user wrote (2026-12-31) "I tested the moved and
  rotated road tiles in the game. That worked perfectly" (earlier: "Moving roads works perfectly. I tested
  it. Adding and rotating tiles is also fine"). Turning exists only for added tiles, so added tiles are
  taken as proven too (my reading). The route points and road area that follow a tile were part of those
  builds; the user did not report on them separately. Deleting a tile: PROVEN too, the user wrote (2026-12-31)
  "I also deleted road tiles and they indeed disapeared".
  How it works:
  - Every route point lies on a road tile's own centre-line points (`Spline Nodes (x)` children, inactive),
    checked for all 30 levels; a few levels also have points that belong to no tile (they are left alone).
    The editor derives the route from the tiles: a moved tile takes its points along, a deleted tile removes
    them, an added tile adds them; points within 2 cm of an existing one are merged.
  - Links: pairs that involve a moved or added point are linked when within 25 cm; all other links stay as
    the game has them. The editor and the build use the same rule.
  - Changes file: `kind: "tile"` (`src` = tile to copy, `to`, `rot` quarter turns), `kind: "remove"`,
    automatic `kind: "node"` moves, and `levels.N.points = {count, del, add}`.
  - Build, route file: points are really added and removed (`graph0_extra`, `graph0_references`,
    `graph_references` with new ids above the highest). Little room: often under 100 bytes to spare before
    the timestamp fields are dropped, then a few kB.
  - Build, new tile: five new objects at the end of the level file (GameObject, Transform under RoadRoot,
    MeshFilter, MeshRenderer, Mesh). The mesh is a copy of the source tile's part of the combined model,
    turned and local to the tile. Lightmap UVs are already baked into the combined model, so the new
    renderer gets scale/offset 1,1,0,0. No collider, no scripts. The object table grows, so the whole level
    file shifts; it must still fit in its existing 1 MB pieces (about 10 kB per tile, 770 kB or more free).
  - Build, delete: the object's points collapse to one point and its transform moves 50 m down.
  - The road area follows the tiles too (asked 2026-12-31): the open road cells inside a tile's square
    (1 m, base platform 3 m) close when the tile is deleted or moved away, and the same pattern opens at the
    new place, turned for added tiles. Hand-painted cells win over these. Hero and air areas do not follow.
  - Unknown: whether the game needs the `SplineNode` scene objects (added points have none, deleted ones
    keep theirs), whether a road without collider and scripts behaves, and how the new tile is lit.
  - Dry runs passed for all 30 levels (two tiles added, one deleted, read back with the second parser), and
    the editor's own saved file for level 1 went through `build.py --dry`.
- `build.py --dry` works everything out and writes no game file.
- **The floor is shown and can be painted** (asked 2026-12-31). PROVEN on the headset: the user wrote
  (2026-12-31) "I tested floor and lights editing in the headset and all works fine". Which tools and levels the user tried was not said. How it works:
  - The ground of every level is one terrain mesh (`Terrain_lvl_N`, made with the "Terrain To Mesh" tool) whose
    material mixes up to four ground materials. A paint map says how much of each shows where: texture
    `Terrain_lvl_N Splatmap` in `sharedassets(N+3).assets`, 1024 x 1024, uncompressed (4 bytes per point = the
    four materials), with 10 smaller copies behind it. Same in all 30 levels. It lies flat over the terrain
    (checked against the mesh; 19 m square in most levels, 32 m in 12 and 20, 50 m in 13).
  - **Real floor patterns** (asked 2026-12-31): the material pictures (ASTC 6x6, 1024 x 1024, stored inside
    `sharedassets`) are decoded by my own decoder `tools/astc.py` (pure Python, normal colour range only), at
    256 x 256 (the game's third size). Check: no block failed in all 50 pictures, and the average colour of
    each decoded picture matches the game's own smallest version within a few steps; the earlier estimated
    blue values are gone. Each picture is one file `models/ground_<name>.js`, shared by the levels that use
    it. A material repeats over the ground: `_T2M_Layer_k_uvScaleOffset` (9.5 x on the 19 m floor of level 1,
    so one picture covers 2 m), with a tint `_T2M_Layer_k_ColorTint`; both are in `floor_NN.js`.
    The editor mixes the four pictures by the weights, divided by the sum of the weights (my choice; the
    weights do not always add up to 255 and I did not check what the game does then). Normal maps, the
    game's lighting and height blending are not used, so the game will look somewhat different.
    `Floor patterns` under Show switches back to plain average colours.
    Tested in the browser on levels 1, 17 and 13: patterns in flat and 3D view, painting, undo, the switch.
  - Editor: `models/floor_NN.js` holds the mix weights as 512 x 512 pictures (`png`: materials 1-3 as red,
    green, blue; `png3`: material 4); the Floor tab paints cells of that
    size (3.7 cm) with one material, or back to the original. Changes file: `levels.N.floor = {res, file,
    pathId, runs: [[first cell, count, material], ...]}`.
  - **Soft brush** (asked 2026-12-31): the brush has `Soft edge` (default) or `Hard edge`. Soft: the inner 40%
    of the brush radius is fully the picked material, the rest fades out (smooth curve). A cell goes from what
    it was at the start of the stroke towards the material, as far as the strongest touch of that stroke, so
    going over a spot twice in one stroke does not harden it; a new stroke does add up. `Original floor` fades
    back the same way. Blended cells are saved as `[first cell, count, "hex"]` in `runs` (8 hex digits per
    cell: its four weights); the build writes those weights to the cell's 2 x 2 points. A blended cell starts
    from the 2 x 2 average of the game's points, so the finer detail of the original is lost in the soft edge.
    Tested: browser level 1 (real mouse strokes soft and hard, undo, soft wipe, reload gives the same floor),
    in memory on all 30 levels with blended cells, and a dry-run build of a soft stroke. Floor painting is proven on the headset (see above).
  - Build (`paint_floor`): a painted cell sets its 2 x 2 points fully to one material; the smaller copies are
    redone for those points only, as a plain average, which is exactly how the game's own copies were made
    (checked: no difference in the originals). The file keeps its size.
  - Tested in memory on all 30 levels: only the asked points change, nothing outside the paint map changes.
  - Not possible this way: new ground materials, or changing the height of the ground.

- **Shadows are baked light, not live** (asked 2026-12-31: "I don't see the shadows of objects in the floor.
  Where are those? If I move scenery I also like to move shadows"). Found in the data:
  - Every level has `LightmapSettings` with two baked-light pictures in its `sharedassets`:
    `level_N_LM0_final` and `level_N_LMA1_final` (2048 x 2048, ASTC 6x6, one size only), plus `_dir` pictures
    (ASTC 4x4). Renderers carry a lightmap index and a part (scale and offset) of the picture.
  - The floor uses index 0, in all 30 levels, and a square part of it (about 0.46 to 0.54 of the picture in
    most levels, 0.83/0.85 in levels 12 and 20, nearly all in 13; level 21 has an offset). That part lies
    over the floor the same way as the paint map (seen in the editor: shadows line up with the objects).
  - It holds the shadows of scenery, buildings and road tiles and the glow of lamps. So in the game a moved
    or deleted object leaves its shadow where it was, and gets none at its new place; the same for a moved,
    added or deleted road tile (dark strip stays). Deduced from the data, NOT looked at on the headset.
  - Editor: `tools/light_export.py` writes the floor's part as `models/light_NN.js` (512 x 512, plus a
    brightness factor: 255 / the 90% brightest value); the floor colour is multiplied by it. `Floor shadows`
    under Show switches it off.
    Tested in the browser on levels 1 and 21.
  - **Light tab** (asked 2026-12-31: "Allow for shadow moving and editing in a separate tab", "editing the
    light file because it also contains highlights", "And some colors as I see that some are yellow and some
    are blue"). The tab edits the floor's part of the light picture on 512 x 512 cells: Darken (towards 30%
    of the cell's light), Lighten (up to the normal lit floor: the average of the cells between the 85% and
    95% brightest), Coloured light (adds 70% of the picked colour; white = highlight), Move a patch (lifts the
    light inside the brush, fills the old place with the average of the ring around it, lays it down where
    the mouse is let go) and Original light. Always a soft edge; strength 25%, 50% or 100%; a stroke works
    from the cell's state at its start, like the floor brush. Shadows do NOT follow moved scenery by
    themselves; the user moves them with Move a patch (my choice: I do not know which shadow belongs to
    which object).
  - Changes file: `levels.N.light = {res: 512, file, pathId, part: [scale x, scale y, offset x, offset y],
    runs: [[first cell, count, "hex"], ...]}` (6 hex digits per cell: its new colour).
  - Build (`paint_light` in `build.py`, needs `astc.py` next to it): takes the old colour of each cell (the
    same point of the picture the editor's export took), spreads the difference smoothly over the points,
    and writes only the blocks that change. Level 21 is the only level whose light picture also has smaller
    copies (12 sizes); those are updated too. The file keeps its size.
  - Writer for the picture format (`encode_block` in `astc.py`, my own): one colour line per block, colours
    of 8 bits, and the better of two weight layouts (4 x 4 weights of 3 bits, or one weight per point in 3
    steps). Writing 3000 of the game's own blocks again gives an average error of 0.3 to 2.5 of 255
    (40 dB or better); sharp edges lose the most.
  - Tested: browser level 1 (real mouse: shadow stroke, yellow and blue glow, moving a lamp's glow, undo,
    reload and save/reopen give the same light); in memory on all 30 levels (a dark spot and a glow arrive
    within 10 of 255 for 95% of the cells, worst 50; cells away from the edit and all bytes outside the
    picture are unchanged); dry-run build of a real stroke. PROVEN on the headset (user, 2026-12-31, same
    message as for the floor): the game accepts the blocks written by my writer.
  - **Shadows follow objects** (asked 2026-12-31). Switch on the Light tab, on by default. For every moved
    or deleted piece of scenery (road tiles too; added tiles get nothing) the editor works out the shadow:
    every triangle of the object's model is pushed along the sun's direction onto the ground (height above
    the object's lowest point, at most 8 m) and drawn into the 512 x 512 grid, then softened by a few cells.
    Inside that shape the old place is filled from its surroundings and the lifted light is laid down at the
    new place. The fill (asked 2026-12-31, "Smoother old place"; before it was one flat colour) grows inwards
    from the cells around the shape (80 rounds of averaging the four neighbours), so it follows the light
    there; cells around the shape that are darker than the normal light there (the average of the brighter
    half of the soft edge) are lifted halfway to it first, so the rim of the old shadow and neighbouring
    shadows pull the fill down less (my choice). Tested in the browser on level 1: the fill of a moved
    container now varies with its surroundings (144 to 262 where the light around it averages 222; it was
    210 everywhere), a small rock's fill stays even; about 6 ms for three objects. This automatic light lies under the hand
    edits, which win; the changes file gets both merged in `levels.N.light`, and opening a file does not
    turn the automatic part into hand edits. Saving first loads every level that has moved or deleted
    scenery, because the shape needs that level's model.
    The sun: the scene's directional light `Sun` (`tools/sun1.py` -> `sun` in `ed/hN.json`). Checked for
    level 1 against the light picture: the darkest direction behind tall objects is the sun's (210 degrees).
    Levels 9 and 30 have no directional light in the scene: there only the object's own footprint is used.
    **Lamp glows follow too** (asked 2026-12-31, "Glows follow lamps"; same switch, now called "Shadows and
    lamp glows follow moved and deleted scenery"). `tools/lamps1.py` lists every switched-on light that is
    not the sun as `lamps` in `ed/hN.json`: place, kind (0 spot, 2 point, 3 area), reach, direction and the
    ids of the objects it hangs under. A lamp belongs to a piece of scenery when one of those ids is the
    scenery's id: 361 point and spot lamps in the 30 levels (glowing crystals `PileOfCrystals_*`,
    `EcoUpLight_lowpoly`, `Lamp_small`, `Lamp`, one mushroom); no area light hangs under scenery. The glow
    is what the light picture has more than its surroundings within 1.2 m of the lamp (surroundings grown
    inwards from the cells around that circle, fading out over the outer 40%); it is taken away at the old
    place and added at the new one, before the shadows are worked out. The 1.2 m is from level 1, where a
    crystal's glow fades out at about 0.8 to 1 m.
    Tested in the browser on level 1: moved crystal (old place 63,111,149 -> 59,74,84 at 0.3 m, new place
    55,59,66 -> 64,102,139), deleted orange crystal (165,120,85 -> 95,99,109), save/reopen the same, about
    30 ms; a dry-run build with a moved and a deleted crystal and a light change of that size (6,710 cells,
    955 blocks). NOT on the headset. Spot lamps (`Lamp_small`, level 3) give only a weak glow in the
    picture; handled the same way but no visible check.
    Not known: 16 of the point lamps on scenery have another value (4, the others 2) in what is probably
    the light's bake setting; if that means they also shine live in the game, their live light may stay
    behind when the scenery moves. Not checked whether the build moves a light that hangs under scenery.
    Known limits: a glow larger than 1.2 m leaves its outer part behind; other shadows that overlap
    the shape are lifted with it; the shadow keeps its direction
    when a tile is turned; the object's own baked light does not change.
    Tested in the browser on level 1: moved container and rock and a deleted rock (old place lighter, new
    place as dark as the old one was), save/reopen gives the same light, the switch, saving from another
    level, and a dry-run build of that edit. NOT on the headset.
  - Only the floor is covered. Scenery and buildings have their own baked light in the same pictures
    (indexes 0 and 1); that is not editable. The `_dir` pictures (light direction) are left alone.

- **Create tab: make a level anew** (asked 2026-12-31; scope chosen by the user: "Everything"; AI: "Copy and
  paste", no key). Code between `// MAKE-BEGIN` and `// MAKE-END` in `editor_tpl.html` (copy: `tools/make_part.js`).
  - *Randomize* makes the ticked parts anew: road, build zones (platforms follow their zone), hidden crates,
    scenery, floor patches, waves. Every result has a number; "Make from number" gives the same level again.
    One Undo takes it all back. It replaces hand edits of the ticked parts. Spawn points, base, the fixed
    pieces at the spawn points and the number of waves stay.
  - Road: from the free cell at each spawn point to an entrance of the base platform, or onto an earlier road
    at a right angle (cross tile stands in where a level has no T tile). The level's own tiles are re-used by
    moving them; only what is missing is added as a copy. Path blockers are deleted.
  - Two limits of the game files decide how long a road may be (measured, not guessed):
    the level file has only so much room for added tiles (`tools/cap_export.py` -> `ed/cap.json`, in the editor
    as `LEVELS[l].cap`; level 15 has room for 1 corner copy, level 21 for 6), and the route file must keep its
    size. In 60 dry-run builds a road never failed when it had no more tiles than the level had, and failed
    17 of 31 times when it had more (before the hero and air areas were rewritten too; with those, most
    longer roads fit again). The first version therefore never made a road longer than the level had.
  - **Longer roads: the route file may grow** (asked by the user 2026-12-31: "Please try with growing the
    route file. I like the option to create longer roads"). `build.py`: when the new route file does not fit in
    its place even in its smallest form, `grow_route` makes the text longer in its own place (steps of 16
    bytes), moves every object behind it in `sharedassetsN.assets` up by the same amount and corrects the
    table of objects and the file size. It runs after floor and light, which write at the original places.
    The file must still fit in its 1 MB pieces (room: 24 kB in levels 7 and 20, far more elsewhere); adding
    a piece is not built. Read back in the build: every other object byte for byte the same.
    Rejected: putting the new route file at the end of the file (needs an extra 1 MB piece in most levels).
    Editor: road choices "Longer" (1.2 to 1.6 times the tiles the level had) and "Very long" (1.6 to 2.2
    times); when that does not fit, the longest road that does, with a remark. Limit for AI roads: 2.2 times.
    The level file's room for added tiles still limits levels such as 15 and 21.
    Dry runs: all 60 "Longer" and "Very long" levels build; 6 need a grown route file (400 to 850 bytes).
    Test build `IronGuard2_mod/long_road_test/` (changes: `IronGuard2/long_road_test.json`): level 1 a road
    of normal length (route file in place), level 2 a very long road, 56 tiles where it had 26 (route file
    848 bytes longer). Road, zones, crates and scenery only; no floor, light or waves changes, shadows do not
    follow. Checked with `tools/verify_grow.py` against the original. PROVEN on the headset (2026-12-31, user: "The longer
    roads work fine"): randomized levels, many tiles added, moved and deleted, and a grown route file work.
  - **Signs, smoke and blinking lights follow their object** (reported by the user 2026-12-31: "Terror corp"
    signs floating in the air where big buildings used to be). The hologram signs, chimney smoke and blinking
    lights are loose objects under the level's `_Sprites` and `_Particles` groups, not part of the scenery
    and not in the editor's 3D model. `tools/decor_export.py` -> `ed/decor.json` lists them (135 in the 30
    levels); in the editor they are items of kind `decor`. They are drawn (asked by the user 2026-12-31) as
    markers: a small board with the sign's name, a grey cloud for smoke, a yellow dot for a light, upright at
    their own height on a thin stem, with a switch under Show. They can be clicked and moved like a crate
    (not their real picture; that is not exported). In the Create tab each belongs to the
    tallest object it stands in or on (fixed objects included, so a sign over a fixed building stays); when
    that object is moved the sign moves the same distance, when it is removed the sign goes 50 m down.
    Changes file: `kind: "decor"`, a plain move of its transform. Scenery that only exists above 80 cm
    (cars on a roof) rides along with the object under it in the same way.
    Only in the Create tab: a building moved by hand in the Move tab still leaves its sign behind. The sign
    can now be moved by hand as well.
    Browser test and dry-run build passed (levels 1, 2, 4, 7, 18); NOT on the headset yet.
  - Save and reopen of a made level gives the same file except the order of the lines and a 1 mm rounding
    in the height of an object here and there.
  - Obstacles: a 10 cm grid of everything higher than 25 cm, drawn from the real triangles of the 3D model
    (terrain included). A cell with 5 or more of its inner 64 points covered is closed for roads. The first
    version counted model points per cell and let roads run through large low-detail rocks (reported by the
    user 2026-12-31). After placing, every road cell is checked again and scenery that still touches it is
    removed. Cells that are road in the game itself may keep what the game has standing there.
  - Scenery that is in the way moves to a free place (first inside the map, then the edge); small objects may
    share a cell; an object with no room is removed (a few per level at most in the tests).
  - Hero and air areas follow (asked by the user 2026-12-31): the closed cells within 20 cm of a moved or
    removed object open, unless something that stays is within 20 cm, and the same pattern closes at the new
    place; the new road is opened in both areas and the new build zones in the hero area. Stored as painted
    cells (`amods`), so they are saved and built like hand-painted ones. Only done by the Create tab: scenery
    moved by hand still does not take the hero and air areas along.
  - Waves: same number of waves, about the same total health per wave times the chosen difficulty, enemies from
    the level's own list, boss groups and their carriers kept.
  - *Ask an AI*: the editor writes a question (map as text, rules, tile limits, enemies, the user's wish, answer
    format), the user pastes it into any AI chat and pastes the answer back. The answer is checked; mistakes are
    listed in plain words to hand back to the AI. No key, nothing is sent by the editor.
  - Tested in the browser (2026-12-31), all 30 levels x 3 road lengths: every level made, every spawn point
    reaches the base over the route links, no warnings, nothing on the road, air and hero areas still connect
    spawn points and base wherever they did before. `build.py --dry` accepts all 60 medium and long ones
    (least room left in a route file: 1.5 kB). Same number gives the same level, undo is clean, save and
    reopen gives the same file, good and wrong AI answers behave. NOT tested on the headset. New for the
    headset in one go: many tiles moved, added and deleted at once, deleted path blockers, many scenery
    objects moved or deleted, hero and air area changes.

- **Clicking scenery shows what it is merged with** (orange = the object, blue = its combined model).
- **Moving scenery: not now** (asked 2026-12-31, postponed by the user).
- **Road area test is done by the user**: move route points 1 m off the road in level 1 and see whether
  enemies follow. Result not known yet.
- **Test one small thing on the headset before building a feature on it.**

## Proven on the headset

- A changed OBB is accepted when pushed with adb to `/sdcard/Android/obb/com.XlabDigital.IronGuard2/`.
  The APK cannot be changed without re-signing, so only the OBB is edited.
- The OBB may have a different size than the original.
- Starting money of a level can be changed (`GameBalance`); the money is not shown on screen in the game.
- Hidden crates can be moved. Crates keep their own height; ground height is 0.05 m.
- Platforms and build zones can be moved, but only when random platform placement is switched off for
  that level (one flag in `IG_PlatformsManager`, on in all 30 levels).
- Levels made by the Create tab work, also with a road much longer than the level had: many road tiles
  added, moved and deleted at once and a route file that grew (2026-12-31, `long_road_test`).
- Enemy routes come from a pre-calculated route file, not from the route points in the level file.
  Changing only the level file does nothing; rewriting the route file works (level 1, 22 cm sideways).

- The newest rules of the random levels work in the game (told by the user on 2027-01-01: "have been tested and
  work fine"). These are the rules of 2027-01-01 in the sections below: roads off stones, ordinary rocks
  shuffled, blast stones under a build zone next to the road, build zones along the road and away from spawn
  points, gates and side roads that are of use, waves that get heavier, corruptors never alone. The user did
  not say which levels were played; where a section below still says "not tested on the headset", this entry
  is newer.

## Known from the files, not tested on the headset

- Scene files `level4`..`level33` are game levels 1..30. Every level has the same structure.
- Each level has its own route file (`level_N_GraphCache` in `sharedassets(N+3).assets`). It holds the route
  line (points and links) and three grids (road, hero, air). All four are decoded.
- Route links were made automatically: every two route points within 25 cm are linked (no link in any level
  is longer; under 1% of near pairs has no link, reason unknown). Links are fixed in the file; the game does
  not redo them.
- Grid format (`graphN_extra.binary`): cell count, then 22 bytes per cell (penalty, flags with bit 0 = open,
  position in mm, grid flags), then 12 bytes per cell (surface normal). Level 1: road grid 280x280 cells of
  5 cm at ground height, 11% open, a band along the road; hero grid 130x130 of 10 cm, 55% open; air grid
  150x150 of 10 cm at 0.8 m height, 75% open, closed around tall objects with a 50 cm margin.
  So there are no fixed air routes: flying units get an open area and find their own way.
- Larger route edits in 17 levels only fit after dropping unused timestamps from the route file
  (the build says so). That variant has not run on the headset.
- Scenery and road surfaces are merged into a few combined models per level; an object in one has no
  position of its own, only its points. Some objects stand alone with their own position.
- Textures are ASTC 6x6. The floor materials are decoded (`tools/astc.py`); for the 3D models only the
  average colour is used.
- Only level 1 has been played with changes.
- Road blockers (`_Gameplay/Pathfinding/PathBlocker`, component `RoadBlocker`) exist in levels 12, 13, 14, 16,
  17, 18, 20, 23, 26 and 29 (2 to 6 per level). The blocker object (logic, click area, collider) has its own
  position and turn and refers only to its own parts, not to route points, so it most likely blocks by place.
  But its visible model is merged into a combined model (seen by the user in the editor, confirmed in level 17),
  so moving a blocker needs the same point shifting as scenery. In the editor since 2026-12-31 and proven
  on the headset (see the decisions above).
- The level menu is the scene file `level3` (in the OBB): a map with exactly 30 fixed mission points
  (`Leveltem (N)` with `MissionPoint`), not a list made from the level settings. `GameBalance` has 30 levels.
  The list of scene files the game can load is in the APK, which cannot be changed without re-signing.
  So a 31st level is not possible with OBB edits alone; replacing an existing level is.

## Open questions

- Do ground enemies need the road grid, or only the route line? (user's test, see above)
- Do other enemy types (flying, heroes) follow the route line?
- Does the game accept shifted points inside a combined model (needed to move scenery and road tiles)?
- What does the game do with a platform that is not on a build zone?
- Adding or removing route points and links; adding whole levels. Not started.
- `IronGuard2/README.md` still says models are in separate files; that is only partly true.

## Where things are

- `IronGuard2/levels/level_NN/`: waves, settings and the raw scene file of each level.
- `IronGuard2/editor/`: `editor.html`, `models/` (3D models, must stay next to it), `build.py`, `README.md`.
- `IronGuard2/editor/tools/`: the scripts that make the editor and the models (`extract.py`, `flag.py`,
  `shapes.py`, `routes_all.py`, `areas.py`, `model.py`, `mkeditor.py`, `editor_tpl.html`) and their data in `ed/`.
  They also need `tools/ig2/ggm.assets`: a copy of `globalgamemanagers.assets` taken out of the APK
  (read-only use of the APK). Paths inside the scripts point to the folder as the desktop app sees it and
  may need adjusting. Run Python with `-I`, from a folder outside the NAS share.
- `IronGuard2_mod/`: `move_test`, `my_map_edit_v2`, `route_test`, `route_test2`, `route_edit_test` are
  Claude's test builds; the plain `main.811...obb` there is the 7777 money copy.

## Random levels keep their gates (2026-12-31)

- Asked by the user: "make sure the gates are preserved in levels that have them and make sure they can actually be
  used"; "Gates need to be preserved"; level 17 has 4 gates, so at least 4 loops.
- Gate levels: 12, 13, 14, 16, 17, 23, 26, 29 (objects named `PathBlocker...`) and 18, 20 (named `RoadBlocker...`).
  The editor did not know the `RoadBlocker` name, so the gates of 18 and 20 were not drawn or movable. Fixed in
  `tools/model.py` (models of 18 and 20 exported again) and in the editor (`/^(Path|Road)Blocker/`).
- Randomize with Roads ticked, in a gate level: after the main road, side roads (loops) are added, one more than
  the number of gates (`paths.loops`). `gatePlan` then gives every gate a straight road cell: one gate per stretch
  between junctions, only where closing it makes the way to the base longer for some spawn point, and never so that
  all gates closed cut the base off. A gate is moved to the cell centre and turned 90 degrees when the road runs the
  other way (its direction in the game is in `GYAW`, from `tools/gates_export.py`). Gates are no longer removed;
  only when no place at all leaves the base reachable (did not happen in the test).
- Assumption, not verified: enemies take the shortest open way. "Useful" is counted in 1 m cells.
- Test (editor, 10 gate levels x 3 road lengths): all gates placed and useful in 29 of 30, in the other one 4 of 4
  placed and 3 useful; direction right everywhere; base reachable with all gates closed. Dry-run builds of levels
  17, 20 and 26 pass. NOT tested on the headset (moved gates were proven earlier in level 17; a gate turned 90
  degrees and the gates of levels 18 and 20 were never tried).
- The AI copy-paste way has no side roads yet: its gates are placed on its roads where possible.

## Changes list has its own tab (2026-12-31)

- Asked by the user: no list of all changes below every tab ("Maybe just add a tab for that"). The list and the two
  "Put back" buttons are now in a tab "Changes"; the tab shows the number of changes.

## Getting the OBB without adb (2027-01-01)

- Tested by the user: with file transfer (MTP) on, the folder `Android/obb/com.XlabDigital.IronGuard2/` is
  visible in Thunar and the OBB can be copied out (size matched the `my_map_edit` build on the headset).
- File transfer was switched on with `adb shell svc usb setFunctions mtp`; no question or notification appeared
  in the headset with developer mode on. So it is NOT proven that this works without a developer account.
- Tested by the user with developer mode OFF: the headset connects over MTP (seen from here: the USB modes are
  MTP plus the three Meta ones, no ADB). So file transfer does not need a developer account.
  Not confirmed yet in that state: that `Android/obb` is visible and the OBB copies out.
- Not tested: copying an edited OBB back to the headset over MTP.
- `action.sh` has `download` (to `IronGuard2_download/<date>/`, never into `IronGuard2_OBB`) and uses file
  transfer for `upload`/`restore` with `--mtp` or when adb sees no headset. It uses `gio` (as Thunar does);
  `IG2_MTP_DIR` can give the folder's address by hand. Tested only on a stand-in folder, not on the headset.
- Decision of the user (2027-01-01): `upload`, `both` and `restore` use file transfer by default; adb only with
  `--adb`.
- Headset test (user): `gio copy` over the existing OBB failed with "libmtp error: Could not send object info"
  and left a 0-byte OBB on the headset. Writing and deleting a small new file in the folder works; 33 GB free.
  The storage is named in the headset's language ("Interne gedeelde opslag"), so never hard-code its name.
  Upload now sends to `<obb>.upload`, removes the old file, then renames. Not yet proven on the headset.
- Headset test 2 (user): sending 1.7 GB as `<obb>.upload` works (40 MB/s). Removing the old (0-byte) OBB then
  failed: "libmtp error: could not delete object". Cause unknown (maybe a stale entry in the headset's file
  list, maybe files put there by adb cannot be removed over MTP). Script now tries rename-aside when delete
  fails, and `action.sh finish` puts a waiting `.upload` in place without sending again.
- Headset test 3 (user): after the failed delete the headset showed no storage at all (`gio list` of the device
  was empty) until access was given again; then `action.sh finish` put the file in place without the
  "cannot be deleted" fallback (size on the headset right: 1765726501). So the delete failure was most likely a
  stale state of the headset's file sharing, not a real refusal. Game start with this file: not confirmed yet.
  A full `upload` in one go (send, delete old, rename) has not succeeded yet on the headset.
- PROVEN on the headset (user, 2027-01-01): "Upload over mtp works fine". Download and upload both work over
  file transfer with developer mode off, so the whole route needs no developer account.
- Idea of the user, not built: a pure Python MTP version, for machines without MTP tools.
- The Claude sandbox cannot reach USB devices or the host's `/tmp`; it can only see which USB modes are on.

## Stones in random levels (2027-01-01)

Two different things are called stones:

- **Ordinary rocks** (`SmallRocks`, `Small_rocks`, `Rocks`; names with rock/stone/boulder). Decision of the user:
  free to move. They are shuffled like other scenery again; no road, crate or other object ends up on one.
  Rocks are measured from 6 cm high (a road tile is 5 cm thick; before, everything under 25 cm was invisible to
  the planner). A rock that cannot move (too big, or near the base) closes its cells (`S.rock`); a small low one
  that still sticks out in a new road cell is removed (`S.peb`).
- **Blast stones** (`Mineral_01..03` with a `Stone_0x` inside; surface `Minerals_green/red/mint`). In the game
  file: `_Gameplay/LevelObjects/Mineral_0x` (63) or `_Geometry/Minerals/Mineral_0x` (19), with the scripts
  `IG_BuildZoneBlocker`, `HittableActorComponent`, `DynamicObstacle`, `MineralObject`. 82 in all, 0 to 7 per
  level; 67 of them lie on a build zone. The player blasts one to free the zone (told by the user).
  Decisions of the user: randomize them too; a blast stone always lies next to a road; there is always a build
  zone over a blast stone. Done (`S.min`): every stone is put on a build zone that lies against the road, side
  to side (its own zone when that one does, else another by chance). Only when no such zone is free it keeps
  its own zone or takes any free one; with no zone left at all the stone is removed. Also done when only the
  roads are made anew. They are no obstacle for the road planner.
  Test: 57 random levels with blast stones, 234 stones: all on a build zone, all against a road, none on a road.
  `model.py` now makes each `LevelObjects/Mineral_0x` a unit (63 new units; all 30 models exported again), so
  they can also be moved by hand. Before, the editor showed them as "Scenery (locked)" and a road could be
  planned over them: that was the fault the user saw.
- Exception for roads: a cell where the game itself has a road tile stays allowed (level 15 needs one).
- Test (browser, 30 levels x 3 lengths, checked against the raw triangles at their new places): 90 of 90 made,
  0 stones left in a new road cell, about 28 rocks moved and 0.3 removed per level, all 234 blast stones on a
  build zone and none on a road. Dry-run builds of levels 5, 16, 23 with moved blast stones pass.
- NOT tested on the headset: whether a moved blast stone still blocks its build zone and can be blasted.

## Build zones in random levels (2027-01-01)

- Asked by the user: at least half of the build zones lie against the road (side to side), as far as there are
  such cells; never a zone directly next to a spawn point (the 8 cells around it, or side to side with its fixed
  piece). The game's own levels do have zones next to spawn points (121 in all).
- Test: 0 zones next to a spawn point; about 80% of all zones against the road; about 3 of 90 runs stay under
  half (38% to 49%, in levels 4, 16, 28, 29 depending on the seed): not enough free cells along the road there.

## Gates and side roads must be of use (2027-01-01)

- Asked by the user: every gate must be able to block something, and every road must be the shortest way for
  some choice of open and closed gates. Assumption as before: enemies walk the shortest open way.
- `roadUse(l,M,gates)` gives the cells on a shortest way for any of the 2^n gate choices. A side road with no
  such cell is taken out and the gates are planned again; a result is only perfect with no unused road cell and
  all gates useful. The search runs longer in gate levels (up to 1500 tries, 4 seconds).
- Test: 27 to 29 of 30 gate-level runs perfect; every placed gate can block, no unused road, base always reachable.
  Level 23 (6 gates) places only 4 or 5; the others are removed and the message says so. This goes against
  "gates need to be preserved" in that one level; not yet put to the user as a choice.

## Random waves get heavier (2027-01-01)

- Asked by the user: a rising trend with some chance in it, and the first wave always the lightest. The weights
  of the game's own waves are handed out from light to heavy, each times 0.85 to 1.15.
- Test: 540 wave sets: first wave lightest in all, rising trend in all, one in four steps goes down a little.

## Corruptors in random waves (2027-01-01)

- Told by the user: corruptors never try to reach the base. In generated waves a wave is never corruptors only,
  and every corruptor group starts while a group of other enemies is coming in (`LONER` in the editor).
- Test: 600 generated wave sets over 30 levels, 640 corruptor groups: none alone, none outside another group.
  The game's own waves and boss groups that are kept are not changed.

## Sharing the editor (2027-01-01)

- Decision of the user: the OBB is the game developer's property; nothing that holds data from it may be shared.
  Only code goes to the user's GitHub account; a script must download the OBB and generate the rest.
- Built: `IronGuard2-editor/` (668 KB, code only): `editor.html` (loads `data/levels.js` and `data/models/`),
  `setup.py`, `build.py`, `action.sh`, `astc.py`, `tools/` (the readers), `README.md`, `.gitignore`.
  Made by setup and kept out of git: `game/` (downloads), `work/` (in-between files, `config.json`, `setup.log`),
  `data/` (what the editor loads), `builds/` (built game files).
- `setup.py`: gets the OBB and the APK from the headset with adb (default), or takes `--obb FILE` and
  `--apk FILE`; `--mtp` gets the OBB over file transfer. It checks size and SHA-256 of the original version 811,
  then runs 17 steps (`--list`, `--only`). About 15 minutes here.
- The APK is needed (`globalgamemanagers.assets`): 288 script names, a few models that levels use (hidden
  crate, barrel, boss capsule parts) and the enemy models for the pictures. The headset gives it only over adb.
  Decision of the user (2027-01-01, final): developer mode is no big hassle, so setup does everything through
  adb and the repo ships nothing from the game. Tried and dropped the same day: shipping those things in a
  `tools/apk_pack.bin` so that the OBB alone would be enough.
- Test: a setup from scratch gave exactly the data the old editor uses (275 data files and 141 model files
  identical, level data equal). The new editor in the browser: 30 levels load, 90 random levels, no errors;
  dry-run builds of levels 5, 16, 23 with the new `build.py` pass. Scan of the shared files: no long number
  lists, no encoded blobs, no private paths. NOT tested: download in `setup.py` (MTP, adb) and `action.sh` of
  the new folder on the real headset; the "no data yet" message of the page.
- `work/config.json` keeps the OBB path relative to the folder; in this checkout it points to the original in
  `IronGuard2_OBB` (read only).
- The old `IronGuard2/editor/` (game data built in) still works and must never be shared.
- Since 2027-01-01 the repository itself is the source: `editor.html`, `setup.py`, `build.py`, `action.sh` and
  `tools/` are edited there directly. The old folder `IronGuard2/editor/` is no longer kept up to date.
- Decision of the user (2027-01-01): all AI instructions are part of the git repository (`CLAUDE.md`, `NOTES.md`).

## adb is the default again (2027-01-01)

- Decision of the user: developer mode is no big hassle, so `action.sh` (both folders) uploads, restores and
  downloads through adb by default; `--mtp` uses file transfer. `finish` and `check` are for file transfer only.
  This replaces the earlier decision "MTP default". Tested with a stand-in adb only, not on the headset.

## The repository explains itself (2027-01-01)

- Decision of the user: after cloning the repository later, work must be able to continue with full knowledge of
  what the project is and why choices were made. So `CLAUDE.md` (rules), `DEVELOPMENT.md` (how everything works
  and how to test) and this file (decisions and proof) are part of the repository, and `tools/dev/` keeps the
  investigation scripts. Nothing may depend on a memory of earlier sessions or on files outside the repository.
- Checked: a copy of the repository without `game/`, `work/`, `data/` and `builds/` is 48 files, 556 KB, with
  no private details and no game data in it.

## Screenshots in the README (2027-01-01)

- Asked by the user: a couple of screenshots in the README. Three were added in `docs/screenshots/` (Move tab
  with level 1, Create tab with a random level 17, Waves tab). They show levels of the game as the editor draws
  them, so they are the one exception to "nothing from the game in git" (see `CLAUDE.md`).
- How they were made, without any extra program: in the browser console, the page is copied into an SVG
  `foreignObject` (the 3D canvas replaced by its picture), drawn on a canvas and saved as JPEG.

## Permission of the game's maker (2027-01-01)

- Told by the user: the maker of the game, Xlab Digital (https://xlabdigital.com/), gave permission to publish
  this level editor. The README says so.
  Claude has not seen the permission itself and does not know its exact wording or limits.
- Taken to cover the editor only (Claude's reading): the rules in `CLAUDE.md` stay as they are, so still no game
  data in git beyond the few README screenshots, unless the user says the permission reaches further.

## Homepage (2027-01-01)

- Asked by the user: a nice homepage hosted by GitHub itself. It is `docs/index.html`, one file with its own
  styling, no scripts and nothing loaded from other sites; it uses the three README screenshots. It follows the
  light or dark setting of the visitor.
- It is served by GitHub Pages from the `main` branch, folder `/docs`; the user switches that on once under
  Settings, Pages. Address: `https://milovdzee.github.io/IronGuard-2-level-editor/`.
- The page explains and shows the editor only. Never put a working editor online: it would need game data.
- Keep it in step with the README when features, setup steps or the permission text change.
- Checked in the browser at 1280 and 390 wide, light and dark. Not seen on GitHub Pages itself yet.
- Pages was switched on by the user on 2027-01-01 (told by the user); the README links to the homepage.
  Claude has not opened the live page.

## Licence (2027-01-01)

- Chosen by the user: GPL version 3, copyright line "MilovdZee". `LICENSE` is the unchanged text from gnu.org
  (35149 bytes). README and homepage say so.
- "Version 3" without "or any later version", and the remark that the licence does not cover the game or what
  the screenshots show of it, are Claude's wording; the user has not confirmed them. No licence headers were
  added to the source files.

## action.py replaces action.sh (2027-01-01)

- Asked by the user, so the project also works on Mac and Windows: the bash script `action.sh` is gone and
  `action.py` does the same, with the same commands and messages. Older entries in this file that say
  `action.sh` mean that shell script.
- What changed for other systems: adb is also looked for as `adb.exe`, in a `platform-tools` folder next to the
  script and in `ANDROID_HOME`; the Downloads folder comes from the home folder; `action.py` starts `setup.py`
  and `build.py` with `-X utf8`, and `setup.py` starts its tools that way, so text files are UTF-8 on Windows
  too; `setup.py` and `build.py` name UTF-8 for their own files; the paths in `work/config.json` are written
  with forward slashes, and a game file on another drive keeps its full path.
- `--mtp` (file transfer through `gio`) stays Linux only and says so.
- Tested on Linux with a stand-in adb and a stand-in build: help, list, setup, build (also a failing and a
  missing one), upload (newest, by name, unknown name), both, restore, download with the comparison, and
  `--mtp` without a device. In the real folder: `list`, `setup --list` and finding the original game file.
- Not tested: a real build and upload through `action.py` with the headset, and anything on Mac or Windows.

## Sharing levels (2027-01-01)

- Chosen by the user: level packs are shared in the GitHub Discussions of the repository, category "Level
  packs". README and homepage have a section "Sharing levels" that links there.
- What may be shared: a random level as level + number + Road and Waves settings, or the editor's changes file
  (in a zip). Never a built game file or the APK. The changes file holds old and new places of moved things and,
  for a level with changed waves, that level's whole wave list, so it carries a little of the game's own
  numbers; the user was told and has not said whether the maker was asked about level packs.
- Claude wrote a pinned post for the user to place. Not checked by Claude: whether Discussions is switched on,
  whether the category exists, and whether GitHub accepts a `.json` attachment (hence "in a zip").

## All levels at once (2027-01-01)

- Asked by the user: a button to make 30 random levels at once. The Create tab has "Randomize all levels" (one
  new number) and "Make all from number" (the number typed). `doAll(seed)` in `editor.html` goes through the
  levels, loads each model, floor and light, and calls `doRandom(seed)` with the ticks and settings of the tab.
- Every level gets the SAME number (Claude's choice): level + number + settings then means the same thing
  whether a level was made alone or in the set, so a set is shared as one number. A level that gives no road
  with it tries number+1000, +2000, ... (5 tries) and the message names those levels.
- It asks for confirmation first, because it replaces hand-made changes in the ticked parts of every level.
  Undo takes back one level at a time (30 steps); there is no single undo for the set.
- `persist()` now tells whether the browser could store the changes; after a set the message warns when it
  could not (the stored state of 30 random levels was about 7 MB here, more than some browsers allow).
- Tested in the browser with number 4242, road "As long as now": 30 of 30 levels made in 23 seconds, every
  level with road, waves, floor and light; level 5 made alone with 4242 is identical to the one in the set;
  undo restores; cancel does nothing. The changes file of the set is about 25 MB (mostly light), so a set is
  shared as its number, not as a file.
- A trial build (`build.py --dry`) of that set was started; painting the light takes over a minute per level,
  so a build of all 30 levels takes a long time. Result: see the next entry when it is there.
- Not tested: a set of 30 on the headset.

## Two builds at once (2027-01-01)

- Fault found: `build.py` kept two short-lived work files (`route_old.zip`, `route_new.zip`) in
  `builds/<name>/` and deleted them after every level. Two builds with the same name running at once removed
  each other's file and both stopped with "No such file". It happened when Claude ran a trial build of the
  30-level set (`--dry`) while the user built under the same default name `my_map_edit`.
- Fix: the two files now live in a private temporary folder per build (`tempfile.mkdtemp`), removed afterwards.
  `--dry` no longer creates the folder in `builds/`.
- The user confirmed that the build works with the fix (2027-01-01). Trial build of the 30-level set: levels
  1 to 22 built without errors in the first run before the clash; a second full run was still going when this
  was written.
- Correction to the entry "All levels at once": a build does not take over a minute per level; 22 levels took
  about 3 minutes in the trial.
- For Claude: never run a trial build in the user's folder while the user may be building; use `--name` with
  a name of its own.

## Street lights and objects with a sign in random levels (2027-01-01)

Asked by the user, in this order: "When I randomize a level the street lights are gone"; all street lights stay
on the map next to roads; never remove an object with a sign above it, it always gets a place; never put the
lights on the road itself; prefer straight parts of the road and use corners only when no other place is left;
spread them as evenly over the road as possible.

- What was wrong: a street light is a unit named `Lamps` (two lamps, 2 objects; levels 1, 2, 6, 7, 8, 9, 14, 16,
  24). It stands on a road cell, so the scenery step saw it as "in the way", scattered it over the map like
  loose scenery, and the step that clears the new road removed it.
- Now (`applyLamps`, `lampKind`, `lampCell`, `lampPosts`, `onRoad`, `lampClear` in `editor.html`):
  - When every pair still fits the road (road not changed), nothing moves.
  - Otherwise all pairs are set out anew on straight pieces of road, at places every 25 cm along them; each next
    pair takes the place farthest from the pairs already standing, then up to 4 rounds of shifting. Corners
    (10 cm towards the inner corner, as the game's own corner pairs) only when no straight place is left.
  - A pair is turned when it lies the wrong way (90 degrees, or 45 for a corner pair), around its own point.
  - A place only counts when both posts are off the road surface (`onRoad`, half width 34 cm; the game's own
    pairs stand 39 to 41 cm from the middle line). No pair is ever removed; more pairs than places share places.
  - The steps that clear the road (`roadCheck` and the removal after it) skip street lights.
- In the game's own levels most pairs stand across the road; in level 1 they stand along its edge. Both count as
  fitting.
- Objects that carry a sign, smoke or a light (`decor`) or have something standing on them (`riders`) are never
  removed: they are placed first, and when the random tries fail `scan()` goes through every cell of the map
  with rules that loosen in three passes. If one ends up on the new road it is moved off instead of removed.
  "Sign" is taken wide here (Claude's reading): anything with such an item on it.
- Tested on level 1 only (the user asked for one level): numbers 11, 22 and 4242 with a short, very long and
  normal road: 13 of 13 lights kept, none with a post on the road, all on straight pieces; 5 of 5 objects with
  a sign kept and none on the road; with Road unticked no light moves. A trial build (`--dry`) with moved lights
  and one turned 90 degrees passes. Not tested: other levels, corner places, and all of it on the headset.
- The trial build of the 30-level set was stopped before it finished; 22 levels had built without errors.

- Correction the same day, reported by the user with a picture: a building with a sign was "removed from the map"
  because it was put behind the mountains. Loose scenery may be placed up to 4 cells outside the playing field;
  for objects with a sign that is as good as gone. Now such an object only gets places inside the playing field
  (`G.b`), in the random tries and in `scan()`, and not on high ground except as the very last resort.
  Tested on level 1 with 12 numbers and all five road lengths: 48 moves of objects with a sign, none outside the
  field, none on the road, none removed; no street light removed.
- Rule from the user, for all scenery: do not use the stretch behind the mountains; only when there is no spot
  left because a very long road takes up the space. Order now in `applyScenery`: 480 random tries inside the
  playing field; for an object that has to leave its place, a search of every cell of the field (`scan`, loose
  scenery up to pass 1, objects with a sign up to pass 2); only then 160 tries up to 4 cells outside the field;
  loose scenery that still finds nothing is removed as before, an object with a sign stays.
  Before this, a third of the tries already looked one cell outside and another third four cells outside.
  Tested on level 1, 6 numbers per road length: Short, Medium and "As long as now": 0 of about 618 moved objects
  outside; Longer: 29 of 537 outside and 2 removed; Very long: 213 of 516 outside and 24 removed; objects with a
  sign never outside. Not tested: other levels and the headset.
- Reported by the user: on level 1 nothing was ever placed on the small raised level in a corner. Cause: `block`
  closes every cell with ground more than 8 cm up or 10 cm down (right for roads and build zones), and scenery
  used the same set. Now scenery uses `sblock` (`gscen`): closed are things that stand there, stones, and ground
  that is steep (more than 12 cm difference within the cell), higher than 60 cm or deeper than 30 cm. Flat raised
  ground is open; the object is lifted by the height of the ground (`gdy`). Roads and build zones still use `block`.
  Tested on level 1 (plateau of 25 cm, 6 cells opened): 6 numbers, 74 of 618 moved objects on the raised level,
  none outside, none removed; looked at in the 3D view. Not tested: other levels and the headset.

## Default road length (2027-01-01)

Asked by the user: the road length on the Create tab starts at "As long as now" (was "Medium"). Not tested in the
browser; it is one `selected` in the list.

## The ship over level 16 (2027-01-01)

Reported by the user: in level 16 "a very huge plane in front of everything" in the tilted 3D view. It is the
object `Ship` (group `LevelObjects`): 45 m long, hanging 52 to 65 m up, beside the map. Seen from above it is out
of the way; in a tilted view it comes between the camera and the map.
Now (`isSky` in `editor.html`): an object that belongs to no unit, is not terrain and has its lowest point above
15 m counts as far backdrop: drawn and clickable only when "Far backdrop" is ticked. Only the editor's view
changes; nothing in the game or in a build. In the levels loaded during the test only level 16 has such an object.
Tested in the browser on level 16: at 8 view angles the ship is gone with the box off and back with it on.

## Levels with more than one base (2027-01-01)

Asked by the user: "When there are two bases make sure they are both connected to roads". Before, `ginfo` knew
one base only (the first), so in a random level the second base got no road. Levels with more bases: 16 (2 bases,
2 spawn points), 28 (2 and 2), 23 (3 bases, 1 spawn point).
- `ginfo`: every base has its own platform and entrances; an entrance has `b` = which base; `nbase`.
- `genRoad`: when as many bases are still without a road as there are roads left to lay, the road must end at one
  of those bases (not join another road); a layout that leaves a base without a road is thrown away.
- More bases than spawn points (level 23): not possible with one road, so only the entrances of the first base
  count, as before. Open: side roads to the other bases of level 23.
- Tested in the browser: level 16 and 28, 6 numbers each over all road lengths: every layout ends at both bases;
  level 16 made in full 4 times, both entrance cells carry road; levels 1 and 23 behave as before.
  Not tested: a build of such a level, and where the enemies walk in the game (the headset).

## Crossings and dead road ends (2027-01-01)

Asked by the user: "When there is a road cross make sure to connect every entry to another road. There should
never be hard stops in roads" (seen on level 19) and "If there was a crossing I want it to stay in the level".
- Cause: levels 19 and 24 have one crossing piece and no T piece. `ginfo` lets a crossing stand in for a T
  (`need[m].alt`), so every junction of a random road there got a crossing with one arm leading nowhere.
- Levels with a crossing piece: 13, 14, 17, 29 (these also have T pieces), 19 and 24 (crossing only).
- `genRoad` now:
  - `xmode` (no T piece, 19 and 24): roads only meet in a full crossing. A road may run into the side of another
    road when the next road runs into the same cell from the opposite side (`pend`). The roads are laid in a
    chance order, because the road the others run into has to lie between them. A layout without a crossing is
    thrown away. No side roads.
  - `wantX` with T pieces (13, 14, 17, 29): when the layout has no crossing, the free side of a junction gets a
    side road that runs into the side of another straight piece, which makes the junction a crossing. Until try
    250 a layout without a crossing is not accepted. Only in levels without gates (none of these has gates).
    Such a side road may be one the enemies never walk; the user asked for the crossing to stay.
  - `roadMasks`: a road may end on a cell of another road whichever of the two comes first in the list (`inner`).
- Tested in the browser, 6 numbers each over all road lengths: levels 13, 14, 17, 19, 24, 29 always one crossing,
  19 and 24 no junction with three arms, no errors, all fit; level 1 as before. Level 19 made in full once and
  looked at. Not tested: a build of these levels and the game on the headset.

## Previous and next level (2027-01-01)

Asked by the user: two buttons beside the level selector (`lprev`, `lnext`). They do the same as choosing a level
in the list and stop at the first and last level. Tested in the browser.

## Every base connected, and a correction on crossings (2027-01-01)

Asked by the user: "Make sure every base is connected when randomly generating a level" (the level number was left
out of the message; taken to be level 23: three bases, one spawn point).
- `ginfo` no longer drops the entrances of the other bases. `genRoad`: after the roads from the spawn points, every
  base still without a road gets a branch (`paths.spurs`): from one of its entrances to the side of a straight
  piece of road. No branch possible = the layout is thrown away. `roadMasks` accepts a side road that ends on a
  base entrance; branch cells do not count as "never walked" (`paths.dead`); `makeLevel` counts them as road.
- Correction: the check of 2027-01-01 on levels 13, 14, 17 and 29 was made without the scenery loaded
  (`loadModel` alone; `gscen` needs `syncCopies(l)` first, else it is null and `gateUnits` finds no gates). With
  it loaded these levels have gates, and the crossing side road was skipped for levels with gates, so they got no
  crossing. Fixed: the crossing side road is now laid before the gates are planned and is kept in `paths.spurs`;
  the second road prefers to join the first so that there is a junction to build it from; a layout with a
  crossing wins over one with better gate places (score +1000).
- For tests in the page: always `syncCopies(l)` after `loadModel(l)` and check `gscen(l)` is not null.
- Tested in the browser with the scenery loaded: level 23, 8 numbers: 3 of 3 bases every time, gates 6 of 6 useful
  in 6 tries, 5 and 2 in the others; level 23 made in full once and looked at. Crossing: 13: 8 of 8, 14: 6 of 6,
  17: 6 of 6, 29: 7 of 8, 19 and 24: always. On 13 the gates were all useful in 4 of 8 tries (2 or 3 of 4 in the
  others). Levels 1 and 16 as before. Some tries take 2 to 4 seconds.
  Not tested: a build of these levels, and where the enemies walk in the game (whether they use the branches to
  the other bases of level 23 is unknown).

## Corruptors end with the walking enemies (2027-01-01)

Reported by the user with a picture of a random wave: the walking enemies were in after 25 seconds, while
corruptor groups kept coming every 14 seconds until 2:11. The earlier rule only made a corruptor group *start*
while others come in.
- Now (`genWaves`, last pass): in every wave a corruptor group's last one comes in no later than the last enemy
  that walks to the base. In this order: the group starts earlier (not before the first walker), then comes in
  faster (not under 1 s apart), and only then gets smaller. Kept boss groups are not changed.
- Tested in the browser: 600 generated wave sets over 30 levels, 699 corruptor groups: none ends after the last
  walker, none starts before the first, none alone. 323 of them now come in less than 3 s apart; 6 shrank to one
  corruptor. Not tested in the game: whether corruptors that close together are too hard.
- Set by the user the same day: corruptors come in at least 3 seconds apart (was 1 s in the first version, which
  was Claude's guess). Every generated corruptor group has a period of 3 s or more; a group that then runs past
  the last walker gets smaller. Same test again (600 sets, 699 groups): none late, none early, none alone,
  smallest period 3 s; the corruptors in all sets together went from 16112 to 13185 (18% fewer).

## A number for how hard a wave is, and the same difficulty on every road length (2027-01-01)

- Asked by the user: put a number on the difficulty of a wave, so a wave on a long road is as hard as on a short
  one; the user expected that how close the enemies come matters.
- The number (`waveNeed`): the damage a second the towers together must at least do to let nobody reach the
  base. Every walking enemy is on the road from coming in until way / speed later; over every stretch of time,
  the health + shield of all enemies that come in and would arrive within it, divided by its seconds; the highest
  value counts. Goes up with more, stronger, faster or closer enemies, down with a longer road. Left out:
  corruptors and speed 0 enemies. Assumed, not known from the game: carried groups walk the whole way from when
  their carrier comes in; speed is in metres a second (1 tile = 1 m); gates open; shortest way to the nearest base.
- `ways(l,M)` gives the way per spawn point, `roadNow(l)` the road as it lies now, `waysOwn(l)` the game's own.
- `genWaves` makes the waves as before and then, per wave, changes the number of enemies of each free group
  (group keeps its duration, so more enemies come closer together) until the number on the new road equals
  the number the same wave has on the game's own road. Only runs when the ways differ. Kept boss groups and
  carriers are not changed.
- Tried and dropped: pressing the whole wave together in time with the same number of enemies. Waves last
  shorter than the walk to the base, so that gave clumps of a few seconds.
- The Waves tab shows the number per wave and the heaviest wave next to that of the game's own level.
- Tested in the browser, level 1 only, 40 roads (5 lengths x 8 numbers), 360 waves: 302 within 10% of the
  target, 12 more than 25% off (small early waves: whole enemies only, one fast enemy alone on a short road
  cannot be made lighter, and the first wave is made the lightest afterwards). Enemies per level: about 60-80 on
  the shortest road, 95-115 as long as now, 130-190 on the longest. Corruptor rules still hold (none late, none
  under 3 s). Not tested: in the game; whether the number matches how hard it feels; more kill money on long
  roads (more enemies) is not weighed in; the AI design path does not use it.

## Crystals on the road, build zones on rocks (2027-01-01)

- Reported by the user for level 4: a rock on the road (it was the loose `Crystal_blue`), and build zones together
  with rocks. Decision of the user: a build zone never lies on a rock; only rocks that can be blasted lie on one.
  This replaces the earlier reading of "a zone may lie on a stone", which let zones onto every fixed rock.
- Cause 1: loose objects (no unit) were only seen as stone when the name starts with stone, mineral, rock or
  boulder. `Crystal_blue` / `Crystal_yellow` (group LevelObjects, 24 cm high, under the 25 cm line of other
  obstacles) were invisible. Now names that start with crystal count too (`rockObj` in `gscen`).
- Cause 2: `genZones` gave fixed rock cells no penalty. Now a cell of `S.rock` never gets a build zone.
- Level 4 has its blast stones as loose objects (group Minerals, two heaps), not as units, so `S.min` is empty
  there and they cannot move. New `S.lmin`: the cells of such heaps that have a build zone in the game; these
  always get a build zone again (first in the list of `genZones`), and no road, as they are rock cells.
- Tested in the browser: level 4, 12 random levels (3 lengths x 4 numbers): 0 road cells on a crystal or rock,
  0 build zones on a rock or crystal, both blast heaps have a zone, 55 of 55 zones. Level 5 (blast stones as
  units), 3 levels: 0 zones on rock, all 7 blast stones on a zone. Other levels not run. Not tested in the game.
- Not changed: the AI design path may still name a zone cell on a rock; a movable rock next to a zone may
  stick a little into its cell.

## Target number of base entrances (2027-01-01)

- Asked by the user: an input on the Create tab for the number of connected base entrances the random roads
  should use. `#gent` ("Base entrances", empty = as it comes, as before) -> `genRoad(l,rnd,len,nent)`.
- How: roads from the spawn points end at a fresh entrance until the number is reached and join another road
  after that; entrances still missing get a branch from the entrance to the side of a straight road piece (the
  same branch as for bases without a road, now the local `spur`). Branches need T pieces. Not used in levels
  with a crossing only (19, 24). A road with the asked number is preferred; when none is found the nearest is
  used and the message says so. More than the level has: all of them, message says so. Every base still gets
  a road first. The number counts the entrances of all bases together.
- Entrances per level (`ginfo(l).entries`, only those inside the playing field): 1 in levels 2, 11, 17, 20, 21,
  24, 25, 26, 29; 2 in 1, 15, 16, 18; 3 in 4, 5, 6, 9, 10, 22, 27, 30; 4 in 3, 7, 8, 12, 13, 14, 19; 6 in 28;
  10 in 23.
- Tested in the browser: level 3 (4 entrances, 2 spawn points), targets 1-4, 5 numbers each: always exactly the
  asked number, no road errors, no dead ends. Level 1 (2 entrances): 1 and 2 work, 3 and 4 give 2. Level 3 made
  in full with 3, 9 and empty. Not tested: levels without T pieces (2, 5, 6, 7, 15, 21, 27, 28, 30) where only
  the spawn roads can reach entrances, levels with gates, and whether enemies use the extra entrances in the
  game (they are taken to walk the shortest way, so a branch may stay unused).
- Seen while testing: with more entrances in use the shortest way gets shorter, so the wave rule gives fewer
  enemies (level 3: 160 with 1 entrance, 40 with 3).

## Every connected base entrance must really be walked to (2027-01-01)

- Told by the user: enemies always take the shortest route, so make sure all base entrances are actually used;
  the shortest route only changes with blockers (gates), which are dynamic.
- `entUse(l,M,gates)`: an entrance counts when, for some spawn point and some setting of open and closed gates,
  it is the one nearest entrance. Two entrances at the same distance do not count (Claude's choice: unknown
  which one the game picks).
- `genRoad`: a road with a connected entrance that no enemy walks to is rejected while better ones can be found
  (score -300 each); `paths.ne` = entrances walked to, `paths.idle` = connected but not walked to; the message
  names both. Without gates no more entrances than spawn points can be in use, so the target is capped at
  that (`genRoad.cap`) and the message says so; the branches to extra entrances are only made in levels with
  gates. This replaces the first version of the same day, which counted connected entrances (level 3 then got
  4 connected with 2 spawn points, two of them never walked to).
- Tested in the browser: level 3 (no gates, 2 spawn points) targets 0-3 and level 1 targets 0-3, 5 numbers each:
  0 idle entrances, 2 at most; level 13 (4 gates) target 3, 3 numbers: 3 in use, 0 idle. Level 3 made in full
  with 3, 2 and empty. Not tested: other levels, level 23 (three bases, one spawn point: its bases keep their
  roads by the earlier rule, the message will name entrances nobody walks to), and the game.

## Show > Roads also hides the road in the 3D picture (2027-01-01)

- Reported by the user: with Roads unticked the roads were still there. The tick only hid the flat outlines
  (SVG); the road tiles of the 3D model were always drawn.
- Now (`noRd` in the draw, and in the pick pass): road tiles and the base platform are left out of the 3D
  picture, the highlight and clicking. The game's light picture is black under the road, so with Floor shadows
  on a black road shape stayed; shader uniform `uN` leaves light texels darker than about 0.1 unlit while roads
  are hidden. A thin dark outline of the old road stays (the soft edge of that black).
- Tested in the browser on level 1, looked at before and after. Gates stay visible (not road tiles).

## Show > Change lines (2027-01-01)

- Asked by the user: a tick next to Roads, Route points and the others for the orange change lines. New layer
  `chgl` ("Change lines", on by default as before): unticked, the dashed orange line from an object's old place
  to its new one and the dashed square at the old place are not drawn. Asked by the user right after: the orange border of a moved object goes with
  the same tick (first version kept it). Lines tested in the browser on level 1.

## What the game file says about minerals (2027-01-01)

- Asked by the user: why can some minerals be blasted and some not. Read from the scene files of all 30 levels
  (read-only): there are 82 `Mineral_0x` objects (63 under `_Gameplay/LevelObjects`, 4 under
  `_Gameplay/Minerals`, 15 under `_Geometry/Minerals`) and every one carries the same scripts
  (`MineralObject`, `IG_BuildZoneBlocker`, `HittableActorComponent`, `DynamicObstacle`, `IG_PlayerDistanceControl`
  ...). The file shows no mineral that cannot be blasted. They differ only by type:
  Mineral_01 health 5000, money 200-300; Mineral_02 5500, 300-400; Mineral_03 6000, 400-500 (reading of the
  numbers is Claude's: the float in `HittableActorComponent` and the two ints in `MineralObject`).
- `IG_BuildZoneBlocker` points at the stone's own collider, not at a build zone. `IG_PlayerDistanceControl` has
  the same values on all (5, 10, 0.25, 0.15); meaning unknown.
- Things that only look like minerals and have no such scripts: `PileOfCrystals_*`, `Crystal Cylinder*`
  (scenery with a lamp), and the loose `Crystal_blue` / `Crystal_yellow` of level 4.
- Open: which stones the user could not blast (a game level or a changed one). A blast stone moved by the
  editor has still not been tried on the headset.

## No platform under a blast stone (2027-01-01)

- Decision of the user: never a platform under a mineral, only a build zone.
- Done in random levels: a blast stone only takes a build zone that carries no platform (`pz` in `makeLevel`);
  for blast stones that cannot move (`S.lmin`, level 4) a zone with a platform on that cell changes places with
  one without (`applyZones`). Not enforced when the user drags a platform by hand, nor in the AI design path.
- Seen: on the game's own map 1 of 2 stones in level 4 and 3 of 7 in level 5 lie under a platform. The game
  normally puts platforms on build zones by chance at the start (map places ignored), so this says nothing
  about what the game does itself.
- Tested in the browser: levels 4 and 5, 8 random levels each: 0 stones under a platform, every stone on a
  build zone, every platform on a build zone. Not tested in the game.

## Tested in the game by the user (2027-01-01)

- Told by the user: a full set of 30 random levels, the street light rules and the rule for objects with a sign
  have all been tested in the game and work. The README sentence about what is not tried yet is updated.
- Told by the user later the same day: the other rules of that day are tested on the headset too: the wave
  difficulty number and the road-length rule for waves, the Base entrances input, crystals as fixed stones, no
  platform under a blast stone, and the corruptor timing. Older "not tested in the game" lines for these in the
  sections above are out of date.

## New screenshots (2027-01-01)

- Asked by the user: new screenshots, with the map under a small angle. The three in `docs/screenshots/` are
  made anew at 1440 x 860 with the view turned 20 degrees (`setCam(20,false)`), zoomed out a little so the
  whole map shows: Move tab (level 1), Waves tab (level 1, with the new damage a second figures), Create tab
  (level 17 made with number 2027, Change lines unticked for a calm picture). Same way of making as before
  (page copied into an SVG `foreignObject`, drawn on a canvas, saved as JPEG).
- The Base entrances input is a little wider (64 px) so its "any" hint is readable.
- The user kept seeing the old Waves picture in the README on GitHub after a forced reload, although GitHub
  served the new file (checked: 261,309 bytes on all three addresses). The pictures got new names
  (`move-tab.jpg`, `create-tab.jpg`, `waves-tab.jpg`) so no cache can hand out the old ones. When a screenshot
  is replaced again, give it a new name too.

## Long loops for the gates (2027-01-02)

- Asked by the user: "When there are blockers in a level try to make long loops for the blockers", example level 12.
- Before: a side road took the nearest way from a straight road cell to another road cell, so loops were short
  (level 12: 3 to 8 cells mostly) and a closed gate cost enemies only a few cells.
- Now, in `genRoad`: (1) a side road first runs out to a point some cells away (2 to 7, from the room that is left,
  shared over the side roads still to make; when there is less room, as far as it goes) and only from there looks
  for the way back; the last tries take the nearest way as before. (2) `gatePlan` prefers the stretch where closing
  the gate makes the way longest (gain counted up to 40, was 6) and keeps that `gain` per gate. (3) Of the first six
  good roads, or what is found in 1.5 s, the one with the largest sum of gains is used (`pick`).
- The same number now gives another road than before in levels with gates. Levels without gates are not changed.
- Checked in the browser on level 12 only, 8 numbers, old against new: longest way round for one closed gate on
  average 4.5 -> 12 cells, with all gates closed 10 -> 19 cells; all 3 gates placed and of use in all 8; it fits
  in all 8; making a road takes 0.1 to 0.3 s. One full Randomize (number 5) ran. NOT tried in the game.
- Seen in passing, NOT changed: in level 12 the game's own road is counted as 5 m from spawn point to base (the
  short way, as if the gates were open), so the road-length rule for waves gives a random level 12 far more
  enemies than the game (732 against 332 in the one run). Whether the game's gates start closed is not known.
  Open question to the user.

## The crossing side road must be walked too (2027-01-02)

- The user showed a random road with a stretch no enemy takes. Found on level 14 (3 gates, keeps a crossing): the
  side road that turns a junction into a crossing (`paths.spurs`) was left out of the count of unused road cells
  (`paths.dead`); 2 of 6 roads had 3 unused cells. Now only a branch to a base entrance is left out (those are
  checked by `entUse`); the count is also made in a level without gates when there is such a side road.
- Checked in the browser on level 14, 12 numbers over all five road lengths: 0 unused cells, 3 of 3 gates of use,
  crossing kept, in all 12. NOT tried in the game. Whether level 14 is the level of the user's picture is a guess.
- Still possible: two ways of exactly the same length count both as used, while the game picks one of them.

## Waves in a level with gates: the road with half the gates closed (2027-01-02)

- Asked by the user: "Calculate the difficulty and decide on waves with at least half the gates closed".
- `ways(l,M,gates)`: with gates, the way of a spawn point is the average of its shortest way over every choice of
  closed gates with at least half of them closed (rounded up) that leaves the base reachable (Claude's choice of
  "average"). `ways1` is the old measure with all gates open. `gatesOwn` / `gatesNow` give the gate cells of the
  game and of the map as it is now; a new random road uses its planned gates. Used for the game's own road, the
  Waves tab figure and the road-length rule of `genWaves`. Levels without gates are not changed.
- Checked in the browser: level 12 own road 5 m open -> 17 m with gates; level 14 about 9 -> 16 m. Three random
  levels each ("as long as now"): way 40-45 m (level 12) and 30-36 m (level 14); enemies 555-772 against 332 in
  the game (level 12) and 902-1009 against 464 (level 14); heaviest wave 148 against 141 damage a second
  (level 12, one case) and 246 against 252 (level 14, one case). NOT tried in the game.
- Open: with the long loops the random road is 2 to 2.5 times as long as the game's, so a random gate level gets
  about twice the enemies. Whether about 1000 enemies in a level runs well on the headset is not known.

## Shorter main road in gate levels (2027-01-02)

- Chosen by the user after seeing that random gate levels got about twice the game's enemies: "Shorter main
  road: make the main road shorter in gate levels so loops do not double the way".
- In `genRoad`, gate levels only: the tries take turns with five lengths of main road (`GMS`, 0.2 to 0.75 of the
  chosen length, was a fixed 0.7 to 0.85) and three reaches for the side roads (`GRF`). Of the first fifteen good
  roads, or what is found in two seconds (was six, 1.5 s), the one is used whose way with half the gates closed is
  nearest to the game's own way times the chosen road length (free within 10%), and among those the one with the
  longest ways round (`GPW`). This replaces "largest sum of gains" from the long-loops note above: the loops are
  as long as that target allows, so shorter than in that first version (sum of gains on level 12: 37 -> 21).
- Also: every other try gets at least one bend in the main road. Before, "Shortest" on level 12 gave a road of 3
  cells straight into the base with no gate of use (was already so before this session's changes).
- Checked in the browser, 8 numbers each: level 12 ("as long as now") way 22 m on average against 17 m in the game
  (was 38); level 14 17 m against 16 m (was 32); all gates of use and no unused road in all of them; level 12 over
  the five lengths: 21, 24, 22, 28, 38 m. Three full random levels 12: 426, 279 and 435 enemies against 332 in the
  game (was 555-772). Making a road takes 0.3 to 0.6 s. NOT tried in the game.

## The floor where the old road lay is filled in (2027-01-02)

- Asked by the user: "Try to fill in the floor where the old roads where".
- Found: the light was already filled in (`lightAuto` treats a moved road tile like moved scenery; level 1: 77
  under the old road against 76 beside it). What stayed behind is the floor itself: the game has another mix of
  ground materials under its road (level 1: rock 193 of 255 under the road, 67 beside it).
- `fillOldRoad(l)`, called by `makeLevel` when Road is ticked, after the floor patches: the cells of the game's
  road where no road lies now, 15 cm wider on every side, get the material mix of the ground around them, grown
  inwards from the edge (240 rounds). Ground under a road that lies there now, under the base platform and under
  spawn pieces is left alone and is not used as a source. It goes into the floor changes like hand paint, so
  Undo and the changes file work as for floor patches; the Create message says "floor filled in where N old road
  tiles lay". Only for random levels, not when road tiles are moved by hand on the Roads tab (not asked).
- Checked in the browser on level 1, number 11: 18 old road cells, mix under the old road after the fill
  123/58/29/45 against 133/67/12/43 for free ground (was 17/193/0/44); about 0.1 s; looked at with roads hidden:
  the rock strip of the old road is gone. NOT tried in the game (painted floor was proven in the game earlier).

## Floor brush: Very soft edge (2027-01-02)

- Asked by the user: "while drawing the floor add a 'Very soft edge' option". Third choice in the Brush list of
  the Floor tab: the paint fades over the whole brush and is full only in the middle (Soft edge fades over the
  outer 60%). Checked in the browser with a 1.2 m brush: strength at 0, 25, 50, 75 and 95% of the radius is
  254, 206, 117, 33, none (Soft: 255, 255, 226, 81, 3; Hard: 255 everywhere).

## Opening a changes file replaces what the editor holds (2027-01-02)

- The user opened a changes file and level 12 showed two roads through each other. Cause: `applyChanges` laid the
  file on top of the changes the editor still held (kept in the browser between visits). Every added road tile of
  both stayed, and moved or removed objects that were not in the file kept their old change.
- Now "Open changes file" first asks ("replaces all changes the editor holds now, in every level") when there are
  changes, then wipes everything (`wipeAll`, the same as "put everything of all levels back") and loads the file.
  A file that is not a changes file is refused before anything is wiped.
- Checked in the browser on level 12: random level A saved, random level B made, file of A opened. Laid on top
  (the old way): 32 road cells and 16 added tiles where A has 28 and 7. Wiped first: the same as A in road, added
  tiles, removed objects, moved items, waves, floor, light, areas and gates; three scenery moves differ by 1 mm
  (rounding in the file). The file dialog itself and the question were not clicked through.

## Hero start and player start (2027-01-02)

- The user: "In level 12 the hero got stuck and I could not move it"; "Does the hero maybe always start at the
  same spot?"; "Just also place the hero start a bit in the center"; "Also show the hero start on the map and
  make it movable. Just like the player start"; "Also move the player start spot to a suitable place a bit in the
  center of where everything is happening. And then a bit at the edge looking to the center".
- Found in the game file: every level has one object `_LevelControl/SuperWeaponManager/HeroDestinationTarget`
  with the script `IG_HeroTarget` (level 12 at -3.278, 0; level 1 at -3.476, 1.471). Taken to be where the hero
  stands at the start (Claude's reading of the name; not proven in the game). In 9 of 12 random levels 12 the
  ground at that spot was closed for heroes: scenery or a build zone had been put on it. Random levels also leave
  closed-in pockets of hero ground (up to 240 cells of 10 cm); those are not removed.
- Data: `tools/extract.py` exports it as item kind `hero`; `tools/mkdata.py` keeps its path, and the `yaw` of the
  player start (0 = looks along +z, 90 = along +x; checked: level 1 and 12 look at the middle of the map).
  Someone who set up earlier runs `python3 setup.py --only items,data` once (NOT run that way here: the two tools
  were run directly). Without a hero item everything below is skipped.
- Editor: the hero start is drawn as a pink star, movable like the player start, in the legend, the Changes list
  and the changes file (`kind: "hero"`, moved by the build's general move, no build change needed).
- Random level (Road ticked): the hero start goes to the free cell nearest to the middle of the box around road
  and base (not road, base, spawn piece, large object, rock; a cell next to the road is preferred). Nothing else is
  put on that cell (build zones, crates, scenery). In the hero area the ground within 35 cm is opened, and when
  the spot is cut off from the largest piece of walkable ground a path three cells wide is opened to it. The
  hero cell is also kept free and connected when the road is not made anew.
  The player start goes to the edge of the box around road, base and build zones, 75 cm outside, on the side
  where the game has it.
- Looking at the middle: the changes file gives a moved player start `turn` (degrees from how the game has it) so
  it looks at the middle of the box around road and base; `build.py` turns `XRPlayerRig` by it. This also holds for
  a player start moved by hand (before, it kept its direction). Worked out when saving, not kept in the editor.
- Checked in the browser on level 12, 8 numbers: hero spot open and on the main walkable ground in all 8, no road,
  zone, crate or platform on it; player start outside the zones on the game's side, turn -12 to -23 degrees;
  save and open gives the same. Dry-run build of one such level passes (hero and player moved, all changes can be
  made). NOT tried in the game: whether the hero really starts at the moved spot, and whether turning the rig
  turns what the player sees.

## Opened files and stored names are not trusted (2027-01-02)

- From an automatic security check after a push: names in a changes file went into the page as HTML (Changes
  list, wave lists), and level keys and ids were not checked (a key like `__proto__`). Changes files are shared
  between players, so this matters.
- Now: `esc()` where names go into the page (also covers what is kept in the browser); `applyChanges` keeps only
  changes for levels that exist (own keys), with numeric ids, and strips `< > & " ' \`` from names (80 characters
  at most); a wave group must name an enemy the game has. Checked in the browser with a file with such a name,
  key, id and enemy: 1 loaded (name without the brackets), 3 skipped, waves refused.
- Later the same day the user: "The hero start is now a bit far from the action. Place it a bit more at the edge
  of the action looging towards the action". Read by Claude as the PLAYER start (the hero start lies in the
  middle and has no direction; the player start is the one that looks); confirmed by the user afterwards ("Player start"). Changed: the
  player start now stands at the edge of the box around road and base only (build zones no longer count), 50 cm
  outside, still on the game's side. Level 12, 6 numbers: 0.9 to 3.9 m from the nearest road cell; it can stand
  beside the base, on ground that has a build zone. Browser only.

## Spread the road over the level (2027-01-02)

- The user: "On level 12 everything stays inside quite a small area. Why?" Measured: a random level stays in the box
  around the game's own road and build zones (`ginfo(l).b`; level 12: 11 x 12 m). The game's road covers 75% of that
  box (box around the road); random roads at "As long as now" about 41%, because of the shorter main road in gate
  levels plus side roads that come back next to it. The user then chose "Spread the road: prefer roads that cover
  more of the area, with the same length and difficulty".
- Now, gate levels only (the only place where one road is picked out of several): `spreadOf` = box around the road
  as part of that box; it counts in the pick with weight `GSP` = 140; the pick looks at `GNP` = 60 good roads (was
  15) or what two seconds give; and the far point of a side road is the one of three chance points farthest from
  the middle of the road so far.
- Level 12, 8 numbers, "As long as now": covered 41% -> 59% on average (36 to 91%), way with half the gates closed
  22.4 -> 22.9 m, road 33 -> 36 tiles, 3 of 3 gates useful, no unused road, 1.1 s per road (was 0.4 s).
  Tried and dropped: weight 40 and 80 (no effect), 250 (82% covered but the way grows to 30 m).
- Levels without gates: the first road that fits is still taken, so nothing changes there (level 14 gave the same
  roads before and after). Browser only, not tried in the game.

## A building with a sign stayed on the new road (2027-01-02)

- Reported by the user with a picture of level 17: two buildings with a "CORP" sign lay across the random road.
- Cause: level 17's field is 110 cells; a random road (about 60 tiles) and the build zones and crates (42) leave
  about 12 free, so `scan()` found no place inside the field for an object of 1 x 1.5 m, the 160 chance tries
  outside found none either, and an object with a sign that finds nothing stays where it is: on the road.
  Reproduced: 4 of 6 numbers had one or two such buildings on the road.
- Now `scan()` goes on outside the field for objects with a sign: ring by ring, the nearest first, up to 4 cells
  out, each ring with the same three passes of rules. This also serves the later check that moves such an
  object off the road. Fits the earlier rule: outside the field only when the field has no spot left.
- Level 17, 6 numbers each for "As long as now" and "Very long": 36 of 36 placements of the three objects with a
  sign off the road, none removed, all 1 cell outside the field (still on the island, 0 to 30 cm up).
  Browser only. Not looked at: loose scenery without a sign, which is still removed when the field is full.

## Ways from the spawn points about equally long (2027-01-02)

- The user: "When there are two spawn make the roads from all spawn within 50% deviation the same length to the
  base with 50% of the blockers closed". Read by Claude as: for two or more spawn points, the longest way is at
  most 1.5 times the shortest (`GEV`), each way being the `ways()` measure (average over every choice with at
  least half of the gates closed; without gates the plain shortest way). The exact meaning of "50% deviation" was
  not asked back.
- `genRoad`: a road that breaks the rule is not taken (`waysEven`); given up after 600 tries in a gate level and
  260 without gates, so a level always gets a road; the fallback road prefers one that keeps the rule.
- Level 17 (2 spawn points, 4 gates), 10 numbers, "As long as now": over the limit 4 of 10 before (up to 1.83),
  0 of 10 now (1.02 to 1.49); about 1.9 s per road (was 1.5 s). Level 1 (2 spawn points, no gates), 8 numbers:
  2 of 8 over before (1.62), 0 of 8 now. Browser only. Levels with 3 or 4 spawn points (9, 14, 19, 24, 25) not
  tried; the AI design path and roads laid by hand are not checked.

## Every part of the road must be walked: loops with two equal halves (2027-01-02)

- The user (the picture did not reach Claude): "Loops like this are not allowed. Without a blocker half of the
  loop roads are never used. So make sure every part of the road can actually be used".
- Found: `roadUse` counts a cell when it lies on A shortest way. The side road that turns a junction into a
  crossing makes a loop; when its two halves are equally long both counted as used, but the game walks only one.
  Levels 13, 14 and 17: 2 or 3 such cells in every road tried.
- Now `genRoad` uses `roadSure`: a cell counts only when the walk passes it whichever of two equal ways is taken,
  for some choice of closed gates. So a loop stays only when a gate makes its other half the only shortest way.
  `roadUse` itself is unchanged (still used outside `genRoad`).
- Crossing: in a gate level a road without a crossing is accepted only after 700 tries (`GXA`, was 250) and a
  road with one wins the pick. Unused road now weighs more than keeping the crossing in the fallback road, so
  the earlier wish "a crossing stays" gives way when nothing else is found (Claude's choice; seen once in 6 on
  level 13). A level with a crossing, T pieces, no gates and two or more spawn points would get its crossing from
  two roads that cross (`crossX`); no such level was tried.
- Also corrected: the equal-ways rule of the same day gave very short roads in levels without gates (level 3: 9
  tiles instead of 33), because it was given up only after the length rule. It is now given up after 120 tries
  there, so in such levels some roads are over the 1.5 limit again (level 1: 1 of 4, level 19: 2 of 4).
- Checked with `roadSure`, "As long as now": level 13 (6 numbers) 0 unused, crossing in 5; level 14 (4) and
  level 17 (4): 0 unused, crossing in all, all gates useful, ways within 1.5; levels 19, 1, 3 (4 each): 0 unused,
  full length. About 2 s per road in gate levels. Browser only; how the game really chooses between two equal
  ways is not known.

## Equal ways made firm in levels without gates (2027-01-02)

- The user, with a picture of level 22 (one spawn point with a long winding road, the other with a short one):
  "I mentioned that road lengths must be at least within 50% from each other. And if there are blockers just
  close half the blockers for the calculation."
- Cause: the correction of earlier that day gave the rule up after 120 tries in levels without gates. Reproduced
  on level 22: 1 of 8 numbers had ways of 30 and 10 m.
- Now, for more than one spawn point and no gates: the tries with the full rules (the first 150) are repeated up to
  `GEX` = 3000 tries or 2.5 s before any rule loosens, and the equal-ways rule is only given up after that. Road
  length is kept (no short roads).
- "As long as now" unless said: level 22, 8 numbers: all within 1.5 (1.0 to 1.5), 26 to 32 tiles; "Shortest" and
  "Very long", 6 numbers each: all within 1.5. Level 1 (6), level 19 with 3 spawn points (6), level 3 (4): all
  within 1.5, full length. Under 0.2 s per road. Browser only. Gate levels unchanged (rule given up after 600 tries).

## Levels with a timer: enemies until the time is up (2027-01-02)

- The user: "Level 8 is with a timer but the timer was not finished but there were no enemies coming anymore".
- Found in the wave files: levels 8, 19 and 24 have one single wave, with the game's last enemy coming in at 480,
  591 and 926 s. Taken as the timer levels and as the length of the timer (Claude's reading: the timer itself was
  not found in the game data; 480 s is exactly 8 minutes).
- Random waves placed the groups by chance inside that time, so the last enemy came in anywhere from 418 to 521 s
  on level 8 (6 numbers): up to a minute too early, or after the end.
- Now `genWaves`, for a level with one wave: start times and intervals of the made groups are scaled so the last
  walking enemy comes in exactly when the game's own last one does, and a group that would start more than 15 s
  (`GGAP`) after everything before it has come in is pulled forward. The number of enemies is not changed.
- Level 8, 6 numbers: last enemy at 480 s in all, longest stretch without a new enemy 9 to 14 s (game: 24 s),
  194 to 282 enemies as before. Level 19 (3 numbers): 591 s; level 24 (3): 926 s. Level 7 (12 waves) unchanged
  path. Browser only, not tried in the game. Waves edited by hand are not checked against the timer.
- Asked by the user the same day: find the timer values in the game data. Found in the balance file
  (`GameBalance`, `Levels`): every level has a `type` (Classic, Timer, Harvesting, Evacuation) and
  `timerEstimatedTime` in seconds: level 8: 490, level 19: 600, level 24: 900; 0 for every other level. (The
  Harvesting levels 5, 16, 22 have `harvestingRequiredMoney` Easy/Medium/Hard instead.) No timer object or
  script was found in the level files themselves. The game's own last enemy comes in at 480, 591 and 926 s, so
  on level 24 after the timer value: "estimated" may mean the level does not simply end at that time (not known).
- `tools/mkdata.py` now writes `timer` into `data/levels.js` (rerun `python3 setup.py --only data`; without it
  the editor falls back to "one single wave"). `genWaves` takes a timer level from `type`, and the last enemy
  comes in at the later of the game's own last enemy and 10 s before the timer: 480, 591, 926 s (checked in the
  browser, two numbers each). The Waves tab shows the timer behind the level type.

## Evacuation levels: the ways of the transports (2027-01-03)

- The user: "In evacuation levels the evacuation vehicles don't move and are not always placed on a road. I think
  they have a dedicated route that needs to match the roads. See level 9".
- Found in the level files of 9, 18 and 27 (type Evacuation in the balance file): objects
  `_Gameplay/Pathfinding/TransportGameplay_N` (scripts `TransportUnitMovement`, `TransportHealth`, `CustomAIPath`,
  `Seeker`, `RVOController`), 3, 2 and 1 of them. `TransportUnitMovement` holds a list of transforms:
  `_Gameplay/Pathfinding/TransportWays/Way_N/Point_1 ... Point_9, Point_Final` (level 18: 8 points plus Final).
  In the game every point lies on the road, the first a few cells after a spawn point, and Final on the base
  platform. The editor never moved them, so with a new road they lay beside it.
  Taken by Claude: the transport starts at Point_1 and drives from point to point with the game's path finder;
  on which map it finds its way (the road area?) is not known.
- Data: `tools/extract.py` exports the points as kind `tway` with `w` (way) and `pi` (place in the row, 99 = Final);
  `tools/mkdata.py` keeps `path`, `w`, `pi`. Setup step `items,data` again for those who set up earlier.
- Editor: the points are drawn (teal, numbered, E = end, a dashed line per way), shown and hidden with Route
  points, movable like any item and saved in the changes file; the build moves them with its general move.
- Random level and AI design (whenever a road is made): `layWays` lays every way along the shortest way from a
  spawn point to the base over the new road (ways take the spawn points in turn), starting 3 cells after the
  spawn point, the points evenly spread, Final on the base platform cell behind the entrance.
- NOT done: when road tiles are changed by hand the ways do not follow; drag the points. Gates are not looked at.
- Level 9, 6 numbers: 0 of 27 road points off the road, 3 of 3 ends on the base (the game's own: the same);
  save and open gives the same; dry-run build of one such level passes (29 points moved). Levels 18 and 27 not
  tried. NOT tried in the game: whether the transports now stand on the road and drive.

