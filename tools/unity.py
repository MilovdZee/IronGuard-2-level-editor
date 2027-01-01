import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import struct
class SF:
    def __init__(s,path):
        s.b=b=path if isinstance(path,(bytes,bytearray)) else open(path,'rb').read()
        s.ver=struct.unpack('>I',b[8:12])[0]; s.doff=struct.unpack('>Q',b[32:40])[0]
        p=48; e=b.index(0,p); s.unity=b[p:e].decode(); p=e+1
        s.platform,tt=struct.unpack('<iB',b[p:p+5]); p+=5; assert not tt
        n=struct.unpack('<i',b[p:p+4])[0]; p+=4; s.types=[]
        for _ in range(n):
            c,st,si=struct.unpack('<iBh',b[p:p+7]); p+=7
            if c==114 or c<0: p+=16
            p+=16; s.types.append((c,si))
        n=struct.unpack('<i',b[p:p+4])[0]; p+=4; s.obj={}
        for _ in range(n):
            p+=-p%4
            pid,st,sz,t=struct.unpack('<qqIi',b[p:p+24]); p+=24; s.obj[pid]=(s.doff+st,sz,s.types[t][0])
        n=struct.unpack('<i',b[p:p+4])[0]; p+=4
        for _ in range(n): p+=-p%4; p+=12
        n=struct.unpack('<i',b[p:p+4])[0]; p+=4; s.ext=[]
        for _ in range(n):
            p=b.index(0,p)+1; p+=20; e=b.index(0,p); s.ext.append(b[p:e].decode()); p=e+1
    def string(s,p):
        l=struct.unpack('<i',s.b[p:p+4])[0]; e=p+4+l; return s.b[p+4:e].decode(errors='replace'), e+(-e%4)
    def pptr(s,p): return struct.unpack('<iq',s.b[p:p+12])
    def gameobject(s,pid):
        o=s.obj[pid][0]; k=struct.unpack('<i',s.b[o:o+4])[0]
        comps=[s.pptr(o+4+12*i)[1] for i in range(k)]; q=o+4+12*k+4; name,q=s.string(q)
        return name,comps,s.b[q+2]
    def transform(s,pid):
        o=s.obj[pid][0]; go=s.pptr(o)[1]; v=struct.unpack('<10f',s.b[o+12:o+52])
        k=struct.unpack('<i',s.b[o+52:o+56])[0]; ch=[s.pptr(o+56+12*i)[1] for i in range(k)]
        return go,v[:4],v[4:7],v[7:10],ch,s.pptr(o+56+12*k)[1],o+12
    def mono(s,pid):
        o,sz,_=s.obj[pid]; go=s.pptr(o)[1]; f,sp=s.pptr(o+16); name,q=s.string(o+28)
        return go,f,sp,name,q,o+sz
