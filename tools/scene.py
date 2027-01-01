import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys,os,collections,re
S=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,S); from unity import SF
B=''
class Scene:
    def __init__(s,path):
        s.L=L=SF(path); s.g=g=igggm()
        s.go={p:L.gameobject(p) for p,v in L.obj.items() if v[2]==1}
        s.tr={p:L.transform(p) for p,v in L.obj.items() if v[2] in(4,224)}
        s.tr_of={t[0]:p for p,t in s.tr.items()}
        s.mb=collections.defaultdict(list); s.bycls=collections.defaultdict(list)
        for p,v in L.obj.items():
            if v[2]==114:
                m=L.mono(p); c=s.script(m[1],m[2]); s.mb[m[0]].append((c,p)); s.bycls[c].append(p)
    def script(s,f,pid):
        L,g=s.L,s.g
        if f==0 or L.ext[f-1]!='globalgamemanagers.assets' or pid not in g.obj: return f'ext{f}:{pid}'
        o=g.obj[pid][0]; n,q=g.string(o); q+=20; c,q=g.string(q); ns,q=g.string(q); return (ns+'.' if ns else '')+c
    def name(s,t): return s.go[s.tr[t][0]][0]
    def data(s,p): m=s.L.mono(p); return s.L.b[m[4]:m[5]]
    def path(s,t):
        r=[]
        while t: r.append(s.name(t)); t=s.tr[t][5]
        return '/'.join(reversed(r))
    def world(s,t):
        # position only; assumes parents up the chain (handles rotation+scale)
        import math
        def rot(q,v):
            x,y,z,w=q; vx,vy,vz=v
            tx=2*(y*vz-z*vy); ty=2*(z*vx-x*vz); tz=2*(x*vy-y*vx)
            return (vx+w*tx+y*tz-z*ty, vy+w*ty+z*tx-x*tz, vz+w*tz+x*ty-y*tx)
        p=(0,0,0); 
        while t:
            _,q,pos,sc,_,f,_=s.tr[t]; p=tuple(a*b for a,b in zip(p,sc)); p=rot(q,p); p=tuple(a+b for a,b in zip(p,pos)); t=f
        return p
