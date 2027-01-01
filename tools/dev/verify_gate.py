import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys, zipfile, struct
M=IGROOT
sys.path.insert(0, IGROOT); sys.dont_write_bytecode=True
import build
def scene(obb, lv):
    with zipfile.ZipFile(obb) as z:
        names=set(z.namelist()); base=f'assets/bin/Data/level{lv+3}'
        parts=[base] if base in names else [f'{base}.split{k}' for k in range(sum(n.startswith(base+'.split') for n in names))]
        return build.Scene(b''.join(z.read(p) for p in parts))
name=sys.argv[1] if len(sys.argv)>1 else 'gate_test'; lv=int(sys.argv[2]) if len(sys.argv)>2 else 1
a=scene(build.SRC,lv); b=scene(M+f'/IronGuard2_mod/{name}/'+build.OBB,lv); d=scene(build.SRC,build.GATE_LEVEL)
body=lambda s,p: bytes(s.b[s.obj[p][0]:s.obj[p][0]+s.size[p]])
diff=[p for p in a.obj if body(a,p)!=body(b,p)]
print('objects before',len(a.obj),'after',len(b.obj),'| old objects that changed:',[(p,a.obj[p][1],a.go_name(struct.unpack('<q',a.b[a.obj[p][0]+4:a.obj[p][0]+12])[0]) if a.obj[p][1]==4 else '') for p in diff])
print('types',len(a.types),'->',len(b.types),'| scripts',len(a.scripts),'->',len(b.scripts),'| files',[e[0] for e in b.ext[len(a.ext):]],'| old tables kept:',a.tinfo==b.tinfo[:len(a.tinfo)] and a.scripts==b.scripts[:len(a.scripts)] and a.ext==b.ext[:len(a.ext)])
g=b.find_go('PathBlocker'); dg=d.find_go('PathBlocker')[0]; print('gates in the built level:',g)
def sig(s,tr):
    S=s.subtree(tr); ix={p:i for i,p in enumerate(S)}; out=[]
    for p in S:
        o,c=s.obj[p]; n=s.size[p]; r=[]
        for q in range(0,n-11,4):
            f,i=struct.unpack('<iq',s.b[o+q:o+q+12])
            if f==0 and i in ix: r.append((q,ix[i]))
        x=[]
        offs={23:[72],64:[52],33:[12]}.get(c,[])
        if c==114:
            sid=s.scripts[s.tinfo[s.type_of(p)][0]]; x.append(('script',s.ext[sid[0]-1][0],sid[1],s.tinfo[s.type_of(p)][1].hex()[:8])); offs=[16]+{2314:[32,44,108],987:[32]}.get(sid[1],[])
        for q in offs:
            f,i=struct.unpack('<iq',s.b[o+q:o+q+12]); x.append((q,s.ext[f-1][0] if f else 'own',i if f else s.obj[i][1]))
        out.append((c,n,tuple(r),tuple(x)))
    return out
for t in g:
    sa=sig(b,t); sd=sig(d,dg); same=sa==sd
    print(' gate',t,'at',[round(v,3) for v in b.world(t)],'parent',b.go_name(struct.unpack('<q',b.b[b.obj[b.tr(t)[3]][0]+4:b.obj[b.tr(t)[3]][0]+12])[0]),'| same structure and same files/scripts as the gate in level',build.GATE_LEVEL,':',same)
    if not same: print([(i,x,y) for i,(x,y) in enumerate(zip(sa,sd)) if x!=y][:3])
    for p in b.subtree(t):
        o,c=b.obj[p]
        if c==33 and struct.unpack('<i',b.b[o+12:o+16])[0]==0:
            mp=struct.unpack('<q',b.b[o+16:o+24])[0]; m=b.mesh(mp); print('  own model',mp,'points',m['vc'],'box',[round(v,3) for v in struct.unpack('<6f',b.b[m['box']:m['box']+24])])
        if c==23: print('  renderer',p,struct.unpack('<HH4f',b.b[o+32:o+52]),'batch',struct.unpack('<HH',b.b[o+84:o+88]))
