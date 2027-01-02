import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys,os,struct,json,math,collections,glob
S=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,S); from scene import Scene,B
n=int(sys.argv[1]); f=iglevel(n)
s=Scene(f); L=s.L
KIND={'IG_BuildZone':'zone','BonusCrate':'crate','IG_SpawnerDescriptor':'spawn','IG_BaseDescriptor':'base','RoadPart':'road','IG_PlayerRig':'player','PlatformControl':'platform','IG_HeroTarget':'hero'}   # hero: where the hero stands at the start, one fixed spot per level
yaw=lambda q:round(math.degrees(math.atan2(2*(q[3]*q[1]+q[0]*q[2]),1-2*(q[1]*q[1]+q[2]*q[2]))),1)
items=[]; seen=set()
for cls,ps in s.bycls.items():
    k=KIND.get(cls.split('.')[-1])
    if not k: continue
    for p in ps:
        go=L.mono(p)[0]; t=s.tr_of[go]
        if t in seen: continue
        seen.add(t); w=s.world(t); it={'id':t,'kind':k,'name':s.name(t),'path':s.path(t),'x':round(w[0],3),'y':round(w[1],3),'z':round(w[2],3),'yaw':yaw(s.tr[t][1]),'on':s.go[go][2]}
        if k=='spawn': it['n']=struct.unpack('<i',s.data(p)[:4])[0]
        if k=='road': it['tile']=s.name(t)
        items.append(it)
# evacuation levels (9, 18, 27): every transport drives along its own way, a row of points (Point_1 ... Point_9, Point_Final)
# under _Gameplay/Pathfinding/TransportWays/Way_N. They lie on the road, the last one on the base. Kind 'tway', w = way, pi = place in the row
import re as _re
for t in s.tr:
    p=s.path(t); m=_re.fullmatch(r'_Gameplay/Pathfinding/TransportWays/Way_(\d+)/Point_(\d+|Final)',p)
    if not m: continue
    w=s.world(t); items.append({'id':t,'kind':'tway','name':'Way %s point %s'%(m.group(1),m.group(2).lower()),'path':p,'x':round(w[0],3),'y':round(w[1],3),'z':round(w[2],3),'yaw':0,'on':1,'w':int(m.group(1)),'pi':99 if m.group(2)=='Final' else int(m.group(2))})
sc=[]
for t in s.tr:
    p=s.path(t)
    if p.startswith('_Geometry/') and 'Terrain' not in p and 'Background' not in p and any(L.obj[c][2]==23 for c in s.go[s.tr[t][0]][1]):
        w=s.world(t); sc.append([round(w[0],2),round(w[2],2)])
pts=[]
for p in s.bycls.get('IronGuard.Pathfinding.SplineNode',[]):
    t=s.tr_of[L.mono(p)[0]]
    if s.name(s.tr[t][5])=='SplineRoot': w=s.world(t); pts.append([round(w[0],2),round(w[2],2)])
json.dump({'level':n,'file':f'level{n+3}','size':len(L.b),'items':items,'scenery':sc,'route':pts},open(IGW+f'/ed/l{n}.json','w'))
c=collections.Counter(i['kind'] for i in items)
gp=collections.Counter(cls.split('.')[-1] for go,v in s.mb.items() for cls,_ in v if s.path(s.tr_of[go]).startswith('_Gameplay/') and s.path(s.tr_of[go]).count('/')<=2)
odd=[i['path'] for i in items if i['kind'] in('platform','zone','crate') and (lambda t:any(s.tr[a][1][3]<0.9999 and abs(s.tr[a][1][3])<0.9999 or max(abs(v-1) for v in s.tr[a][3])>1e-3 for a in anc(t)))(i['id'])] if False else []
def anc(t):
    r=[]; t=s.tr[t][5]
    while t: r.append(t); t=s.tr[t][5]
    return r
nonid=sum(1 for i in items if i['kind'] in('platform','zone','crate') and any(abs(abs(s.tr[a][1][3])-1)>1e-4 or max(abs(v-1) for v in s.tr[a][3])>1e-3 or max(abs(v) for v in s.tr[a][2])>1e-4 for a in anc(i['id'])))
ys=sorted({i['y'] for i in items if i['kind'] in('platform','zone')})
print(n,dict(c),'scenery',len(sc),'route',len(pts),'parents not plain',nonid,'heights',ys[:6],'other',[k for k in gp if k not in KIND and k.startswith(('IG_','Harv','Evac','Timer'))][:8])
