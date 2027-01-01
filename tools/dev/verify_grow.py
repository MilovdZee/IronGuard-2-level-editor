import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
# check a built game file: the sharedassets file of a level against the original, object by object
#   python3 -I verify_grow.py <built obb> <level>
import sys,os,io,struct,zipfile,zlib
sys.dont_write_bytecode=True
M=IGROOT; sys.path.insert(0,M); import build
obb,lv=sys.argv[1],int(sys.argv[2]); assert os.path.realpath(obb)!=os.path.realpath(build.SRC)
def load(path):
    z=zipfile.ZipFile(path); names=set(z.namelist()); base=f'assets/bin/Data/sharedassets{lv+3}.assets'
    parts=[base] if base in names else [f'{base}.split{k}' for k in range(sum(n.startswith(base+'.split') for n in names))]
    sizes=[z.getinfo(p).file_size for p in parts]; assert all(s==1<<20 for s in sizes[:-1]) and 0<sizes[-1]<=1<<20, sizes[-3:]
    d=b''.join(z.read(p) for p in parts); ms,fs,do=struct.unpack('>IqQ',d[20:40]); assert fs==len(d),(fs,len(d))
    return d,build.Scene(d[:48+ms+64]),len(parts),z
a,sa,na,za=load(build.SRC); b,sb,nb,zb=load(obb)
assert zb.testzip() is None, 'zip check of the built file failed'
assert na==nb and list(sa.obj)==list(sb.obj); diff=[]; prev=0
for pid,(o,c) in sorted(sb.obj.items(),key=lambda x:x[1][0]):
    assert o>=prev and o%4==0 and o+sb.size[pid]<=len(b), pid; prev=o+sb.size[pid]
    oa,ca=sa.obj[pid]; assert c==ca
    if a[oa:oa+sa.size[pid]]!=b[o:o+sb.size[pid]]: diff.append((pid,c,sa.size[pid],sb.size[pid],o-oa))
print('pieces',nb,'size',len(a),'->',len(b),'objects',len(sb.obj),'moved',sum(1 for p in sb.obj if sb.obj[p][0]!=sa.obj[p][0]),'shifts',sorted({sb.obj[p][0]-sa.obj[p][0] for p in sb.obj}))
print('objects that differ:',diff)
for pid,c,s0,s1,sh in diff:
    if c!=49: continue
    o=sb.obj[pid][0]; t=b[o:o+s1]; l0=struct.unpack('<i',t[:4])[0]; p=4+l0+(-l0%4); n=struct.unpack('<i',t[p:p+4])[0]
    print(' text',t[4:4+l0].decode(),'length',n,'fills object:',len(t)-(p+4+n)<4)
    if t[p+4:p+8]==b'PK\3\4':
        cz=zipfile.ZipFile(io.BytesIO(t[p+4:p+4+n])); assert cz.testzip() is None; e=cz.read('graph0_extra.binary'); print('  route zip ok,',len(cz.namelist()),'parts,',struct.unpack('<i',e[:4])[0],'route points')
