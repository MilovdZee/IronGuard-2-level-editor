import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys, zipfile, struct, re
M=IGROOT
sys.path.insert(0, IGROOT); sys.dont_write_bytecode=True
import build
def raw(z, names, lv):
    base=f'assets/bin/Data/level{lv+3}'
    parts=[base] if base in names else [f'{base}.split{k}' for k in range(sum(n.startswith(base+'.split') for n in names))]
    return b''.join(z.read(p) for p in parts)
with zipfile.ZipFile(build.SRC) as z:
    names=set(z.namelist())
    for lv in (1,17,12):
        d=raw(z,names,lv); sc=build.Scene(d)
        ext=[m.group().decode() for m in re.finditer(rb'(sharedassets\d+\.assets|globalgamemanagers\.assets|globalgamemanagers|resources\.assets|unity default resources|unity_builtin_extra)', d[:400000])]
        print('level',lv,'files it may use:',ext)
        if lv==1: continue
        # the first blocker: its scripts and the material of its model
        for p,(o,c) in sc.obj.items():
            if c!=1: continue
            k=struct.unpack('<i',d[o:o+4])[0]; q=o+4+12*k+4; n=struct.unpack('<i',d[q:q+4])[0]
            if d[q+4:q+4+n]==b'PathBlocker':
                tr=struct.unpack('<q',d[o+8:o+16])[0]; print('  blocker transform',tr)
                todo=[tr]
                while todo:
                    t=todo.pop(); todo+=sc.children(t)
                    for comp in sc.components(t):
                        co,cc=sc.obj[comp]
                        if cc==114:
                            fid,pid=struct.unpack('<iq',d[co+16:co+28]); print('   script: file',fid,'id',pid,'size',sc.size[comp])
                        if cc==23:
                            kk=struct.unpack('<i',d[co+68:co+72])[0]; print('   renderer materials:',[struct.unpack('<iq',d[co+72+12*i:co+84+12*i]) for i in range(kk)])
                        if cc==33: print('   model:',struct.unpack('<iq',d[co+12:co+24]))
                break
