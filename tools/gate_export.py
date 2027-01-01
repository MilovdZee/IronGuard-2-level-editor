import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
# The gate model for the editor: the parts of the first PathBlocker of level 12, taken from the editor's own
# model file of that level, put around the gate's own place and turned back to "not turned". -> ed/gate.json
import sys, os, json, zlib, base64, struct, glob
S=os.path.dirname(os.path.abspath(__file__)); M=IGDATA+'/models'
fn=[f for f in glob.glob(M+'/*.js') if open(f).read(8).startswith('IGM(12,')][0]
t=open(fn).read().strip(); assert t.startswith('IGM(') and t.rstrip(';').endswith(')')
n,b64,objs,units=json.loads('['+t.rstrip(';')[4:-1]+']')
buf=zlib.decompress(base64.b64decode(b64),-15)
nv,n0,n1,sc,n2,np_=struct.unpack('<IIIfII',buf[4:28]); o=28
pos=struct.unpack(f'<{nv*3}h',buf[o:o+nv*6]); o+=nv*6; o+=(4-o%4)%4
nrm=struct.unpack(f'<{nv*4}b',buf[o:o+nv*4]); o+=nv*4; col=buf[o:o+nv*4]; o+=nv*4
idx=struct.unpack(f'<{n0+n1+n2}I',buf[o:o+(n0+n1+n2)*4])
gates=[(i,u) for i,u in enumerate(units) if u[1].startswith('PathBlocker')]
print('gates in the model of level 12:',[(u[1],u[2:5]) for i,u in gates])
ROOT=(0.0,0.0,-3.0)   # the gate the build copies: at this place, turned half a turn (see gate_cmp.py / build.add_gate)
ui,u=min(gates,key=lambda g:sum((g[1][2+k]-ROOT[k])**2 for k in range(3))); assert max(abs(u[2+k]-ROOT[k]) for k in range(3))<.01,u
P=[];N=[];C=[];I=[];vm={}
for ob in objs:
    if ob[7]!=ui: continue
    for t in range(ob[4],ob[4]+ob[5]):
        v=idx[t]
        if v not in vm:
            vm[v]=len(P)//3; x,y,z=[pos[v*3+k]*sc-ROOT[k] for k in range(3)]
            P+= [round(-x,3),round(y,3),round(-z,3)]; N+=[-nrm[v*4],nrm[v*4+1],-nrm[v*4+2]]; C+=list(col[v*4:v*4+4])
        I.append(vm[v])
xs=P[0::3]; ys=P[1::3]; zs=P[2::3]
print('parts',sum(ob[7]==ui for ob in objs),'points',len(P)//3,'triangles',len(I)//3,'box x',min(xs),max(xs),'y',min(ys),max(ys),'z',min(zs),max(zs))
json.dump({'pos':P,'nrm':N,'col':C,'idx':I},open(IGW+'/ed/gate.json','w'),separators=(',',':'))
print('wrote',os.path.getsize(IGW+'/ed/gate.json'),'bytes')
