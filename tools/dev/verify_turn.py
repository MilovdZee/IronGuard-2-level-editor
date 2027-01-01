import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys, zipfile, json, struct, math
M=IGROOT
sys.path.insert(0, IGROOT); sys.dont_write_bytecode=True
import build
def scene(obb, lv):
    with zipfile.ZipFile(obb) as z:
        names=set(z.namelist()); base=f'assets/bin/Data/level{lv+3}'
        parts=[base] if base in names else [f'{base}.split{k}' for k in range(sum(n.startswith(base+'.split') for n in names))]
        return build.Scene(b''.join(z.read(p) for p in parts))
a=scene(build.SRC,17); b=scene(M+'/IronGuard2_mod/turn_test/'+build.OBB,17)
ch=json.load(open(M+'/IronGuard2_mod/turn_test/changes.json'))['changes']
print('objects', len(a.obj), len(b.obj), 'same ids', set(a.obj)==set(b.obj))
diff=[p for p in a.obj if bytes(a.b[a.obj[p][0]:a.obj[p][0]+a.size[p]])!=bytes(b.b[b.obj[p][0]:b.obj[p][0]+b.size[p]])]
print('objects that differ:', [(p,a.obj[p][1]) for p in diff])
for c in ch:
    if not c.get('turn'): continue
    t=c['id']; qa=a.tr(t)[0]; qb=b.tr(t)[0]; ma,_=a.matrix(t); mb,_=b.matrix(t)
    fa=(ma[0][2],ma[2][2]); fb=(mb[0][2],mb[2][2])   # where the object's forward points, seen from above
    ang=math.degrees(math.atan2(fb[0],fb[1])-math.atan2(fa[0],fa[1]))%360
    print(c['name'],'turn asked',c['turn'],'| forward turned by',round(ang,2),'| place',[round(v,3) for v in a.world(t)],'->',[round(v,3) for v in b.world(t)])
    for ch_ in a.children(t)[:6]:
        print('   child',ch_,[round(v,3) for v in a.world(ch_)],'->',[round(v,3) for v in b.world(ch_)], 'components', [a.obj[x][1] for x in a.components(ch_)])
    print('   own components', [a.obj[x][1] for x in a.components(t)])
    for mp,subs,_ in a.unit_parts(t):
        m=a.mesh(mp); m2=b.mesh(mp)
        for i in subs:
            q=m['subs']+48*i+24; print('   part box', [round(v,2) for v in struct.unpack('<6f',a.b[q:q+24])],'->',[round(v,2) for v in struct.unpack('<6f',b.b[q:q+24])])
