import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys,os,struct,json,collections,zipfile,zlib,base64,math
S=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,S); from scene import Scene,B
from unity import SF
n=int(sys.argv[1]); out=sys.argv[2] if len(sys.argv)>2 else None
Z=zipfile.ZipFile(IGOBB); NAMES=set(Z.namelist()); files={}
def load(name):
    if name not in files:
        base='assets/bin/Data/'+name; f=None
        if name=='globalgamemanagers.assets': f=igggm()
        elif base in NAMES: f=SF(Z.read(base))
        elif base+'.split0' in NAMES:
            parts=[]; k=0
            while f'{base}.split{k}' in NAMES: parts.append(Z.read(f'{base}.split{k}')); k+=1
            f=SF(b''.join(parts))
        files[name]=f
    return files[name]
def ref(f,fid,pid):
    if pid==0: return None
    g=f if fid==0 else load(f.ext[fid-1]) if fid-1<len(f.ext) else None
    return (g,pid) if g and pid in g.obj else None
texc={}
def texcol(g,pid):
    k=(id(g),pid)
    if k not in texc:
        o,sz,c=g.obj[pid]; b=g.b; c=None
        if g.obj[pid][2]==28:
            name,p=g.string(o); fmt=struct.unpack('<i',b[p+20:p+24])[0]; tail=b[o+sz-96:o+sz]; i=tail.rfind(b'\xfc\xfd\xff\xff\xff\xff\xff\xff')
            if fmt>=48 and i>=0 and i+16<=len(tail): c=tuple(v/65535 for v in struct.unpack('<4H',tail[i+8:i+16]))[:3]
            elif fmt in(3,4,5):
                sp=p+28; # find image data end: stream data (16 bytes) at the object end
                e=o+sz-16; isz=struct.unpack('<I',b[p+12:p+16])[0]; e-=(-isz)%4 if False else 0
                px=b[e-4:e] if fmt in(4,5) else b[e-3:e]+b'\xff'
                while px==b'\0\0\0\0' and e>o: e-=1; px=b[e-4:e]
                c=tuple(v/255 for v in (px[1:4] if fmt==5 else px[:3]))
            texc[k]=(c,name,fmt)
        else: texc[k]=(None,'?',-1)
    return texc[k]
def strs(f,p):
    k=struct.unpack('<i',f.b[p:p+4])[0]; p+=4
    for _ in range(k): _,p=f.string(p)
    return p
matc={}
def material(f,pid):
    k=(id(f),pid)
    if k in matc: return matc[k]
    b=f.b; o=f.obj[pid][0]; name,p=f.string(o); p+=12; p=strs(f,p); p=strs(f,p); p+=12
    q=struct.unpack('<i',b[p:p+4])[0]; p+=4
    for _ in range(q): _,p=f.string(p); _,p=f.string(p)
    p=strs(f,p); q=struct.unpack('<i',b[p:p+4])[0]; p+=4; tex={}
    for _ in range(q): nm,p=f.string(p); tex[nm]=f.pptr(p); p+=28
    for sz in (4,4):
        q=struct.unpack('<i',b[p:p+4])[0]; p+=4
        for _ in range(q): nm,p=f.string(p); p+=sz
    q=struct.unpack('<i',b[p:p+4])[0]; p+=4; col={}
    for _ in range(q): nm,p=f.string(p); col[nm]=struct.unpack('<4f',b[p:p+16]); p+=16
    base=None; src=None
    for key in ('_Diffuse','_BaseMap','_MainTex','_Albedo','_BaseColorMap'):
        r=key in tex and ref(f,*tex[key])
        if r:
            c,tn,fmt=texcol(*r); src=(key,tn,fmt)
            if c: base=c; break
    if base is None:
        cs=[]
        for key,v in tex.items():
            r=ref(f,*v)
            if r:
                c,tn,fmt=texcol(*r)
                if c and not any(w in (key+tn).lower() for w in ('normal','mask','control','splat','_n','_ms','metal','emis','_e','noise','lut')): cs.append(c); src=(key,tn,fmt)
        if cs: base=tuple(sum(c[i] for c in cs)/len(cs) for i in range(3))
        if len(sys.argv)>3: print('fallback',name,{k:(texcol(*ref(f,*v))[1:] if ref(f,*v) else v) for k,v in tex.items()},cs)
    tint=col.get('_BaseColor') or col.get('_Color') or col.get('_MainColor') or (1,1,1,1)
    snow=None
    if '_Snow' in tex:
        r=ref(f,*tex['_Snow']); snow=(r and texcol(*r)[0]) or (0.9,0.92,0.95)
    known=base is not None
    if base is None: base=(0.55,0.55,0.55) if tex else (1,1,1)
    c=tuple(min(1,max(0,a*t)) for a,t in zip(base,tint[:3]))
    matc[k]=dict(name=name,col=c,snow=snow,known=known or not any(v[1] for v in tex.values()),src=src,alpha=tint[3]); return matc[k]
s=Scene(iglevel(n)); L=s.L; b=L.b
FS=[4,2,1,1,2,2,1,1,2,2,4,4]
def mesh(pid,F=None):
    F=F or L; b=F.b
    o=F.obj[pid][0]; name,p=F.string(o); k=struct.unpack('<i',b[p:p+4])[0]; p+=4
    subs=[struct.unpack('<IIiIII6f',b[p+48*i:p+48*i+48]) for i in range(k)]; p+=48*k
    z=struct.unpack('<9i',b[p:p+36]); assert z[:6]==(0,0,0,0,0,0) and z[7]==0 and z[8]==0,'skinned or blend shapes'
    p+=36; comp=b[p]; p+=4
    fmt=struct.unpack('<i',b[p:p+4])[0]; p+=4; ic=struct.unpack('<i',b[p:p+4])[0]; p+=4; ib=p; p+=ic; p+=-p%4
    vc,nc=struct.unpack('<Ii',b[p:p+8]); p+=8; assert 0<nc<=14; ch=[struct.unpack('<4B',b[p+4*i:p+4*i+4]) for i in range(nc)]; p+=4*nc
    stride=sum(FS[f]*(d&15) for st,off,f,d in ch if st==0); ds=struct.unpack('<i',b[p:p+4])[0]; p+=4
    if comp: return packed(b,p+ds+(-ds%4),subs,fmt)
    assert ch[0][0]==0 and ch[0][2]==0 and ch[0][3]&15==3 and ch[1][0]==0 and ch[1][3]&15>=3 and ch[1][2] in(0,1),'vertex layout'
    assert ds>=vc*stride and all(c[0]==0 for c in ch if c[3]),'vertex data elsewhere'
    nf='<3f' if ch[1][2]==0 else '<3e'; no=ch[1][1]; isz=2 if fmt==0 else 4
    return dict(subs=subs,idx=lambda fb,n_: struct.unpack_from(f'<{n_}{"H" if isz==2 else "I"}',b,ib+fb),
                pos=lambda v: struct.unpack_from('<3f',b,p+v*stride),nrm=lambda v: struct.unpack_from(nf,b,p+v*stride+no))
def pbv(b,p,isfloat):
    n=struct.unpack('<I',b[p:p+4])[0]; p+=4; rng=start=0
    if isfloat: rng,start=struct.unpack('<2f',b[p:p+8]); p+=8
    l=struct.unpack('<I',b[p:p+4])[0]; d=b[p+4:p+4+l]; p+=4+l; p+=-p%4; bits=b[p]; p+=4
    vals=[]
    if n and bits:
        big=int.from_bytes(d,'little'); mask=(1<<bits)-1; vals=[(big>>(i*bits))&mask for i in range(n)]
        if isfloat: vals=[start+v/mask*rng for v in vals]
    return vals,p
def packed(b,p,subs,fmt):
    V,p=pbv(b,p,True); _,p=pbv(b,p,True); _,p=pbv(b,p,True); _,p=pbv(b,p,True); _,p=pbv(b,p,False); _,p=pbv(b,p,False); _,p=pbv(b,p,False); _,p=pbv(b,p,True); _,p=pbv(b,p,False); T,p=pbv(b,p,False)
    assert V and T and len(V)%3==0,'packed mesh empty'
    nv=len(V)//3; Nn=[[0.0,0.0,0.0] for _ in range(nv)]
    for t in range(0,len(T)-2,3):
        a,c,d=T[t:t+3]; ax,ay,az=V[3*a:3*a+3]; ux,uy,uz=V[3*c]-ax,V[3*c+1]-ay,V[3*c+2]-az; vx,vy,vz=V[3*d]-ax,V[3*d+1]-ay,V[3*d+2]-az
        n_=(uy*vz-uz*vy,uz*vx-ux*vz,ux*vy-uy*vx)
        for i in (a,c,d):
            Nn[i][0]+=n_[0]; Nn[i][1]+=n_[1]; Nn[i][2]+=n_[2]
    def nrm(v):
        x,y,z=Nn[v]; l=math.sqrt(x*x+y*y+z*z) or 1; return (x/l,y/l,z/l)
    isz=2 if fmt==0 else 4
    return dict(subs=subs,idx=lambda fb,n_: T[fb//isz:fb//isz+n_],pos=lambda v: tuple(V[3*v:3*v+3]),nrm=nrm)
meshes={p:mesh(p) for p,v in L.obj.items() if v[2]==43 and v[1]>1000}
SKIP=('BuildZones','HiddenCrates','Platforms/','Hologram','XR','Tutorial','Spline','bg_clouds','tunnel_shader','QuadFade','Debug','Marker','Alert','Fade','Vignette')
def rot(q,v):
    x,y,z,w=q; vx,vy,vz=v; tx=2*(y*vz-z*vy); ty=2*(z*vx-x*vz); tz=2*(x*vy-y*vx)
    return (vx+w*tx+y*tz-z*ty, vy+w*ty+z*tx-x*tz, vz+w*tz+x*ty-y*tx)
def chain(t):
    c=[]
    while t: _,q,pos,sc,_,fa,_=s.tr[t]; c.append((q,pos,sc)); t=fa
    return c
extm={}; objs=[]; units=[]; uix={}; MESHNO={p:i+1 for i,p in enumerate(sorted(meshes))}
P=[];N=[];C=[];I=[[],[]]; vmap={}; stats=collections.Counter(); unknown=collections.Counter(); used=collections.Counter(); other=collections.Counter(); FAR=130.0
for go,(nm,comps,act) in s.go.items():
    r=[c for c in comps if L.obj[c][2]==23]; f=[c for c in comps if L.obj[c][2]==33]
    if not (r and f): continue
    fid,mp=L.pptr(L.obj[f[0]][0]+12)
    ch_=None
    if fid:
        path=s.path(s.tr_of[go]); g=ref(L,fid,mp)
        if g and g[0].obj[mp][2]==43 and not any(k in path for k in SKIP):
            try:
                if (id(g[0]),mp) not in extm: extm[(id(g[0]),mp)]=mesh(mp,g[0])
                ch_=chain(s.tr_of[go])
            except AssertionError as e: stats['loose skipped: '+str(e)]+=1
            except Exception as e: stats['loose failed']+=1
    if ch_ is None and (fid or mp not in meshes):
        stats['other mesh']+=1
        if len(sys.argv)>3:
            import re; other[re.sub(r'[ _(]*\d+\)?$','',s.path(s.tr_of[go]).split('/')[1] if '/' in s.path(s.tr_of[go]) else nm)+'/'+re.sub(r'[ _(]*\d+\)?$','',nm)]+=1
        continue
    t=s.tr_of[go]; path=s.path(t); alive=True; tt=t
    while tt: alive=alive and s.go[s.tr[tt][0]][2]; tt=s.tr[tt][5]
    if not alive or not b[L.obj[r[0]][0]+12]: stats['inactive']+=1; continue
    o=L.obj[r[0]][0]+68; k=struct.unpack('<i',b[o:o+4])[0]
    if not 0<k<=32: stats['odd']+=1; continue
    first,cnt=struct.unpack('<HH',b[o+4+12*k:o+8+12*k])
    if ch_ is not None: m=extm[(id(g[0]),mp)]; first=0; k=min(k,len(m['subs'])); stats['loose objects']+=1
    else:
        m=meshes[mp]
        if cnt!=k or first+cnt>len(m['subs']): stats['odd']+=1; continue
    back=1 if '/Background' in path or path.startswith('_Geometry/Background') else 0
    o0=len(I[back]); mnames=[]; pth=s.path(s.tr_of[go]).split('/')
    for j in range(k):
        mr=ref(L,*struct.unpack('<iq',b[o+4+12*j:o+16+12*j])); mat=material(*mr) if mr else dict(name='?',col=(.6,.6,.6),snow=None,known=False,alpha=1)
        if not mat['known']: unknown[mat['name']+' '+str(mat.get('src'))]+=1
        used[mat['name']]+=1; mnames.append(mat['name'])
        fb,icnt,topo,bv,fv,vcnt=m['subs'][first+j][:6]
        if topo!=0: stats['not triangles']+=1; continue
        idx=m['idx'](fb,icnt)
        col=mat['col']; sn=mat['snow']
        cc=(round(col[0]*255),round(col[1]*255),round(col[2]*255),255 if sn else 0)
        for t0 in range(0,icnt-2,3):
          tri=idx[t0:t0+3]
          vs=[]
          for i in tri:
            v=i+bv; key=(go if ch_ is not None else mp,v,cc)
            g=vmap.get(key)
            if g is None:
                pp=m['pos'](v); nn=m['nrm'](v)
                if ch_ is not None:
                    for q_,pos_,sc_ in ch_:
                        pp=tuple(a+c for a,c in zip(rot(q_,tuple(a*c for a,c in zip(pp,sc_))),pos_)); nn=rot(q_,tuple(a/c if c else 0 for a,c in zip(nn,sc_)))
                    l=math.sqrt(sum(a*a for a in nn)) or 1; nn=tuple(a/l for a in nn)
                g=vmap[key]=len(P); P.append(pp); N.append(nn); C.append(cc)
            vs.append(g)
          if any(max(abs(c) for c in P[g]) >FAR for g in vs): stats['far tris dropped']+=1; continue
          I[back].append(vs[0]); I[back].append(vs[1]); I[back].append(vs[2])
        stats['parts']+=1
    if len(I[back])>o0:
        u=-1
        up=-1
        if pth[0]=='_Geometry' and len(pth)>=3 and pth[1]!='Background' and not pth[1].startswith('Terrain') and not back: up=len(pth)-3
        elif pth[:3]==['_Gameplay','Pathfinding','RoadRoot'] and len(pth)>=4: up=len(pth)-4
        elif pth[:2]==['_Gameplay','Pathfinding'] and len(pth)>=3 and pth[2].startswith(('PathBlocker','RoadBlocker')): up=len(pth)-3
        elif pth[:2]==['_Gameplay','LevelObjects'] and len(pth)>=3 and pth[2].startswith('Mineral'): up=len(pth)-3   # the stones the player blasts: one unit each, so they can be moved
        if up>=0:
            ut=s.tr_of[go]
            for _ in range(up): ut=s.tr[ut][5]
            if ut not in uix: uix[ut]=len(units); units.append([ut,s.name(ut)]+[round(v,4) for v in s.world(ut)])
            u=uix[ut]
        objs.append([nm,pth[1] if len(pth)>2 else pth[0],0 if ch_ is not None else MESHNO[mp],back,o0,len(I[back])-o0,', '.join(dict.fromkeys(mnames)),u])
# movable objects: own little models, stored relative to the object's place
items=json.load(open(IGW+f'/ed/l{n}.json')); items=items['items'] if isinstance(items,dict) else items
props=[]; I2=[]
for it in items:
    if it['kind'] not in ('platform','zone','crate'): continue
    root=it['id']; org=s.world(root); start=len(I2); todo=[root]
    while todo:
        t=todo.pop(); go=s.tr[t][0]; nm,comps,act=s.go[go]
        if not act and t!=root and it['kind']!='zone': continue
        todo+=s.tr[t][4]
        if any(w in nm for w in ('Hologram','shadow','_ao')): continue
        r=[c for c in comps if L.obj[c][2]==23]; fl=[c for c in comps if L.obj[c][2]==33]
        if not (r and fl): continue
        fid,mp=L.pptr(L.obj[fl[0]][0]+12); g=ref(L,fid,mp)
        if not g or g[0].obj[mp][2]!=43: continue
        try:
            if (id(g[0]),mp) not in extm: extm[(id(g[0]),mp)]=mesh(mp,g[0])
        except Exception as e: stats['item mesh skipped']+=1; continue
        m=extm[(id(g[0]),mp)]; ch_=chain(t); o=L.obj[r[0]][0]+68; k=struct.unpack('<i',b[o:o+4])[0]
        for j in range(min(k,len(m['subs'])) if 0<k<=32 else 0):
            mr=ref(L,*struct.unpack('<iq',b[o+4+12*j:o+16+12*j])); col=material(*mr)['col'] if mr else (.7,.7,.7)
            if it['kind']=='zone': col=(.15,.72,.38)
            cc=(round(col[0]*255),round(col[1]*255),round(col[2]*255),0)
            fb,icnt,topo,bv,fv,vcnt=m['subs'][j][:6]
            if topo!=0: continue
            loc={}
            for i in m['idx'](fb,icnt):
                v=i+bv; gi=loc.get(v)
                if gi is None:
                    pp=m['pos'](v); nn=m['nrm'](v)
                    for q_,pos_,sc_ in ch_:
                        pp=tuple(a+c for a,c in zip(rot(q_,tuple(a*c for a,c in zip(pp,sc_))),pos_)); nn=rot(q_,tuple(a/c if c else 0 for a,c in zip(nn,sc_)))
                    l=math.sqrt(sum(a*a for a in nn)) or 1
                    gi=loc[v]=len(P); P.append(tuple(a-c for a,c in zip(pp,org))); N.append(tuple(a/l for a in nn)); C.append(cc)
                I2.append(gi)
    if len(I2)>start: props.append((root,len(I[0])+len(I[1])+start,len(I2)-start)); stats['item models '+it['kind']]+=1
mx=FAR; sc=mx/32767; P=[tuple(max(-FAR,min(FAR,c)) for c in p) for p in P]
pos=struct.pack(f'<{len(P)*3}h',*[round(c/sc) for p in P for c in p])
nrm=struct.pack(f'<{len(P)*4}b',*[v for q in N for v in (*(max(-127,min(127,round(c*127))) for c in q),0)])
col=bytes(v for c in C for v in c); idx=struct.pack(f'<{len(I[0])+len(I[1])+len(I2)}I',*I[0],*I[1],*I2)+b''.join(struct.pack('<3I',*p) for p in props)
head=struct.pack('<4sIIIfII',b'IGM2',len(P),len(I[0]),len(I[1]),sc,len(I2),len(props)); raw=head+pos+(b'\0\0' if len(pos)%4 else b'')+nrm+col+idx
co=zlib.compressobj(9,8,-15); z=co.compress(raw)+co.flush()
ys=sorted(p[1] for p in P)
print(n,'verts',len(P),'tris',len(I[0])//3,'+backdrop',len(I[1])//3,dict(stats),'raw',len(raw),'packed',len(z),'extent',round(mx,1),'heights',round(ys[0],2),round(ys[len(ys)//2],2),round(ys[-1],2),'materials',len(used),'objects',len(objs),'movable units',len(units),'alone',sum(o[2]==0 for o in objs),'combined models',len(meshes),'colour unknown',dict(unknown),dict(other.most_common(25)))
if len(sys.argv)>3: print({k:(tuple(round(c,2) for c in v['col']),bool(v['snow']),v['src']) for k,v in ((m['name'],m) for m in matc.values())})
if out:
    os.makedirs(out,exist_ok=True); 
    for ob in objs:
        if ob[3]: ob[4]+=len(I[0])
    open(f'{out}/level_{n:02d}.js','w').write(f'IGM({n},"'+base64.b64encode(z).decode()+'",'+json.dumps(objs,separators=(',',':'))+','+json.dumps(units,separators=(',',':'))+');\n')
