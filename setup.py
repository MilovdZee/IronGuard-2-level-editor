#!/usr/bin/env python3
"""IronGuard 2 level editor: first-time setup.

This project contains no data from the game. This script reads YOUR OWN copy of the game and makes, on your own
computer, the files the editor needs (folder data/). Nothing made here may be shared: .gitignore keeps it out of git.

    python3 setup.py                      get the game file and the app file from the headset with adb, then make the data
    python3 setup.py --obb FILE           use a game file (main.811.com.XlabDigital.IronGuard2.obb) you already have
    python3 setup.py --apk FILE           use an app file (APK) you already have
    python3 setup.py --mtp                get the game file over file transfer (MTP) instead of adb
    python3 setup.py --only STEP[,STEP]   run only some steps again (see --list)
    python3 setup.py --list               show the steps

Two files of the game are needed, both fetched with adb (switch on developer mode in the headset, connect it by
USB and allow USB debugging):
  * the game file (OBB, 1.7 GB), from Android/obb/com.XlabDigital.IronGuard2/
  * the app file (APK, 120 MB): it holds the names of the game's scripts and the enemy models

The game file must be the ORIGINAL one: put the original back on the headset before you run this.
Both files are only read. Takes about 15 minutes.
"""
import sys, os, json, subprocess, argparse, zipfile, shutil, hashlib, time, re
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
OBB = 'main.811.com.XlabDigital.IronGuard2.obb'
PKG = 'com.XlabDigital.IronGuard2'
SHA = 'cea7c17ab0a8148cc86701d980eca587a2a1fdf19ad83450c20770a052f55370'   # the original game file, version 811
SIZE = 1765673253
WORK = os.environ.get('IG2_WORK') or os.path.join(HERE, 'work')
DATA = os.environ.get('IG2_DATA') or os.path.join(HERE, 'data')
GAME = os.path.join(HERE, 'game')
TOOLS = os.path.join(HERE, 'tools')
LEVELS = list(range(1, 31))


def die(msg): sys.exit('Error: ' + msg)
def run(cmd, **k): return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **k)


# ---------------------------------------------------------------- getting the two game files
def mtp_dir():
    """Address of the game's folder on the headset, for gio. The storage's name differs per headset language."""
    if os.environ.get('IG2_MTP_DIR'): return os.environ['IG2_MTP_DIR'].rstrip('/')
    if not shutil.which('gio'): die('gio not found (it comes with glib; the headset also needs gvfs with MTP support). Or use adb: leave out --mtp')
    roots = sorted(set(re.findall(r'mtp://\S+', run(['gio', 'mount', '-li']).stdout)))
    stores = 0
    for root in roots:
        run(['gio', 'mount', root])
        for store in run(['gio', 'list', '-u', root]).stdout.split():
            stores += 1; d = store.rstrip('/') + '/Android/obb/' + PKG
            if run(['gio', 'info', d]).returncode == 0: return d
    if not roots: die('found no headset in file-transfer mode. Connect it by USB and allow access to files inside the headset. Or give the file: --obb FILE')
    if not stores: die('found the headset, but it shows no storage: allow access to files inside the headset and try again.')
    die('found the headset, but not the folder Android/obb/' + PKG + ' on it. Is the game installed?')


def get_obb_mtp(dest):
    d = mtp_dir(); os.makedirs(os.path.dirname(dest), exist_ok=True)
    print('Downloading the game file from the headset (1.7 GB)', flush=True)
    if subprocess.run(['gio', 'copy', '-p', d + '/' + OBB, dest + '.part']).returncode: die('the download failed.')
    print(); os.replace(dest + '.part', dest)


def find_adb():
    exe = 'adb.exe' if os.name == 'nt' else 'adb'
    places = [shutil.which('adb'), os.path.join(os.path.expanduser('~'), 'bin', exe), os.path.join(HERE, 'platform-tools', exe)]
    places += [os.path.join(os.environ[v], 'platform-tools', exe) for v in ('ANDROID_HOME', 'ANDROID_SDK_ROOT') if os.environ.get(v)]
    a = next((p for p in places if p and os.path.isfile(p) and os.access(p, os.X_OK)), None)
    if not a: die('adb not found. Put it in your PATH, in the folder bin in your home folder, or put the folder platform-tools next to this script.')
    if run([a, 'get-state']).stdout.strip() != 'device': die('no headset found over adb. Connect it by USB and allow USB debugging inside the headset.')
    return a


def get_obb_adb(dest):
    a = find_adb(); os.makedirs(os.path.dirname(dest), exist_ok=True)
    print('Downloading the game file with adb (1.7 GB)', flush=True)
    if subprocess.run([a, 'pull', f'/sdcard/Android/obb/{PKG}/{OBB}', dest + '.part']).returncode: die('the download failed.')
    os.replace(dest + '.part', dest)


def get_apk_adb(dest):
    a = find_adb(); os.makedirs(os.path.dirname(dest), exist_ok=True)
    paths = [l[8:].strip() for l in run([a, 'shell', 'pm', 'path', PKG]).stdout.splitlines() if l.startswith('package:')]
    base = [p for p in paths if p.endswith('base.apk')] or paths
    if not base: die('the game is not installed on the headset.')
    print('Downloading the app file with adb (120 MB)', flush=True)
    if subprocess.run([a, 'pull', base[0], dest + '.part']).returncode: die('the download failed.')
    os.replace(dest + '.part', dest)


def check_obb(path, quick):
    size = os.path.getsize(path)
    if size != SIZE:
        die(f'{path}\nis {size} bytes; the original game file (version 811) is {SIZE} bytes. Either this is a changed game file '
            '(put the original back on the headset first) or another version of the game, which this editor does not know.')
    if quick: return
    print('Checking that this is the original game file ...', flush=True)
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 22), b''): h.update(blk)
    if h.hexdigest() != SHA: die(path + '\nhas the right size but is not the original game file of version 811.')


def unpack_apk(apk):
    """The one file needed from the app: globalgamemanagers.assets (script names, enemy models) -> work/ig2/ggm.assets"""
    out = os.path.join(WORK, 'ig2', 'ggm.assets'); os.makedirs(os.path.dirname(out), exist_ok=True)
    with zipfile.ZipFile(apk) as z:
        names = set(z.namelist()); base = 'assets/bin/Data/globalgamemanagers.assets'
        parts = [base] if base in names else []
        k = 0
        while not (base in names) and f'{base}.split{k}' in names: parts.append(f'{base}.split{k}'); k += 1
        if not parts: die(apk + '\nis not the IronGuard 2 app file: it has no globalgamemanagers.assets.')
        with open(out + '.part', 'wb') as h:
            for p in parts: h.write(z.read(p))
    os.replace(out + '.part', out)


# ---------------------------------------------------------------- the steps
def tool(name, *args): return [sys.executable, '-I', '-X', 'utf8', os.path.join(TOOLS, name + '.py')] + [str(a) for a in args]
def per_level(name, *args): return [(f'level {n}', tool(name, n, *args)) for n in LEVELS]

def steps():
    M = os.path.join(DATA, 'models')
    return [
        ('text',    'Waves and balance',            [('', tool('export_text'))]),
        ('items',   'Things in each level',         per_level('extract') + per_level('flag')),
        ('shapes',  'Outlines of the scenery',      per_level('shapes')),
        ('routes',  'Routes',                       per_level('routes_all')),
        ('areas',   'Areas',                        per_level('areas')),
        ('tiles',   'Road tiles',                   per_level('tiles')),
        ('waves',   'Waves for the editor',         [('', tool('waves_export'))]),
        ('room',    'Room for longer roads',        [('', tool('cap_export'))]),
        ('decor',   'Signs, smoke and lights',      [('', tool('decor_export'))]),
        ('gates',   'Gates',                        [('', tool('gates_export'))]),
        ('models',  '3D models',                    per_level('model', M)),
        ('floors',  'Floors',                       [(f'level {n}', tool('floor_export', M, n)) for n in LEVELS]),
        ('lights',  'Light and shadow',             [(f'level {n}', tool('light_export', M, n)) for n in LEVELS]),
        ('lamps',   'Sun and lamps',                [('', tool('sun1', *LEVELS)), ('', tool('lamps1', *LEVELS))]),
        ('enemies', 'Enemy pictures (slow)',        [('', tool('enemy_render', M))]),
        ('gate',    'Gate model',                   [('', tool('gate_export'))]),
        ('data',    'Level data for the editor',    [('', tool('mkdata'))]),
    ]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--obb'); ap.add_argument('--apk'); ap.add_argument('--mtp', action='store_true')
    ap.add_argument('--only'); ap.add_argument('--list', action='store_true'); ap.add_argument('--quick', action='store_true', help='skip the check that the game file is the original (size only)')
    a = ap.parse_args()
    S = steps()
    if a.list:
        for k, label, _ in S: print(f'{k:8} {label}')
        return
    os.makedirs(os.path.join(WORK, 'ed'), exist_ok=True); os.makedirs(os.path.join(DATA, 'models'), exist_ok=True)
    cfgf = os.path.join(WORK, 'config.json'); cfg = json.load(open(cfgf, encoding='utf-8')) if os.path.exists(cfgf) else {}
    for k in ('obb', 'apk'):      # kept relative to this folder, so the folder also works from another mount point
        if cfg.get(k): cfg[k] = os.path.normpath(os.path.join(HERE, cfg[k]))
    def rel(v):                   # with forward slashes on every system; a file on another drive keeps its full path
        try: return os.path.relpath(v, HERE).replace(os.sep, '/')
        except ValueError: return v
    def save(): json.dump({k: (rel(v) if k in ('obb', 'apk') else v) for k, v in cfg.items()}, open(cfgf, 'w', encoding='utf-8'))

    # the game file
    obb = os.path.abspath(a.obb) if a.obb else cfg.get('obb') if cfg.get('obb') and os.path.exists(cfg['obb']) else os.path.join(GAME, OBB)
    if not os.path.exists(obb):
        if a.obb: die('file not found: ' + obb)
        (get_obb_mtp if a.mtp else get_obb_adb)(obb)
    check_obb(obb, a.quick or (cfg.get('obb') == obb and cfg.get('checked')))
    cfg.update(obb=obb, checked=True); save()
    print('Game file:', obb)

    # the app file: only globalgamemanagers.assets is taken from it
    apk = os.path.abspath(a.apk) if a.apk else cfg.get('apk') if cfg.get('apk') and os.path.exists(cfg['apk']) else os.path.join(GAME, 'IronGuard2.apk')
    ggm = os.path.join(WORK, 'ig2', 'ggm.assets')
    if not os.path.exists(apk) and (a.apk or not os.path.exists(ggm)):
        if a.apk: die('file not found: ' + apk)
        get_apk_adb(apk)
    if os.path.exists(apk) and (a.apk or not os.path.exists(ggm) or cfg.get('apk') != apk):
        print('App file: ', apk); unpack_apk(apk); cfg['apk'] = apk; save()

    only = set(a.only.split(',')) if a.only else None
    if only and only - {k for k, _, _ in S}: die('unknown step: ' + ', '.join(sorted(only - {k for k, _, _ in S})) + ' (see --list)')
    env = dict(os.environ, IG2_WORK=WORK, IG2_DATA=DATA, IG2_OBB=obb, PYTHONDONTWRITEBYTECODE='1')
    todo = [s for s in S if not only or s[0] in only]; t0 = time.time(); log = open(os.path.join(WORK, 'setup.log'), 'a', encoding='utf-8')
    for i, (key, label, jobs) in enumerate(todo, 1):
        t1 = time.time()
        for j, (what, cmd) in enumerate(jobs, 1):
            msg = f'[{i}/{len(todo)}] {label}' + (f': {j}/{len(jobs)}' if len(jobs) > 1 else '')
            sys.stderr.write(('\r' + msg + ' ' * 12) if sys.stderr.isatty() else (msg + '\n' if j == 1 or j == len(jobs) else '')); sys.stderr.flush()
            r = run(cmd, env=env, cwd=TOOLS); log.write(f'--- {key} {what}\n{r.stdout}\n'); log.flush()
            if r.returncode:
                sys.stderr.write('\n'); print(r.stdout[-3000:])
                die(f'step "{key}" {what} failed (full output in work/setup.log). After fixing, go on with:  python3 setup.py --only {",".join(k for k, _, _ in todo[i-1:])}')
        if sys.stderr.isatty(): sys.stderr.write(f'\r[{i}/{len(todo)}] {label}: done in {time.time()-t1:.0f} s' + ' ' * 12 + '\n')
    print(f'\nReady in {(time.time()-t0)/60:.1f} minutes. Open editor.html in your browser.')


if __name__ == '__main__':
    main()
