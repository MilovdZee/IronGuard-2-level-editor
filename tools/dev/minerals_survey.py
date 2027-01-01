import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys,os,collections,json,zipfile
S=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,S); sys.dont_write_bytecode=True
from scene import Scene,B
Z=zipfile.ZipFile(IGOBB); NAMES=set(Z.namelist())
def data(name):
    base='assets/bin/Data/'+name
    if base in NAMES: return Z.read(base)
    parts=[];k=0
    while f'{base}.split{k}' in NAMES: parts.append(Z.read(f'{base}.split{k}')); k+=1
    return b''.join(parts)
tot=collections.Counter(); first=True
for n in range(1,31):
    s=Scene(data(f'level{n+3}'))
    items=json.load(open(IGW+f'/ed/l{n}.json')); items=items['items'] if isinstance(items,dict) else items
    kinds=collections.defaultdict(set)
    for it in items: kinds[it.get('kind') or it.get('k')].add((round(it['x']),round(it['z'])))
    tops=[]
    for t,v in s.tr.items():
        if s.name(t).startswith('Mineral') and v[5] and s.name(v[5]) in('LevelObjects','Minerals'):
            tops.append(t)
    row=[]
    for t in tops:
        w=s.world(t); c=(round(w[0]),round(w[2])); where=[k for k,v in kinds.items() if c in v and k not in('node',)]
        tot['minerals']+=1; tot['on '+(','.join(sorted(map(str,where))) or 'nothing')]+=1
        tot['parent '+s.name(s.tr[t][5])]+=1
        row.append((s.name(t),round(w[0],2),round(w[2],2),where))
        if first:
            first=False; print('top comps',[c for c,p in s.mb[s.tr[t][0]]]); 
            for c,p in s.mb[s.tr[t][0]]: print('   ',c,len(s.data(p)),s.data(p)[:64].hex())
    print(n,len(tops),row[:4])
print(dict(tot)); print('item keys',list(items[0].keys()))
