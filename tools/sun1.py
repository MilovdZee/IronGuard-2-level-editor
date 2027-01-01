import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys,os,struct,json
S=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,S)
ns=[int(x) for x in sys.argv[1:]]
import floor2
for n in ns:
    d=floor2.info(n)[0]; g=d['g']; s=g['s']; L=s.L; b=L.b; best=None; allc=[]
    go2tr={v[0]:t for t,v in s.tr.items()}
    for p,(o,sz,c) in L.obj.items():
        if c!=108: continue
        typ=struct.unpack('<i',b[o+16:o+20])[0]
        if typ!=1: continue
        go=L.pptr(o)[1]; nm=s.go[go][0]; inten=struct.unpack('<f',b[o+40:o+44])[0]; en=b[o+12]; t=go2tr.get(go)
        v=(0.,0.,1.)
        for q_,pos_,sc_ in g['chain'](t): v=g['rot'](q_,v)
        allc.append((nm,en,round(inten,2),[round(x,3) for x in v]))
        if en and (best is None or inten>best[0]): best=(inten,v)
    print(n,allc)
    h=json.load(open(IGW+f'/ed/h{n}.json')); h['sun']=[round(x,4) for x in best[1]] if best else None; json.dump(h,open(IGW+f'/ed/h{n}.json','w'))
