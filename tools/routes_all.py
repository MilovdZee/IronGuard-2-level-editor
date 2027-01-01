import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys,os,struct,zipfile,io,json,math,collections
S=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,S); from scene import Scene,B
from unity import SF
n=int(sys.argv[1]); s=Scene(iglevel(n)); L=s.L
d=s.data(s.bycls['AstarPath'][0]); ln=struct.unpack('<i',d[4:8])[0]; q=8+ln+(-ln%4); fid,pid=struct.unpack('<iq',d[q:q+12]); ext=L.ext[fid-1]
z=zipfile.ZipFile(IGOBB); names=set(z.namelist()); base='assets/bin/Data/'+ext
split=base not in names; SZ=1<<20
def rd(a,k):
    if not split: return z.read(base)[a:a+k]
    out=b''
    while k>0:
        c=z.read(f'{base}.split{a>>20}')[a&(SZ-1):(a&(SZ-1))+k]; assert c; out+=c; a+=len(c); k-=len(c)
    return out
h=rd(0,48); ms=struct.unpack('>I',h[20:24])[0]; open(IGW+f'/ed/h{n}','wb').write(rd(0,ms+64)); f=SF(IGW+f'/ed/h{n}'); o,sz,c=f.obj[pid]; assert c==49
t=rd(o,sz); l0=struct.unpack('<i',t[:4])[0]; name=t[4:4+l0].decode(); p=4+l0+(-l0%4); k=struct.unpack('<i',t[p:p+4])[0]; cache=t[p+4:p+4+k]; cz=zipfile.ZipFile(io.BytesIO(cache))
meta=cz.read('meta.json').decode(); e=cz.read('graph0_extra.binary'); cnt=struct.unpack('<i',e[:4])[0]; assert len(e)==4+24*cnt
P=[tuple(v/1000 for v in struct.unpack_from('<3i',e,16+24*i)) for i in range(cnt)]
root=[t2 for t2 in s.tr if s.name(t2)=='SplineRoot'][0]; ch=s.tr[root][4]; W=[s.world(c2) for c2 in ch]
gr=cz.read('graph_references.binary'); ids=struct.unpack(f'<{(len(gr)-4)//4}i',gr[4:]); id2={v:i for i,v in enumerate(ids)}
r=cz.read('graph0_references.binary'); p=0; links=set(); bad=0
for i in range(cnt):
    kk=struct.unpack_from('<i',r,p)[0]; p+=4
    for _ in range(max(kk,0)):
        tg,cost,edge=struct.unpack_from('<iIB',r,p); p+=9; j=id2[tg]; bad+=(j>=cnt)+(abs(cost-round(math.dist(P[i],P[j])*1000))>1); links.add((min(i,j),max(i,j)))
ok=p==len(r); same=len(W)==cnt; gap=max(math.dist(a,b2) for a,b2 in zip(P,W)) if same else -1
wd=[struct.unpack('<i',s.data(mb)[12:16])[0] for c2 in ch for cls,mb in s.mb[s.tr[c2][0]] if cls.endswith('SplineNode')]
json.dump({'level':n,'file':ext,'pathId':pid,'name':name,'nodes':ch,'pos':[[round(v,3) for v in w] for w in W],'links':sorted(links),'astar':s.bycls['AstarPath'][0]},open(IGW+f'/ed/r{n}.json','w'))
print(n,ext,pid,name,'cache',k,'pad after obj',sz-(p if False else 4+l0+(-l0%4)+4+k),'graphs','PointGraph' in meta.split('typeNames')[1][:40],'nodes',cnt,'scene',len(W),'gap',round(gap,4),'links',len(links),'bad',bad,'parsed',ok,'directions',dict(collections.Counter(wd)),'eocd comment',struct.unpack_from('<H',cache,cache.rindex(b'PK\5\6')+20)[0])
