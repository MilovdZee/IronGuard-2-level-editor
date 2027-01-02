"""Puts everything the editor needs about the 30 levels in one file: data/levels.js"""
import json,os
import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W,X,DATA
S=W; B=X
g=json.load(open(B+'balance/GameBalance.json'))['Levels']; g=g if isinstance(g,list) else list(g.values())
types={int(x['id']):x.get('type') for x in g}
timers={int(x['id']):x.get('timerEstimatedTime') or 0 for x in g}   # seconds; only the levels of type Timer have one (8: 490, 19: 600, 24: 900)
L={}
for n in range(1,31):
    d=json.load(open(S+f'/ed/l{n}.json')); its=[]
    for i in d['items']:
        if not i['on']: continue
        k={a:i[a] for a in('id','kind','name','x','y','z')}
        if i['kind'] in('platform','zone','crate','player','hero','tway'): k['path']=i['path']
        if i['kind']=='tway': k['w']=i['w']; k['pi']=i['pi']   # way of an evacuation transport: which way, and the place in its row (99 = the last point)
        if i['kind']=='player': k['yaw']=i['yaw']   # the way the player looks: 0 = along +z, 90 = along +x
        if 'n' in i: k['n']=i['n']
        its.append(k)
    for q in json.load(open(S+'/ed/decor.json'))[str(n)]: its.append({'id':q[0],'kind':'decor','name':q[1],'x':q[2],'y':q[3],'z':q[4]})   # loose signs, smoke and blinking lights: not drawn, they follow scenery in the Create tab
    r=json.load(open(S+f'/ed/r{n}.json'))
    its+=[{'id':t_,'kind':'node','name':'Spline Node','ni':i,'x':p[0],'y':p[1],'z':p[2]} for i,(t_,p) in enumerate(zip(r['nodes'],r['pos']))]
    L[n]={'type':types.get(n),'pm':json.load(open(S+f'/ed/f{n}.json'))['mb'],'items':its,'shapes':[[o['n'],o['g'],o['h']]+o['p'] for o in sorted(json.load(open(S+f'/ed/s{n}.json')),key=lambda o:o['h'])],'links':r['links'],'rf':{'file':r['file'],'pathId':r['pathId']},'areas':json.load(open(S+f'/ed/a{n}.json')),'tiles':json.load(open(S+f'/ed/t{n}.json')),'floor':json.load(open(S+f'/ed/g{n}.json')) if os.path.exists(S+f'/ed/g{n}.json') else None,'light':json.load(open(S+f'/ed/h{n}.json')) if os.path.exists(S+f'/ed/h{n}.json') else None}
    L[n]['waves']=json.load(open(S+f'/ed/w{n}.json'))
    if timers.get(n): L[n]['timer']=timers[n]
    L[n]['cap']=json.load(open(S+'/ed/cap.json'))[str(n)]
    print(n,len(its),sum(1 for i in d['items'] if not i['on']),end=' | ')
g=json.load(open(W+'/ed/gates.json')); gyaw={l:{str(x[0]):x[5] for x in v} for l,v in g.items() if v}
os.makedirs(DATA,exist_ok=True)
out={'levels':L,'enemies':json.load(open(W+'/ed/enemies.json')),'gate':json.load(open(W+'/ed/gate.json')),'gyaw':gyaw}
open(DATA+'/levels.js','w').write('window.IG2DATA='+json.dumps(out,separators=(',',':'))+';\n'); print('\nwrote',os.path.getsize(DATA+'/levels.js'))
