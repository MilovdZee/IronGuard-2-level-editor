import os as _o,sys as _s; _s.path.insert(0,_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))); from cfg import W as IGW,X as IGX,OBB as IGOBB,ROOT as IGROOT,DATA as IGDATA,level as iglevel,ggm as igggm
import sys,os,struct,random,math
S=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,S)
ns=[int(x) for x in sys.argv[1:]]
import floor2,astc
for n in ns:
    d=floor2.info(n)[0]; g=d['g']; s=g['s']; L=s.L; b=L.b
    o=[o for p,(o,sz,c) in L.obj.items() if c==157][0]; fid,pid=struct.unpack('<iq',b[o+36:o+48]); f,p=g['ref'](L,fid,pid); to,tsz,c=f.obj[p]; nm,q=f.string(to); hdr=struct.unpack('<7i',f.b[q:q+28]); isz=hdr[3]
    i=f.b.find(struct.pack('<I',isz),q+28,q+400)+4; data=f.b[i:i+isz]; nb=isz//16; rnd=random.Random(n); se=0; mx=0; cnt=0; worst=[]
    for _ in range(3000):
        k=rnd.randrange(nb//3); blk=data[k*16:k*16+16]; px=astc.block(blk,6,6); enc=astc.encode_block([p[:3] for p in px]); px2=astc.block(enc,6,6)
        assert all(p[3]==255 for p in px2)
        e=[abs(a[c]-b_[c]) for a,b_ in zip(px,px2) for c in range(3)]; se+=sum(x*x for x in e); cnt+=len(e); mx=max(mx,max(e)); worst.append(sum(x*x for x in e)/len(e))
    worst.sort(); rms=(se/cnt)**.5
    print(f'level {n} {nm}: 3000 blocks written again: average error {rms:.2f} of 255 (PSNR {20*math.log10(255/max(rms,1e-9)):.1f} dB), largest single error {mx}, 99% of blocks under {worst[int(len(worst)*.99)]**.5:.2f}')
