import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
# every road blocker (gate) of every level, with or without a visible model -> ed/gates.json
# {level: [[transform id, name, x, y, z, turn in degrees, has a model in the combined model, active]]}
import sys, os, json, zipfile, struct, math
S=os.path.dirname(os.path.abspath(__file__)); M=IGROOT
sys.path.insert(0, IGROOT); sys.dont_write_bytecode=True
import build
out={}
with zipfile.ZipFile(build.SRC) as z:
    names=set(z.namelist())
    for lv in range(1,31):
        base=f'assets/bin/Data/level{lv+3}'
        parts=[base] if base in names else [f'{base}.split{k}' for k in range(sum(n.startswith(base+'.split') for n in names))]
        sc=build.Scene(b''.join(z.read(p) for p in parts)); g=[]
        for p,(o,c) in sc.obj.items():
            if c!=1: continue
            nm=sc.go_name(p)
            if not nm.startswith(('PathBlocker','RoadBlocker')): continue
            tr=struct.unpack('<q',sc.b[o+8:o+16])[0]
            k=struct.unpack('<i',sc.b[o:o+4])[0]; q=o+4+12*k+4; n=struct.unpack('<i',sc.b[q:q+4])[0]; q+=4+n+(-n%4); active=sc.b[q+2]
            m,_=sc.matrix(tr); yaw=round(math.degrees(math.atan2(m[0][2],m[2][2])))%360
            g.append([tr,nm+'#'+str(len(sc.subtree(tr)))]+[round(v,3) for v in sc.world(tr)]+[yaw,len(sc.unit_parts(tr)),active])
        out[lv]=g
        if g: print(lv,[(x[1],x[2:5],x[5],x[6],x[7]) for x in g])
json.dump(out,open(IGW+'/ed/gates.json','w'),separators=(',',':'))
