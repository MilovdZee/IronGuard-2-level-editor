import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
# loose decoration that belongs to scenery but is not part of it: hologram signs, chimney smoke, blinking lights
# (children of the level's _Sprites and _Particles groups)   ->  ed/decor.json  {level: [[transform id, name, x, y, z], ...]}
import sys,os,json,re
sys.dont_write_bytecode=True; S=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,S); from signs2 import load,gos
out={}
for lv in range(1,31):
    sc=load(lv); G=gos(sc); t2n={c[0]:nm for nm,c in G.values() if c}; row=[]
    for tr,nm in t2n.items():
        if sc.obj[tr][1] in (4,224) and sc.tr(tr)[3]==0 and nm in ('_Sprites','_Particles'):
            for c in sc.children(tr):
                n=t2n.get(c,'')
                if re.match(r'Hologram|vfx_smoke|BlinkLight',n): w=sc.world(c); row.append([c,n]+[round(v,4) for v in w])
    out[lv]=row; print(lv,len(row),flush=True)
json.dump(out,open(IGW+'/ed/decor.json','w'))
