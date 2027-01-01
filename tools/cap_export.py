import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
# how many road tiles can be ADDED to each level: the level file must still fit in its pieces of 1 MB
#   python3 -I cap_export.py   -> ed/cap.json  {level: {room: bytes free, cost: {tile type: bytes for one added copy}}}
import sys,os,json,re,zipfile
sys.dont_write_bytecode=True
S=os.path.dirname(os.path.abspath(__file__)); M=IGROOT; sys.path.insert(0,M); import build
out={}
with zipfile.ZipFile(build.SRC) as z:   # read-only
    names=set(z.namelist())
    for lv in range(1,31):
        base=f'assets/bin/Data/level{lv+3}'; parts=[base] if base in names else [f'{base}.split{k}' for k in range(sum(n.startswith(base+'.split') for n in names))]
        data=b''.join(z.read(p) for p in parts); sc=build.Scene(data); room=len(parts)*(1<<20)-len(data) if len(parts)>1 else 1<<30
        its=[i for i in json.load(open(IGW+f'/ed/l{lv}.json'))['items'] if i['on'] and i['kind']=='road']; cost={}
        for i in its:
            ty=re.sub(r' \(\d+\)$','',i['name'])
            if ty in cost or re.search('platform',ty,re.I): continue
            try: s2,ntr,pts=build.Scene(data).add_tile(i['id'],[i['x']+20,i['y'],i['z']],0); cost[ty]=len(s2.b)-len(data)
            except AssertionError as e: cost[ty]=None; print(lv,ty,'cannot be copied:',e)
        out[lv]={'room':room,'cost':cost}; print(lv,len(parts),'pieces room',room,cost,flush=True)
json.dump(out,open(IGW+'/ed/cap.json','w'))
