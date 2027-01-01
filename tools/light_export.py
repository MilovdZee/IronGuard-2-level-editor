import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
# baked light of the floor (with the shadows of scenery) -> models/light_NN.js for the editor.  python3 -I light_export.py <outdir> <levels...>
import sys,os,struct,json,base64
S=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,S)
OUT=sys.argv[1]; NS=[int(x) for x in sys.argv[2:]]
import floor2,astc
from floor_export import png
R=512
def export(n):
    ds=floor2.info(n); assert len(ds)==1; d=ds[0]; g=d['g']; s=g['s']; L=s.L; b=L.b
    rr=[c for c in s.go[s.tr[d['t']][0]][1] if L.obj[c][2]==23][0]; ro=L.obj[rr][0]; idx=struct.unpack('<H',b[ro+32:ro+34])[0]; so=struct.unpack('<4f',b[ro+36:ro+52])
    assert idx<0xFFFE,'the floor has no baked light'
    o=[o for p,(o,sz,c) in L.obj.items() if c==157][0]; cnt=struct.unpack('<i',b[o+32:o+36])[0]; assert idx<cnt<64,(idx,cnt)
    fid,pid=struct.unpack('<iq',b[o+36+36*idx:o+48+36*idx]); f,p=g['ref'](L,fid,pid); to,tsz,c=f.obj[p]; assert c==28
    nm,q=f.string(to); hdr=struct.unpack('<7i',f.b[q:q+28]); w,h,isz,fmt=hdr[1],hdr[2],hdr[3],hdr[5]; assert fmt in (48,49,50,51,52,53),('format',fmt)
    i=f.b.find(struct.pack('<I',isz),q+28,q+400)+4; assert i>3; data=f.b[i:i+isz]; bs={48:4,49:5,50:6,51:8,52:10,53:12}[fmt]; nx=-(-w//bs)
    json.dump(dict(file=[k for k,v in g['files'].items() if v is f][0],pathId=p,part=list(so),name=nm),open(IGW+f'/ed/h{n}.json','w'))
    if OUT=='-': return nm,p
    x0=so[2]*w; y0=so[3]*h; sx=so[0]*w/R; sy=so[1]*h/R; cache={}; rgb=bytearray(R*R*3)
    for y in range(R):
        Y=min(h-1,int(y0+(y+.5)*sy))
        for x in range(R):
            X=min(w-1,int(x0+(x+.5)*sx)); k=(X//bs,Y//bs)
            if k not in cache: oo=(k[1]*nx+k[0])*16; cache[k]=astc.block(data[oo:oo+16],bs,bs)
            rgb[(y*R+x)*3:(y*R+x)*3+3]=bytes(cache[k][(Y%bs)*bs+X%bs][:3])
    lum=sorted((rgb[j]+rgb[j+1]+rgb[j+2])/3 for j in range(0,len(rgb),3*7)); ref=max(1,lum[int(len(lum)*.9)])
    js=dict(k=round(255/ref,3),png='data:image/png;base64,'+base64.b64encode(png(R,R,bytes(rgb))).decode())
    fn=OUT+f'/light_{n:02d}.js'; open(fn,'w').write(f'IGL({n},'+json.dumps(js,separators=(',',':'))+');\n')
    return nm,(w,h),fmt,'index',idx,'part',[round(v,3) for v in so],'blocks',len(cache),'bright ref',round(ref),os.path.getsize(fn)
for n in NS:
    try: print(n,*export(n),flush=True)
    except Exception as e: print(n,'FAILED',type(e).__name__,e,flush=True)
