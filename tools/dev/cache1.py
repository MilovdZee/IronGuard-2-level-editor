import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys,os,struct,zipfile,json,collections,math
S=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,S); from scene import Scene,B
z=zipfile.ZipFile(IGW+'/ig2/level_1_GraphCache.zip')
e=z.read('graph0_extra.binary'); n=struct.unpack('<i',e[:4])[0]; nodes=[struct.unpack('<iIIiii',e[4+24*i:28+24*i]) for i in range(n)]
print('point nodes',n,'markers',collections.Counter(x[0] for x in nodes),'penalty',collections.Counter(x[1] for x in nodes).most_common(3),'flags',collections.Counter(hex(x[2]) for x in nodes).most_common(4))
P=[(x[3]/1000,x[4]/1000,x[5]/1000) for x in nodes]; print('first',P[:4])
s=Scene(B+'IronGuard2/levels/level_01/level4'); L=s.L
root=[t for t in s.tr if s.name(t)=='SplineRoot'][0]; SN=[s.world(c) for c in s.tr[root][4]]
print('scene SplineRoot children',len(SN),'max distance scene[i] vs cache[i]',max(math.dist(a,b) for a,b in zip(SN,P)))
r=z.read('graph0_references.binary'); p=0; conns=[]; 
for i in range(n):
    c=struct.unpack('<i',r[p:p+4])[0]; p+=4; cs=[]
    for k in range(max(c,0)):
        idx,cost,edge=struct.unpack('<iIB',r[p:p+9]); p+=9; cs.append((idx,cost,edge))
    conns.append(cs)
print('references consumed',p,'of',len(r),'total connections',sum(map(len,conns)),'degree',collections.Counter(map(len,conns)))
allidx=[c[0] for cs in conns for c in cs]; print('target index range',min(allidx),max(allidx),'edge bytes',collections.Counter(c[2] for cs in conns for c in cs).most_common(4))
gr=z.read('graph_references.binary'); cnt=(len(gr)-4)//4; print('header',struct.unpack('<i',gr[:4])); ids=struct.unpack(f'<{cnt}i',gr[4:]); print('global node ids',cnt,ids[:6],'...',ids[240:246])
# where do targets land: inside point graph or in the grid?
id2=dict((v,i) for i,v in enumerate(ids)); tg=collections.Counter('point' if id2.get(a,-1)<n else 'grid1' if id2[a]<n+78400 else 'other' for a in allidx); print('connection targets',tg)
sym=sum(1 for i,cs in enumerate(conns) for c in cs if id2[c[0]]<n and not any(id2[d[0]]==i for d in conns[id2[c[0]]])); print('one-way point links',sym)
print('cost vs distance sample',[(c[1],round(math.dist(P[i],P[id2[c[0]]])*1000)) for i,cs in enumerate(conns[:6]) for c in cs if id2[c[0]]<n][:8])
for g,(w,name) in {1:(280,'road'),2:(130,'hero'),3:(150,'air')}.items():
    e=z.read(f'graph{g}_extra.binary'); k=struct.unpack('<i',e[:4])[0]; rec=(len(e)-4)//k
    a=[struct.unpack_from('<IIiiiH3f',e,4+rec*i) for i in range(k)]
    walk=sum(x[1]&1 for x in a); ys=collections.Counter(x[3] for x in a).most_common(3)
    print(name,'nodes',k,'record',rec,'walkable',walk,'heights',ys,'flags',collections.Counter(hex(x[1]) for x in a).most_common(3),'gridflags',collections.Counter(hex(x[5]) for x in a).most_common(4),'normals',collections.Counter(tuple(round(v,2) for v in x[6:9]) for x in a).most_common(2),'first pos',a[0][2:5],'last',a[-1][2:5])
    rr=z.read(f'graph{g}_references.binary'); print('   references',len(rr),collections.Counter(struct.unpack(f'<{len(rr)//4}i',rr)).most_common(3))
    if g==1:
        json.dump({'w':w,'walk':[x[1]&1 for x in a]},open(IGW+'/ig2/road_grid.json','w'))
