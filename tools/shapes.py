import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys,os,struct,json,collections
S=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,S); from scene import Scene,B
n=int(sys.argv[1]); dbg=len(sys.argv)>2
s=Scene(iglevel(n)); L=s.L; b=L.b
FS=[4,2,1,1,2,2,1,1,2,2,4,4]
def mesh(pid):
    o=L.obj[pid][0]; name,p=L.string(o); k=struct.unpack('<i',b[p:p+4])[0]; p+=4
    subs=[struct.unpack('<IIiIII6f',b[p+48*i:p+48*i+48]) for i in range(k)]; p+=48*k
    z=struct.unpack('<8i',b[p:p+32]); assert z[:4]==(0,0,0,0) and z[4]==0 and z[5]==0 and z[7]==0,z; p+=32   # shapes, bindpose, bone hashes, root hash, bones aabb
    assert struct.unpack('<i',b[p:p+4])[0]==0; p+=4   # variable bone weights
    p+=4; fmt=struct.unpack('<i',b[p:p+4])[0]; p+=4
    ic=struct.unpack('<i',b[p:p+4])[0]; p+=4+ic; p+=-p%4
    vc,nc=struct.unpack('<Ii',b[p:p+8]); p+=8; assert nc==14,nc
    ch=[struct.unpack('<4B',b[p+4*i:p+4*i+4]) for i in range(nc)]; p+=4*nc
    assert ch[0][0]==0 and ch[0][2]==0 and ch[0][3]&15==3,ch[0]
    stride=sum(FS[f]*(d&15) for st,off,f,d in ch if st==0); ds=struct.unpack('<i',b[p:p+4])[0]; p+=4
    return dict(name=name,subs=subs,vc=vc,stride=stride,data=p,ds=ds,posoff=ch[0][1])
meshes={p:mesh(p) for p,v in L.obj.items() if v[2]==43 and v[1]>1000}
if dbg: print({p:(m['name'],len(m['subs']),m['vc'],m['stride']) for p,m in meshes.items()})
# find where MeshRenderer keeps (materials, firstSubMesh, subMeshCount)
rend=[]
for go,(nm,comps,act) in s.go.items():
    r=[c for c in comps if L.obj[c][2]==23]; f=[c for c in comps if L.obj[c][2]==33]
    if r and f:
        fid,mp=L.pptr(L.obj[f[0]][0]+12)
        if fid==0 and mp in meshes: rend.append((go,r[0],mp))
def sbi(r,mp,off):
    o=L.obj[r][0]+off; k=struct.unpack('<i',b[o:o+4])[0]
    if not 0<k<=32: return None
    o+=4+12*k; first,cnt=struct.unpack('<HH',b[o:o+4])
    return (first,cnt) if cnt==k and first+cnt<=len(meshes[mp]['subs']) else None
best=max(range(16,120,4),key=lambda off:sum(sbi(r,mp,off) is not None for _,r,mp in rend))
good=sum(sbi(r,mp,best) is not None for _,r,mp in rend)
def hull(pts):
    pts=sorted(set(pts))
    if len(pts)<3: return pts
    def half(ps):
        h=[]
        for p in ps:
            while len(h)>=2 and (h[-1][0]-h[-2][0])*(p[1]-h[-2][1])-(h[-1][1]-h[-2][1])*(p[0]-h[-2][0])<=0: h.pop()
            h.append(p)
        return h
    lo=half(pts); up=half(pts[::-1]); return lo[:-1]+up[:-1]
def simplify(h,eps=0.02):
    # drop points that barely change the outline
    out=list(h); ch=True
    while ch and len(out)>4:
        ch=False
        for i in range(len(out)):
            a,p,c=out[i-1],out[i],out[(i+1)%len(out)]
            ar=abs((p[0]-a[0])*(c[1]-a[1])-(p[1]-a[1])*(c[0]-a[0]))
            d=((c[0]-a[0])**2+(c[1]-a[1])**2)**.5
            if d>0 and ar/d<eps: out.pop(i); ch=True; break
    return out
out=[]; inside=tot=0; skip=collections.Counter()
for go,r,mp in rend:
    path=s.path(s.tr_of[go]); top=path.split('/')
    if not s.go[go][2] or top[0] not in('_Geometry','_Gameplay') or 'Terrain' in path or '/RoadRoot/' in path or '/Platforms/' in path or '/BuildZones/' in path or '/HiddenCrates/' in path: skip['excluded']+=1; continue
    q=sbi(r,mp,best)
    if not q: skip['no batch info']+=1; continue
    m=meshes[mp]; pts=[]; ymin=1e9; ymax=-1e9
    for i in range(q[0],q[0]+q[1]):
        fb,icnt,topo,bv,fv,vcnt,cx,cy,cz,ex,ey,ez=m['subs'][i]
        base=m['data']+fv*m['stride']+m['posoff']
        for j in range(vcnt):
            x,y,z=struct.unpack_from('<3f',b,base+j*m['stride']); pts.append((round(x,2),round(z,2))); ymin=min(ymin,y); ymax=max(ymax,y)
            tot+=1; inside+=abs(x-cx)<=ex+.01 and abs(y-cy)<=ey+.01 and abs(z-cz)<=ez+.01
    if not pts: continue
    h=simplify(hull(pts)); bg=top[1]=='Background' if len(top)>1 else False
    out.append({'n':s.go[go][0],'g':top[1] if top[0]=='_Geometry' else top[2] if len(top)>2 else top[1],'h':round(ymax,2),'b':round(ymin,2),'p':[c for pt in h for c in pt]})
json.dump(out,open(IGW+f'/ed/s{n}.json','w'),separators=(',',':'))
sz=os.path.getsize(IGW+f'/ed/s{n}.json'); hs=sorted(o['h'] for o in out)
print(n,'renderers',len(rend),'batch info found',good,'at offset',best,'shapes',len(out),dict(skip),'vertices inside own box',f'{inside}/{tot}','json',sz,'heights',hs[0] if hs else None,hs[len(hs)//2] if hs else None,hs[-1] if hs else None,'groups',dict(collections.Counter(o['g'] for o in out).most_common(12)))
