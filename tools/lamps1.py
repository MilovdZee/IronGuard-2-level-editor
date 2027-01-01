import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
# lamps of a level (every switched-on light that is not the sun): place, kind, reach and the objects it hangs under -> 'lamps' in ed/hN.json
import sys,os,struct,json,collections
S=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,S)
ns=[int(x) for x in sys.argv[1:]]
import floor2
for n in ns:
    d=floor2.info(n)[0]; g=d['g']; s=g['s']; L=s.L; b=L.b; go2tr={v[0]:t for t,v in s.tr.items()}; lamps=[]; kinds=collections.Counter()
    for p,(o,sz,c) in L.obj.items():
        if c!=108 or not b[o+12]: continue
        typ=struct.unpack('<i',b[o+16:o+20])[0]
        if typ==1: continue
        go=L.pptr(o)[1]; nm,comps,act=s.go[go]; t=go2tr.get(go)
        if not t: continue
        col=struct.unpack('<4f',b[o+24:o+40]); inten,rng,spot=struct.unpack('<3f',b[o+40:o+52])
        v=(0.,0.,1.); anc=[]; tt=t; on=True
        while tt:
            _,q,pos,sc,_,fa,_=s.tr[tt]; v=g['rot'](q,v); anc.append(tt); on=on and s.go[s.tr[tt][0]][2]; tt=fa
        if not on: continue
        w=s.world(t); kinds[(typ,nm.split(' (')[0])]+=1
        lamps.append([round(w[0],3),round(w[1],3),round(w[2],3),typ,round(rng,2),round(spot,1),round(v[0],3),round(v[1],3),round(v[2],3),anc[:8]])
    h=json.load(open(IGW+f'/ed/h{n}.json')); h['lamps']=lamps; json.dump(h,open(IGW+f'/ed/h{n}.json','w'))
    print(n,len(lamps),dict(kinds),'e.g.',lamps[:2] if n==1 else '')
