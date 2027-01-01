import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys,os,struct,zlib
S=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,S)
lv=sys.argv[1]; lvl=int(sys.argv[2]); out=sys.argv[3]
import floor2,astc
from floor_export import png
d=floor2.info(int(lv))[0]
for k in range(4):
    r=d['tex'].get(f'_T2M_Layer_{k}_Diffuse')
    if not r: continue
    f,p=r; o,sz,c=f.obj[p]; nm,q=f.string(o); hdr=struct.unpack('<7i',f.b[q:q+28]); w,h,isz,fmt=hdr[1],hdr[2],hdr[3],hdr[5]
    i=f.b.find(struct.pack('<I',isz),q+28,q+400)+4; data=f.b[i:i+isz]
    bs={48:4,49:5,50:6,51:8,52:10,53:12}[fmt]
    astc.stats.clear(); md,W,H=astc.mip(data,w,h,bs,bs,lvl); px,bad=astc.decode(md,W,H,bs,bs)
    avg=[sum(px[c::4])/(W*H) for c in range(3)]
    last,_,_=astc.mip(data,w,h,bs,bs,hdr[6]-1); flat=astc.block(last[:16],bs,bs)[0]
    # block edges against inside: mean step between neighbours across block borders and inside blocks
    ed=[0,0]; ins=[0,0]
    for y in range(0,H,3):
        for x in range(1,W):
            dv=abs(px[(y*W+x)*4+1]-px[(y*W+x-1)*4+1]); t=ed if x%bs==0 else ins; t[0]+=dv; t[1]+=1
    print(k,nm,fmt,(w,h),'mip',(W,H),'bad',bad,'avg',[round(a) for a in avg],'game avg',flat[:3],'step edge/inside',round(ed[0]/ed[1],2),round(ins[0]/ins[1],2),dict(astc.stats))
    open(f'{out}/t{lv}_{k}.png','wb').write(png(W,H,bytes(b for i in range(0,len(px),4) for b in px[i:i+3])))
