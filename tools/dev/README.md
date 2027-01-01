# Investigation and verification scripts

Not part of setup. They were written to find out how the game's files are built up and to check builds, and are
kept as worked examples. They read the game files through `tools/cfg.py` like the readers do, and never write to
them. Several were written for one question and may need small changes before they run again; some expect
files from earlier experiments that are not kept.

- `survey.py`, `minerals_survey.py`, `gate_scan.py`, `gate_meta.py`, `apk_use.py`, `enemy_scan.py`: look things up
  across all levels (blast stones, gates, what levels take from the app file, enemies)
- `verify_gate.py`, `verify_grow.py`, `verify_turn.py`: check a built game file after one kind of change
- `astc_test.py`, `enc_test.py`: the texture reader and writer
- `cache1.py`: the route file (graph cache)
- `sa_room.py`: room left in the level files
