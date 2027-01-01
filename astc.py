# decoder for ASTC pictures (2D, normal colour range), written from the format's public description. Pure Python.
WR={(0,2):(0,0,1),(0,3):(1,0,0),(0,4):(0,0,2),(0,5):(0,1,0),(0,6):(1,0,1),(0,7):(0,0,3),
    (1,2):(0,1,1),(1,3):(1,0,2),(1,4):(0,0,4),(1,5):(0,1,2),(1,6):(1,0,3),(1,7):(0,0,5)}
CR=[(0,0,8),(1,0,6),(0,1,5),(0,0,7),(1,0,5),(0,1,4),(0,0,6),(1,0,4),(0,1,3),(0,0,5),(1,0,3),(0,1,2),(0,0,4),(1,0,2),(0,1,1),(0,0,3),(1,0,1)]
def isebits(n,t,q,b): return n*b+((8*n+4)//5 if t else 0)+((7*n+2)//3 if q else 0)
def trits(T):
    if (T>>2)&7==7: C=((T>>5)<<2)|(T&3); t4=t3=2
    else:
        C=T&31
        if (T>>5)&3==3: t4=2; t3=T>>7
        else: t4=T>>7; t3=(T>>5)&3
    if C&3==3: t2=2; t1=C>>4; t0=(((C>>3)&1)<<1)|(((C>>2)&1)&~((C>>3)&1))
    elif (C>>2)&3==3: t2=2; t1=2; t0=C&3
    else: t2=C>>4; t1=(C>>2)&3; t0=(((C>>1)&1)<<1)|((C&1)&~((C>>1)&1))
    return t0,t1,t2,t3,t4
def quints(Q):
    if (Q>>1)&3==3 and (Q>>5)&3==0:
        q0=q1=4; b0=Q&1; q2=(b0<<2)|((((Q>>4)&1)&~b0)<<1)|(((Q>>3)&1)&~b0)
    else:
        if (Q>>1)&3==3: q2=4; C=(((Q>>3)&3)<<3)|((~(Q>>5)&3)<<1)|(Q&1)
        else: q2=(Q>>5)&3; C=Q&31
        if C&7==5: q1=4; q0=(C>>3)&3
        else: q1=(C>>3)&3; q0=C&7
    return q0,q1,q2
def ise(v,pos,n,t,q,b):
    out=[]; mb=(1<<b)-1
    if t:
        while len(out)<n:
            m=[]; T=0; sh=0
            for sz in (2,2,1,2,1):
                if len(out)+len(m)>=n: break
                m.append((v>>pos)&mb); pos+=b; T|=((v>>pos)&((1<<sz)-1))<<sh; pos+=sz; sh+=sz
            out+=[(d,x) for d,x in zip(trits(T),m)]
    elif q:
        while len(out)<n:
            m=[]; Q=0; sh=0
            for sz in (3,2,2):
                if len(out)+len(m)>=n: break
                m.append((v>>pos)&mb); pos+=b; Q|=((v>>pos)&((1<<sz)-1))<<sh; pos+=sz; sh+=sz
            out+=[(d,x) for d,x in zip(quints(Q),m)]
    else:
        for _ in range(n): out.append((0,(v>>pos)&mb)); pos+=b
    return out
def cunq(d,m,t,q,b):
    if not t and not q:
        v=m<<(8-b); s=b
        while s<8: v|=v>>s; s*=2
        return v&255
    a=m&1; x=m>>1; A=0x1FF if a else 0
    if t: B,C=[(0,204),(x<<8|x<<4|x<<2|x<<1,93),(x<<7|x<<2|x,44),(x<<6|x,22),(x<<5|x>>2,11),(x<<4|x>>4,5)][b-1]
    else: B,C=[(0,113),(x<<8|x<<3|x<<2,54),(x<<7|x<<1|x>>1,26),(x<<6|x>>1,13),(x<<5|x>>3,6)][b-1]
    T=(d*C+B)^A; return (A&0x80)|(T>>2)
def wunq(d,m,t,q,b):
    if not t and not q:
        v={1:m*63,2:m*21,3:(m<<3)|m,4:(m<<2)|(m>>2),5:(m<<1)|(m>>4)}[b]
    elif b==0: v=(0,32,63)[d] if t else (0,16,32,47,63)[d]
    else:
        a=m&1; x=m>>1; A=0x7F if a else 0
        if t: B,C=[(0,50),(x<<6|x<<2|x,23),(x<<5|x,11)][b-1]
        else: B,C=[(0,28),(x<<6|x<<1,13)][b-1]
        T=(d*C+B)^A; v=(A&0x20)|(T>>2)
    return v+1 if v>32 else v
M=0xFFFFFFFF
def hash52(p):
    p^=p>>15; p=(p-(p<<17))&M; p=(p+(p<<7))&M; p=(p+(p<<4))&M; p^=p>>5; p=(p+(p<<16))&M; p^=p>>7; p^=p>>3; p^=(p<<6)&M; p^=p>>17; return p
def partfn(seed,pc,small):
    seed+=(pc-1)*1024; r=hash52(seed)
    s=[r&15,(r>>4)&15,(r>>8)&15,(r>>12)&15,(r>>16)&15,(r>>20)&15,(r>>24)&15,(r>>28)&15]
    s=[x*x for x in s]
    if seed&1: sh1=4 if seed&2 else 5; sh2=6 if pc==3 else 5
    else: sh1=6 if pc==3 else 5; sh2=4 if seed&2 else 5
    s=[x>>(sh1 if i%2==0 else sh2) for i,x in enumerate(s)]
    def f(x,y):
        if small: x<<=1; y<<=1
        a=(s[0]*x+s[1]*y+(r>>14))&63; b=(s[2]*x+s[3]*y+(r>>10))&63
        c=(s[4]*x+s[5]*y+(r>>6))&63 if pc>=3 else 0; d=(s[6]*x+s[7]*y+(r>>2))&63 if pc>=4 else 0
        if a>=b and a>=c and a>=d: return 0
        if b>=c and b>=d: return 1
        return 2 if c>=d else 3
    return f
def bts(a,b):
    b=(b>>1)|(a&0x80); a=(a>>1)&0x3F
    if a&0x20: a-=0x40
    return a,b
cl=lambda x:0 if x<0 else 255 if x>255 else x
def bc(r,g,b,a): return ((r+b)>>1,(g+b)>>1,b,a)
def endpoints(mode,v):
    if mode==0: return (v[0],)*3+(255,),(v[1],)*3+(255,)
    if mode==1:
        l0=(v[0]>>2)|(v[1]&0xC0); l1=min(255,l0+(v[1]&0x3F)); return (l0,)*3+(255,),(l1,)*3+(255,)
    if mode==4: return (v[0],)*3+(v[2],),(v[1],)*3+(v[3],)
    if mode==5:
        b,a=bts(v[1],v[0]); d,c=bts(v[3],v[2]); return (a,a,a,c),(cl(a+b),)*3+(cl(c+d),)
    if mode==6: return (v[0]*v[3]>>8,v[1]*v[3]>>8,v[2]*v[3]>>8,255),(v[0],v[1],v[2],255)
    if mode==10: return (v[0]*v[3]>>8,v[1]*v[3]>>8,v[2]*v[3]>>8,v[4]),(v[0],v[1],v[2],v[5])
    if mode in(8,12):
        a0,a1=(v[6],v[7]) if mode==12 else (255,255)
        if v[1]+v[3]+v[5]>=v[0]+v[2]+v[4]: return (v[0],v[2],v[4],a0),(v[1],v[3],v[5],a1)
        return bc(v[1],v[3],v[5],a1),bc(v[0],v[2],v[4],a0)
    if mode in(9,13):
        r1,r0=bts(v[1],v[0]); g1,g0=bts(v[3],v[2]); b1,b0=bts(v[5],v[4])
        if mode==13: a1,a0=bts(v[7],v[6]); A0=a0; A1=cl(a0+a1)
        else: A0=A1=255
        if r1+g1+b1>=0: return (r0,g0,b0,A0),(cl(r0+r1),cl(g0+g1),cl(b0+b1),A1)
        e0=bc(r0+r1,g0+g1,b0+b1,A1); e1=bc(r0,g0,b0,A0); return tuple(cl(x) for x in e0),tuple(cl(x) for x in e1)
    raise ValueError('colour mode %d (wide colour range) not handled'%mode)
ERR=(255,0,255,255)
stats={}
def block(data,bw,bh):
    v=int.from_bytes(data,'little'); N=bw*bh
    if v&0x1FF==0x1FC:
        stats['flat']=stats.get('flat',0)+1
        return [tuple((v>>(64+16*i+8))&255 for i in range(4))]*N
    m=v&0x7FF; D=(m>>10)&1; H=(m>>9)&1; A=(m>>5)&3; B=(m>>7)&3
    if m&3:
        R=((m>>4)&1)|((m&3)<<1); k=(m>>2)&3
        if k==0: W,Ht=B+4,A+2
        elif k==1: W,Ht=B+8,A+2
        elif k==2: W,Ht=A+2,B+8
        elif B&2==0: W,Ht=A+2,(B&1)+6
        else: W,Ht=(B&1)+2,A+2
    else:
        R=((m>>4)&1)|(((m>>2)&3)<<1); k=(m>>7)&3
        if (m>>6)&7==7 and m&0xF==0 and False: pass
        if k==0: W,Ht=12,A+2
        elif k==1: W,Ht=A+2,12
        elif k==2: W,Ht=A+6,((m>>9)&3)+6; D=H=0
        elif A==0: W,Ht=6,10
        elif A==1: W,Ht=10,6
        else: raise ValueError('reserved block mode')
    if R<2 or W>bw or Ht>bh: raise ValueError('bad block mode')
    wt=WR[(H,R)]; nw=W*Ht*(2 if D else 1); wb=isebits(nw,*wt)
    if nw>64 or wb<24 or wb>96: raise ValueError('bad weight size')
    pc=((v>>11)&3)+1
    if pc==4 and D: raise ValueError('4 parts with 2 planes')
    below=128-wb
    if D: below-=2; ccs=(v>>below)&3
    else: ccs=-1
    if pc==1: cems=[(v>>13)&15]; cpos=17; part=None
    else:
        seed=(v>>13)&0x3FF; c6=(v>>23)&63; cpos=29
        if c6&3==0: cems=[c6>>2]*pc
        else:
            ex=3*pc-4; below-=ex; c=c6|(((v>>below)&((1<<ex)-1))<<6); base=(c&3)-1
            cems=[((base+((c>>(2+i))&1))<<2)|((c>>(2+pc+2*i))&3) for i in range(pc)]
        part=partfn(seed,pc,N<31)
    nv=sum(2*((c>>2)+1) for c in cems)
    if nv>18: raise ValueError('too many colour values')
    avail=below-cpos
    for t,q,b in CR:
        if isebits(nv,t,q,b)<=avail: break
    else: raise ValueError('no room for colours')
    cv=[cunq(d,x,t,q,b) for d,x in ise(v,cpos,nv,t,q,b)]
    eps=[]; i=0
    for c in cems: n=2*((c>>2)+1); eps.append(endpoints(c,cv[i:i+n])); i+=n
    rv=int(format(v,'0128b')[::-1],2)
    ws=[wunq(d,x,*wt) for d,x in ise(rv,0,nw,*wt)]
    np_=2 if D else 1; out=[]
    Ds=(1024+bw//2)//(bw-1); Dt=(1024+bh//2)//(bh-1)
    for y in range(bh):
        gt=(Dt*y*(Ht-1)+32)>>6; jt=gt>>4; ft=gt&15
        for x in range(bw):
            gs=(Ds*x*(W-1)+32)>>6; js=gs>>4; fs=gs&15; v0=js+jt*W
            w11=(fs*ft+8)>>4; w10=ft-w11; w01=fs-w11; w00=16-fs-ft+w11
            wp=[]
            for p in range(np_):
                g=lambda i: ws[i*np_+p] if i<W*Ht else 0
                wp.append((g(v0)*w00+g(v0+1)*w01+g(v0+W)*w10+g(v0+W+1)*w11+8)>>4)
            e0,e1=eps[part(x,y) if part else 0]
            out.append(tuple((e0[c]*(64-w)+e1[c]*w+32)>>6 for c in range(4) for w in (wp[1] if c==ccs else wp[0],)))
    stats[(pc,D)]=stats.get((pc,D),0)+1
    return out
def decode(data,w,h,bw,bh):
    """-> bytearray RGBA, row 0 first as stored"""
    nx=-(-w//bw); ny=-(-h//bh); out=bytearray(w*h*4); bad=0
    for by in range(ny):
        for bx in range(nx):
            o=(by*nx+bx)*16
            try: px=block(data[o:o+16],bw,bh)
            except (ValueError,KeyError,IndexError) as e: px=[ERR]*(bw*bh); bad+=1; stats['err:'+str(e)]=stats.get('err:'+str(e),0)+1
            for y in range(bh):
                Y=by*bh+y
                if Y>=h: break
                n=min(bw,w-bx*bw); out[(Y*w+bx*bw)*4:(Y*w+bx*bw+n)*4]=bytes(c for p in px[y*bw:y*bw+n] for c in p)
    return out,bad
def mip(data,w,h,bw,bh,level):
    o=0
    for k in range(level): o+=(-(-max(1,w>>k)//bw))*(-(-max(1,h>>k)//bh))*16
    W=max(1,w>>level); Hh=max(1,h>>level); n=(-(-W//bw))*(-(-Hh//bh))*16
    return data[o:o+n],W,Hh

# ---- writer: one simple kind of block (one colour line, 4 x 4 weights of 3 bits, colours of 8 bits), for 6 x 6 blocks ----
WQ=[0,9,18,27,37,46,55,64]
def _infl(bw,bh,W,Ht):
    """for each point of the block: its four weight positions and shares (as the decoder does it)"""
    out=[]; Ds=(1024+bw//2)//(bw-1); Dt=(1024+bh//2)//(bh-1)
    for y in range(bh):
        gt=(Dt*y*(Ht-1)+32)>>6; jt=gt>>4; ft=gt&15
        for x in range(bw):
            gs=(Ds*x*(W-1)+32)>>6; js=gs>>4; fs=gs&15; v0=js+jt*W
            w11=(fs*ft+8)>>4; w10=ft-w11; w01=fs-w11; w00=16-fs-ft+w11
            out.append([(i,s) for i,s in ((v0,w00),(v0+1,w01),(v0+W,w10),(v0+W+1,w11)) if s and i<W*Ht])
    return out
INF=_infl(6,6,4,4)
GINF=[[] for _ in range(16)]
for _p,_l in enumerate(INF):
    for _i,_s in _l: GINF[_i].append((_p,_s))
REV8=[int(format(i,'08b')[::-1],2) for i in range(256)]
TRIT5={}
for _T in range(255,-1,-1): TRIT5[trits(_T)]=_T
assert len(TRIT5)==243
def encode_block(px):
    """px: 36 (r,g,b) of a 6 x 6 block, row by row -> 16 bytes"""
    n=36; m=[sum(p[c] for p in px)/n for c in range(3)]
    d=[max(p[c] for p in px)-min(p[c] for p in px) for c in range(3)]
    if max(d)==0:
        e0=e1=tuple(int(round(v)) for v in m); q=[0]*16
    else:
        v=[float(x) or .001 for x in d]
        for _ in range(6):          # main direction of the colours
            a=[0.,0.,0.]
            for p in px:
                t=sum((p[c]-m[c])*v[c] for c in range(3))
                for c in range(3): a[c]+=t*(p[c]-m[c])
            ln=sum(x*x for x in a)**.5
            if ln<1e-9: break
            v=[x/ln for x in a]
        if sum(v)<0: v=[-x for x in v]
        ts=[sum((p[c]-m[c])*v[c] for c in range(3)) for p in px]; t0=min(ts); t1=max(ts)
        e0=tuple(min(255,max(0,int(round(m[c]+v[c]*t0)))) for c in range(3)); e1=tuple(min(255,max(0,int(round(m[c]+v[c]*t1)))) for c in range(3))
        if sum(e1)<sum(e0): e0,e1=e1,e0
        dd=[e1[c]-e0[c] for c in range(3)]; den=sum(x*x for x in dd) or 1
        want=[min(64.,max(0.,64*sum((p[c]-e0[c])*dd[c] for c in range(3))/den)) for p in px]
        g=[sum(want[p]*s for p,s in GINF[i])/sum(s for p,s in GINF[i]) for i in range(16)]
        for _ in range(4):          # fit the 16 weights to the 36 points
            got=[sum(g[i]*s for i,s in l)/16 for l in INF]
            for i in range(16):
                num=sum((want[p]-got[p])*s/16 for p,s in GINF[i]); dn=sum((s/16)**2 for p,s in GINF[i])
                g[i]=min(64.,max(0.,g[i]+.9*num/dn))
        q=[min(range(8),key=lambda k:abs(WQ[k]-x)) for x in g]
    def pack(mode,rv):
        v=mode|(8<<13)               # one part; colour mode 8 (two plain colours of 8 bits)
        for j,val in enumerate((e0[0],e1[0],e0[1],e1[1],e0[2],e1[2])): v|=val<<(17+8*j)
        b=bytearray(v.to_bytes(16,'little')); r=rv.to_bytes(16,'little')
        for i in range(16): b[15-i]|=REV8[r[i]]
        return bytes(b)
    rv=0
    for i,k in enumerate(q): rv|=k<<(3*i)
    A=pack(83,rv)                    # block mode 83: 4 x 4 weights of 3 bits, spread smoothly over the block
    if max(d)<12: return A
    # second way, better for sharp edges: one weight per point, three steps each (block mode 276)
    t3=[0 if x<16 else 1 if x<48 else 2 for x in want]; rv=0; pos=0
    for i in range(0,36,5):
        grp=t3[i:i+5]; T=TRIT5[tuple(grp+[0]*(5-len(grp)))]; nb=(8*len(grp)+4)//5; rv|=(T&((1<<nb)-1))<<pos; pos+=nb
    B=pack(276,rv)
    def err(blk): return sum((a[c]-p[c])**2 for a,p in zip(block(blk,6,6),px) for c in range(3))
    return A if err(A)<=err(B) else B
