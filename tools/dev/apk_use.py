import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys,os,json,collections,zipfile
S=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,S); sys.dont_write_bytecode=True
from scene import Scene,B
Z=zipfile.ZipFile(IGOBB); NAMES=set(Z.namelist())
def data(n):
    base=f'assets/bin/Data/level{n+3}'
    if base in NAMES: return Z.read(base)
    parts=[];k=0
    while f'{base}.split{k}' in NAMES: parts.append(Z.read(f'{base}.split{k}')); k+=1
    return b''.join(parts)
scripts={}; refs=collections.Counter()
for n in range(1,31):
    s=Scene(data(n)); L=s.L; gi=[i+1 for i,e in enumerate(L.ext) if e=='globalgamemanagers.assets']
    for p,v in L.obj.items():
        if v[2]==114:
            m=L.mono(p)
            if m[1] in gi: scripts[m[2]]=s.script(m[1],m[2])
        elif v[2]==33 and gi:   # MeshFilter: PPtr mesh after gameobject pptr
            import struct
            o=v[0]; f,pid=struct.unpack('<iq',L.b[o+12:o+24])
            if f in gi:
                go=L.pptr(o)[1]; t=s.tr_of.get(go); refs[(s.path(t).split('/')[1] if t and '/' in s.path(t) else '?', s.go[go][0].split(' (')[0])]+=1
json.dump({str(k):v for k,v in sorted(scripts.items())},open(S+'/scripts_tbl.json','w'),indent=0)
print('scripts',len(scripts),'bytes',os.path.getsize(S+'/scripts_tbl.json')); print(list(scripts.items())[:4])
print('meshes from app file used by levels:',len(refs),sum(refs.values())); print(refs.most_common(40))
