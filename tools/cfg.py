"""Where things are. Nothing in this folder holds data from the game: setup.py makes all of it in work/ and data/."""
import os, sys, json, zipfile
sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
W = os.environ.get('IG2_WORK') or os.path.join(ROOT, 'work')      # in-between files
X = W + '/export/'                                                 # the game's text files (waves, balance)
DATA = os.environ.get('IG2_DATA') or os.path.join(ROOT, 'data')    # what the editor loads
OBBNAME = 'main.811.com.XlabDigital.IronGuard2.obb'

def _obb():
    p = os.environ.get('IG2_OBB'); c = os.path.join(W, 'config.json')
    if not p and os.path.exists(c):
        with open(c, encoding='utf-8') as h: p = json.load(h).get('obb')
        if p: p = os.path.normpath(os.path.join(ROOT, p))
    return p or os.path.join(ROOT, 'game', OBBNAME)
OBB = _obb()

def level(n):
    """The scene file of game level n (level<n+3> in the game file), read-only, its pieces joined."""
    with zipfile.ZipFile(OBB) as z:
        names = set(z.namelist()); base = f'assets/bin/Data/level{n+3}'
        if base in names: return z.read(base)
        parts = []; k = 0
        while f'{base}.split{k}' in names: parts.append(z.read(f'{base}.split{k}')); k += 1
        return b''.join(parts)


_G = None
def ggm():
    """The app's shared file (globalgamemanagers.assets: script names and a few models), copied out of the APK by setup.py."""
    global _G
    if _G is None:
        from unity import SF
        _G = SF(os.path.join(W, 'ig2', 'ggm.assets'))
    return _G
