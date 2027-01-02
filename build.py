#!/usr/bin/env python3
"""Build a modified IronGuard 2 OBB from a changes file saved by editor.html.

    python3 build.py my_changes.json            -> builds/<name>/main.811...obb
    python3 build.py my_changes.json --check    also re-reads every entry of the result (about a minute)

The original OBB (see setup.py) is only ever opened for reading.
"""
import sys, os, json, struct, zipfile, zlib, re, argparse, time, io, math, tempfile, shutil

OBB = 'main.811.com.XlabDigital.IronGuard2.obb'
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE
def _src():
    """The original game file: IG2_OBB, else the place setup.py noted in work/config.json, else game/."""
    p = os.environ.get('IG2_OBB'); c = os.path.join(HERE, 'work', 'config.json')
    if not p and os.path.exists(c):
        with open(c, encoding='utf-8') as h: p = json.load(h).get('obb')
        if p: p = os.path.normpath(os.path.join(HERE, p))
    return p or os.path.join(HERE, 'game', OBB)
SRC = _src()
MODS = os.path.join(ROOT, 'builds')
TOL = 0.005  # metres; the editor rounds positions to millimetres
GATE_LEVEL = 12  # added gates are copies of the first gate of this level


class Progress:
    """Progress meter on stderr: one updating line in a terminal, a line per 10% elsewhere."""
    def __init__(s, label, total):
        s.label, s.total, s.done, s.t0, s.last, s.step = label, max(total, 1), 0, time.time(), 0, -1
        s.tty = sys.stderr.isatty(); s.show()

    def add(s, n):
        s.done += n; now = time.time()
        if s.tty:
            if now - s.last >= 0.1: s.show()
        elif s.done * 10 // s.total > s.step: s.show()

    def show(s, end=False):
        s.last = time.time(); f = min(s.done / s.total, 1.0); el = s.last - s.t0; s.step = int(f * 10)
        if s.tty:
            bar = '#' * int(f * 30)
            eta = f'{(el / f - el):4.0f} s left' if 0.02 < f < 1 else f'{el:4.0f} s' if end else ' ' * 11
            sys.stderr.write(f'\r{s.label:<22} [{bar:<30}] {f * 100:5.1f}%  {s.done / 1e6:7.0f} / {s.total / 1e6:.0f} MB  {eta} ')
            if end: sys.stderr.write('\n')
        else:
            sys.stderr.write(f'{s.label}: {f * 100:3.0f}%\n')
        sys.stderr.flush()

    def finish(s):
        s.done = s.total
        if s.tty or s.step < 10: s.show(end=True)


class Scene:
    """Just enough of a Unity 2023.2 scene file to find and move objects."""
    def __init__(s, data):
        s.b = b = bytearray(data)
        doff = struct.unpack('>Q', b[32:40])[0]
        p = b.index(0, 48) + 1
        assert not b[p + 4], 'scene has type trees; not supported'
        p += 5
        s.typecnt = p; n = struct.unpack('<i', b[p:p + 4])[0]; p += 4; types = []; s.tinfo = []
        for _ in range(n):
            c, _st, si = struct.unpack('<iBh', b[p:p + 7]); p += 7; sh = b''
            if c == 114 or c < 0: sh = bytes(b[p:p + 16]); p += 16
            s.tinfo.append((si, sh, bytes(b[p:p + 16]))); p += 16; types.append(c)   # script number, script hash, type hash
        s.cntpos = p; n = struct.unpack('<i', b[p:p + 4])[0]; p += 4; s.obj = {}; s.size = {}; s.entry = {}; s.types = types; s.doff = doff
        for _ in range(n):
            p += -p % 4
            pid, st, sz, t = struct.unpack('<qqIi', b[p:p + 24]); s.entry[pid] = p; p += 24
            s.obj[pid] = (doff + st, types[t]); s.size[pid] = sz
        s.tabend = p
        n = struct.unpack('<i', b[p:p + 4])[0]; p += 4; s.scripts = []   # the scripts the types refer to: (file number, id)
        for _ in range(n):
            f = struct.unpack('<i', b[p:p + 4])[0]; p += 4; p += -p % 4; s.scripts.append((f, struct.unpack('<q', b[p:p + 8])[0])); p += 8
        n = struct.unpack('<i', b[p:p + 4])[0]; p += 4; s.ext = []        # the other game files this level uses: (name, raw record)
        for _ in range(n):
            q = p; p = b.index(0, p) + 1 + 20; e = b.index(0, p); s.ext.append((b[p:e].decode(), bytes(b[q:e + 1]))); p = e + 1
        s.rpos = p

    def set_random_platforms(s, pid, on):
        """Switch 'Arrange platforms randomly' of the level's IG_PlatformsManager (MonoBehaviour pid)."""
        o, c = s.obj[pid]; assert c == 114, 'not a script object'
        n = struct.unpack('<i', s.b[o + 28:o + 32])[0]; q = o + 32 + n + (-n % 4) + 24   # after two references
        flag, count = struct.unpack('<ii', s.b[q:q + 8])
        assert flag in (0, 1) and 0 < count < 100, 'platform manager looks different than expected'
        for k in range(count):   # the list that follows must be the platforms
            f, p = struct.unpack('<iq', s.b[q + 8 + 12 * k:q + 20 + 12 * k]); assert f == 0 and s.obj[p][1] == 114
        s.b[q:q + 4] = struct.pack('<i', 1 if on else 0); return bool(flag)

    def tr(s, pid):
        o, c = s.obj[pid]; assert c in (4, 224), 'not a Transform'
        v = struct.unpack('<10f', s.b[o + 12:o + 52]); k = struct.unpack('<i', s.b[o + 52:o + 56])[0]
        father = struct.unpack('<q', s.b[o + 60 + 12 * k:o + 68 + 12 * k])[0]
        return v[:4], v[4:7], v[7:10], father, o + 28   # rotation, position, scale, parent, offset of position

    def matrix(s, pid):
        """World matrix (3x3, translation) of a transform; identity for pid 0."""
        m, t = [[1, 0, 0], [0, 1, 0], [0, 0, 1]], [0.0, 0.0, 0.0]
        chain = []
        while pid: chain.append(pid); pid = s.tr(pid)[3]
        for pid in reversed(chain):
            (x, y, z, w), pos, sc, _, _ = s.tr(pid)
            r = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                 [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                 [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
            l = [[r[i][j] * sc[j] for j in range(3)] for i in range(3)]
            t = [t[i] + sum(m[i][j] * pos[j] for j in range(3)) for i in range(3)]
            m = [[sum(m[i][k] * l[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
        return m, t

    def world(s, pid):
        m, t = s.matrix(s.tr(pid)[3]); pos = s.tr(pid)[1]
        return [t[i] + sum(m[i][j] * pos[j] for j in range(3)) for i in range(3)]

    def children(s, pid):
        o = s.obj[pid][0]; k = struct.unpack('<i', s.b[o + 52:o + 56])[0]
        return [struct.unpack('<q', s.b[o + 60 + 12 * i:o + 68 + 12 * i])[0] for i in range(k)]

    def components(s, tr):
        go = struct.unpack('<q', s.b[s.obj[tr][0] + 4:s.obj[tr][0] + 12])[0]; o = s.obj[go][0]
        k = struct.unpack('<i', s.b[o:o + 4])[0]
        return [struct.unpack('<q', s.b[o + 8 + 12 * i:o + 16 + 12 * i])[0] for i in range(k)]

    def mesh(s, pid):
        """Layout of a combined mesh: submesh table, vertex data and the mesh's own box."""
        b = s.b; o = s.obj[pid][0]; n = struct.unpack('<i', b[o:o + 4])[0]; p = o + 4 + n + (-n % 4)
        k = struct.unpack('<i', b[p:p + 4])[0]; subs = p + 4; p = subs + 48 * k
        z = struct.unpack('<9i', b[p:p + 36]); assert z[:6] == (0,) * 6 and z[7] == 0 and z[8] == 0 and b[p + 36] == 0, 'mesh type not supported'
        p += 44; ic = struct.unpack('<i', b[p:p + 4])[0]; p += 4 + ic; p += -p % 4
        vc, nc = struct.unpack('<Ii', b[p:p + 8]); p += 8; assert 0 < nc <= 14
        ch = [struct.unpack('<4B', b[p + 4 * i:p + 4 * i + 4]) for i in range(nc)]; p += 4 * nc
        fs = [4, 2, 1, 1, 2, 2, 1, 1, 2, 2, 4, 4]; stride = sum(fs[f] * (d & 15) for st, off, f, d in ch if st == 0)
        assert ch[0][0] == 0 and ch[0][2] == 0 and ch[0][3] & 15 == 3, 'vertex layout not supported'
        ds = struct.unpack('<i', b[p:p + 4])[0]; data = p + 4; assert ds >= vc * stride
        p = data + ds; p += -p % 4; box = None
        try:   # skip the (empty) packed section to reach the mesh's own box
            for isfloat in (1, 1, 1, 1, 0, 0, 0, 1, 0, 0):
                p += 12 if isfloat else 4; l = struct.unpack('<I', b[p:p + 4])[0]; p += 4 + l; p += -p % 4; p += 4
            p += 4; c = struct.unpack('<6f', b[p:p + 24])
            if all(e >= 0 for e in c[3:]) and max(map(abs, c)) < 1e5: box = p
        except Exception: pass
        return dict(subs=subs, k=k, vc=vc, stride=stride, pos=data + ch[0][1], box=box, data=data, ch=ch)

    def grown(s, new, replaced, types=(), scripts=(), exts=()):
        """A new Scene with objects added (new: list of (class id or ('T', type number), bytes), numbered from the
        highest id up) and objects replaced by larger versions (replaced: {id: bytes}). New data goes at the end
        of the file. types / scripts / exts: raw type records, (file, id) scripts and raw file records to add."""
        b = s.b; ms, fs, do = struct.unpack('>IqQ', b[20:40]); assert do == s.doff and fs == len(b)
        data = bytearray(b[do:])
        def put(blob):
            data.extend(b'\0' * (-len(data) % 8)); at = len(data); data.extend(blob); return at
        rows = {pid: list(struct.unpack('<qqIi', b[e:e + 24])) for pid, e in s.entry.items()}
        for pid, blob in replaced.items(): rows[pid][1] = put(blob); rows[pid][2] = len(blob)
        nxt = max(s.obj) + 1; ids = []
        for cls, blob in new:
            if isinstance(cls, tuple): t = cls[1]; assert 0 <= t < len(s.types) + len(types)
            else: assert cls in s.types, f'this level has no objects of type {cls}'; t = s.types.index(cls)
            rows[nxt] = [nxt, put(blob), len(blob), t]; ids.append(nxt); nxt += 1
        meta = bytearray(b[48:s.typecnt]) + struct.pack('<i', len(s.types) + len(types)) + b[s.typecnt + 4:s.cntpos] + b''.join(types)
        meta += struct.pack('<i', len(rows))
        for r in rows.values(): meta += b'\0' * (-len(meta) % 4) + struct.pack('<qqIi', *r)
        allsc = list(s.scripts) + list(scripts); meta += struct.pack('<i', len(allsc))
        for f, i in allsc: meta += struct.pack('<i', f); meta += b'\0' * (-len(meta) % 4) + struct.pack('<q', i)
        meta += struct.pack('<i', len(s.ext) + len(exts)) + b''.join(e[1] for e in s.ext) + b''.join(exts) + b[s.rpos:48 + ms]
        meta = bytes(meta); ndo = max(do, 48 + len(meta) + (-(48 + len(meta)) % 16))
        out = bytearray(b[:48]) + meta + b'\0' * (ndo - 48 - len(meta)) + data
        struct.pack_into('>IqQ', out, 20, len(meta), len(out), ndo)
        return Scene(bytes(out)), ids

    def subtree(s, tr):
        """Every object of the transform `tr` and everything below it: game objects, transforms and components."""
        out = []; todo = [tr]
        while todo:
            t = todo.pop(0); out.append(struct.unpack('<q', s.b[s.obj[t][0] + 4:s.obj[t][0] + 12])[0])
            out += [c for c in s.components(t) if c not in out]; todo += s.children(t)
        return list(dict.fromkeys(out))

    def go_name(s, go):
        o = s.obj[go][0]; k = struct.unpack('<i', s.b[o:o + 4])[0]; q = o + 4 + 12 * k + 4; n = struct.unpack('<i', s.b[q:q + 4])[0]
        return bytes(s.b[q + 4:q + 4 + n]).decode('utf8', 'replace')

    def find_go(s, name):
        """Transforms of the game objects with this name."""
        return [struct.unpack('<q', s.b[o + 8:o + 16])[0] for p, (o, c) in s.obj.items() if c == 1 and s.go_name(p) == name]

    def type_of(s, pid): return struct.unpack('<i', s.b[s.entry[pid] + 20:s.entry[pid] + 24])[0]

    def part_mesh(s, mp, subs, origin, rt, scale, name):
        """A model of its own made from parts of a combined model: points become rt * (p - origin) / scale,
        directions (normal, tangent) become rt * direction. rt = the turn of the object, backwards."""
        app = lambda v: [sum(rt[i][j] * v[j] for j in range(3)) for i in range(3)]
        b = s.b; m = s.mesh(mp); mo = s.obj[mp][0]; assert m['box'], 'mesh layout not supported'
        nl = struct.unpack('<i', b[mo:mo + 4])[0]; p = mo + 4 + nl + (-nl % 4) + 4 + 48 * m['k']; head = bytes(b[p:p + 44])
        assert head[40:44] == b'\0\0\0\0', 'only 16-bit index models are supported'
        ic = struct.unpack('<i', b[p + 44:p + 48])[0]; ib = p + 48; q = ib + ic; q += -q % 4
        vc, nc = struct.unpack('<Ii', b[q:q + 8]); chan = bytes(b[q + 8:q + 8 + 4 * nc]); ch = m['ch']
        assert all(c[0] == 0 for c in ch if c[3] & 15), 'vertex layout not supported'
        st = m['stride']; v0 = m['data']; tail = bytes(b[m['box'] + 24:mo + s.size[mp]]); pre = bytes(b[v0 + vc * st:m['box']])
        vout = bytearray(); iout = bytearray(); sub = bytearray(); lo = [1e9] * 3; hi = [-1e9] * 3
        for i in subs:
            fb, cnt, topo, bv, fv, n = struct.unpack('<6I', b[m['subs'] + 48 * i:m['subs'] + 48 * i + 24]); assert topo == 0 and bv == 0
            idx = struct.unpack(f'<{cnt}H', b[ib + fb:ib + fb + 2 * cnt]); assert min(idx) >= fv and max(idx) < fv + n
            base = len(vout) // st; slo = [1e9] * 3; shi = [-1e9] * 3
            for v in range(fv, fv + n):
                rec = bytearray(b[v0 + v * st:v0 + (v + 1) * st])
                w = [c / scale for c in app([c - origin[j] for j, c in enumerate(struct.unpack_from('<3f', rec, ch[0][1]))])]
                struct.pack_into('<3f', rec, ch[0][1], *w)
                for ci in (1, 2):
                    if ci < nc and ch[ci][3] & 15 >= 3:
                        fm = {0: '<3f', 1: '<3e'}.get(ch[ci][2]); assert fm, 'vertex layout not supported'
                        struct.pack_into(fm, rec, ch[ci][1], *app(struct.unpack_from(fm, rec, ch[ci][1])))
                vout += rec
                for j in range(3): slo[j] = min(slo[j], w[j]); shi[j] = max(shi[j], w[j])
            sub += struct.pack('<6I6f', len(iout), cnt, 0, 0, base, n, *[(slo[j] + shi[j]) / 2 for j in range(3)], *[(shi[j] - slo[j]) / 2 for j in range(3)])
            iout += struct.pack(f'<{cnt}H', *[base + (x - fv) for x in idx])
            lo = [min(lo[j], slo[j]) for j in range(3)]; hi = [max(hi[j], shi[j]) for j in range(3)]
        mesh = struct.pack('<i', len(name)) + name + b'\0' * (-len(name) % 4) + struct.pack('<i', len(subs)) + bytes(sub) + head
        mesh += struct.pack('<i', len(iout)) + bytes(iout) + b'\0' * (-len(iout) % 4)
        mesh += struct.pack('<Ii', len(vout) // st, nc) + chan + struct.pack('<i', len(vout)) + bytes(vout) + pre
        mesh += struct.pack('<6f', *[(lo[j] + hi[j]) / 2 for j in range(3)], *[(hi[j] - lo[j]) / 2 for j in range(3)]) + tail
        return mesh, len(vout) // st

    def add_gate(s, donor, dtr, to, deg):
        """Put a copy of the road blocker (gate) `dtr` of the scene `donor` into this scene at `to`, turned
        `deg` degrees. A gate is 45 objects that refer only to each other, to their parent, to one part
        of a combined model, and to other game files; all of that is renumbered for this level."""
        b = donor.b; S = donor.subtree(dtr); assert len(S) == 45, 'the gate looks different than expected'
        nxt = max(s.obj) + 1; new_id = {p: nxt + i for i, p in enumerate(S)}; mesh_id = nxt + len(S)
        # the other game files: the same file can have another number in this level, or be missing from its list
        names = [e[0] for e in s.ext]; exts = []
        def fmap(f):
            name, rawrec = donor.ext[f - 1]
            if name not in names: names.append(name); exts.append(rawrec)
            return names.index(name) + 1
        # script types this level does not have yet
        types = []; scripts = []; tmap = {}
        def tnum(p):
            c = donor.obj[p][1]
            if c != 114: assert c in s.types, f'this level has no objects of type {c}'; return s.types.index(c)
            si, sh, th = donor.tinfo[donor.type_of(p)]
            for i, (c2, (si2, sh2, th2)) in enumerate(zip(s.types, s.tinfo)):
                if c2 == 114 and sh2 == sh: return i
            if sh not in tmap:
                f, sid = donor.scripts[si]; scripts.append((fmap(f), sid))
                types.append(struct.pack('<iBh', 114, 0, len(s.scripts) + len(scripts) - 1) + sh + th); tmap[sh] = len(s.types) + len(types) - 1
            return tmap[sh]
        dparent = donor.tr(dtr)[3]; pm, pt = donor.matrix(dparent)
        assert all(abs(pm[i][j] - (i == j)) < 1e-6 for i in range(3) for j in range(3)) and max(map(abs, pt)) < 1e-6, 'gate parent is not at the origin'
        cand = s.find_go(donor.go_name(struct.unpack('<q', b[donor.obj[dparent][0] + 4:donor.obj[dparent][0] + 12])[0]))
        assert len(cand) == 1, 'this level has no (single) group for gates'
        father = cand[0]; fm_, ft = s.matrix(father)
        assert all(abs(fm_[i][j] - (i == j)) < 1e-6 for i in range(3) for j in range(3)) and max(map(abs, ft)) < 1e-6, 'gate group is not at the origin'
        XREF = {2314: (32, 44, 108), 987: (32,)}   # references to other files inside two of the scripts, by script id
        new = []; mesh = None
        for p in S:
            o, c = donor.obj[p]; n = donor.size[p]; blob = bytearray(b[o:o + n])
            for q in range(0, n - 11, 4):   # references to the gate's own objects
                f, i = struct.unpack('<iq', b[o + q:o + q + 12])
                if f == 0 and i in new_id: struct.pack_into('<q', blob, q + 4, new_id[i])
            def ext(q):
                f = struct.unpack('<i', blob[q:q + 4])[0]; assert 0 < f <= len(donor.ext), 'the gate looks different than expected'
                struct.pack_into('<i', blob, q, fmap(f))
            if c == 114:
                ext(16); sid = donor.scripts[donor.tinfo[donor.type_of(p)][0]][1]
                for q in XREF.get(sid, ()): ext(q)
            elif c == 23:
                k = struct.unpack('<i', blob[68:72])[0]; assert k == 1, 'renderer layout not supported'; ext(72)
                struct.pack_into('<HH4f', blob, 32, 0xFFFF, 0xFFFF, 1, 1, 0, 0)   # no baked light of the other level
                first, cnt = struct.unpack('<HH', blob[84:88])
                if cnt: struct.pack_into('<HH', blob, 84, 0, 0)                   # no longer part of a combined model
            elif c == 33:
                f, mp = struct.unpack('<iq', blob[12:24])
                if f: ext(12)
                else:   # the part inside the donor level's combined model becomes a model of its own
                    assert mesh is None and mp in donor.obj and donor.obj[mp][1] == 43, 'the gate looks different than expected'
                    go = struct.unpack('<q', b[o + 4:o + 12])[0]; gtr = struct.unpack('<q', b[donor.obj[go][0] + 8:donor.obj[go][0] + 16])[0]
                    wm, wt = donor.matrix(gtr); sc_ = math.sqrt(sum(wm[i][0] ** 2 for i in range(3)))
                    rt = [[wm[j][i] / sc_ for j in range(3)] for i in range(3)]   # the turn backwards = the turn matrix mirrored
                    assert sc_ > 0 and all(abs(sum(rt[i][k] * wm[k][j] for k in range(3)) - sc_ * (i == j)) < 1e-4 for i in range(3) for j in range(3)), 'gate model has an uneven size in its level'
                    parts = [x for x in donor.unit_parts(gtr, own_only=True)]; assert len(parts) == 1 and parts[0][0] == mp
                    mesh, pts = donor.part_mesh(mp, parts[0][1], wt, rt, sc_, b'Gate (added)'); struct.pack_into('<iq', blob, 12, 0, mesh_id)
            elif c == 64: ext(52)
            if p == S[1]:   # the gate's own transform: place, turn and parent
                assert struct.unpack('<q', b[o + 4:o + 12])[0] == S[0]; k = struct.unpack('<i', blob[52:56])[0]
                h = math.radians(deg % 360) / 2; qy = (0.0, math.sin(h), 0.0, math.cos(h)); x, y, z, w = 0.0, 0.0, 0.0, 1.0
                ax, ay, az, aw = qy; rot = (aw * x + ax * w + ay * z - az * y, aw * y - ax * z + ay * w + az * x, aw * z + ax * y - ay * x + az * w, aw * w - ax * x - ay * y - az * z)
                struct.pack_into('<4f3f', blob, 12, *rot, *to); struct.pack_into('<iq', blob, 56 + 12 * k, 0, father)
            new.append((('T', tnum(p)), bytes(blob)))
        assert mesh is not None, 'the gate has no model'
        new.append((43, mesh))
        fo = s.obj[father][0]; fk = struct.unpack('<i', s.b[fo + 52:fo + 56])[0]
        fnew = bytes(s.b[fo:fo + 52]) + struct.pack('<i', fk + 1) + bytes(s.b[fo + 56:fo + 56 + 12 * fk]) + struct.pack('<iq', 0, new_id[S[1]]) + bytes(s.b[fo + 56 + 12 * fk:fo + s.size[father]])
        out, ids = s.grown(new, {father: fnew}, types, scripts, exts)
        assert ids[:len(S)] == [new_id[p] for p in S] and ids[-1] == mesh_id
        return out, new_id[S[1]], dict(objects=len(new), types=len(types), files=[names[len(s.ext) + i] for i in range(len(exts))], points=pts)

    def unit_parts(s, root, own_only=False):
        """Merged model parts under a transform: {mesh id: (list of submesh numbers, renderer id)} per renderer."""
        b = s.b; todo = [root]; out = []
        while todo:
            t = todo.pop(); comps = s.components(t)
            if not own_only: todo += s.children(t)
            r = [c for c in comps if s.obj[c][1] == 23]; fl = [c for c in comps if s.obj[c][1] == 33]
            if not (r and fl): continue
            fid, mp = struct.unpack('<iq', b[s.obj[fl[0]][0] + 12:s.obj[fl[0]][0] + 24])
            if fid or mp not in s.obj or s.obj[mp][1] != 43: continue
            o = s.obj[r[0]][0] + 68; k = struct.unpack('<i', b[o:o + 4])[0]; assert 0 < k <= 32, 'renderer layout not supported'
            first, cnt = struct.unpack('<HH', b[o + 4 + 12 * k:o + 8 + 12 * k]); assert cnt == k, 'renderer layout not supported'
            out.append((mp, list(range(first, first + cnt)), r[0]))
        return out

    def add_tile(s, src, to, quarter):
        """Place a new road tile: a copy of the model of tile `src`, turned `quarter` quarter turns, at `to`.
        It becomes a new object with its own small model (only what is needed to show it)."""
        b = s.b; parts = s.unit_parts(src, own_only=True); assert len(parts) == 1, 'this tile has no model of its own'
        mp, subs, rend = parts[0]; m = s.mesh(mp); mo = s.obj[mp][0]; assert m['box'], 'mesh layout not supported'
        nl = struct.unpack('<i', b[mo:mo + 4])[0]; p = mo + 4 + nl + (-nl % 4) + 4 + 48 * m['k']; head = bytes(b[p:p + 44])
        assert head[40:44] == b'\0\0\0\0', 'only 16-bit index models are supported'
        ic = struct.unpack('<i', b[p + 44:p + 48])[0]; ib = p + 48; q = ib + ic; q += -q % 4
        vc, nc = struct.unpack('<Ii', b[q:q + 8]); chan = bytes(b[q + 8:q + 8 + 4 * nc]); ch = [struct.unpack('<4B', chan[4 * i:4 * i + 4]) for i in range(nc)]
        assert all(c[0] == 0 for c in ch if c[3] & 15), 'vertex layout not supported'
        st = m['stride']; v0 = m['pos'] - ch[0][1]; tail = bytes(b[v0 + vc * st + (-(vc * st) % 4) if False else m['box'] + 24:mo + s.size[mp]])
        pre = bytes(b[v0 + vc * st:m['box']])   # the (empty) packed section before the box
        src_pos = s.world(src); c, sn = [(1, 0), (0, 1), (-1, 0), (0, -1)][quarter % 4]
        def turn(x, y, z): return (x * c + z * sn, y, -x * sn + z * c)
        vout = bytearray(); iout = bytearray(); sub = bytearray(); lo = [1e9] * 3; hi = [-1e9] * 3
        for i in subs:
            fb, cnt, topo, bv, fv, n = struct.unpack('<6I', b[m['subs'] + 48 * i:m['subs'] + 48 * i + 24]); assert topo == 0 and bv == 0
            idx = struct.unpack(f'<{cnt}H', b[ib + fb:ib + fb + 2 * cnt]); assert min(idx) >= fv and max(idx) < fv + n
            base = len(vout) // st; slo = [1e9] * 3; shi = [-1e9] * 3
            for v in range(fv, fv + n):
                rec = bytearray(b[v0 + v * st:v0 + (v + 1) * st])
                x, y, z = struct.unpack_from('<3f', rec, ch[0][1]); x, y, z = turn(x - src_pos[0], y - src_pos[1], z - src_pos[2])
                struct.pack_into('<3f', rec, ch[0][1], x, y, z)
                for ci in (1, 2):   # normal and tangent turn with it
                    if ci < nc and ch[ci][3] & 15 >= 3:
                        fm = {0: '<3f', 1: '<3e'}.get(ch[ci][2]); assert fm, 'vertex layout not supported'
                        struct.pack_into(fm, rec, ch[ci][1], *turn(*struct.unpack_from(fm, rec, ch[ci][1])))
                vout += rec
                for j, w in enumerate((x, y, z)): slo[j] = min(slo[j], w); shi[j] = max(shi[j], w)
            sub += struct.pack('<6I6f', len(iout), cnt, 0, 0, base, n, *[(slo[j] + shi[j]) / 2 for j in range(3)], *[(shi[j] - slo[j]) / 2 for j in range(3)])
            iout += struct.pack(f'<{cnt}H', *[base + (x - fv) for x in idx])
            lo = [min(lo[j], slo[j]) for j in range(3)]; hi = [max(hi[j], shi[j]) for j in range(3)]
        name = b'Road tile (added)'
        mesh = struct.pack('<i', len(name)) + name + b'\0' * (-len(name) % 4) + struct.pack('<i', len(subs)) + bytes(sub) + head
        mesh += struct.pack('<i', len(iout)) + bytes(iout) + b'\0' * (-len(iout) % 4)
        mesh += struct.pack('<Ii', len(vout) // st, nc) + chan + struct.pack('<i', len(vout)) + bytes(vout) + pre
        mesh += struct.pack('<6f', *[(lo[j] + hi[j]) / 2 for j in range(3)], *[(hi[j] - lo[j]) / 2 for j in range(3)]) + tail
        nxt = max(s.obj) + 1; go, tr, mf, mr, me = nxt, nxt + 1, nxt + 2, nxt + 3, nxt + 4
        father = s.tr(src)[3]; assert father, 'tile has no parent'
        fm_, ft = s.matrix(father); assert all(abs(fm_[i][j] - (i == j)) < 1e-6 for i in range(3) for j in range(3)) and max(map(abs, ft)) < 1e-6, 'road root is not at the origin'
        pp = lambda pid: struct.pack('<iq', 0, pid)
        sgo = struct.unpack('<q', b[s.obj[src][0] + 4:s.obj[src][0] + 12])[0]; g = s.obj[sgo][0]; k = struct.unpack('<i', b[g:g + 4])[0]
        layer = bytes(b[g + 4 + 12 * k:g + 8 + 12 * k]); gname = b'Road (added)'
        gobj = struct.pack('<i', 3) + pp(tr) + pp(mf) + pp(mr) + layer + struct.pack('<i', len(gname)) + gname + b'\0' * (-len(gname) % 4) + b'\0\0\1'
        tobj = pp(go) + struct.pack('<4f3f3f', 0, 0, 0, 1, *to, 1, 1, 1) + struct.pack('<i', 0) + pp(father)
        fobj = pp(go) + pp(me)
        ro = s.obj[rend][0]; robj = bytearray(b[ro:ro + s.size[rend]]); k = len(subs)
        robj[0:12] = pp(go); struct.pack_into('<4f', robj, 36, 1, 1, 0, 0); struct.pack_into('<HH', robj, 72 + 12 * k, 0, 0)
        fo = s.obj[father][0]; fk = struct.unpack('<i', b[fo + 52:fo + 56])[0]
        fnew = bytes(b[fo:fo + 52]) + struct.pack('<i', fk + 1) + bytes(b[fo + 56:fo + 56 + 12 * fk]) + pp(tr) + bytes(b[fo + 56 + 12 * fk:fo + s.size[father]])
        new, ids = s.grown([(1, gobj), (4, tobj), (33, fobj), (23, bytes(robj)), (43, mesh)], {father: fnew})
        assert ids == [go, tr, mf, mr, me]
        return new, tr, len(vout) // st

    def remove_unit(s, root):
        """Make an object vanish: its merged model parts shrink to a single point (nothing is drawn)."""
        b = s.b; want = {}
        for mp, subs, _ in s.unit_parts(root): want.setdefault(mp, set()).update(subs)
        points = 0
        for mp, subs in want.items():
            m = s.mesh(mp)
            for i in subs:
                q = m['subs'] + 48 * i; fv, n = struct.unpack('<II', b[q + 16:q + 24]); c = bytes(b[q + 24:q + 36])
                for v in range(fv, fv + n): b[m['pos'] + v * m['stride']:m['pos'] + v * m['stride'] + 12] = c
                b[q + 36:q + 48] = struct.pack('<3f', 0, 0, 0); points += n
        return len(want), points

    def turn(s, pid, deg):
        """Turn a transform `deg` degrees around the vertical line through its own place (its children follow)."""
        def mul(a, b):
            ax, ay, az, aw = a; bx, by, bz, bw = b
            return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                    aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)
        pq = (0.0, 0.0, 0.0, 1.0); chain = []; p = s.tr(pid)[3]
        while p: chain.append(p); p = s.tr(p)[3]
        for p in reversed(chain): pq = mul(pq, s.tr(p)[0])
        h = math.radians(deg) / 2; qy = (0.0, math.sin(h), 0.0, math.cos(h)); inv = (-pq[0], -pq[1], -pq[2], pq[3])
        q = mul(mul(mul(inv, qy), pq), s.tr(pid)[0]); n = math.sqrt(sum(v * v for v in q))
        o = s.tr(pid)[4] - 16; s.b[o:o + 16] = struct.pack('<4f', *[v / n for v in q])

    def shift_scenery(s, root, d, deg=0, pivot=None):
        """Shift the points of every merged (static-batched) model part under transform `root` by d,
        after turning them `deg` degrees around the vertical line through `pivot`.
        Returns (parts, points). The caller moves and turns the transform itself."""
        co, sn = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        b = s.b; todo = [root]; want = {}; parts = 0
        while todo:
            t = todo.pop(); todo += s.children(t); comps = s.components(t)
            r = [c for c in comps if s.obj[c][1] == 23]; fl = [c for c in comps if s.obj[c][1] == 33]
            if not (r and fl): continue
            fid, mp = struct.unpack('<iq', b[s.obj[fl[0]][0] + 12:s.obj[fl[0]][0] + 24])
            if fid or mp not in s.obj or s.obj[mp][1] != 43: continue   # a model of its own: follows its transform
            o = s.obj[r[0]][0] + 68; k = struct.unpack('<i', b[o:o + 4])[0]; assert 0 < k <= 32, 'renderer layout not supported'
            first, cnt = struct.unpack('<HH', b[o + 4 + 12 * k:o + 8 + 12 * k]); assert cnt == k, 'renderer layout not supported'
            want.setdefault(mp, set()).update(range(first, first + cnt)); parts += 1
        points = 0
        for mp, subs in want.items():
            m = s.mesh(mp); assert max(subs) < m['k']
            rng = lambda i: struct.unpack('<II', b[m['subs'] + 48 * i + 16:m['subs'] + 48 * i + 24])   # first vertex, count
            mine = set()
            for i in subs: fv, n = rng(i); assert fv + n <= m['vc']; mine.update(range(fv, fv + n))
            for i in range(m['k']):
                if i not in subs:
                    fv, n = rng(i)
                    assert not (n and (fv in mine or fv + n - 1 in mine)), 'this object shares points with another object'
            vecs = []   # normal and tangent turn with the points
            if deg:
                for ci in (1, 2):
                    if ci < len(m['ch']) and m['ch'][ci][0] == 0 and m['ch'][ci][3] & 15 >= 3:
                        fm = {0: '<3f', 1: '<3e'}.get(m['ch'][ci][2]); assert fm, 'vertex layout not supported'
                        vecs.append((m['data'] + m['ch'][ci][1], fm))
            for v in mine:
                q = m['pos'] + v * m['stride']; x, y, z = struct.unpack('<3f', b[q:q + 12])
                if deg:
                    x, z = x - pivot[0], z - pivot[2]; x, z = x * co + z * sn + pivot[0], -x * sn + z * co + pivot[2]
                    for base, fm in vecs:
                        q2 = base + v * m['stride']; nx, ny, nz = struct.unpack_from(fm, b, q2)
                        struct.pack_into(fm, b, q2, nx * co + nz * sn, ny, -nx * sn + nz * co)
                b[q:q + 12] = struct.pack('<3f', x + d[0], y + d[1], z + d[2])
            lo = [1e9] * 3; hi = [-1e9] * 3
            for i in range(m['k']):
                q = m['subs'] + 48 * i + 24; c = list(struct.unpack('<6f', b[q:q + 24]))
                if i in subs and deg:   # a turned part gets a new box from its points
                    fv, n = rng(i)
                    if n:
                        P = [struct.unpack('<3f', b[m['pos'] + v * m['stride']:m['pos'] + v * m['stride'] + 12]) for v in range(fv, fv + n)]
                        a0 = [min(p[j] for p in P) for j in range(3)]; a1 = [max(p[j] for p in P) for j in range(3)]
                        c = [(a0[j] + a1[j]) / 2 for j in range(3)] + [(a1[j] - a0[j]) / 2 for j in range(3)]; b[q:q + 24] = struct.pack('<6f', *c)
                elif i in subs: c[:3] = [c[j] + d[j] for j in range(3)]; b[q:q + 24] = struct.pack('<6f', *c)
                lo = [min(lo[j], c[j] - c[3 + j]) for j in range(3)]; hi = [max(hi[j], c[j] + c[3 + j]) for j in range(3)]
            if m['box']:   # the whole model's box must still hold everything
                b[m['box']:m['box'] + 24] = struct.pack('<6f', *[(lo[j] + hi[j]) / 2 for j in range(3)], *[(hi[j] - lo[j]) / 2 for j in range(3)])
            points += len(mine)
        return parts, points

    def move(s, pid, to):
        m, t = s.matrix(s.tr(pid)[3]); d = [to[i] - t[i] for i in range(3)]
        (a, b, c), (d0, e, f), (g, h, i) = m
        det = a * (e * i - f * h) - b * (d0 * i - f * g) + c * (d0 * h - e * g)
        assert abs(det) > 1e-9, 'parent has zero scale'
        inv = [[e * i - f * h, c * h - b * i, b * f - c * e], [f * g - d0 * i, a * i - c * g, c * d0 - a * f],
               [d0 * h - e * g, b * g - a * h, a * e - b * d0]]
        local = [sum(inv[r][k] * d[k] for k in range(3)) / det for r in range(3)]
        o = s.tr(pid)[4]; s.b[o:o + 12] = struct.pack('<3f', *local)


def rebuild(src, out, repl, align=4096, progress=None):
    """Copy the zip src to out with the entries in repl {name: bytes} replaced.
    Everything after a replaced entry shifts by a multiple of `align`, so uncompressed entries keep their alignment."""
    with zipfile.ZipFile(src) as z:
        infos = {i.filename: i for i in z.infolist()}; cd = z.start_dir
        assert all(i.flag_bits & 8 == 0 for i in infos.values())
    with open(src, 'rb') as r, open(out, 'wb') as w:
        r.seek(cd); tail = bytearray(r.read()); e = tail.rindex(b'PK\5\6')
        def copy(a, b):
            r.seek(a)
            while a < b:
                d = r.read(min(8 << 20, b - a)); w.write(d); a += len(d)
                if progress: progress.add(len(d))
        pos = 0; shifts = []; new = {}
        for name in sorted(repl, key=lambda n: infos[n].header_offset):
            i = infos[name]; data = repl[name]; copy(pos, i.header_offset)
            r.seek(i.header_offset); h = bytearray(r.read(30)); assert h[:4] == b'PK\3\4'
            nl, xl = struct.unpack('<HH', h[26:30]); nx = r.read(nl + xl)
            if i.compress_type == 8:
                c = zlib.compressobj(9, 8, -15, 9); comp = c.compress(data) + c.flush()
            else:
                comp = data
            grow = len(comp) - i.compress_size; pad = (-grow) % align
            if 0 < pad < 4: pad += align
            extra = nx[nl:] + (struct.pack('<HH', 0xD935, pad - 4) + b'\0' * (pad - 4) if pad else b'')
            assert len(extra) < 65536
            crc = zlib.crc32(data)
            h[14:26] = struct.pack('<III', crc, len(comp), len(data)); h[28:30] = struct.pack('<H', len(extra))
            w.write(h + nx[:nl] + extra + comp); shifts.append((i.header_offset, grow + pad))
            if progress: progress.add(i.compress_size)
            new[name] = (crc, len(comp), len(data)); pos = i.header_offset + 30 + nl + xl + i.compress_size
        copy(pos, cd); newcd = w.tell(); assert newcd + len(tail) < 2 ** 32 - 1, 'result would pass 4 GB'
        p = 0
        while tail[p:p + 4] == b'PK\1\2':
            n, x, k = struct.unpack('<HHH', tail[p + 28:p + 34]); nm = tail[p + 46:p + 46 + n].decode()
            off = struct.unpack('<I', tail[p + 42:p + 46])[0]
            tail[p + 42:p + 46] = struct.pack('<I', off + sum(d for o, d in shifts if o < off))
            if nm in new: tail[p + 16:p + 28] = struct.pack('<III', *new[nm])
            p += 46 + n + x + k
        assert p == e; tail[e + 16:e + 20] = struct.pack('<I', newcd); w.write(tail)


def pack(data):
    c = zlib.compressobj(9, 8, -15, 9); return c.compress(data) + c.flush()


def pack_best(data):
    best = None
    for level in (9, 6):
        for mem in (9, 8):
            for strategy in (0, 1):
                c = zlib.compressobj(level, 8, -15, mem, strategy); d = c.compress(data) + c.flush()
                if best is None or len(d) < len(best): best = d
    return best


def zip_without_extras(raw, inner):
    """Write the zip again without the per-entry timestamp fields (about 70 bytes per entry), which nothing reads.
    Unchanged entries keep their packed bytes; entries in `inner` get the new content."""
    out = bytearray(); central = bytearray(); src = zipfile.ZipFile(io.BytesIO(raw)); n = 0
    for i in src.infolist():
        assert i.flag_bits & 8 == 0 and i.compress_type == 8
        nl, xl = struct.unpack('<HH', raw[i.header_offset + 26:i.header_offset + 30]); name = raw[i.header_offset + 30:i.header_offset + 30 + nl]
        if i.filename in inner:
            data = inner[i.filename]; comp = pack_best(data); crc = zlib.crc32(data); size = len(data)
        else:
            a = i.header_offset + 30 + nl + xl; comp = raw[a:a + i.compress_size]; crc = i.CRC; size = i.file_size
        head = bytearray(raw[i.header_offset:i.header_offset + 30])
        head[14:26] = struct.pack('<III', crc, len(comp), size); head[28:30] = b'\0\0'
        t = (i.date_time[0] - 1980) << 25 | i.date_time[1] << 21 | i.date_time[2] << 16 | i.date_time[3] << 11 | i.date_time[4] << 5 | i.date_time[5] // 2
        central += struct.pack('<4sHHHHIIIIHHHHHII', b'PK\1\2', i.create_version | i.create_system << 8, i.extract_version, i.flag_bits, 8,
                               t & 0xFFFFFFFF, crc, len(comp), size, len(name), 0, 0, 0, i.internal_attr, i.external_attr, len(out)) + name
        central[-len(name) - 46 + 12:-len(name) - 46 + 16] = head[10:14]   # same time and date words as the local header
        out += head + name + comp; n += 1
    cd = len(out); out += central + struct.pack('<4sHHHHIIH', b'PK\5\6', 0, 0, n, n, len(central), cd, 0)
    return out


def paint_area(e, j, spec, what):
    """Open or close cells of one grid of the route file (e = its graphN_extra.binary, changed in place).
    Per cell: 22 bytes (penalty, flags with bit 0 = open, position, grid flags: bits 0-7 = links to the eight
    neighbours, bit 8 = open before the safety margin was applied). Returns (opened, closed)."""
    cnt = struct.unpack_from('<i', e, 0)[0]; w = round(j['unclampedSize']['x'] / j['nodeSize']); d = cnt // w
    assert w * d == cnt and len(e) == 4 + 34 * cnt, f'{what}: grid layout not as expected'
    if (w, d) != (spec.get('w'), spec.get('d')): sys.exit(f"{what}: the grid is {w}x{d} cells, the changes file expects {spec.get('w')}x{spec.get('d')}. Nothing was built.")
    walk = bytearray(e[8 + 22 * i] & 1 for i in range(cnt)); changed = set()
    for key, v in (('open', 1), ('close', 0)):
        for i in spec.get(key, []):
            assert isinstance(i, int) and 0 <= i < cnt, f'{what}: cell {i} does not exist'
            if walk[i] != v: walk[i] = v; changed.add(i)
    offs = [(0, -1), (1, 0), (0, 1), (-1, 0), (1, -1), (1, 1), (-1, 1), (-1, -1)]; cut = bool(j.get('cutCorners'))
    W = lambda x, y: 0 <= x < w and 0 <= y < d and walk[y * w + x]
    C = lambda x, y: 0 <= x < w and 0 <= y < d and (y * w + x) in changed
    todo = set()
    for i in changed:
        x, y = i % w, i // w; e[8 + 22 * i] = e[8 + 22 * i] & 0xFE | walk[i]
        g = struct.unpack_from('<H', e, 24 + 22 * i)[0]; struct.pack_into('<H', e, 24 + 22 * i, g & ~0x100 | walk[i] << 8)
        todo.update((y + b) * w + x + a for a in (-1, 0, 1) for b in (-1, 0, 1) if 0 <= x + a < w and 0 <= y + b < d)
    for i in todo:   # links to neighbours: only those that involve a changed cell are recalculated
        x, y = i % w, i // w; g = struct.unpack_from('<H', e, 24 + 22 * i)[0]
        for k, (dx, dy) in enumerate(offs):
            if not (i in changed or C(x + dx, y + dy) or (k > 3 and (C(x + dx, y) or C(x, y + dy)))): continue
            if not walk[i]: on = 0
            elif k < 4: on = W(x + dx, y + dy)
            else:
                a, b = W(x + dx, y), W(x, y + dy); on = W(x + dx, y + dy) and ((a or b) if cut else (a and b))
            g = g | 1 << k if on else g & ~(1 << k)
        struct.pack_into('<H', e, 24 + 22 * i, g)
    return sum(walk[i] for i in changed), sum(not walk[i] for i in changed)


def move_route_points(z, names, lv, route, moves, repl, workdir, areas=None, points=None):
    """Rewrite the level's pre-calculated route file (a zip inside a TextAsset) for moved route points.
    The game takes enemy routes from this file, not from the route points in the level file."""
    assert re.fullmatch(r'sharedassets\d+\.assets', route['file']), route['file']
    base = 'assets/bin/Data/' + route['file']; split = base not in names; SZ = 1 << 20

    def rd(a, k):
        if not split: return z.read(base)[a:a + k]
        out = b''
        while k > 0:
            c = z.read(f'{base}.split{a >> 20}')[a & (SZ - 1):(a & (SZ - 1)) + k]; assert c
            out += c; a += len(c); k -= len(c)
        return out
    meta = struct.unpack('>I', rd(0, 48)[20:24])[0]; sa = Scene(rd(0, meta + 64))
    o, cls = sa.obj[route['pathId']]; assert cls == 49, 'route file object is not a TextAsset'
    t = rd(o, sa.size[route['pathId']]); l0 = struct.unpack('<i', t[:4])[0]
    assert t[4:4 + l0].decode().lower() == f'level_{lv}_graphcache', t[4:4 + l0]
    p = 4 + l0 + (-l0 % 4); n = struct.unpack('<i', t[p:p + 4])[0]; start = o + p + 4
    cache = t[p + 4:p + 4 + n]; assert cache[:4] == b'PK\3\4'
    cz = zipfile.ZipFile(io.BytesIO(cache))
    e = bytearray(cz.read('graph0_extra.binary')); r = bytearray(cz.read('graph0_references.binary'))
    gr = cz.read('graph_references.binary'); ids = struct.unpack(f'<{(len(gr) - 4) // 4}i', gr[4:])
    id2 = {v: i for i, v in enumerate(ids)}; cnt = struct.unpack('<i', e[:4])[0]; assert len(e) == 4 + 24 * cnt
    P = [list(struct.unpack_from('<3i', e, 16 + 24 * i)) for i in range(cnt)]; moved = set()
    for c in moves:
        i = c['ni']; was = [round(v * 1000) for v in c['from']]
        if max(abs(a - b) for a, b in zip(was, P[i])) > 5:
            sys.exit(f"Level {lv}: route point {i} is at {[v / 1000 for v in P[i]]} in the route file, "
                     f"not at {c['from']} as the changes file expects. Nothing was built.")
        P[i] = [round(v * 1000) for v in c['to']]; moved.add(i)
    # links as they are in the file
    q = 0; L = [{} for _ in range(cnt)]   # ordered, so untouched points keep their bytes
    for i in range(cnt):
        k = struct.unpack_from('<i', r, q)[0]; q += 4
        for _ in range(max(k, 0)):
            j = id2[struct.unpack_from('<i', r, q)[0]]; assert j < cnt; L[i][j] = 1; q += 9
    assert q == len(r)
    points = points or {}; dele = set(points.get('del', [])); add = [[round(v * 1000) for v in p] for p in points.get('add', [])]
    assert all(isinstance(i, int) and 0 <= i < cnt for i in dele), 'a deleted route point does not exist'
    assert not (dele & moved), 'a route point is both moved and deleted'
    if points.get('count', cnt) != cnt: sys.exit(f"Level {lv}: the route file has {cnt} points, the changes file expects {points['count']}. Nothing was built.")
    P += add; L += [{} for _ in add]; touched = moved | set(range(cnt, len(P))); MAXD = 250   # mm: the game's own rule
    for i in dele:
        for j in L[i]: L[j].pop(i, None)
        L[i] = {}
    relinked = 0
    for i in touched:   # every pair with a touched point: linked when within 25 cm, as the game made them
        for j in range(len(P)):
            if j == i or j in dele: continue
            near = math.dist(P[i], P[j]) <= MAXD
            if near != (j in L[i]): relinked += 1
            if near: L[i][j] = 1; L[j][i] = 1
            else: L[i].pop(j, None); L[j].pop(i, None)
    keep = [i for i in range(len(P)) if i not in dele]; newid = max(ids) + 1
    nid = {i: (ids[i] if i < cnt else newid + i - cnt) for i in keep}
    e = bytearray(struct.pack('<i', len(keep))); r = bytearray(); nlinks = 0
    for i in keep:
        e += struct.pack('<iII3i', 0, 0, 1, *P[i]); r += struct.pack('<i', len(L[i]))
        for j in L[i]: r += struct.pack('<iIB', nid[j], round(math.dist(P[i], P[j])), 63); nlinks += 1
    inner = {'graph0_extra.binary': bytes(e), 'graph0_references.binary': bytes(r)} if moves or dele or add else {}
    if dele or add:
        hdr = struct.unpack('<i', gr[:4])[0]; assert hdr == max(ids), 'route file numbering not as expected'
        allid = [nid[i] for i in keep] + list(ids[cnt:])
        inner['graph_references.binary'] = struct.pack(f'<{len(allid) + 1}i', max(allid), *allid)
    costs = nlinks
    painted = []
    if areas:
        graphs = {json.loads(cz.read(f'graph{g}.json')).get('name'): g for g in range(1, 8) if f'graph{g}.json' in cz.namelist()}
        for nm, spec in areas.items():
            if nm not in graphs: sys.exit(f"Level {lv}: the route file has no area called '{nm}'. Nothing was built.")
            g = graphs[nm]; ex = bytearray(cz.read(f'graph{g}_extra.binary'))
            op, cl = paint_area(ex, json.loads(cz.read(f'graph{g}.json')), spec, f'Level {lv}, {nm} area')
            if op or cl: inner[f'graph{g}_extra.binary'] = bytes(ex); painted.append(f'{nm} area: {op} cells opened, {cl} closed')
    if not inner: return None
    wanted = dict(inner)
    # two short-lived work files, in the system's temporary folder: a network folder can lose sight of a fresh file
    tmpd = tempfile.mkdtemp(prefix='ig2_route_'); old = os.path.join(tmpd, 'route_old.zip'); new = os.path.join(tmpd, 'route_new.zip')
    with open(old, 'wb') as f: f.write(cache)
    for attempt in (0, 1, 2):
        if attempt == 1:   # win back space: repack unchanged parts that pack tighter than the original
            for i in cz.infolist():
                if i.filename not in inner:
                    d = cz.read(i)
                    if len(pack(d)) < i.compress_size: inner[i.filename] = d
        if attempt < 2:
            rebuild(old, new, inner, align=1)
            with open(new, 'rb') as f: out = bytearray(f.read())
        else:              # still too large: also drop the timestamp fields
            out = zip_without_extras(cache, inner)
        gap = len(cache) - len(out)
        if gap >= 0: break
    shutil.rmtree(tmpd, ignore_errors=True)
    grow = 0
    if gap < 0:   # it does not fit in its place: the route file gets longer (in steps of 16 bytes) and grow_route makes room
        grow = -(gap // 16) * 16; gap += grow   # the smallest form (the last attempt) is used, so it grows as little as possible
    eo = out.rindex(b'PK\5\6'); assert eo + 22 == len(out) and 0 <= gap < 65536
    struct.pack_into('<H', out, eo + 20, gap); out += b'\0' * gap   # zip comment as padding: same length as before, or a multiple of 16 longer
    chk = zipfile.ZipFile(io.BytesIO(bytes(out))); assert chk.testzip() is None and chk.namelist() == cz.namelist()
    for nm in cz.namelist(): assert chk.read(nm) == (wanted[nm] if nm in wanted else cz.read(nm)), nm
    what = '; '.join(([f'{len(moved)} route points moved, {len(add)} added, {len(dele)} deleted, {relinked} links changed, {nlinks // 2} links in total'] if moves or dele or add else []) + painted)
    if grow:
        print(f"level {lv:2}: route file rewritten: {what}; it does not fit in its place and grows by {grow} bytes (a grown route file is not proven on the headset)")
        return {'lv': lv, 'base': base, 'split': split, 'pid': route['pathId'], 'start': start, 'n': n, 'text': bytes(out)}
    a = start
    while a < start + n:   # write back into the 1 MB pieces it lies in
        nm = f'{base}.split{a >> 20}' if split else base; piece = bytearray(repl.get(nm) or z.read(nm))
        lo = a & (SZ - 1) if split else a; k = min(len(piece) - lo, start + n - a)
        piece[lo:lo + k] = out[a - start:a - start + k]; repl[nm] = bytes(piece); a += k
    print(f"level {lv:2}: route file rewritten: " + '; '.join(([f'{len(moved)} route points moved, {len(add)} added, {len(dele)} deleted, {relinked} links changed, {nlinks // 2} links in total'] if moves or dele or add else []) + painted)
          + ('' if attempt < 2 else ' (timestamps dropped to make room)') + f', {gap} bytes to spare')
    return None

def grow_route(z, names, repl, job):
    """Put a longer route file into its game file (sharedassetsN.assets). The text gets longer in its own place, every
    object behind it moves up by the same number of bytes and the table of objects is corrected. Runs after the floor
    and the light were painted, because those write at the places of the original file. The file must still fit in
    its 1 MB pieces."""
    lv, base, pid, text, start, n = job['lv'], job['base'], job['pid'], job['text'], job['start'], job['n']; SZ = 1 << 20
    parts = [f'{base}.split{k}' for k in range(sum(x.startswith(base + '.split') for x in names))] if job['split'] else [base]
    whole = bytearray(b''.join(repl.get(p) or z.read(p) for p in parts))
    ms, fs, do = struct.unpack('>IqQ', whole[20:40]); assert fs == len(whole), 'file size does not match its header'
    sa = Scene(bytes(whole[:48 + ms + 64])); o, cls = sa.obj[pid]; sz = sa.size[pid]; D = len(text) - n
    assert cls == 49 and o < start < o + sz and struct.unpack_from('<i', whole, start - 4)[0] == n, 'route file not where expected'
    assert D > 0 and D % 16 == 0 and all(e + 24 <= start for e in sa.entry.values())
    room = len(parts) * SZ - len(whole) if job['split'] else D
    if D > room: sys.exit(f"Level {lv}: the route file must grow by {D} bytes, but its game file has room for only {room}. Make the road shorter. Nothing was built.")
    new = whole[:start - 4] + struct.pack('<i', n + D) + text + whole[start + n:]
    for q, (off, c) in sa.obj.items():
        if off > o: e = sa.entry[q] + 8; struct.pack_into('<q', new, e, struct.unpack_from('<q', new, e)[0] + D)
    struct.pack_into('<I', new, sa.entry[pid] + 16, sz + D); struct.pack_into('>q', new, 24, fs + D)
    sb = Scene(bytes(new[:48 + ms + 64])); assert list(sb.obj) == list(sa.obj) and len(new) == fs + D   # read back: every object unchanged, at its new place
    mo, mn = memoryview(whole), memoryview(new)
    for q, (off, c) in sa.obj.items():
        o2, c2 = sb.obj[q]; assert c2 == c and o2 == off + (D if off > o else 0) and o2 + sb.size[q] <= len(new)
        if q != pid: assert sb.size[q] == sa.size[q] and mn[o2:o2 + sb.size[q]] == mo[off:off + sa.size[q]], f'object {q} changed'
    t = bytes(mn[o:o + sz + D]); l0 = struct.unpack('<i', t[:4])[0]; p = 4 + l0 + (-l0 % 4)
    assert t[:p] == bytes(mo[o:o + p]) and struct.unpack('<i', t[p:p + 4])[0] == n + D and t[p + 4:p + 4 + n + D] == text and len(t) - (p + 4 + n + D) < 4
    mo.release(); mn.release()
    for i, nm in enumerate(parts):
        d = bytes(new[i * SZ:(i + 1) * SZ] if i < len(parts) - 1 else new[i * SZ:]) if job['split'] else bytes(new)
        if job['split'] and i < len(parts) - 1: assert len(d) == SZ
        if d != z.read(nm): repl[nm] = d
        else: repl.pop(nm, None)
    print(f"level {lv:2}: {os.path.basename(base)} is {D} bytes longer now; {sum(off > o for off, c in sa.obj.values())} objects behind the route file moved up, {room - D} bytes of room left")


def paint_floor(z, names, lv, fl, repl):
    """Paint the ground of a level. The terrain has a paint map (1024 x 1024 points, four values per point) that says
    how much of each of its four ground materials shows there. A painted cell (2 x 2 points) gets one material fully,
    or the mix the editor's soft brush worked out for it.
    The smaller copies of the map, which the game uses at a distance, are redone for the painted cells only."""
    assert re.fullmatch(r'sharedassets\d+\.assets', fl['file']), fl['file']
    base = 'assets/bin/Data/' + fl['file']; split = base not in names; SZ = 1 << 20

    def rd(a, k):
        if not split: return z.read(base)[a:a + k]
        out = []
        while k > 0:
            c = z.read(f'{base}.split{a >> 20}')[a & (SZ - 1):(a & (SZ - 1)) + k]; assert c
            out.append(c); a += len(c); k -= len(c)
        return b''.join(out)
    meta = struct.unpack('>I', rd(0, 48)[20:24])[0]; sa = Scene(rd(0, meta + 64))
    o, cls = sa.obj[fl['pathId']]; assert cls == 28, 'floor paint map is not a texture'
    size = sa.size[fl['pathId']]; head = rd(o, 512); l0 = struct.unpack('<i', head[:4])[0]
    name = head[4:4 + l0].decode(); assert name.lower() == f'terrain_lvl_{lv} splatmap', name
    p = 4 + l0 + (-l0 % 4); w, h, isz, _, fmt, mips = struct.unpack('<6i', head[p + 4:p + 28])
    R = 512; assert (w, h, fmt) == (2 * R, 2 * R, 4) and fl.get('res') == R, 'unexpected paint map format'
    i = head.find(struct.pack('<I', isz), p + 28); assert i > 0 and size - (i + 4 + isz) == 16
    offs = []; a = 0
    for m in range(mips): offs.append(a); a += max(1, w >> m) * max(1, h >> m) * 4
    assert a == isz
    start = o + i + 4; px = bytearray(rd(start, isz)); cells = set()
    one = [bytes(255 if c == k else 0 for c in range(4)) for k in range(4)]
    for s0, cnt, k in fl['runs']:
        assert s0 >= 0 and cnt > 0 and s0 + cnt <= R * R, 'floor paint outside the map'
        if isinstance(k, str):      # blended cells (soft brush edge): four weights per cell, as 8 hex digits
            wb = bytes.fromhex(k); assert len(wb) == 4 * cnt, 'bad blended floor cells'
            for j in range(cnt):
                y, x = divmod(s0 + j, R)
                for dy in (0, 1):
                    a = ((2 * y + dy) * w + 2 * x) * 4; px[a:a + 8] = wb[4 * j:4 * j + 4] * 2
            cells.update(range(s0, s0 + cnt)); continue
        assert isinstance(k, int) and 0 <= k < 4, 'bad floor material'
        while cnt:
            y, x = divmod(s0, R); n = min(cnt, R - x)
            for dy in (0, 1):
                a = ((2 * y + dy) * w + 2 * x) * 4; px[a:a + 8 * n] = one[k] * (2 * n)
            cells.update(range(s0, s0 + n)); s0 += n; cnt -= n
    cur = {(c % R, c // R) for c in cells}
    for m in range(1, mips):
        wm = max(1, w >> m); wu = max(1, w >> (m - 1)); up = offs[m - 1]; here = offs[m]
        for x, y in cur:
            a = up + (2 * y * wu + 2 * x) * 4; b = a + wu * 4; d = here + (y * wm + x) * 4
            for c in range(4): px[d + c] = (px[a + c] + px[a + 4 + c] + px[b + c] + px[b + 4 + c] + 2) >> 2
        cur = {(x >> 1, y >> 1) for x, y in cur}
    a = start
    while a < start + isz:   # write back into the 1 MB pieces it lies in
        nm = f'{base}.split{a >> 20}' if split else base; piece = bytearray(repl.get(nm) or z.read(nm))
        lo = a & (SZ - 1) if split else a; k = min(len(piece) - lo, start + isz - a)
        if piece[lo:lo + k] != px[a - start:a - start + k]: piece[lo:lo + k] = px[a - start:a - start + k]; repl[nm] = bytes(piece)
        a += k
    print(f"level {lv:2}: floor painted: {len(cells)} cells, {100 * len(cells) / R / R:.1f}% of the ground")
    return len(cells)


def paint_light(z, names, lv, li, repl):
    """Change the baked light of a level's floor (its shadows, highlights and coloured glows). The light is a picture of
    2048 x 2048 points in blocks of 6 x 6 (ASTC); the floor uses a square part of it. The editor works on 512 x 512 cells
    over that part and saves the new colour of each changed cell. Here the difference with the old colour of the cell is
    spread smoothly over the points, and only the blocks that change are written again. The file keeps its size."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import astc
    assert re.fullmatch(r'sharedassets\d+\.assets', li['file']), li['file']
    base = 'assets/bin/Data/' + li['file']; split = base not in names; SZ = 1 << 20

    def rd(a, k):
        if not split: return z.read(base)[a:a + k]
        out = []
        while k > 0:
            c = z.read(f'{base}.split{a >> 20}')[a & (SZ - 1):(a & (SZ - 1)) + k]; assert c
            out.append(c); a += len(c); k -= len(c)
        return b''.join(out)
    meta = struct.unpack('>I', rd(0, 48)[20:24])[0]; sa = Scene(rd(0, meta + 64))
    o, cls = sa.obj[li['pathId']]; assert cls == 28, 'floor light is not a picture'
    size = sa.size[li['pathId']]; head = rd(o, 512); l0 = struct.unpack('<i', head[:4])[0]
    name = head[4:4 + l0].decode(); assert name.lower() == f'level_{lv}_lm0_final', name
    p = 4 + l0 + (-l0 % 4); w, h, isz, _, fmt, mips = struct.unpack('<6i', head[p + 4:p + 28])
    R = 512; BS = 6; nx = -(-w // BS); ny = -(-h // BS)
    offs = []; a = 0
    for m in range(mips): offs.append(a); a += (-(-max(1, w >> m) // BS)) * (-(-max(1, h >> m) // BS)) * 16
    assert (w, h, fmt) == (2048, 2048, 50) and 1 <= mips <= 12 and isz == a and li.get('res') == R, 'unexpected light picture format'
    i = head.find(struct.pack('<I', isz), p + 28); assert i > 0 and size - (i + 4 + isz) == 16
    sx, sy, ox, oy = [float(v) for v in li['part']]; assert 0 < sx <= 1.001 and 0 < sy <= 1.001 and -.001 <= ox < 1 and -.001 <= oy < 1, 'bad floor part'
    x0 = ox * w; y0 = oy * h; fx = sx * w / R; fy = sy * h / R
    start = o + i + 4; data = bytearray(rd(start, isz)); cache = {}

    def blk(bx, by):
        if (bx, by) not in cache: a = (by * nx + bx) * 16; cache[(bx, by)] = astc.block(bytes(data[a:a + 16]), BS, BS)
        return cache[(bx, by)]
    delta = {}
    for s0, cnt, hx in li['runs']:
        assert s0 >= 0 and cnt > 0 and s0 + cnt <= R * R, 'light edit outside the floor'
        nb = bytes.fromhex(hx); assert len(nb) == 3 * cnt, 'bad light cells'
        for j in range(cnt):
            cy, cx = divmod(s0 + j, R); X = min(w - 1, int(x0 + (cx + .5) * fx)); Y = min(h - 1, int(y0 + (cy + .5) * fy))
            old = blk(X // BS, Y // BS)[(Y % BS) * BS + X % BS]; d = tuple(nb[3 * j + c] - old[c] for c in range(3))
            if any(d): delta[(cx, cy)] = d
    todo = set()
    for cx, cy in delta:      # the points a cell reaches: up to one cell away on each side
        for by in range(max(0, int(y0 + (cy - .5) * fy - .5) // BS), min(ny - 1, int(y0 + (cy + 1.5) * fy + .5) // BS) + 1):
            for bx in range(max(0, int(x0 + (cx - .5) * fx - .5) // BS), min(nx - 1, int(x0 + (cx + 1.5) * fx + .5) // BS) + 1): todo.add((bx, by))
    changed = 0; Z = (0, 0, 0); get = delta.get; chg = {}
    for n, (bx, by) in enumerate(sorted(todo)):
        px = blk(bx, by); new = []; dif = False
        for yy in range(BS):
            v = (by * BS + yy + .5 - y0) / fy - .5; cy = int(v // 1); tv = v - cy
            for xx in range(BS):
                u = (bx * BS + xx + .5 - x0) / fx - .5; cx = int(u // 1); tu = u - cx
                a = get((cx, cy), Z); b = get((cx + 1, cy), Z); c = get((cx, cy + 1), Z); d = get((cx + 1, cy + 1), Z)
                pp = px[yy * BS + xx]
                if a is Z and b is Z and c is Z and d is Z: new.append(pp[:3]); continue
                q = tuple(min(255, max(0, int(round(pp[k] + (a[k] * (1 - tu) + b[k] * tu) * (1 - tv) + (c[k] * (1 - tu) + d[k] * tu) * tv)))) for k in range(3))
                dif = dif or q != pp[:3]; new.append(q)
        if dif:
            a = (by * nx + bx) * 16; data[a:a + 16] = astc.encode_block(new); changed += 1; chg[(bx, by)] = (px, new)
        if n % 500 == 499: print(f"\rlevel {lv:2}: floor light: block {n + 1} of {len(todo)}", end='', flush=True)
    if len(todo) >= 500: print('\r' + ' ' * 60 + '\r', end='')
    for m in range(1, mips):   # smaller copies (only some levels have them): each point moves by the average change of the four points above it
        wm = max(1, w >> m); hm = max(1, h >> m); nxm = -(-wm // BS); up = chg; chg = {}
        for bx, by in sorted({((ux * BS + i) // 2 // BS, (uy * BS + j) // 2 // BS) for ux, uy in up for i in (0, BS - 1) for j in (0, BS - 1)}):
            if bx * BS >= wm or by * BS >= hm: continue
            a = offs[m] + (by * nxm + bx) * 16; px = astc.block(bytes(data[a:a + 16]), BS, BS); new = []; dif = False
            for yy in range(BS):
                for xx in range(BS):
                    acc = [0, 0, 0]
                    for sy_ in (0, 1):
                        for sx_ in (0, 1):
                            X = 2 * (bx * BS + xx) + sx_; Y = 2 * (by * BS + yy) + sy_; u = up.get((X // BS, Y // BS))
                            if u:
                                k = (Y % BS) * BS + X % BS
                                for c in range(3): acc[c] += u[1][k][c] - u[0][k][c]
                    pp = px[yy * BS + xx]; q = tuple(min(255, max(0, int(round(pp[c] + acc[c] / 4)))) for c in range(3))
                    dif = dif or q != pp[:3]; new.append(q)
            if dif: data[a:a + 16] = astc.encode_block(new); changed += 1; chg[(bx, by)] = (px, new)
    a = start
    while a < start + isz:   # write back into the 1 MB pieces it lies in
        nm = f'{base}.split{a >> 20}' if split else base; piece = bytearray(repl.get(nm) or z.read(nm))
        lo = a & (SZ - 1) if split else a; k = min(len(piece) - lo, start + isz - a)
        if piece[lo:lo + k] != data[a - start:a - start + k]: piece[lo:lo + k] = data[a - start:a - start + k]; repl[nm] = bytes(piece)
        a += k
    print(f"level {lv:2}: floor light changed: {len(delta)} cells, {100 * len(delta) / R / R:.1f}% of the ground, {changed} blocks written again")
    return changed


WAVE_KEYS = ['streamId', 'wave', 'enemyId', 'spawnerId', 'isSubStream', 'startTime', 'period', 'amount', 'health', 'shield', 'reward']
BALANCE = 'assets/bin/Data/26f5e1651bfc2c746a4bd871e9854a7d'   # GameBalance: levels (starting money), enemies, turrets, ...

def text_asset(data):
    """A small Unity file that holds one text (waves of a level, the balance file).
    Returns (name, offset of the text's length field, text, offset of the object's size in the file's table)."""
    assert struct.unpack('>I', data[8:12])[0] == 22 and data[16] == 0, 'unknown file version'
    fsize, doff = struct.unpack('>qq', data[24:40]); assert fsize == len(data), 'file size does not match its header'
    p = data.index(b'\0', 48) + 1 + 4; assert data[p] == 0, 'file has a type tree'; p += 1
    assert struct.unpack('<i', data[p:p + 4])[0] == 1 and struct.unpack('<i', data[p + 4:p + 8])[0] == 49, 'not a single text'
    p += 4 + 4 + 1 + 2 + 16; assert struct.unpack('<i', data[p:p + 4])[0] == 1, 'more than one object'
    p = (p + 4 + 3) & ~3; start, size = struct.unpack('<qI', data[p + 8:p + 20]); assert start == 0 and doff + size == len(data), 'unexpected layout'
    n = struct.unpack('<I', data[doff:doff + 4])[0]; name = data[doff + 4:doff + 4 + n].decode(); t = doff + ((4 + n + 3) & ~3)
    ln = struct.unpack('<I', data[t:t + 4])[0]; assert t + 4 + ln <= len(data) and len(data) - (t + 4 + ln) < 4, 'text does not fill the file'
    return name, t, data[t + 4:t + 4 + ln], p + 16

def set_text(data, text):
    """Put another text into such a file. With the same length the file keeps its size; a longer text makes the file longer."""
    name, t, old, szpos = text_asset(data); doff = struct.unpack('>q', data[32:40])[0]
    if len(text) == len(old): return data[:t + 4] + text + data[t + 4 + len(text):]
    body = data[doff:t] + struct.pack('<I', len(text)) + text + b'\0' * (-len(text) % 4)
    out = bytearray(data[:doff] + body); out[24:32] = struct.pack('>q', len(out)); out[szpos:szpos + 4] = struct.pack('<I', len(body))
    assert text_asset(bytes(out))[2] == text
    return bytes(out)

def write_waves(z, names, lv, spec, repl):
    """Replace the waves of a level (levels.N.waves of the changes file: {file, streams})."""
    nm = spec['file']; assert nm in names, 'waves file not found in the game file'
    name, t, old, _ = text_asset(repl.get(nm) or z.read(nm)); assert name == f'Streams_level_{lv}', f'{nm} holds {name}, not the waves of level {lv}'
    was = json.loads(old); st = spec['streams']; assert isinstance(st, list) and st, 'no enemy groups'
    enemies = set(json.loads(text_asset(z.read(BALANCE))[2])['Enemies']); ids = [s.get('streamId') for s in st] if all(isinstance(s, dict) for s in st) else []
    assert len(ids) == len(st) and len(set(ids)) == len(ids), 'two groups have the same number'
    for s in st:
        assert list(s) == WAVE_KEYS, f'group {s.get("streamId")}: unexpected fields'
        assert isinstance(s['enemyId'], str) and s['enemyId'] in enemies, f'group {s["streamId"]}: unknown enemy {s["enemyId"]!r}'
        assert isinstance(s['isSubStream'], bool), f'group {s["streamId"]}: isSubStream must be true or false'
        for k in WAVE_KEYS:
            if k not in ('enemyId', 'isSubStream'): assert type(s[k]) is int and 0 <= s[k] < 2 ** 31, f'group {s["streamId"]}: {k} must be a whole number'
        assert s['amount'] >= 1 and s['wave'] >= 1, f'group {s["streamId"]}: count and wave start at 1'
        if s['isSubStream']: assert s['spawnerId'] in ids and s['spawnerId'] != s['streamId'], f'group {s["streamId"]}: its carrier {s["spawnerId"]} does not exist'
    waves = sorted({s['wave'] for s in st}); assert waves == list(range(1, len(waves) + 1)), f'wave numbers must run from 1 without gaps, got {waves}'
    assert all(any(not s['isSubStream'] for s in st if s['wave'] == w) for w in waves), 'every wave needs a group that comes from a spawn point'
    spawns = {s['spawnerId'] for s in was if not s['isSubStream']}; bad = {s['spawnerId'] for s in st if not s['isSubStream']} - spawns
    assert not bad, f'spawn point {sorted(bad)} is not used in this level (it has {sorted(spawns)})'
    text = b'[\r\n' + b',\r\n'.join(json.dumps(s, separators=(',', ':')).encode() for s in st) + b'\r\n'
    grow = len(text) + 1 > len(old)
    text = text + b']' if grow else text + b' ' * (len(old) - len(text) - 1) + b']'
    assert json.loads(text) == st
    data = set_text(repl.get(nm) or z.read(nm), text); repl[nm] = data
    print(f"level {lv:2}: waves: {len({s['wave'] for s in was})} waves, {len(was)} groups, {sum(s['amount'] for s in was)} enemies -> "
          f"{len(waves)} waves, {len(st)} groups, {sum(s['amount'] for s in st)} enemies" + ('; the waves file grows (not proven on the headset)' if grow else ''))

def set_money(z, names, lv, spec, repl):
    """Starting money of a level, in the balance file; the file keeps its length (spaces are added or taken away)."""
    assert BALANCE in names; data = repl.get(BALANCE) or z.read(BALANCE); name, t, old, _ = text_asset(data); assert name == 'GameBalance'
    to = spec['to']; assert type(to) is int and 0 <= to <= 9999999, 'starting money must be a whole number up to 9999999'
    a = old.index(b'"Levels"'); m = re.compile(rb'"%d":\s*\{[^{}]*?"startingMoney":(\s*)(\d+)(,\s*)' % lv).search(old, a); assert m, 'level not found in the balance file'
    assert json.loads(old)['Levels'][str(lv)]['startingMoney'] == int(m.group(2)), 'found the wrong number'
    room = len(m.group(1)) + len(m.group(2)); num = str(to).encode(); tail = m.group(3)
    if len(num) > room:
        cut = len(num) - room; assert tail.endswith(b' ' * cut), 'no room for this number'; tail = tail[:-cut]; room = len(num)
    text = old[:m.start(1)] + b' ' * (room - len(num)) + num + tail + old[m.end(3):]
    assert len(text) == len(old) and json.loads(text)['Levels'][str(lv)]['startingMoney'] == to
    chk = json.loads(text); chk['Levels'][str(lv)]['startingMoney'] = int(m.group(2)); assert chk == json.loads(old), 'something else changed'
    repl[BALANCE] = set_text(data, text)
    print(f"level {lv:2}: starting money {int(m.group(2))} -> {to}")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('changes'); ap.add_argument('--name'); ap.add_argument('--check', action='store_true'); ap.add_argument('--dry', action='store_true', help='work everything out but write no game file')
    a = ap.parse_args()
    ch = json.load(open(a.changes, encoding='utf-8'))
    name = re.sub(r'[^A-Za-z0-9_-]+', '_', a.name or ch.get('name') or 'map_edit').strip('_') or 'map_edit'
    outdir = os.path.join(MODS, name); out = os.path.join(outdir, OBB)
    assert os.path.commonpath([os.path.realpath(outdir), os.path.realpath(MODS)]) == os.path.realpath(MODS)
    assert '_OBB' not in out and '_backup' not in out and os.path.realpath(out) != os.path.realpath(SRC)
    ch.setdefault('changes', []); lvopt = {int(k): v for k, v in (ch.get('levels') or {}).items()}
    if not ch['changes'] and not lvopt: sys.exit('The changes file contains no changes.')

    repl = {}; donor = None
    if not a.dry: os.makedirs(outdir, exist_ok=True)
    with zipfile.ZipFile(SRC) as z:   # read-only
        names = set(z.namelist()); cd_start = z.start_dir
        for lv in sorted({c['level'] for c in ch['changes']} | set(lvopt)):
            base = f'assets/bin/Data/level{lv + 3}'
            parts = [base] if base in names else [f'{base}.split{k}' for k in range(sum(n.startswith(base + '.split') for n in names))]
            old = [z.read(p) for p in parts]; sc = Scene(b''.join(old))
            added = 0
            for c in (c for c in ch['changes'] if c['level'] == lv and c.get('kind') == 'tile'):   # new road tiles first
                now = sc.world(c['src'])
                if max(abs(x - y) for x, y in zip(now, c['from'])) > TOL: sys.exit(f"Level {lv}: the road tile to copy is not where the changes file expects it. Nothing was built.")
                try: sc, ntr, pts = sc.add_tile(c['src'], c['to'], c.get('rot', 0))
                except AssertionError as e: sys.exit(f"Level {lv}: a road tile cannot be added: {e}. Nothing was built.")
                got = sc.world(ntr); assert max(abs(x - y) for x, y in zip(got, c['to'])) < 1e-3; added += 1
                print(f"level {lv:2}: road tile added: copy of {c.get('name', c['src'])} at {c['to']}, turned {90 * (c.get('rot', 0) % 4)} degrees, {pts} points")
            for c in (c for c in ch['changes'] if c['level'] == lv and c.get('kind') == 'gate'):   # new gates (road blockers)
                if donor is None:   # every gate is a copy of the first gate of level 12
                    dbase = f'assets/bin/Data/level{GATE_LEVEL + 3}'
                    dparts = [dbase] if dbase in names else [f'{dbase}.split{k}' for k in range(sum(n.startswith(dbase + '.split') for n in names))]
                    donor = Scene(b''.join(z.read(p) for p in dparts)); dgates = donor.find_go('PathBlocker')
                    if not dgates: sys.exit('The gate to copy was not found in the game files. Nothing was built.')
                gdeg = float(c['turn']) % 360 if c.get('turn') is not None else 90.0 * (c.get('rot', 0) % 4)
                try: sc, gtr, info = sc.add_gate(donor, dgates[0], c['to'], gdeg)
                except AssertionError as e: sys.exit(f"Level {lv}: a gate cannot be added: {e}. Nothing was built.")
                got = sc.world(gtr); assert max(abs(x - y) for x, y in zip(got, c['to'])) < 1e-3; added += 1
                print(f"level {lv:2}: gate added at {c['to']}, turned {gdeg:g} degrees: {info['objects']} objects, {info['points']} points"
                      + (f", {info['types']} script types added" if info['types'] else '') + (f", files added to the level's list: {', '.join(info['files'])}" if info['files'] else ''))
            for c in (c for c in ch['changes'] if c['level'] == lv and c.get('kind') not in ('tile', 'gate')):
                now = sc.world(c['id'])
                if max(abs(x - y) for x, y in zip(now, c['from'])) > TOL:
                    sys.exit(f"Level {lv}: {c.get('path', c['id'])} is at {[round(v, 3) for v in now]} in the game, "
                             f"not at {c['from']} as the changes file expects. Nothing was built.")
                if c.get('kind') == 'remove':
                    try: nm_, points = sc.remove_unit(c['id'])
                    except AssertionError as e: sys.exit(f"Level {lv}: {c.get('name', c['id'])} cannot be deleted: {e}. Nothing was built.")
                    sc.move(c['id'], [c['from'][0], c['from'][1] - 50, c['from'][2]])
                    print(f"level {lv:2}: {c.get('name', c['id'])} deleted ({points} points)"); continue
                if c.get('kind') == 'scenery':
                    deg = float(c.get('turn') or 0) % 360
                    try: nparts, points = sc.shift_scenery(c['id'], [c['to'][i] - c['from'][i] for i in range(3)], deg, now)
                    except AssertionError as e: sys.exit(f"Level {lv}: {c.get('name', c['id'])} cannot be moved: {e}. Nothing was built.")
                    if deg: sc.turn(c['id'], deg)
                    print(f"level {lv:2}: scenery {c.get('name', c['id'])}: {nparts} merged parts, {points} points shifted by {[round(c['to'][i] - c['from'][i], 3) for i in range(3)]}" + (f", turned {deg:g} degrees" if deg else ''))
                sc.move(c['id'], c['to'])
                if c.get('kind') == 'player' and c.get('turn'):   # the player start is turned to look at the middle of the action
                    assert isinstance(c['turn'], (int, float)) and -360 <= c['turn'] <= 360; sc.turn(c['id'], c['turn'])
                got = sc.world(c['id']); assert max(abs(x - y) for x, y in zip(got, c['to'])) < 1e-3
                if c.get('kind') not in ('node', 'scenery'): print(f"level {lv:2}: {c.get('path', c['id'])}  {c['from']} -> {c['to']}")
            opt = lvopt.get(lv)
            moves = [c for c in ch['changes'] if c['level'] == lv and c.get('kind') == 'node']
            areas = (opt or {}).get('areas')
            points = (opt or {}).get('points')
            if moves or areas or points:
                if not (opt and opt.get('route')): sys.exit(f'Level {lv}: route points or areas were changed but the changes file has no route file information.')
                grow = move_route_points(z, names, lv, opt['route'], moves, repl, outdir, areas, points)
            else: grow = None
            if opt and opt.get('floor'):
                try: paint_floor(z, names, lv, opt['floor'], repl)
                except AssertionError as e: sys.exit(f"Level {lv}: the floor cannot be painted: {e}. Nothing was built.")
            if opt and opt.get('light'):
                try: paint_light(z, names, lv, opt['light'], repl)
                except (AssertionError, ValueError, KeyError) as e: sys.exit(f"Level {lv}: the floor light cannot be changed: {e}. Nothing was built.")
            if grow:
                try: grow_route(z, names, repl, grow)
                except AssertionError as e: sys.exit(f"Level {lv}: the route file cannot be made longer: {e}. Nothing was built.")
            if opt and opt.get('waves'):
                try: write_waves(z, names, lv, opt['waves'], repl)
                except (AssertionError, ValueError, KeyError, TypeError) as e: sys.exit(f"Level {lv}: the waves cannot be changed: {e}. Nothing was built.")
            if opt and opt.get('money'):
                try: set_money(z, names, lv, opt['money'], repl)
                except (AssertionError, ValueError, KeyError, TypeError) as e: sys.exit(f"Level {lv}: the starting money cannot be changed: {e}. Nothing was built.")
            if opt and 'randomPlatforms' in opt:
                was = sc.set_random_platforms(opt['managerId'], opt['randomPlatforms'])
                print(f"level {lv:2}: random platform placement {'on' if was else 'off'} -> {'on' if opt['randomPlatforms'] else 'off'}")
            elif any(c['level'] == lv and c.get('kind') == 'platform' for c in ch['changes']):
                print(f"level {lv:2}: NOTE: platforms were moved but random placement stays on, so the game will ignore their new places.\n"
                      f"          Open this file in the editor, tick 'Platforms start where this map shows them' and save again.")
            whole = bytes(sc.b); SZ = 1 << 20
            if len(whole) > sum(map(len, old)) and len(parts) > 1 and len(whole) > len(parts) * SZ:
                sys.exit(f"Level {lv}: with {added} added road tiles the level file no longer fits in its {len(parts)} pieces. Add fewer tiles. Nothing was built.")
            for i, (nm, o) in enumerate(zip(parts, old)):
                d = whole if len(parts) == 1 else whole[i * SZ:(i + 1) * SZ if i < len(parts) - 1 else len(whole)]
                if len(parts) > 1 and i < len(parts) - 1: assert len(o) == SZ
                if d != o: repl[nm] = d
    if not repl: sys.exit('Nothing differs from the original. Nothing was built.')
    if a.dry:
        try: os.rmdir(outdir)
        except OSError: pass
        print(f'\nDry run: all changes can be made; {len(repl)} entries would be replaced. No game file was written.'); return

    os.makedirs(outdir, exist_ok=True); tmp = out + '.part'
    pr = Progress('Writing the game file', cd_start); rebuild(SRC, tmp, repl, progress=pr); pr.finish()
    with zipfile.ZipFile(tmp) as z, zipfile.ZipFile(SRC) as o:
        assert [i.filename for i in z.infolist()] == [i.filename for i in o.infolist()]
        for i in z.infolist():
            j = o.getinfo(i.filename)
            if i.filename in repl: assert z.read(i) == repl[i.filename]
            else: assert (i.CRC, i.file_size, i.compress_size) == (j.CRC, j.file_size, j.compress_size)
        if a.check:
            pr = Progress('Checking the result', sum(i.compress_size for i in z.infolist()))
            for i in z.infolist():
                c = 0
                with z.open(i) as f:
                    while d := f.read(4 << 20): c = zlib.crc32(d, c)
                assert c == i.CRC, f'damaged entry {i.filename}'
                pr.add(i.compress_size)
            pr.finish()
            print('all', len(z.infolist()), 'entries read back correctly')
    os.replace(tmp, out)
    json.dump(ch, open(os.path.join(outdir, 'changes.json'), 'w', encoding='utf-8'), indent=1)
    print(f"\nBuilt {out}\n{os.path.getsize(out):,} bytes (original {os.path.getsize(SRC):,}); {len(repl)} entries replaced.")
    print(f"\nTo install:\n  adb push '{out}' /sdcard/Android/obb/com.XlabDigital.IronGuard2/")


if __name__ == '__main__':
    main()
