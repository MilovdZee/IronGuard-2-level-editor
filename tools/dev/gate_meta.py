import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys, zipfile, struct
M=IGROOT
sys.path.insert(0, IGROOT); sys.dont_write_bytecode=True
import build
def raw(z, names, lv):
    base=f'assets/bin/Data/level{lv+3}'
    parts=[base] if base in names else [f'{base}.split{k}' for k in range(sum(n.startswith(base+'.split') for n in names))]
    return b''.join(z.read(p) for p in parts)
def meta(d):
    """types [(class, stripped, script index, script hash, type hash)], script types [(file, id)], externals [name], end offsets"""
    b=d; p=b.index(0,48)+1; p+=5; n=struct.unpack('<i',b[p:p+4])[0]; p+=4; types=[]
    for _ in range(n):
        c,st,si=struct.unpack('<iBh',b[p:p+7]); p+=7; sh=b''
        if c==114 or c<0: sh=bytes(b[p:p+16]); p+=16
        th=bytes(b[p:p+16]); p+=16; types.append((c,st,si,sh,th))
    n=struct.unpack('<i',b[p:p+4])[0]; p+=4
    for _ in range(n): p+=-p%4; p+=24
    spos=p; n=struct.unpack('<i',b[p:p+4])[0]; p+=4; scripts=[]
    for _ in range(n):
        f=struct.unpack('<i',b[p:p+4])[0]; p+=4; p+=-p%4; i=struct.unpack('<q',b[p:p+8])[0]; p+=8; scripts.append((f,i))
    epos=p; n=struct.unpack('<i',b[p:p+4])[0]; p+=4; ext=[]
    for _ in range(n):
        e=b.index(0,p); p=e+1; guid=b[p:p+16]; p+=16; t=struct.unpack('<i',b[p:p+4])[0]; p+=4; e=b.index(0,p); ext.append((b[p:e].decode(),t,bytes(guid))); p=e+1
    rpos=p; nref=struct.unpack('<i',b[p:p+4])[0]; p+=4; e=b.index(0,p); user=b[p:e]; p=e+1
    ms=struct.unpack('>I',b[20:24])[0]
    return dict(types=types,scripts=scripts,ext=ext,spos=spos,epos=epos,rpos=rpos,nref=nref,end=p,metaend=48+ms,user=user)
if __name__=='__main__':
    with zipfile.ZipFile(build.SRC) as z:
        names=set(z.namelist())
        for lv in (17,1):
            d=raw(z,names,lv); m=meta(d); sc=build.Scene(d)
            print('LEVEL',lv,'types',len(m['types']),'scripts',len(m['scripts']),'nref',m['nref'],'end',m['end'],'metaend',m['metaend'],'doff',sc.doff,'user',m['user'])
            print(' externals:',[(i+1,e[0],e[1]) for i,e in enumerate(m['ext'])])
            print(' classes:',sorted(set(t[0] for t in m['types'])))
            print(' script types (114):',sum(t[0]==114 for t in m['types']))
