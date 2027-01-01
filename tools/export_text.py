"""The game's own text files (waves per level, balance) -> work/export/. Read-only on the game file."""
import zipfile, re, json, struct, os, csv, shutil
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); from cfg import X, OBB
OUT = X.rstrip('/')
if os.path.isdir(OUT): shutil.rmtree(OUT)
def put(rel, data):
    f = os.path.join(OUT, rel); os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'wb') as h: h.write(data if isinstance(data, bytes) else data.encode())
def text_asset(b):
    for m in re.finditer(rb'Streams_level_|GameBalance', b):
        i = m.start(); n = struct.unpack('<i', b[i-4:i])[0]
        if not 0 < n < 64: continue
        name = b[i:i+n].decode(); j = i+n; j += -j % 4
        size = struct.unpack('<i', b[j:j+4])[0]
        if 0 < size <= len(b)-j-4: return name, b[j+4:j+4+size]
found = {}
with zipfile.ZipFile(OBB, 'r') as z:
    for i in z.infolist():
        if re.fullmatch(r'assets/bin/Data/[0-9a-f]{32}', i.filename) and i.file_size < 200000:
            r = text_asset(z.read(i))
            if r:
                assert r[0] not in found, r[0]
                found[r[0]] = (i.filename, r[1])
bal = json.loads(found['GameBalance'][1].decode('utf-8-sig'))
put('balance/GameBalance.json', found['GameBalance'][1])
src = {'balance/GameBalance.json': found['GameBalance'][0]}
rows = []
for n in range(1, 31):
    a, raw = found[f'Streams_level_{n}']; w = json.loads(raw.decode('utf-8-sig')); d = f'levels/level_{n:02}'
    put(d+'/waves.json', raw); src[d+'/waves.json'] = a
    rows += [{'level': n, **x} for x in w]
keys = list(dict.fromkeys(k for r in rows for k in r))
with open(OUT+'/all_waves.csv', 'w', newline='', encoding='utf-8') as h:
    c = csv.DictWriter(h, keys); c.writeheader(); c.writerows(rows)
put('sources.json', json.dumps(src, indent=2)+'\n')
print('text files', len(found), 'wave lines', len(rows))
