import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys,os,struct,json
S=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,S); from scene import Scene,B
n=int(sys.argv[1]); s=Scene(iglevel(n)); L=s.L
p=[v for k,v in s.bycls.items() if k.endswith('IG_PlatformsManager')][0][0]; m=L.mono(p); d=s.data(p)
v=struct.unpack('<iqiqii',d[:32]); cnt=v[5]; pl=[struct.unpack('<iq',d[32+12*i:44+12*i])[1] for i in range(cnt)]
ok=all(q in L.obj and s.script(*L.mono(q)[1:3]).endswith('PlatformControl') or s.script(*L.mono(q)[1:3]).startswith('Gameplay.TurretPlatform.PlatformControl') for q in pl)
nplat=sum(len(v) for k,v in s.bycls.items() if 'PlatformControl' in k.split('.')[-1])
zones=[tuple(round(x,2) for x in s.world(s.tr_of[L.mono(q)[0]])) for q in s.bycls['IronGuard.Gameplay.IG_BuildZone']]
onz=sum(1 for q in pl if any(abs(a-b)<.06 and abs(c-e)<.06 for (a,_,c) in [s.world(s.tr_of[L.mono(q)[0]])] for (b,_,e) in zones))
json.dump({'level':n,'mb':p,'flag_off':m[4]+24,'flag':v[4]},open(IGW+f'/ed/f{n}.json','w'))
print(n,'random flag',v[4],'raw bytes',d[24:28].hex(),'listed',cnt,'of',nplat,'list ok',ok,'platforms on a zone',onz,'len',len(d),'tail',d[32+12*cnt:].hex())
