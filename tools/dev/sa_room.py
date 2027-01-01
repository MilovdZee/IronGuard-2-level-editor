import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
# room for a larger route file: per level the size of its sharedassets file, the room in its last 1 MB piece and the route file's size
import sys,os,json,struct,zipfile
sys.dont_write_bytecode=True
S=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); M=IGROOT; sys.path.insert(0,M); import build
with zipfile.ZipFile(build.SRC) as z:   # read-only
    names=set(z.namelist())
    for lv in range(1,31):
        r=json.load(open(IGW+f'/ed/l{lv}.json')) if False else None
        base=f'assets/bin/Data/sharedassets{lv+3}.assets'; split=base not in names
        parts=[base] if not split else [f'{base}.split{k}' for k in range(sum(n.startswith(base+'.split') for n in names))]
        sizes=[z.getinfo(p).file_size for p in parts]; total=sum(sizes)
        head=z.read(parts[0]); ms,fs,do=struct.unpack('>IqQ',head[20:40]); meta=b''.join(z.read(p) for p in parts[:(48+ms>>20)+1]); sa=build.Scene(meta[:ms+64])
        ta=[(pid,sa.size[pid]) for pid,(o,c) in sa.obj.items() if c==49]; big=max(ta,key=lambda x:x[1])
        last=max(o+sa.size[pid] for pid,(o,c) in sa.obj.items())
        print(lv,'pieces',len(parts),'total',total,'header says',fs,'room in last piece',(1<<20)-sizes[-1] if split else 'not split','route',big,'objects end',last,'others resS' ,[n for n in names if n.startswith(base[:-7]) and not n.startswith(base)][:2],flush=True)
