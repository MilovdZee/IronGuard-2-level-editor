import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import json,re,collections,math
D=[(1,0),(0,1),(-1,0),(0,-1)]
for n in range(1,31):
    d=json.load(open(f'ed/l{n}.json')); r=json.load(open(f'ed/r{n}.json')); T=json.load(open(f'ed/t{n}.json'))
    its=[i for i in d['items'] if i['on']]; roads=[i for i in its if i['kind']=='road']
    cell={}; plat=[]; types=collections.Counter(); odd=0
    for i in roads:
        ty=re.sub(r' \(\d+\)$','',i['name']); types[ty]+=1; ns=T.get(str(i['id']),[]); big=bool(re.search('platform',ty,re.I)); h=1.4 if big else .4; m=set()
        for k in ns:
            dx=r['pos'][k][0]-i['x']; dz=r['pos'][k][2]-i['z']
            for j,(a,b) in enumerate(D):
                if dx*a+dz*b>h: m.add(j)
        if big: plat.append((i,m)); continue
        if abs(i['x']-round(i['x']))>.02 or abs(i['z']-round(i['z']))>.02: odd+=1
        cell[(round(i['x']),round(i['z']))]=(ty,m,len(ns))
    sp=[i for i in its if i['kind']=='spawn']; base=[i for i in its if i['kind']=='base']
    stubs=[]
    for s in sp:
        F=[c for c in cell if math.hypot(c[0]-s['x'],c[1]-s['z'])<.6]; st=[]
        for c in F:
            for j in cell[c][1]:
                q=(c[0]+D[j][0],c[1]+D[j][1])
                if q not in F and q in cell: st.append(q)
        stubs.append((len(F),len(st)))
    pe=[]
    for p,m in plat:
        pc=(round(p['x']),round(p['z']))
        for j in range(4):
            q=(pc[0]+2*D[j][0],pc[1]+2*D[j][1]); pe.append('R' if q in cell else '-')
    z=[i for i in its if i['kind']=='zone']; zi=sum(1 for i in z if abs(i['x']-round(i['x']))>.02 or abs(i['z']-round(i['z']))>.02); zy=collections.Counter(round(i['y'],2) for i in z).most_common(2)
    pl=[i for i in its if i['kind']=='platform']; onz=sum(1 for p in pl if any(abs(p['x']-q['x'])<.06 and abs(p['z']-q['z'])<.06 for q in z))
    bd=[round(math.hypot(base[0]['x']-p['x'],base[0]['z']-p['z']),1) for p,m in plat] if base else '?'
    emp=sum(1 for c,v in cell.items() if not v[1])
    print(n,dict(types),'odd',odd,'nomask',emp,'| spawns',len(sp),stubs,'| plat',len(plat),''.join(pe),'base',bd,'| zones',len(z),'nonint',zi,zy,'| platf',len(pl),'on zone',onz,'| crates',sum(1 for i in its if i['kind']=='crate'))
