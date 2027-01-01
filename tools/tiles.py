import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
# per level: which route points lie on which road tile (from the tile's own centre-line points)
import sys,os,collections,json,math
S=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,S); from scene import Scene,B
n=int(sys.argv[1]); s=Scene(iglevel(n))
r=json.load(open(IGW+f'/ed/r{n}.json')); P=r['pos']
root=[t for t in s.tr if s.path(t)=='_Gameplay/Pathfinding/RoadRoot']; assert len(root)==1; root=root[0]
grid=collections.defaultdict(list)
for k,p in enumerate(P): grid[(round(p[0]*10),round(p[2]*10))].append(k)
tiles={}; tot=0; far=0; owners=collections.Counter()
for c in s.tr:
    par=s.tr[c][5]
    if not par or not s.name(par).startswith('Spline Nodes'): continue
    t=s.tr[par][5]
    if not t or s.tr[t][5]!=root: continue
    w=s.world(c); tot+=1; gx,gz=round(w[0]*10),round(w[2]*10)
    best=min(((math.dist(w,P[k]),k) for dx in(-1,0,1) for dz in(-1,0,1) for k in grid.get((gx+dx,gz+dz),[])),default=(9,-1))
    if best[0]<0.02: tiles.setdefault(t,set()).add(best[1]); owners[best[1]]+=1
    else: far+=1
rw=s.world(root); rq=s.tr[root][1]; rs=s.tr[root][3]
json.dump({str(t):sorted(v) for t,v in tiles.items()},open(IGW+f'/ed/t{n}.json','w'),separators=(',',':'))
print(n,'tiles with points',len(tiles),'template points',tot,'without route point',far,'| route points',len(P),'on a tile',len(owners),'on two',sum(v==2 for v in owners.values()),'on more',sum(v>2 for v in owners.values()),'| RoadRoot at',[round(v,3) for v in rw],[round(v,3) for v in rq],[round(v,3) for v in rs])
