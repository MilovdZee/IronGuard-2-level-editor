import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
# Coloured enemy pictures for the Waves tab, drawn from the game's own 3D models and textures.
# Reads the app's shared file (a copy of assets/bin/Data/globalgamemanagers.assets from the APK, made by setup.py in work/ig2/ggm.assets), read-only.
#   python3 -I enemy_render.py <outdir> [enemy ...]     -> <outdir>/enemies.js  (IGE({name: dataURL}))
import sys,os,struct,json,math,base64,zlib,time
S=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,S); from unity import SF; import astc
f=SF(IGW+'/ig2/ggm.assets'); b=f.b
SIZE=160; SS=3
tr={}; tr_of={}
for pid,(o,sz,c) in f.obj.items():
    if c in (4,224): t=f.transform(pid); tr[pid]=t; tr_of[t[0]]=pid
def trs(q,pos,sc):
    x,y,z,w=q
    R=(1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w), 2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w), 2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y))
    return (R[0]*sc[0],R[1]*sc[1],R[2]*sc[2],pos[0], R[3]*sc[0],R[4]*sc[1],R[5]*sc[2],pos[1], R[6]*sc[0],R[7]*sc[1],R[8]*sc[2],pos[2])
def mul(A,B):
    return tuple(A[4*r]*B[c]+A[4*r+1]*B[4+c]+A[4*r+2]*B[8+c]+(A[4*r+3] if c==3 else 0) for r in range(3) for c in range(4))
def world(t):
    M=None
    while t:
        _,q,pos,sc,_,fa,_=tr[t]; L=trs(q,pos,sc); M=L if M is None else mul(L,M); t=fa
    return M
def strs(p):
    k=struct.unpack('<i',b[p:p+4])[0]; p+=4
    for _ in range(k): _,p=f.string(p)
    return p
def material(pid):
    o=f.obj[pid][0]; name,p=f.string(o); p+=12; p=strs(p); p=strs(p); p+=12
    q=struct.unpack('<i',b[p:p+4])[0]; p+=4
    for _ in range(q): _,p=f.string(p); _,p=f.string(p)
    p=strs(p); q=struct.unpack('<i',b[p:p+4])[0]; p+=4; tex={}
    for _ in range(q): nm,p=f.string(p); tex[nm]=f.pptr(p); p+=28
    for sz in (4,4):
        q=struct.unpack('<i',b[p:p+4])[0]; p+=4
        for _ in range(q): nm,p=f.string(p); p+=sz
    q=struct.unpack('<i',b[p:p+4])[0]; p+=4; col={}
    for _ in range(q): nm,p=f.string(p); col[nm]=struct.unpack('<4f',b[p:p+16]); p+=16
    return name,tex,col
BLK={48:4,49:5,50:6,51:8,52:10,53:12}; texc={}
def texture(pid,target):
    if (pid,target) in texc: return texc[(pid,target)]
    o,sz,c=f.obj[pid]; assert c==28; nm,q=f.string(o); hdr=struct.unpack('<7i',b[q:q+28]); w,h,isz,fmt=hdr[1],hdr[2],hdr[3],hdr[5]
    i=b.find(struct.pack('<I',isz),q+28,q+400)+4; assert i>3 and i+isz<=o+sz,(nm,'picture not in this file')
    lv=0
    while max(w,h)>>lv>target: lv+=1
    if fmt in BLK:
        d,W,H=astc.mip(b[i:i+isz],w,h,BLK[fmt],BLK[fmt],lv); px,bad=astc.decode(d,W,H,BLK[fmt],BLK[fmt]); assert not bad,(nm,bad)
    elif fmt==4:
        off=sum(max(1,w>>k)*max(1,h>>k)*4 for k in range(lv)); W=max(1,w>>lv); H=max(1,h>>lv); px=b[i+off:i+off+W*H*4]
    else: raise AssertionError((nm,'texture format',fmt))
    texc[(pid,target)]=(nm,W,H,bytes(px)); return texc[(pid,target)]
FS=[4,2,1,1,2,2,1,1,2,2,4,4]; FC='fe'  # channel formats: 0 float, 1 half
def mesh(pid):
    o=f.obj[pid][0]; name,p=f.string(o); k=struct.unpack('<i',b[p:p+4])[0]; p+=4
    subs=[struct.unpack('<IIiIII6f',b[p+48*i:p+48*i+48]) for i in range(k)]; p+=48*k
    n=struct.unpack('<i',b[p:p+4])[0]; p+=4+40*n; n=struct.unpack('<i',b[p:p+4])[0]; p+=4+12*n
    n=struct.unpack('<i',b[p:p+4])[0]; p+=4
    for _ in range(n): _,p=f.string(p); p+=12
    n=struct.unpack('<i',b[p:p+4])[0]; p+=4+4*n
    nb=struct.unpack('<i',b[p:p+4])[0]; p+=4; bind=[struct.unpack('<16f',b[p+64*i:p+64*i+64]) for i in range(nb)]; p+=64*nb
    n=struct.unpack('<i',b[p:p+4])[0]; p+=4+4*n; p+=4
    n=struct.unpack('<i',b[p:p+4])[0]; p+=4+24*n; n=struct.unpack('<i',b[p:p+4])[0]; p+=4+4*n
    comp=b[p]; p+=4; assert comp==0,(name,'compressed mesh')
    fmt=struct.unpack('<i',b[p:p+4])[0]; p+=4; ic=struct.unpack('<i',b[p:p+4])[0]; p+=4; ib=p; p+=ic; p+=-p%4
    vc,nc=struct.unpack('<Ii',b[p:p+8]); p+=8; assert 0<nc<=14,(name,nc); ch=[struct.unpack('<4B',b[p+4*i:p+4*i+4]) for i in range(nc)]; p+=4*nc
    ds=struct.unpack('<i',b[p:p+4])[0]; p+=4
    ns=max(c[0] for c in ch if c[3]&15)+1; stride=[sum(FS[c[2]]*(c[3]&15) for c in ch if c[0]==s and c[3]&15) for s in range(ns)]; so=[]; q=0
    for s in range(ns): so.append(q); q+=vc*stride[s]; q+=-q%16
    assert so[-1]+vc*stride[-1]<=ds,(name,'vertex data')
    def col(ci,nd):
        st,off,fm,dim=ch[ci]; dim&=15; assert dim>=nd and fm in (0,1),(name,'channel',ci,fm,dim)
        base=p+so[st]+off; s=stride[st]; F='<%d%s'%(nd,FC[fm]); return [struct.unpack_from(F,b,base+v*s) for v in range(vc)]
    pos=col(0,3); nrm=col(1,3); uv=col(4,2) if nc>4 and ch[4][3]&15 else [(0,0)]*vc
    isz=2 if fmt==0 else 4; tris=[]
    for fb,icnt,topo,bv,fv,vcnt,*_ in subs:
        assert topo==0,(name,'not triangles'); idx=struct.unpack_from('<%d%s'%(icnt,'H' if isz==2 else 'I'),b,ib+fb); tris.append([i+bv for i in idx])
    return dict(name=name,pos=pos,nrm=nrm,uv=uv,tris=tris,bind=bind)
def parts(root):
    """renderers below a root transform: [(matrix, mesh, [material ids], path)]"""
    out=[]; stack=[(root,'')]
    while stack:
        t,pth=stack.pop(); go=tr[t][0]; nm,comps,act=f.gameobject(go)
        if not act: continue
        for c in tr[t][4]: stack.append((c,pth+'/'+nm))
        for c in comps:
            o,sz,cl=f.obj[c]
            if cl not in (23,137) or not b[o+12]: continue
            k=struct.unpack('<i',b[o+68:o+72])[0]; mats=[f.pptr(o+72+12*j)[1] for j in range(k)] if 0<k<9 else []
            if cl==23:
                mf=[x for x in comps if f.obj[x][2]==33]
                if not mf: continue
                fi,mp=f.pptr(f.obj[mf[0]][0]+12)
                if fi or mp not in f.obj: continue
                out.append((world(t),mesh(mp),mats,pth+'/'+nm,''))
            else:
                for q in range(o+72+12*k,o+sz-15,4):
                    fi,mp=f.pptr(q)
                    if fi==0 and mp in f.obj and f.obj[mp][2]==43: break
                else: continue
                m=mesh(mp); nbn=struct.unpack('<i',b[q+12:q+16])[0]; bones=[f.pptr(q+16+12*j)[1] for j in range(nbn)]
                assert nbn==len(m['bind']) and all(x in tr for x in bones),(nm,'bones',nbn,len(m['bind']))
                # skinned: every bone times its bind matrix gives the same matrix while the model stands in its rest pose
                Ms=[]
                for bn,B in zip(bones,m['bind']):
                    Bm=tuple(B[c*4+r] for r in range(3) for c in range(4)); Ms.append(mul(world(bn),Bm))
                dev=max(abs(a-c) for M in Ms for a,c in zip(M,Ms[0]))
                out.append((Ms[0],m,mats,pth+'/'+nm,'skinned, %d bones, pose differs %.3f'%(nbn,dev)))
    return out
def png4(w,h,rgba):
    raw=b''.join(b'\0'+rgba[y*w*4:(y+1)*w*4] for y in range(h))
    def ch(t,d): return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+ch(b'IDAT',zlib.compress(raw,9))+ch(b'IEND',b'')
def norm(v): l=math.sqrt(sum(x*x for x in v)) or 1; return tuple(x/l for x in v)
def cross(a,c): return (a[1]*c[2]-a[2]*c[1],a[2]*c[0]-a[0]*c[2],a[0]*c[1]-a[1]*c[0])
def render(root,cam=(1.0,0.75,1.6),log=print):
    D=norm(tuple(-x for x in cam)); Rv=norm(cross((0,1,0),D)); U=cross(D,Rv); Lg=norm((Rv[0]*-.5+U[0]*.8-D[0]*.6,Rv[1]*-.5+U[1]*.8-D[1]*.6,Rv[2]*-.5+U[2]*.8-D[2]*.6))
    jobs=[]
    for M,m,mats,pth,note in parts(root):
        for si,tl in enumerate(m['tris']):
            if si>=len(mats) or mats[si] not in f.obj or f.obj[mats[si]][2]!=21: continue
            mn,tex,col=material(mats[si]); a=tex.get('_BaseMap') or tex.get('_MainTex')
            if not a or a[0] or a[1] not in f.obj: log('   skipped',pth,mn); continue
            e=tex.get('_EmissionMap'); ec=col.get('_EmissionColor',(0,0,0,1)); tint=col.get('_BaseColor') or col.get('_Color') or (1,1,1,1)
            A=texture(a[1],512); E=texture(e[1],256) if e and e[0]==0 and e[1] in f.obj and max(ec[:3])>0 else None
            vs=[]
            for (x,y,z),(nx,ny,nz),(u,v) in zip(m['pos'],m['nrm'],m['uv']):
                wx=M[0]*x+M[1]*y+M[2]*z+M[3]; wy=M[4]*x+M[5]*y+M[6]*z+M[7]; wz=M[8]*x+M[9]*y+M[10]*z+M[11]
                n=norm((M[0]*nx+M[1]*ny+M[2]*nz,M[4]*nx+M[5]*ny+M[6]*nz,M[8]*nx+M[9]*ny+M[10]*nz))
                vs.append((wx*Rv[0]+wy*Rv[1]+wz*Rv[2],wx*U[0]+wy*U[1]+wz*U[2],wx*D[0]+wy*D[1]+wz*D[2],n[0]*Lg[0]+n[1]*Lg[1]+n[2]*Lg[2],u,v))
            jobs.append((vs,tl,A,E,tuple(min(1,c) for c in ec[:3]),tint[:3])); log('  ',pth,m['name'],len(vs),'points',len(tl)//3,'triangles |',mn,A[0],E[0] if E else '-',note)
    assert jobs,'nothing to draw'
    xs=[v[0] for j in jobs for v in j[0]]; ys=[v[1] for j in jobs for v in j[0]]; W=SIZE*SS
    sc=(W-4*SS)/max(max(xs)-min(xs),max(ys)-min(ys)); cx=(max(xs)+min(xs))/2; cy=(max(ys)+min(ys))/2
    zb=[1e30]*(W*W); img=bytearray(W*W*3); cov=bytearray(W*W)
    for vs,tl,A,E,ec,tint in jobs:
        an,aw,ah,ap=A; P=[((v[0]-cx)*sc+W/2,W/2-(v[1]-cy)*sc,v[2],v[3],v[4],v[5]) for v in vs]
        for t in range(0,len(tl)-2,3):
            p0=P[tl[t]]; p1=P[tl[t+1]]; p2=P[tl[t+2]]
            x0,y0=p0[0],p0[1]; x1,y1=p1[0],p1[1]; x2,y2=p2[0],p2[1]
            ar=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
            if abs(ar)<1e-9: continue
            ia=1/ar; xa=max(0,int(min(x0,x1,x2))); xb=min(W-1,int(max(x0,x1,x2))); ya=max(0,int(min(y0,y1,y2))); yb=min(W-1,int(max(y0,y1,y2)))
            for py in range(ya,yb+1):
                fy=py+.5; row=py*W
                for px in range(xa,xb+1):
                    fx=px+.5
                    w1=((fx-x0)*(y2-y0)-(x2-x0)*(fy-y0))*ia
                    if w1<0: continue
                    w2=((x1-x0)*(fy-y0)-(fx-x0)*(y1-y0))*ia
                    if w2<0: continue
                    w0=1-w1-w2
                    if w0<0: continue
                    z=w0*p0[2]+w1*p1[2]+w2*p2[2]; i=row+px
                    if z>=zb[i]: continue
                    zb[i]=z; cov[i]=1
                    lt=w0*p0[3]+w1*p1[3]+w2*p2[3]; lt=.42+.78*(lt if lt>0 else -lt*.25)
                    u=w0*p0[4]+w1*p1[4]+w2*p2[4]; v=w0*p0[5]+w1*p1[5]+w2*p2[5]
                    q=(int(v*ah)%ah*aw+int(u*aw)%aw)*4
                    r=ap[q]*lt*tint[0]; g=ap[q+1]*lt*tint[1]; bl=ap[q+2]*lt*tint[2]
                    if E:
                        q=(int(v*E[2])%E[2]*E[1]+int(u*E[1])%E[1])*4; ep=E[3]; r+=ep[q]*ec[0]*1.6; g+=ep[q+1]*ec[1]*1.6; bl+=ep[q+2]*ec[2]*1.6
                    i*=3; img[i]=255 if r>255 else int(r); img[i+1]=255 if g>255 else int(g); img[i+2]=255 if bl>255 else int(bl)
    out=bytearray(SIZE*SIZE*4); n2=SS*SS
    for Y in range(SIZE):
        for X in range(SIZE):
            r=g=bl=c=0
            for dy in range(SS):
                i=(Y*SS+dy)*W+X*SS
                for dx in range(SS):
                    if cov[i+dx]: j=(i+dx)*3; r+=img[j]; g+=img[j+1]; bl+=img[j+2]; c+=1
            if c: o=(Y*SIZE+X)*4; out[o]=r//c; out[o+1]=g//c; out[o+2]=bl//c; out[o+3]=255*c//n2
    return bytes(out)
if __name__=='__main__':
    NAMES=[e[0] for e in json.load(open(IGW+'/ed/enemies.json'))['list']]; want=sys.argv[2:] or NAMES; out={}
    roots={f.gameobject(t[0])[0]:pid for pid,t in tr.items() if not t[5]}
    for nm in want:
        t0=time.time(); print(nm); px=render(roots[nm]); d=png4(SIZE,SIZE,px); out[nm]='data:image/png;base64,'+base64.b64encode(d).decode()
        open(sys.argv[1]+'/'+nm+'.png','wb').write(d); print('   %d bytes, %.0f s'%(len(d),time.time()-t0),flush=True)
    if not sys.argv[2:]: open(sys.argv[1]+'/enemies.js','w').write('IGE('+json.dumps(out,separators=(',',':'))+');\n'); print(len(out),'pictures',os.path.getsize(sys.argv[1]+'/enemies.js'))
