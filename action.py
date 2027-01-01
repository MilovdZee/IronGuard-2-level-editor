#!/usr/bin/env python3
"""IronGuard 2: build a game file from a saved edit and upload it to the headset.

  action.py setup  [options]        first use: get the game files and make the editor's data (see setup.py --help)
  action.py build  [changes.json]   build a game file (default: newest edit in your Downloads folder)
  action.py upload [name]           upload a built game file (default: the newest build)
  action.py both   [changes.json]   build, then upload the result
  action.py restore                 upload the original game file again
  action.py list                    show the built game files
  action.py download                build nothing: copy the game file from the headset to game/downloads
  action.py finish                  (--mtp only) finish an upload that was sent but could not be put in place
  action.py check                   (--mtp only) show the game's folder on the headset and test writing there

Upload, restore and download go through adb: switch on developer mode, connect the headset by USB and
allow USB debugging. The game is stopped before an upload.
Add --mtp to use file transfer (MTP) instead, which needs no developer mode; close the game first.
--mtp works on Linux only (it uses gio).

Runs on Linux, Mac and Windows with Python 3.8 or newer; on Windows start it as: python action.py ...
The original game file (see setup.py) is only read, never written.
"""
import sys, os, re, glob, json, time, shutil, filecmp, tempfile, subprocess

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
OBB = 'main.811.com.XlabDigital.IronGuard2.obb'
PKG = 'com.XlabDigital.IronGuard2'
MODS = os.path.join(HERE, 'builds')
REMOTE = f'/sdcard/Android/obb/{PKG}'
DOWNLOADS = os.path.join(HERE, 'game', 'downloads')
ME = 'action.py'
# Child scripts read and write their text files as UTF-8 on every system (Windows would use another one).
PY = [sys.executable, '-B', '-X', 'utf8']
NO_MTP = ("the game's folder was not found on the headset over file transfer. Connect the headset by USB, "
          "allow access to files inside the headset, and check that your file manager can open it.")
NO_GIO = 'gio not found. File transfer (--mtp) works on Linux only: gio comes with glib, and the headset needs gvfs with MTP support.'
NO_HEADSET = 'no headset found. Connect it by USB and allow USB debugging inside the headset.'


def die(msg):
    print('Error: ' + msg, file=sys.stderr); sys.exit(1)

def usage():
    print(__doc__.strip())

def out(cmd):
    """Run a command quietly; return (exit code, what it printed)."""
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError:
        return 1, ''
    return p.returncode, p.stdout.decode('utf-8', 'replace')

def show(cmd):
    """Run a command that prints its own progress; return its exit code."""
    sys.stdout.flush()
    return subprocess.run(cmd).returncode

def original():
    """Path of the original game file, as build.py finds it."""
    sys.path.insert(0, HERE)
    import build
    return build.SRC

def size_of(path):
    return os.path.getsize(path)


# ---------------------------------------------------------------- adb
def find_adb():
    exe = 'adb.exe' if os.name == 'nt' else 'adb'
    places = [shutil.which('adb'), os.path.join(os.path.expanduser('~'), 'bin', exe),
              os.path.join(HERE, 'platform-tools', exe)]
    for var in ('ANDROID_HOME', 'ANDROID_SDK_ROOT'):
        if os.environ.get(var): places.append(os.path.join(os.environ[var], 'platform-tools', exe))
    for p in places:
        if p and os.path.isfile(p) and os.access(p, os.X_OK): return p
    die('adb not found. Put it in your PATH, in the folder bin in your home folder, or put the folder '
        'platform-tools next to this script.')

def adb_ready():
    adb = find_adb()
    if out([adb, 'get-state'])[1].strip() != 'device': die(NO_HEADSET)
    return adb

def adb_size(adb, remote):
    s = out([adb, 'shell', 'stat', '-c', '%s', remote])[1].strip()
    return int(s) if s.isdigit() else None


# ---------------------------------------------------------------- file transfer (MTP) through gio, Linux only
def need_gio():
    if not shutil.which('gio'): die(NO_GIO)

def mtp_dir():
    """Address of the game's OBB folder on the headset, for gio (IG2_MTP_DIR overrides)."""
    if os.environ.get('IG2_MTP_DIR'): return os.environ['IG2_MTP_DIR'].rstrip('/')
    roots = sorted(set(re.findall(r'mtp://\S+', out(['gio', 'mount', '-li'])[1])))
    stores = 0
    for root in roots:
        out(['gio', 'mount', root])
        for store in out(['gio', 'list', '-u', root])[1].split():
            stores += 1
            d = store.rstrip('/') + '/Android/obb/' + PKG
            if out(['gio', 'info', d])[0] == 0: return d
    if not roots: print('Found no device in file-transfer mode.', file=sys.stderr)
    elif not stores: print('Found the headset, but it shows no storage: it is not giving access to its files right now.', file=sys.stderr)
    else: print(f'Found the headset and its storage, but not the folder Android/obb/{PKG} in it.', file=sys.stderr)
    die(NO_MTP)

def mtp_size(addr):
    """Size in bytes of a file on the headset, None when it is not there."""
    m = re.search(r'standard::size:\s*(\d+)', out(['gio', 'info', '-a', 'standard::size', addr])[1])
    return int(m.group(1)) if m else None

def mtp_swap(d):
    """Make the uploaded <obb>.upload in folder d the game file."""
    tmp, old = OBB + '.upload', OBB + '.old'
    again = f'Restart the headset, connect it again and run: {ME} finish --mtp'
    if out(['gio', 'info', f'{d}/{OBB}'])[0] == 0 and out(['gio', 'remove', f'{d}/{OBB}'])[0] != 0:
        print('The headset does not let the old game file be deleted; moving it aside instead.')
        out(['gio', 'remove', f'{d}/{old}'])
        if out(['gio', 'rename', f'{d}/{OBB}', old])[0] != 0:
            die(f'the old game file on the headset can be neither deleted nor renamed. The new one is there as {tmp}. {again}')
    if out(['gio', 'rename', f'{d}/{tmp}', OBB])[0] != 0:
        die(f'could not rename {tmp} to {OBB} on the headset. {again}')
    out(['gio', 'remove', f'{d}/{old}'])

def do_finish():
    need_gio(); d = mtp_dir()
    size = mtp_size(f'{d}/{OBB}.upload')
    if size is None: die(f'there is no unfinished upload ({OBB}.upload) on the headset.')
    print(f'Unfinished upload on the headset: {size} bytes')
    mtp_swap(d)
    print(f"Done: the headset now has this file ({mtp_size(f'{d}/{OBB}')} bytes). Start the game to test.")

def mtp_push(file):
    need_gio(); d = mtp_dir(); size = size_of(file)
    print('Close the game in the headset first, if it is running.')
    print(f'Uploading {file} ({size} bytes) over file transfer')
    # Sent under a temporary name and renamed afterwards: the headset refuses a new file that has the name of
    # an existing one, and this way the old file stays until the new one is complete.
    tmp = OBB + '.upload'
    out(['gio', 'remove', f'{d}/{tmp}'])
    if show(['gio', 'copy', '-p', file, f'{d}/{tmp}']) != 0: die('the upload failed. The old game file is still in place.')
    print()
    got = mtp_size(f'{d}/{tmp}')
    if got != size:
        die(f"the upload on the headset is {'missing' if got is None else got}, expected {size} bytes. "
            'The old game file is still in place. Upload again.')
    mtp_swap(d)
    got = mtp_size(f'{d}/{OBB}')
    if got != size: die(f"the file on the headset is {'missing' if got is None else got}, expected {size} bytes. Upload again.")
    print(f'Done: the headset now has this file ({got} bytes). Start the game to test.')

def do_check():
    need_gio(); d = mtp_dir()
    print(f'Folder on the headset: {d}')
    print('Contents:'); show(['gio', 'list', '-l', d])
    m = re.search(r'filesystem::free:\s*(\d+)', out(['gio', 'info', '-f', '-a', 'filesystem::free', d])[1])
    print(f"Free space (bytes): {m.group(1) if m else 'unknown'}")
    fd, tmp = tempfile.mkstemp(); os.write(fd, b'IronGuard 2 write test\n'); os.close(fd)
    t = f'{d}/ig2_write_test.txt'
    try:
        if show(['gio', 'copy', tmp, t]) == 0:
            print('Writing a new file in this folder: works')
            if show(['gio', 'remove', t]) == 0: print('Deleting it again: works')
            else: print('Deleting it again: FAILED (remove ig2_write_test.txt by hand)')
        else:
            print('Writing a new file in this folder: FAILED')
    finally:
        os.remove(tmp)


# ---------------------------------------------------------------- the commands
def builds():
    """The built game files, newest first."""
    return sorted(glob.glob(os.path.join(MODS, '*', OBB)), key=os.path.getmtime, reverse=True)

def newest_edit():
    """Newest changes file of the editor in the Downloads folder."""
    d = os.path.join(os.path.expanduser('~'), 'Downloads')
    for f in sorted(glob.glob(os.path.join(d, '*.json')), key=os.path.getmtime, reverse=True):
        try:
            with open(f, encoding='utf-8', errors='replace') as h:
                if re.search(r'"game":\s*"IronGuard2', h.read(4096)): return f
        except OSError:
            pass
    return None

def do_build(edit):
    if not edit:
        edit = newest_edit()
        if not edit: die(f'no saved edit found in your Downloads folder. Give the file: {ME} build <changes.json>')
        print(f'Using the newest saved edit: {edit}')
    if not os.path.isfile(edit): die(f'file not found: {edit}')
    src = original()
    if not os.path.isfile(src): die(f'original game file not found: {src}')
    sys.stdout.flush()
    # build.py prints how to install by hand at the end; that part is left out here.
    p = subprocess.Popen(PY + ['-u', os.path.join(HERE, 'build.py'), edit], stdout=subprocess.PIPE)
    skip = False
    for raw in p.stdout:
        line = raw.decode('utf-8', 'replace')
        if line.startswith('To install:'): skip = True
        if not skip: sys.stdout.write(line); sys.stdout.flush()
    if p.wait() != 0: sys.exit(1)

def push(file, mtp):
    if not os.path.isfile(file): die(f'file not found: {file}')
    if mtp: return mtp_push(file)
    adb = adb_ready(); size = size_of(file)
    print('Stopping the game on the headset')
    out([adb, 'shell', 'am', 'force-stop', PKG])
    print(f'Uploading {file} ({size} bytes)')
    if show([adb, 'push', file, f'{REMOTE}/{OBB}']) != 0: die('the upload failed. Upload again.')
    got = adb_size(adb, f'{REMOTE}/{OBB}')
    if got != size: die(f"the file on the headset is {'missing' if got is None else got} bytes, expected {size}. Upload again.")
    print(f'Done: the headset now has this file ({got} bytes). Start the game to test.')

def do_upload(name, mtp):
    if name:
        file = os.path.join(MODS, name, OBB)
        if not os.path.isfile(file): die(f"no build named '{name}'. See: {ME} list")
    else:
        b = builds()
        if not b: die(f'nothing built yet. Run: {ME} build')
        file = b[0]
        print(f'Using the newest build: {os.path.basename(os.path.dirname(file))}')
    push(file, mtp)

def do_list():
    b = builds()
    if not b: print('Nothing built yet.')
    for f in b:
        when = time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(f)))
        print(f'{os.path.basename(os.path.dirname(f)):<28} {when}  {size_of(f)} bytes')

def do_download(mtp):
    dest = os.path.join(DOWNLOADS, time.strftime('%Y-%m-%d_%H%M%S')); target = os.path.join(dest, OBB)
    if mtp:
        need_gio(); d = mtp_dir(); size = mtp_size(f'{d}/{OBB}')
        if size is None: die(f"the game's folder on the headset has no {OBB}")
        os.makedirs(dest, exist_ok=True)
        print(f'Downloading the game file from the headset ({size} bytes)')
        if show(['gio', 'copy', '-p', f'{d}/{OBB}', target]) != 0: die('the download failed.')
        print()
    else:
        adb = adb_ready(); size = adb_size(adb, f'{REMOTE}/{OBB}')
        if size is None: die(f"the game's folder on the headset has no {OBB}")
        os.makedirs(dest, exist_ok=True)
        print(f'Downloading the game file from the headset ({size} bytes)')
        if show([adb, 'pull', f'{REMOTE}/{OBB}', target]) != 0: die('the download failed.')
    got = size_of(target) if os.path.isfile(target) else None
    if got != size: die(f"the copy is {'missing' if got is None else got} bytes, expected {size}. Download again.")
    print(f'Saved: {target}')
    src = original(); same = None
    for f in [src] + builds():
        if os.path.isfile(f) and size_of(f) == size and filecmp.cmp(f, target, shallow=False):
            same = 'the original game file' if f == src else f"your build '{os.path.basename(os.path.dirname(f))}'"
            break
    print(f'It is identical to {same}.' if same else 'It is not the original and none of your builds.')


def main():
    argv = sys.argv[1:]
    if argv and argv[0] == 'setup':             # everything after "setup" goes to setup.py as it is
        sys.exit(subprocess.run(PY + [os.path.join(HERE, 'setup.py')] + argv[1:]).returncode)
    mtp = '--mtp' in argv
    args = [a for a in argv if a not in ('--mtp', '--adb')]
    cmd = args[0] if args else ''
    arg = args[1] if len(args) > 1 else ''
    if cmd == 'build':
        do_build(arg); print(); print(f'Upload it with: {ME} upload')
    elif cmd == 'upload': do_upload(arg, mtp)
    elif cmd == 'both':
        do_build(arg); print(); do_upload('', mtp)
    elif cmd == 'restore':
        print('Restoring the original game file'); push(original(), mtp)
    elif cmd == 'list': do_list()
    elif cmd == 'download': do_download(mtp)
    elif cmd == 'check': do_check()
    elif cmd == 'finish': do_finish()
    elif cmd in ('', 'help', '-h', '--help'): usage()
    else:
        usage(); die(f'unknown command: {cmd}')


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nStopped.', file=sys.stderr); sys.exit(130)
