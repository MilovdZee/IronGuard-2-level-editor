import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import re,sys,os
S=os.path.dirname(os.path.abspath(__file__))
src=open(S+'/model.py').read(); head=src[:src.index("meshes={p:mesh(p)")]+src[src.index("def rot(q,v):"):src.index("    return c\n",src.index("def chain(t):"))+13]
def info(n):
    sys.argv=['x',str(n)]; g={'__file__':S+'/model.py'}; exec(compile(head,'model_head','exec'),g)
    s=g['s']; L=s.L; b=L.b; struct=g['struct']; ref=g['ref']; FS=g['FS']; out=[]
    for t in s.tr:
        nm=s.name(t)
        if not nm.startswith('Terrain_lvl'): continue
        comps=s.go[s.tr[t][0]][1]; r=[c for c in comps if L.obj[c][2]==23]; mf=[c for c in comps if L.obj[c][2]==33]
        if not r: continue
        o=L.obj[r[0]][0]; fid,pid=L.pptr(o+72); f,p=ref(L,fid,pid); mb=f.b; mo=f.obj[p][0]; name,q=f.string(mo)
        q+=12; q=g['strs'](f,q); q=g['strs'](f,q); q+=12
        c=struct.unpack('<i',mb[q:q+4])[0]; q+=4
        for _ in range(c): _,q=f.string(q); _,q=f.string(q)
        q=g['strs'](f,q); c=struct.unpack('<i',mb[q:q+4])[0]; q+=4; tex={}
        for _ in range(c):
            tn,q=f.string(q); tp=f.pptr(q); q+=28; rr=ref(f,*tp)
            if rr: tex[tn]=rr
        fl={}
        for sz in (4,4):
            c=struct.unpack('<i',mb[q:q+4])[0]; q+=4
            for _ in range(c): nm2,q=f.string(q); fl[nm2]=struct.unpack('<f',mb[q:q+4])[0]; q+=sz
        c=struct.unpack('<i',mb[q:q+4])[0]; q+=4; col={}
        for _ in range(c): nm2,q=f.string(q); col[nm2]=struct.unpack('<4f',mb[q:q+16]); q+=16
        # splat
        tf,tpid=tex['_T2M_SplatMap_0']; to,tsz,tc=tf.obj[tpid]; tname,tq=tf.string(to); w,h,isz,_,fmt,mips=struct.unpack('<6i',tf.b[tq+4:tq+28])
        i=tf.b.find(struct.pack('<I',isz),tq+28,tq+400); data=i+4
        # mesh
        mfid,mpid=L.pptr(L.obj[mf[0]][0]+12); mr=ref(L,mfid,mpid)
        out.append(dict(n=n,t=t,name=nm,chain=g['chain'](t),mat=name,tex=tex,fl=fl,col=col,splat=(tf,tpid,to,tsz,data,w,h,isz,fmt,mips,tname),mesh=mr,g=g,texfile=[k for k,v in g['files'].items() if v is tf]))
    return out
if __name__=='__main__':
    import struct
    for n in sys.argv[1:]:
        for d in info(int(n)):
            tf,tpid,to,tsz,data,w,h,isz,fmt,mips,tname=d['splat']; g=d['g']
            print('level',n,d['name'],'chain',[[tuple(round(v,3) for v in x) for x in c] for c in d['chain']])
            print(' splat',tname,'file',d['texfile'],'obj',to,tsz,'data at',data-to,'end gap',to+tsz-(data+isz),w,h,fmt,mips)
            print(' cols',{k:tuple(round(x,2) for x in v) for k,v in d['col'].items() if 'uv' in k.lower() or 'Layer_0' in k or 'Layer_1_' in k})
            print(' floats',{k:round(v,2) for k,v in d['fl'].items() if 'Layer_0' in k or 'Layer_1_' in k})
            px=tf.b[data:data+w*h*4]; sm=[0]*4
            for i in range(0,len(px),4*97):
                for k in range(4): sm[k]+=px[i+k]
            tot=sum(sm) or 1; print(' layer share',[round(v/tot,3) for v in sm],'sample sums',[sum(px[i:i+4]) for i in (0,4000,2000000,4000000)])
            for k in range(4):
                r=d['tex'].get(f'_T2M_Layer_{k}_Diffuse'); print('  layer',k,r and g['texcol'](*r))
            F,mp=d['mesh']; b=F.b; o=F.obj[mp][0]; name,p=F.string(o); k=struct.unpack('<i',b[p:p+4])[0]; p+=4+48*k+36; comp=b[p]; p+=4
            ifmt=struct.unpack('<i',b[p:p+4])[0]; p+=4; ic=struct.unpack('<i',b[p:p+4])[0]; p+=4+ic; p+=-p%4
            vc,nc=struct.unpack('<Ii',b[p:p+8]); p+=8; ch=[struct.unpack('<4B',b[p+4*i:p+4*i+4]) for i in range(nc)]; p+=4*nc; ds=struct.unpack('<i',b[p:p+4])[0]; p+=4
            print(' mesh',name,'in level file' if F is g['L'] else 'elsewhere','verts',vc,'compression',comp,'channels',[(i,c) for i,c in enumerate(ch) if c[3]],'datasize',ds)
            if not comp:
                stride=sum(g['FS'][c[2]]*(c[3]&15) for c in ch if c[0]==0); uo=ch[4][1]; uf='<2f' if ch[4][2]==0 else '<2e'
                pts=[(struct.unpack_from('<3f',b,p+v*stride),struct.unpack_from(uf,b,p+v*stride+uo)) for v in range(0,vc,max(1,vc//9))]
                for P,U in pts: print('   pos',[round(x,3) for x in P],'uv',[round(x,4) for x in U])
