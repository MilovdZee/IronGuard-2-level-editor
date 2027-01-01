import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
# waves of every level for the editor: ed/wN.json = {file, len, money, streams}, ed/enemies.json = enemy defaults
import json,os,collections
S=os.path.dirname(os.path.abspath(__file__)); B=IGX
K=['streamId','wave','enemyId','spawnerId','isSubStream','startTime','period','amount','health','shield','reward']
src=json.load(open(B+'sources.json')); g=json.load(open(B+'balance/GameBalance.json')); kinds=collections.Counter(); use=collections.Counter()
for n in range(1,31):
    raw=open(B+f'levels/level_{n:02d}/waves.json','rb').read(); st=json.loads(raw)
    for s in st:
        assert list(s.keys())==K,(n,s)
        for k in K: kinds[(k,type(s[k]).__name__)]+=1
        use[s['enemyId']]+=1
    ids=[s['streamId'] for s in st]; assert len(set(ids))==len(ids)
    for s in st:
        if s['isSubStream']: assert s['spawnerId'] in ids,(n,s)
    json.dump({'file':src[f'levels/level_{n:02d}/waves.json'],'len':len(raw),'money':g['Levels'][str(n)]['startingMoney'],'streams':[[int(s[k]) if k=='isSubStream' else s[k] for k in K] for s in st]},open(IGW+f'/ed/w{n}.json','w'),separators=(',',':'))
print(sorted(kinds.items()))
json.dump({'file':src['balance/GameBalance.json'],'list':[[e,g['Enemies'][e]['$baseHp'],g['Enemies'][e]['$baseShield'],g['Enemies'][e]['speed']] for e,_ in use.most_common()]},open(IGW+'/ed/enemies.json','w'),separators=(',',':'))
print(open(IGW+'/ed/enemies.json').read()[:600])
import csv
rows=list(csv.DictReader(open(B+'all_waves.csv')))
print('non-sub with spawner>4:',[(r['level'],r['streamId'],r['spawnerId']) for r in rows if r['isSubStream']=='False' and int(r['spawnerId'])>4][:5])
par={}
for r in rows:
    if r['isSubStream']=='True': par[(r['level'],r['spawnerId'])]=1
print('parents:',collections.Counter(next(q['enemyId'] for q in rows if q['level']==l and q['streamId']==s) for l,s in par))
print('health per enemy varies:',{e:sorted(set(int(r['health']) for r in rows if r['enemyId']==e))[:6] for e in ('Worker','Fighter','Dropship')}, 'reward', sorted(set(int(r['reward']) for r in rows if r['enemyId']=='Fighter')))
