import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys,os,re,zipfile,struct,collections,json
S=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,S); from unity import SF
z=zipfile.ZipFile(IGOBB)
groups=collections.defaultdict(list)
for i in z.infolist():
    m=re.match(r'(.*)\.split(\d+)$',i.filename); groups[m.group(1) if m else i.filename].append((int(m.group(2)) if m else 0,i.filename))
EN='Worker|Fighter|Spider|Medium|Scout|Booster|Repairer|Corruptor|Devastator|Pyramid|Dropship|Annihilator|Orbus|Jammer|Splitter|Scuttler|Boss|Capsule'
pat=re.compile(EN+'|enemy|icon|portrait|avatar',re.I); out=[]
for g,parts in sorted(groups.items()):
    if g.endswith(('.resS','.resource')) or '/level' in g and False: continue
    if not (g.endswith('.assets') or re.search(r'/[0-9a-f]{32}$',g) or re.search(r'/level\d+$',g)): continue
    if re.search(r'/level\d+$',g): continue
    b=b''.join(z.read(n) for _,n in sorted(parts))
    try: f=SF(b)
    except Exception as e: continue
    for pid,(o,sz,c) in f.obj.items():
        if c in (28,213):
            try: nm,q=f.string(o)
            except Exception: continue
            if pat.search(nm):
                w=h=fmt=None
                if c==28: hdr=struct.unpack('<7i',f.b[q:q+28]); w,h,fmt=hdr[1],hdr[2],hdr[5]
                out.append((os.path.basename(g),pid,c,nm,w,h,fmt))
json.dump(out,open(IGW+'/enemy_scan.json','w'))
print(len(out))
for r in out:
    if re.search(EN,r[3],re.I) and not re.search('normal|_n$|mask|emis|metal|rough|_ao',r[3],re.I): print(r)
