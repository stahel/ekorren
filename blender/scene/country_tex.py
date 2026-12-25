"""Pictures for the Swedish country house: wallpaper, striped and checked cloth, the paper star, book spines and three paintings. Run by textures.py"""
def shade(name,img,kind='PNG',q=90): save(name,img,q,kind)
hexc=lambda h:np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
# ---- wallpaper: small leafy sprigs in a lighter blue on dark blue, in rows that shift by half. One tile is 36 cm ----
n=512; y,x=np.mgrid[0:n,0:n].astype(float); wp=np.zeros((n,n,3))+hexc('4a5c73'); LEAF,TIP,DOT=hexc('6c839b'),hexc('738aa2'),hexc('758a9e')
for cx,cy,s in ((128,128,1),(384,384,-1),(128,640,1),(384,-128,-1),(640,128,1),(-128,384,-1)):
    X_,Y_=(x-cx)*s,y-cy; wp[(np.abs(X_-14*np.sin(Y_/38))<2.4)&(Y_>-46)&(Y_<74)]=LEAF
    for i,(ly,sd) in enumerate(((52,1),(34,-1),(12,1),(-8,-1),(-26,1))):
        u,v=(X_-14*np.sin(ly/38))*sd,Y_-ly+(X_-14*np.sin(ly/38))*sd*.75; l=34-i*3; wp[(u>0)&(u<l)&(np.abs(v)<7.5*np.sin(np.pi*np.clip(u/l,0,1))**.8)]=LEAF
    u,v=-(Y_+44),X_-14*np.sin(-46/38); wp[(u>0)&(u<30)&(np.abs(v)<7*np.sin(np.pi*np.clip(u/30,0,1))**.8)]=TIP      # one leaf at the top
for cx in (0,256,512): wp[(np.abs(x-cx)<2)]=DOT; wp[(np.abs(x-cx)<5.5)&(y%32<7)]=DOT
shade('wallpaper_c',wp)
# ---- cloth ----
n=256; y,x=np.mgrid[0:n,0:n]; W_,B_,LB=hexc('ece6d8'),hexc('3d5f86'),hexc('8ea6bd'); t=np.zeros((n,n,3))+W_
for a,b,c in ((10,34,B_),(40,44,B_),(74,78,LB),(84,88,LB),(94,98,LB),(128,132,B_),(138,162,B_),(168,172,B_),(202,206,LB),(212,216,LB),(222,226,LB)): t[(x>=a)&(x<b)]=c
shade('ticking_c',t); h1,h2=(x%64)<32,(y%64)<32; t=np.zeros((n,n,3))+W_; t[h1^h2]=hexc('93a9c2'); t[h1&h2]=hexc('34567f'); shade('check_c',t)
# ---- the lit paper star, one half of a point: bright near the middle, a fold's shade, and rows of small holes. u: across from the ridge, v: from the middle out ----
y,x=np.mgrid[0:128,0:64]/np.array([128.,64.])[:,None,None]; v=1-y; s=np.array((1.,.80,.50))*(1.02-.42*v[...,None]**1.3); s=s*np.array((1,.93,.80))**(v[...,None]*1.6); s*=(1-.16*x)[...,None]
for k in range(4): s[np.hypot((x-.42)*(1-v*.6),(v-.22-.18*k)*2.6)<.055]=(1.,.95,.78)
s[(x<.03)|(x>.965)]*=.8; shade('paperstar_c',s,'JPEG')
# ---- book spines: a mix of old leather, linen and paper, 32 spines ----
S=np.zeros((512,1024,3)); br=np.random.default_rng(8); yy,xx=np.mgrid[0:512,0:32]
pal=[hexc(c) for c in ('e4dac2','c9b893','8c2f2b','3f5f82','d8cfc0','6f7f5c','b98a4a','e9e3d3','5a3a2a','a9b8c2','c56a4a','2f4a58','d9c27e','efe9dc','7c5236','94a58c')]
for i in range(32):
    c0=pal[(i*7+int(br.integers(3)))%16]*br.uniform(.88,1.05); s=np.zeros((512,32,3))+c0; s*=(1-.30*((xx-15.5)/16)**2)[...,None]*(1+.03*spec(512,1,seed=100+i)[:,:32,None]); g=hexc('c9a24f') if c0.mean()<.42 else hexc('4a3527')
    for yb in ((br.integers(40,60),br.integers(440,470)) if i%3 else (br.integers(24,50),br.integers(84,110),br.integers(400,430),br.integers(455,480))): s[yb:yb+br.integers(2,6)]=g
    if i%4==1: s[100:220]=hexc('efe9dc')*(1-.30*((xx[:120]-15.5)/16)**2)[...,None]
    y0=br.integers(120,150)
    for r_ in range(br.integers(6,15)):
        if br.random()<.85: ww=br.integers(4,9); s[y0+r_*11:y0+r_*11+5,16-ww:16+ww]=g if i%4!=1 else hexc('4a3527')
    S[:,i*32:i*32+32]=s
save('books_c',S)
# ---- paintings. Coordinates wobble a little, so that every edge looks like the work of a brush ----
def canvas(w,h,seed,k=.006):
    y,x=np.mgrid[0:h,0:w].astype(float)/h; n=1024; a=spec(n,3.4,lo=6,seed=seed)[:h,:w]; b=spec(n,3.4,lo=6,seed=seed+1)[:h,:w]; return x+a*k,y+b*k
def varnish(im,seed,k=.035): h,w=im.shape[:2]; return np.clip(im*(1+k*spec(1024,.7,3,1,lo=20,seed=seed)[:h,:w,None]+k*spec(1024,1.8,seed=seed+1)[:h,:w,None]),0,1)
def ridges(n=512):              # misty ridges of spruce under an evening sky
    y,x=np.mgrid[0:n,0:n]/float(n); im=ramp(y*1.6+.06*spec(n,2.4,2,1,seed=3),[(.80,.62,.42),(.86,.75,.58),(.62,.66,.66)])
    for j,b in enumerate((.48,.58,.70,.82)): q=spec(n,2.5,seed=21+j)[0]; m=y>b+.03*q[(x*(n-1)).astype(int)]; im[m]=(np.array([(.47,.52,.52),(.34,.40,.34),(.36,.30,.16),(.20,.17,.10)][j])*(1+.10*spec(n,1.2,3,1,seed=3+j)[...,None]))[m]
    return im*(1+.05*spec(n,.6,2,1,lo=20,seed=53)[...,None])
def lake(w=896,h=640):          # its sister: blue dusk, a moon over the ridges, and a forest lake that mirrors them
    y,x=np.mgrid[0:h,0:w]/float(h); N=1024; WD=w/h; sh=.60; cut=lambda e,a,b,sd:spec(N,e,a,b,seed=sd)[:h,:w,None]
    Y=np.where(y>sh,2*sh-y-.012*np.sin(y*260+np.sin(x*19)*1.5)*np.clip((y-sh)*6,0,1),y)      # below the shore: the picture upside down, rippled
    im=ramp(Y*1.75,[(.13,.20,.32),(.25,.35,.46),(.56,.57,.58),(.80,.66,.52)])*(1+.05*cut(2.4,2,1,61)); d=np.hypot(x-.98,Y-.15); im+=(.30*np.exp(-(d/.11)**2))[...,None]*np.array((.9,.85,.7)); im[d<.036]=(.95,.90,.76)
    for j,(b,a,c) in enumerate(((.42,.030,(.36,.43,.50)),(.485,.034,(.22,.31,.34)),(.555,.040,(.12,.19,.19)))): q=spec(N,2.4,seed=71+j)[0][:w]; k=1.+.9*np.abs(np.arange(w)/h-.75)*(j==2); m=Y>b-(.10*(k-1))[(x*h).astype(int).clip(0,w-1)]+a*q[(x*h).astype(int).clip(0,w-1)]; im[m]=(np.array(c)*(1+.10*cut(1.2,3,1,81+j)))[m]
    m=y>sh; im[m]=im[m]*.80+np.array((.05,.075,.10)); im[np.abs(y-sh)<.002]=(.24,.31,.34)
    m=y>.90-.05*np.sin(x*2.1+.4)+.012*spec(N,2.4,seed=91)[0][:w][(x*h).astype(int).clip(0,w-1)]; im[m]=(np.array((.17,.14,.09))*(1+.14*cut(1.2,3,1,92)))[m]
    return np.clip(im*(1+.05*cut(.6,2,1,95)),0,1)
def kurbits(n=512):             # flowers from a gourd, as painted on cupboards in Dalarna
    x,y=canvas(n,n,341,.004); im=np.zeros((n,n,3))+hexc('efe4c8'); X_=np.abs(x-.5); R_,BL,OC,GR,DK=(hexc(c) for c in ('a8352a','35587f','d39a3a','4f6b45','2e2a2a'))
    def petal(cx,cy,a,l,w,c):
        for q,k in ((c,1.),(c*.55+.45,.62),(c,.30)): u=(X_-cx)*np.cos(a)+(y-cy)*np.sin(a); v=-(X_-cx)*np.sin(a)+(y-cy)*np.cos(a); t=np.clip(u/l,0,1); im[(u>0)&(u<l*(.75+.25*k))&(np.abs(v)<w*k*np.sin(np.pi*t**.75)**.7)]=q
    def stem(P):
        for (a,b),(c,d) in zip(P,P[1:]): L2=(c-a)**2+(d-b)**2; t=np.clip(((X_-a)*(c-a)+(y-b)*(d-b))/L2,0,1); im[np.hypot(X_-a-t*(c-a),y-b-t*(d-b))<.008]=GR
    c=lambda a,b,d,n=14:[((1-t)**2*a[0]+2*t*(1-t)*b[0]+t*t*d[0],(1-t)**2*a[1]+2*t*(1-t)*b[1]+t*t*d[1]) for t in np.linspace(0,1,n)]
    stem(c((0,.78),(.02,.5),(0,.30))); stem(c((0,.70),(.24,.66),(.27,.46))); stem(c((0,.62),(.12,.52),(.15,.30))); stem(c((0,.75),(.20,.84),(.32,.68)))
    for a in np.linspace(-2.9,-.24,7): petal(0,.32,a,.20,.040,R_ if int(a*9)%2 else BL)
    for a in np.linspace(-2.6,.5,6): petal(.27,.46,a,.13,.028,BL if int(a*7)%2 else OC)
    for a in np.linspace(-2.4,-.2,5): petal(.15,.30,a,.10,.022,OC)
    for a in np.linspace(-1.9,1.2,5): petal(.32,.68,a,.10,.024,R_)
    for cx,cy,a in ((.02,.55,-.5),(.10,.66,.5),(.20,.62,.2),(.16,.80,.7),(.08,.44,-.9)): petal(cx,cy,a,.10,.020,GR)
    for cx,cy,r in ((0,.32,.050),(.27,.46,.034),(.15,.30,.026),(.32,.68,.028)): d=np.hypot(X_-cx,y-cy); im[d<r]=DK; im[d<r*.72]=OC; im[d<r*.35]=R_
    m=((X_/(.15*(1-.45*np.clip((.92-y)/.16,0,1)**2)))**2+((y-.85)/.085)**2<1); im[m]=OC; im[m&(np.sin(X_*95)>.35)]=R_; im[(np.abs(y-.935)<.012)&(X_<.12)]=DK
    e=np.minimum(np.minimum(x,1-x),np.minimum(y,1-y)); im[(e<.050)&(e>.036)]=R_; im[(e<.028)&(e>.022)]=BL; return varnish(im,351,.03)
for k,f in enumerate((ridges,lake,kurbits)): save(f'paint{k}_c',f(),92)
