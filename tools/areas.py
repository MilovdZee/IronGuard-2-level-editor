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
out={}; msg=[]
for g in range(1,4):
    j=json.loads(cz.read(f'graph{g}.json')); e=cz.read(f'graph{g}_extra.binary'); cnt=struct.unpack_from('<i',e,0)[0]
    w=round(j['unclampedSize']['x']/j['nodeSize']); d=cnt//w; assert w*d==cnt and len(e)==4+34*cnt,(g,w,d,cnt,len(e))
    P=lambda i: struct.unpack_from('<3i',e,4+22*i+8)
    p0,p1,pw=P(0),P(1),P(w); ns=round(j['nodeSize']*1000)
    straight=(p1[0]-p0[0],p1[2]-p0[2])==(ns,0) and (pw[0]-p0[0],pw[2]-p0[2])==(0,ns)
    bits=bytearray((cnt+7)//8); op=0
    for i in range(cnt):
        if struct.unpack_from('<I',e,4+22*i+4)[0]&1: bits[i>>3]|=1<<(i&7); op+=1
    import base64
    out[j['name']]={'w':w,'d':d,'ns':j['nodeSize'],'x':p0[0]/1000,'z':p0[2]/1000,'y':round(j['center']['y'],2),'b':base64.b64encode(bytes(bits)).decode()}
    msg.append(f"{j['name']} {w}x{d} {100*op//cnt}% open{'' if straight else ' NOT AXIS-ALIGNED'}")
json.dump(out,open(IGW+f'/ed/a{n}.json','w'),separators=(',',':')); print(n,' | '.join(msg),'| names',sorted(out))
