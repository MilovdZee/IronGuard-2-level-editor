import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
# floor of a level: the terrain's paint map (which of up to four ground materials shows where) -> models/floor_NN.js for the editor
import sys,os,struct,zlib,base64,json,re
S=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,S); import floor2
RES=512
import astc,hashlib
GT={}; GH={}   # (file id, path id) -> (key, average, why not); key -> content hash
def ground(f,p,out,fn):
    """decode one ground picture at about 256 points wide -> models/ground_<key>.js; returns (key, average colour, reason if none)"""
    if (fn,p) in GT: return GT[(fn,p)]
    o,sz,c=f.obj[p]; nm,q=f.string(o); hdr=struct.unpack('<7i',f.b[q:q+28]); w,h,isz,fmt,mips=hdr[1],hdr[2],hdr[3],hdr[5],hdr[6]
    i=f.b.find(struct.pack('<I',isz),q+28,q+400) if isz>0 else -1; res=(None,None,'format %d, %dx%d, size %d'%(fmt,w,h,isz))
    lvl=0
    while max(w,h)>>lvl>256 and lvl<mips-1: lvl+=1
    px=None
    if i>=0 and fmt in (48,49,50,51,52,53):
        bs={48:4,49:5,50:6,51:8,52:10,53:12}[fmt]; md,W,H=astc.mip(f.b[i+4:i+4+isz],w,h,bs,bs,lvl); px,bad=astc.decode(md,W,H,bs,bs)
        if bad: px=None; res=(None,None,'%d blocks not decoded'%bad)
        else: rgb=bytes(b for j in range(0,len(px),4) for b in px[j:j+3])
    elif i>=0 and fmt in (3,4,5):
        n=3 if fmt==3 else 4; o0=1 if fmt==5 else 0; off=sum(max(1,w>>k)*max(1,h>>k)*n for k in range(lvl)); W=max(1,w>>lvl); H=max(1,h>>lvl)
        raw=f.b[i+4+off:i+4+off+W*H*n]; rgb=bytes(raw[j*n+o0+c_] for j in range(W*H) for c_ in range(3)); px=rgb
    if px is not None and max(W,H)<=512:
        key=re.sub(r'[^A-Za-z0-9]+','_',nm).strip('_'); hs=hashlib.sha1(rgb).hexdigest(); k2=key; j=2
        while k2 in GH and GH[k2]!=hs: k2=key+'_'+str(j); j+=1
        key=k2; GH[key]=hs; avg=[sum(rgb[c_::3])/(W*H) for c_ in range(3)]
        if out: open(os.path.dirname(out)+'/ground_'+key+'.js','w').write('IGT('+json.dumps(key)+','+json.dumps('data:image/png;base64,'+base64.b64encode(png(W,H,rgb)).decode())+');\n')
        res=(key,avg,'')
    GT[(fn,p)]=res; return res
def png(w,h,rgb,n=3):
    raw=b''.join(b'\0'+rgb[y*w*n:(y+1)*w*n] for y in range(h))
    def ch(t,d): return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2 if n==3 else 0,0,0,0))+ch(b'IDAT',zlib.compress(raw,9))+ch(b'IEND',b'')
def export(n,out):
    notes=[]; ds=floor2.info(n); assert len(ds)==1,('terrain objects',len(ds)); d=ds[0]; g=d['g']
    tf,tpid,to,tsz,data,w,h,isz,fmt,mips,tname=d['splat']
    assert (w,h,fmt)==(1024,1024,4) and to+tsz-(data+isz)==16,(w,h,fmt,to+tsz-(data+isz))
    assert not any(k in d['tex'] for k in ('_T2M_SplatMap_1','_T2M_SplatMap_2')),'more than one paint map'
    # where the terrain lies, and whether the paint map is laid flat over it
    F,mp=d['mesh']; b=F.b; o=F.obj[mp][0]; name,p=F.string(o); k=struct.unpack('<i',b[p:p+4])[0]; p+=4+48*k+36; comp=b[p]; p+=8
    ic=struct.unpack('<i',b[p:p+4])[0]; p+=4+ic; p+=-p%4; vc,nc=struct.unpack('<Ii',b[p:p+8]); p+=8+4*nc; dsz=struct.unpack('<i',b[p:p+4])[0]; p+=4+dsz; p+=-p%4
    assert comp, 'terrain mesh not packed'
    V,p=g['pbv'](b,p,True); UV,p=g['pbv'](b,p,True); nv=len(V)//3
    def world(pp):
        for q_,pos_,sc_ in d['chain']: pp=tuple(a+c for a,c in zip(g['rot'](q_,tuple(a*c for a,c in zip(pp,sc_))),pos_))
        return pp
    W=[world(tuple(V[3*i:3*i+3])) for i in range(nv)]
    x0=min(v[0] for v in W); x1=max(v[0] for v in W); z0=min(v[2] for v in W); z1=max(v[2] for v in W)
    err=max(max(abs(UV[2*i]-(W[i][0]-x0)/(x1-x0)),abs(UV[2*i+1]-(W[i][2]-z0)/(z1-z0))) for i in range(nv)) if len(UV)>=2*nv else None
    layers=[]
    for kk in range(4):
        r=d['tex'].get(f'_T2M_Layer_{kk}_Diffuse')
        if not r: layers.append(None); continue
        c,tn,_=g['texcol'](*r); tint=d['col'].get(f'_T2M_Layer_{kk}_ColorTint',(1,1,1,1)); c=list(c or (.6,.6,.6)); est=False
        if c[2]==0 and c[1]>.2: c[2]=c[1]*.8; est=True      # blue missing in the stored average: estimated
        nm=re.sub(r'^T ','',re.sub(r'[_ ]*(Albedo|BaseColor|Base_Color|DiffuseDensity|DiffuseSmoothness|Diffuse|dif|Color|_A|_D|1K)( (level|lvl) \d+)?$','',tn).replace('_',' ').strip())
        key,avg,why=ground(*r,out,[k_ for k_,v_ in g['files'].items() if v_ is r[0]][0])
        if avg: c=[a/255 for a in avg]; est=False
        so=d['col'].get(f'_T2M_Layer_{kk}_uvScaleOffset',(1,1,0,0))
        layers.append([nm,[round(min(1,a*t)*255) for a,t in zip(c,tint)],key,[round(v,4) for v in so],[round(v,3) for v in tint[:3]]])
        notes.append((kk,tn,key or why,'flat colour estimated' if est else ''))
    px=tf.b[data:data+w*h*4]; f=w//RES; rgb=bytearray(RES*RES*3); share=[0]*4; bad=0; w3=bytearray(RES*RES)
    for y in range(RES):
        rows=[px[(y*f+j)*w*4:(y*f+j+1)*w*4] for j in range(f)]
        acc=[[sum(t) for t in zip(*[r[c+4*i::4*f] for r in rows for i in range(f)])] if layers[c] else None for c in range(4)]
        for c in range(4):
            if acc[c]: share[c]+=sum(acc[c])
        use=[c for c in range(4) if acc[c]]; tot_=[sum(acc[c][x] for c in use) or 1 for x in range(RES)]
        for ch in range(3):
            rgb[y*RES*3+ch:(y+1)*RES*3:3]=bytes(min(255,(acc[ch][x]+f*f//2)//(f*f)) if acc[ch] else 0 for x in range(RES))
        if acc[3]: w3[y*RES:(y+1)*RES]=bytes(min(255,(acc[3][x]+f*f//2)//(f*f)) for x in range(RES))
    tot=sum(share) or 1
    info=dict(x=round(x0,3),z=round(z0,3),w=round(x1-x0,3),d=round(z1-z0,3),res=RES,layers=layers)
    json.dump(dict(file=d['texfile'][0],pathId=tpid,w=info['w'],name=tname),open(IGW+f'/ed/g{n}.json','w'))
    if out:
        js=dict(info,png='data:image/png;base64,'+base64.b64encode(png(RES,RES,bytes(rgb))).decode())
        if layers[3]: js['png3']='data:image/png;base64,'+base64.b64encode(png(RES,RES,bytes(w3),1)).decode()
        open(out,'w').write(f'IGF({n},'+json.dumps(js,separators=(',',':'))+');\n')
    return [(l and l[0]) for l in layers],'uv err',err,notes,(os.path.getsize(out) if out else 0)
if __name__=='__main__':
    OUT=sys.argv[1]; NS=[int(x) for x in sys.argv[2:]]
    for n in NS:
        try: print(n,*export(n,OUT+f'/floor_{n:02d}.js' if OUT!='-' else None),flush=True)
        except Exception as e: print(n,'FAILED',type(e).__name__,e,flush=True)
