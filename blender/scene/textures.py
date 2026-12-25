"""Procedural, tileable PBR textures (numpy). Run in Blender: writes WORK/tex/*.jpg, which build.sh pack turns into demo/assets/tex/*.webp"""
import bpy,sys,os,numpy as np
OUT=os.environ['WORK']+'/tex/'; os.makedirs(OUT,exist_ok=True)
rng=np.random.default_rng(11)
def save(name,a,q=90,kind='JPEG'):
    a=np.asarray(a,np.float32); 
    if a.ndim==2: a=np.repeat(a[...,None],3,2)
    h,w=a.shape[:2]; px=np.ones((h,w,4),np.float32); px[...,:3]=np.clip(a,0,1)[::-1]
    im=bpy.data.images.new(name,w,h); im.colorspace_settings.name='Non-Color'; im.pixels.foreach_set(px.ravel())
    im.filepath_raw=OUT+name+('.png' if kind=='PNG' else '.jpg'); im.file_format=kind; im.save(quality=q)
def spec(n,beta=1.8,ax=1,ay=1,lo=0,hi=1e9,seed=None):
    r=rng if seed is None else np.random.default_rng(seed)
    f=np.fft.fft2(r.standard_normal((n,n))); fy=np.fft.fftfreq(n)[:,None]*n*ay; fx=np.fft.fftfreq(n)[None]*n*ax
    k=np.hypot(fx,fy); k[0,0]=1; A=k**(-beta/2*1.0); A[(k<lo)|(k>hi)]=0; A[0,0]=0
    g=np.fft.ifft2(f*A).real; return g/g.std()
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def normal(h,s):
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*s   # rows run downward
    n=np.stack([-gx,gy,np.ones_like(h)],-1); return n/np.linalg.norm(n,axis=-1,keepdims=True)*.5+.5
def ramp(t,cols):
    t=np.clip(t,0,1)*(len(cols)-1); i=np.minimum(t.astype(int),len(cols)-2); f=(t-i)[...,None]; c=np.array(cols); return c[i]*(1-f)+c[i+1]*f
def sample(a,y,x): n=a.shape[0]; return a[np.mod(y.astype(int),n),np.mod(x.astype(int),n)]
def pack(name,c,h,ns,r): save(name+'_c',c); save(name+'_n',normal(h,ns),92); save(name+'_r',r,85)
N=1024; Y,X=np.mgrid[0:N,0:N].astype(float)
def grain(n,seed):   # grain runs along rows' Y axis
    w=spec(n,3.2,1,6,seed=seed)*18; f=spec(n,1.1,1,26,lo=6,seed=seed+1); r=.5+.5*np.sin((X[:n,:n]+w*2.2)*2*np.pi*9/n+spec(n,3,1,8,seed=seed+2)*1.6)
    p=np.clip(spec(n,.5,1,14,lo=60,seed=seed+3)-1.3,0,2); return f,r,p
f,r,p=grain(N,20)
# oak floor: 8 planks across, staggered joints
pw=N//8; pi=(X//pw).astype(int); off=np.array([0,390,730,170,560,900,300,660])[pi]; pj=((Y+off)//(N//2)).astype(int)%2
sd=np.random.default_rng(4); ox=sd.integers(0,N,(8,2))[pi,pj]; oy=sd.integers(0,N,(8,2))[pi,pj]; tone=sd.normal(0,1,(8,2))[pi,pj]
F,Rr,Pp=[sample(q,Y+oy,X+ox) for q in (f,r,p)]
ex=np.minimum(X%pw,pw-1-X%pw); ey=np.minimum((Y+off)%(N//2),N//2-1-(Y+off)%(N//2)); gap=ss(0,2.6,np.minimum(ex,ey))
t=.50+.13*F*.6+.16*(Rr-.5)+.13*tone-.16*Pp; c=ramp(t,[(.20,.105,.055),(.37,.215,.118),(.53,.335,.195),(.68,.47,.30)])
pack('oak',c*(.25+.75*gap)[...,None],gap*1.6+F*.05-Pp*.12+tone*.12*ss(2,8,ex),1.5,np.clip(.40+.05*F+.10*Pp+.25*(1-gap),0,1))
# walnut furniture wood
t=.45+.11*f*.7+.22*(r-.5)-.16*p; pack('wood',ramp(t,[(.42,.36,.31),(.66,.58,.52),(.84,.77,.71),(1,.95,.90)]),f*.06-p*.15,1.6,np.clip(.42+.05*f+.1*p,0,1))
# brick
bh=N//12; bw=N//4; row=(Y//bh).astype(int); xo=X+(row%2)*bw/2; col=(xo//bw).astype(int)%4
wob=spec(N,2.4,seed=31)*2.2; ex=np.minimum(xo%bw,bw-xo%bw)+wob; ey=np.minimum(Y%bh,bh-Y%bh)+wob*.8; m=ss(4,9,np.minimum(ex,ey))
tn=sd.normal(0,1,(12,4))[row%12,col]; n1=spec(N,1.6,seed=32); n2=spec(N,.6,lo=40,seed=33)
bc=ramp(.5+.17*tn+.12*n1+.05*n2,[(.22,.10,.075),(.42,.18,.12),(.55,.27,.18),(.66,.40,.29)]); mc=np.array([.56,.52,.47])*(1+.07*n2[...,None])
pack('brick',bc*m[...,None]+mc*(1-m[...,None]),m*5+n1*.7+n2*.35,.55,np.clip(.86+.04*n1,0,1))
# plaster / stone
a=spec(N,2.2,seed=41); b=spec(N,1.,lo=20,seed=42); pack('plaster',np.repeat((.965+.012*a+.006*b)[...,None],3,2),a*.35+b*.18,.9,np.clip(.88+.02*b,0,1))
v=1-np.abs(spec(N,3,seed=43)); pack('stone',ramp(.62+.10*spec(N,2,seed=44)-.22*ss(.86,1,v),[(.45,.43,.41),(.72,.70,.67),(.90,.885,.86),(.97,.96,.95)]),spec(N,1.2,seed=45)*.1,.6,.38+.05*a)
# fabrics (neutral, tinted per material)
M=512; y,x=np.mgrid[0:M,0:M].astype(float); q=16; u=x/q*np.pi; w=y/q*np.pi; over=((x//q+y//q)%2)
sl=spec(M,1.5,1,10,seed=51)*.5; hh=np.where(over,np.abs(np.sin(u))**.6*(.65+.35*np.abs(np.sin(w))),np.abs(np.sin(w))**.6*(.65+.35*np.abs(np.sin(u))))
fib=spec(M,.4,lo=30,seed=52); cc=.60+.34*hh+.045*fib+.035*sl+.04*np.where(over,1,-1); pack('linen',np.repeat(np.clip(cc,0,1)[...,None],3,2),hh*2.2+fib*.15,1.1,np.full((M,M),.92))
nap=spec(M,1.6,seed=53); pack('velvet',np.repeat((.86+.05*nap+.03*spec(M,.3,lo=60,seed=54))[...,None],3,2),spec(M,.4,lo=50,seed=55)*.2+nap*.15,.9,np.full((M,M),.78))
k=32; kx=(x%k)/k-.5; ky=((y+np.abs(kx)*k*1.15)%k)/k; hk=np.exp(-((np.abs(kx)-.24)/.15)**2)*np.sin(np.pi*ky)**.5
pack('knit',np.repeat((.50+.48*hk+.035*fib)[...,None],3,2),hk*5+fib*.2,.9,np.full((M,M),.95))
bx=(x//32).astype(int); wv=np.sin(np.pi*(y/21.333+bx%2)); hw=np.sqrt(np.clip(1-((x%32)/16-1)**2,0,1))*.5+.5*wv; pack('wicker',ramp(.5+.33*hw+.06*sl,[(.16,.09,.045),(.42,.27,.14),(.66,.47,.27),(.80,.62,.40)]),hw*5,.8,np.full((M,M),.72))
# bark: vertical fissured plates
wx=X+spec(N,3,seed=61)*16; wy=Y+spec(N,3,seed=62)*26; pts=np.random.default_rng(6).random((170,2))*[N,N]; d1=np.full((N,N),1e9); d2=d1.copy()
for px,py in pts:
    dx=np.abs(wx-px)%N; dx=np.minimum(dx,N-dx); dy=np.abs(wy-py)%N; dy=np.minimum(dy,N-dy)*.42; d=np.hypot(dx,dy); s=d<d1; d2=np.where(s,d1,np.minimum(d2,d)); d1=np.where(s,d,d1)
cr=ss(0,13,d2-d1); b1=spec(N,1.5,1,2,seed=63); hb=cr*7+b1*1.3
pack('bark',ramp(.30+.38*cr+.10*b1,[(.085,.055,.04),(.20,.135,.10),(.36,.265,.205),(.52,.42,.35)]),hb,.55,np.full((N,N),.93))
# rug: nordic, 1536x1024 unique
W,H=1536,1024; y,x=np.mgrid[0:H,0:W].astype(float); st=8; gx=np.floor(x/st); gy=np.floor(y/st); gw,gh=W//st,H//st
RED=np.array((.42,.055,.05)); CR=np.array((.86,.79,.68)); GR=np.array((.10,.16,.12)); GO=np.array((.66,.43,.18))
bd=np.minimum(np.minimum(gx,gw-1-gx),np.minimum(gy,gh-1-gy)); img=np.zeros((H,W,3))+RED
def paint(m,c): img[m]=c
along=np.where(np.minimum(gy,gh-1-gy)<np.minimum(gx,gw-1-gx),gx,gy); alc=np.abs(along-np.where(np.minimum(gy,gh-1-gy)<np.minimum(gx,gw-1-gx),(gw-1)/2,(gh-1)/2))
paint(bd<3,CR); paint((bd>=3)&(bd<4),GR); paint((bd>=5)&(bd<17),GR); z=np.abs((alc%12)-6); paint((bd>=5)&(bd<17)&(np.abs(bd-10.5)+z<5.2),CR); paint((bd>=5)&(bd<17)&(np.abs(bd-10.5)+z<2.6),RED)
paint((bd>=18)&(bd<20),GO); paint((bd>=21)&(bd<22),CR)
ins=bd>=24; cx=(gw-1)/2; cy=(gh-1)/2; tx=((gx-cx+18)%36)-18; ty=((gy-cy+18)%36)-18; ax,ay=np.abs(tx),np.abs(ty); mn,mx=np.minimum(ax,ay),np.maximum(ax,ay)
star=((mx<13)&(mn<=mx*.5)&(mn+mx*.0>=0)&(np.abs(mx-7)+mn*1.0<7))|((ax+ay<5)); diag=(np.abs(ax-ay)<1.5)&(mx<11)
paint(ins&star,CR); paint(ins&diag,CR); paint(ins&(ax+ay<2.5),RED); paint(ins&(ax+ay>=33)&(ax+ay<35),GO)
pile=np.sin(np.pi*(y%st)/st)**.5*np.abs(np.sin(np.pi*(x%st)/st))**.5; nz=np.tile(spec(512,.5,lo=20,seed=71),(2,3)); lo=np.tile(spec(512,2.5,seed=72),(2,3))
img=img*(.62+.38*pile+.10*nz+.045*lo)[...,None]; hh=pile*2+nz*.5
gx_=np.gradient(hh,axis=1);gy_=np.gradient(hh,axis=0); nn=np.stack([-gx_*.9,gy_*.9,np.ones_like(hh)],-1); nn/=np.linalg.norm(nn,axis=-1,keepdims=True); save('rug_c',img); save('rug_n',nn*.5+.5)
# gift wraps
g=256; y,x=np.mgrid[0:g,0:g].astype(float); P=lambda name,m,a,b:save('wrap_'+name,np.where(m[...,None],np.array(a),np.array(b)))
P('stripe',(x//16)%4<1,(.90,.85,.75),(.55,.055,.06)); P('dot',np.hypot(((x+32*((y//32)%2))%64)-32+0,(y%32)-16)<7,(.93,.80,.50),(.07,.20,.14))
P('kraft',np.zeros((g,g),bool),(1,1,1),(.62,.47,.32))
tx=(x%64)-32;ty=(y%64)-32; an=np.arctan2(ty,tx); rr=np.hypot(tx,ty); sf=(rr<22)&((np.abs(np.sin(an*3))*rr<2.0)|((np.abs(rr-12)<1.6)&(np.abs(np.sin(an*3))*rr<6))); P('snow',sf,(.96,.95,.92),(.52,.40,.27)); P('gold',spec(g,1,seed=90)>9,(1,1,1),(.72,.52,.24))
# dusk snow view outside: 32 x 16 m seen from 14 m away, repeats sideways. The demo adds the falling snow
OW,OH=4096,2048; vr=np.random.default_rng(5); y,x=np.mgrid[0:OH,0:OW].astype(np.float32); y/=OH; x/=OW
sky=ramp(y*1.5,[(.05,.085,.20),(.10,.17,.36),(.27,.35,.55),(.62,.52,.58)]).astype(np.float32)
for _ in range(420): a,b=int(vr.integers(0,OH*.38)),int(vr.integers(1,OW-1)); sky[a:a+2,b:b+2]+=vr.uniform(.06,.4)*(1-a/OH/.38)
def wave(n,s): q=np.fft.irfft(np.fft.rfft(np.random.default_rng(s).standard_normal(OW))*np.r_[0,1/np.arange(1,OW//2+1)**n]); return (q/q.std()).astype(np.float32)
for b,a,c0,n,sd in ((.575,.012,(.42,.45,.60),1.6,1),(.615,.010,(.31,.36,.52),1.15,2)):       # hills, then a distant forest
    m=np.clip((y-(b+a*wave(n,sd))[None])*OH/3+.5,0,1)[...,None]; sky=sky*(1-m)+np.array(c0,np.float32)*m
def fir(cx,base,h,wd,dark,snow,fog):    # cx, base, h, wd in pixels. Drooping branches from the ground up, each with snow on its back
    k=max(16,int(h/7)); FOG=np.array((.47,.50,.65),np.float32); col=lambda c:np.array(c,np.float32)*(1-fog)+FOG*fog
    y0,y1=int(base-h*.35),int(base+3); w=max(1,int(h*.011)); xs=np.arange(int(cx)-w,int(cx)+w+1)%OW; sky[y0:y1,xs]=col((.05,.045,.06))
    for i in range(k):
        t=(i+vr.uniform(-.4,.4))/k; t=min(max(t,0),1)                                           # 0 at the lowest branch, 1 at the top
        for sd in (-1,1,-1,1) if i<k*.8 else (-1,1):
            l=wd*(1-t)**.80*vr.uniform(.55,1.08)*(1 if t>.08 else .8)+1.5; n=int(l)+2; u=np.arange(n)/n; off=0 if vr.random()<.6 else -l*.35
            top=base-h*(.06+.94*t)+l*(.18*u+.34*u*u)-l*.10*np.maximum(0,u-.75)*2+np.interp(np.arange(n),np.arange(0,n+6,3),vr.uniform(-1,1,len(np.arange(0,n+6,3))))*max(.8,l*.022)
            th=(h/k*.95+l*.10)*(1-u*.72)*np.interp(np.arange(n),np.arange(0,n+4,2),vr.uniform(.35,1.25,len(np.arange(0,n+4,2))))+1.5; sn=np.clip(np.interp(u,np.linspace(0,1,8),vr.uniform(-.5,1,8)),0,1)*max(1.6,th.mean()*.42)*snow
            a=int(top.min())-1; b=int((top+th).max())+2; a=max(a,0); b=min(b,OH); cols=(int(cx)+sd*(np.arange(n)+int(off)))%OW; Y_=np.arange(a,b)[:,None]
            in_=np.clip(Y_-top+.5,0,1)*np.clip(top+th-Y_+.5,0,1); q=np.clip((Y_-top)/th,0,1); lit=np.clip((top+sn-Y_)+.5,0,1)[...,None]
            c=col(dark)*(1.25-.65*q[...,None])*(.75+.35*u[None,:,None])*vr.uniform(.85,1.15); s_=col((.60,.67,.84))*(.80+.25*u[None,:,None]); c=c*(1-lit)+s_*lit
            p=sky[a:b][:,cols]; sky[a:b,cols]=p*(1-in_[...,None])+c*in_[...,None]
for base,n,hT,fog in ((.655,120,.075,.62),(.685,62,.14,.40),(.735,30,.235,.17)):
    g=base+.004*wave(2.2,int(n)); m=np.clip((y-g[None])*OH/4+.5,0,1)[...,None]; sn=ramp((y-base)/.30,[(.42,.49,.67),(.52,.59,.77),(.58,.65,.82)]).astype(np.float32); sky=sky*(1-m)+sn*m
    for cx in (np.arange(n)+vr.uniform(-.42,.42,n))/n*OW:
        h=hT*OH*vr.uniform(.55,1.2); b=g[int(cx)%OW]*OH+vr.uniform(0,.018)*OH; e=int(h*.03); w=int(h*.22); r0=np.arange(int(b)-e,int(b)+2*e+1); fx=(np.arange(-w,w+1)+int(cx))%OW
        if r0[-1]<OH: sh=np.exp(-(np.arange(-w,w+1)/(w*.6))**2)[None]*np.exp(-((r0-b)/(e+1.))**2)[:,None]; sky[np.ix_(r0,fx)]*=(1-.35*(1-fog)*sh)[...,None]
        fir(cx,b,h,h*vr.uniform(.17,.24),(.045,.075,.085),vr.uniform(.6,1.1),fog)
sky=sky.reshape(OH//2,2,OW//2,2,3).mean((1,3))
save('outside_c',sky)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'treemat.py')).read()); exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'country_tex.py')).read())
print('ok')
