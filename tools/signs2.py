import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys,os,struct,zipfile,re,collections
sys.dont_write_bytecode=True
M=IGROOT; sys.path.insert(0,M); import build
def load(lv):
    with zipfile.ZipFile(build.SRC) as z:
        names=set(z.namelist()); base=f'assets/bin/Data/level{lv+3}'
        parts=[base] if base in names else [f'{base}.split{k}' for k in range(sum(n.startswith(base+'.split') for n in names))]
        return build.Scene(b''.join(z.read(p) for p in parts))
def gos(sc):
    out={}
    for pid,(o,c) in sc.obj.items():
        if c!=1: continue
        b=sc.b; n=struct.unpack_from('<i',b,o)[0]; comps=[struct.unpack_from('<iq',b,o+4+12*i)[1] for i in range(n)]; p=o+4+12*n+4; l=struct.unpack_from('<i',b,p)[0]
        out[pid]=(b[p+4:p+4+l].decode('utf8','replace'),comps)
    return out
if __name__=='__main__':
    lv=int(sys.argv[1]); pat=re.compile(sys.argv[2],re.I); sc=load(lv); G=gos(sc)
    for pid,(nm,comps) in G.items():
        if pat.search(nm):
            tr=comps[0]; w=sc.world(tr); print(pid,repr(nm),'tr',tr,'cls',[sc.obj[c][1] for c in comps],'world',[round(v,2) for v in w],'children',len(sc.children(tr)))
