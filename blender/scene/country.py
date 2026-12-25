"""The parts that make the room a Swedish country house of about 1900: hearth, windows, furniture, clock, food and flowers.
Run by room.py once its tools (box, soft, tube, lathe ...) are there"""
def swirl(n,f): return [f(i/(n-1)) for i in range(n)]
def loft(mat,rings,M=None,cap=True,**k):   # skin over closed rings with as many points each
    n=len(rings[0]); v=[p for q in rings for p in q]; f=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(rings)-1) for j in range(n)]
    if cap: f+=[list(range(n))[::-1],[(len(rings)-1)*n+j for j in range(n)]]
    emit(mat,v,f,M=M,**k)
def rrect(w,d,z,r=.02,n=3,x=0,y=0):         # rounded rectangle
    o=[]
    for sx,sy,a0 in ((1,1,0),(-1,1,1),(-1,-1,2),(1,-1,3)): o+=[(x+sx*(w/2-r)+r*math.cos((a0+i/n)*math.pi/2),y+sy*(d/2-r)+r*math.sin((a0+i/n)*math.pi/2),z) for i in range(n+1)]
    return o
def bend(P,n=5):                            # a smooth line through points, n steps between each two
    P=np.array([tuple(p) for p in P]); Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); o=[.5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3) for a,b,c,d in zip(Q,Q[1:],Q[2:],Q[3:]) for f in np.arange(n)/n]; return np.array(o+[P[-1]])
def arm(m,P,R,n):                            # an armrest: a smooth rod with a rounded front end
    k=len(P); P=bend(P,n); R=np.interp(np.linspace(0,k-1,len(P)),range(k),R); d=P[-1]-P[-2]; d/=np.linalg.norm(d); e=R[-1]
    tube(m,np.vstack([P,*[P[-1]+d*e*math.sin(a) for a in (.5,1.,1.57)]]),np.r_[R,e*math.cos(.5),e*math.cos(1.),.0005],12)
def basis(c,u,n): return Matrix(((u[0],n[0],0,c[0]),(u[1],n[1],0,c[1]),(0,0,1,c[2]),(0,0,0,1)))
# ================= windows: two casements below and two panes above, thin white curtains, a lit paper star =================
STARS=[]
def window(c,u,n,w,h):    # c = centre bottom at wall plane, u along, n into room
    M=basis(c,u,n); TR=h*.69
    for s in (1,-1): box('trim',(s*(w/2+.05),.012,h/2),(.12,.04,h+.02),.006,M); box('trim',(s*(w/2-.02),-.09,h/2),(.05,.18,h),.004,M)
    box('trim',(0,.014,h+.055),(w+.26,.045,.11),.006,M); box('trim',(0,.024,h+.118),(w+.32,.07,.022),.006,M); box('trim',(0,.02,-.023),(w+.30,.11,.045),.010,M); box('trim',(0,.05,-.02),(w-.12,.17,.045),.012,M); box('trim',(0,.012,-.085),(w+.16,.024,.09),.006,M); box('trim',(0,-.09,h-.02),(w-.09,.18,.05),0,M); box('trim',(0,-.09,.02),(w-.09,.18,.05),0,M)
    box('trim',(0,-.115,h/2),(.085,.06,h),.006,M); box('trim',(0,-.115,TR),(w-.092,.056,.085),.006,M)                 # the cross
    for s in (1,-1):
        x=s*(w/4+.005); W=w/2-.09
        for z0,z1 in ((.045,TR-.043),(TR+.043,h-.045)):
            for q in (1,-1): box('trim',(x+q*(W/2-.022),-.125,(z0+z1)/2),(.044,.036,z1-z0),0,M); box('trim',(x,-.125,(z0 if q<0 else z1)-q*.022),(W-.088,.036,.044),0,M)
        for i in (1,2): box('trim',(x,-.125,.045+(TR-.088)*i/3),(W-.07,.026,.022),.004,M)
        lathe('brass',[(.001,-.03),(.006,-.03),(.006,.03),(.001,.03)],M@T(s*.052,-.095,TR*.45),8); lathe('brass',[(.001,0),(.008,.004),(.009,.012),(.001,.016)],M@T(s*.052,-.095,TR*.45,rx=-math.pi/2),8)
    q=[M@Vector(p) for p in ((-w/2-2.6,-.75,-1.5),(w/2+2.6,-.75,-1.5),(w/2+2.6,-.75,h+1.5),(-w/2-2.6,-.75,h+1.5))]; vs=[tuple(a) for a in q]; nn=np.cross(V(*vs[1])-V(*vs[0]),V(*vs[2])-V(*vs[0])); emit('outside',vs,[(0,1,2,3) if nn@V(*n)>0 else (3,2,1,0)],uv=[(0,0),(1,0),(1,1),(0,1)],smooth=False)
    rz=h+.17; tube('trim',[M@Vector((a,.13,rz)) for a in np.linspace(-w/2-.40,w/2+.40,3)],.011,8)
    for s in (1,-1): lathe('trim',[(.001,-.022),(.016,-.018),(.021,0),(.016,.018),(.001,.022)],M@T(s*(w/2+.415),.13,rz),12)
    def cloth(x0,x1,z0,z1,folds,amp,nx,nz,off,tie=None):
        v=[];uv=[];f=[]
        for j in range(nz+1):
            t=j/nz; z=z0+(z1-z0)*t
            for i in range(nx+1):
                a=i/nx; k=1-(.38*math.exp(-((z-tie)/.40)**2) if tie else 0); x=x1+(x0-x1)*(1-a)*k if tie else x0+(x1-x0)*a; ph=a*2*math.pi*folds
                v.append(M@Vector((x+.004*math.sin(ph*2+z*3),off+amp*(1-.45*t)*math.sin(ph+.4*math.sin(z*1.7+a*5))+.006*math.sin(ph*.37+z*2),z))); uv.append((abs(x1-x0)*a*4,z*3))
        for j in range(nz):
            for i in range(nx): q=j*(nx+1)+i; f.append((q,q+1,q+nx+2,q+nx+1))
        emit('curtain',v,f,uv=uv,face=n)
    tie=1.05-c[2]; X=w/2+.36
    for s in (1,-1):
        cloth(s*(X-.40),s*X,-c[2]+.02,rz-.005,6.5,.026,60,20,.13,tie)
        tube('curtain',[M@Vector((s*(X-.125)+.132*math.cos(a),.13+.045*math.sin(a),tie+.012*math.cos(a)*s)) for a in np.linspace(0,2*math.pi,21)],.010,6)
    cloth(-X-.02,X+.02,rz-.30,rz+.025,int(26*w/1.9),.020,150,4,.165)                                      # the valance
    # the star: seven folded points, lit from inside
    R0,R1,DP=.26,.098,.050; SX,SZ=-w*.25,h-.46; sc=M@Vector((SX,.075,SZ))      # in the middle of one upper pane, clear of the cross
    v=[];uv=[];f=[]
    for y in (1,-1):
        for i in range(7):
            a=math.pi/2+i*2*math.pi/7; tip=(R0*math.cos(a),0,R0*math.sin(a))
            for sd in (1,-1): b=a+sd*math.pi/7; o=len(v); v+=[(0,y*DP,0),tip,(R1*math.cos(b),0,R1*math.sin(b))]; uv+=[(0,0),(0,1),(1,.34)]; f.append((o,o+1,o+2) if sd*y<0 else (o,o+2,o+1))
    S_=M.copy(); S_.translation=sc; emit('paperstar',v,f,uv=uv,M=S_,smooth=False,fix=False); tube('iron',[M@Vector((SX,.075,SZ+R0-.01)),M@Vector((SX,.10,rz))],.0018,4); p=M@Vector((SX,.075+.16,SZ)); STARS.append((p.x,p.y,p.z))
# ================= hearth: whitewashed, with an arched opening and a rounded hood right up to the ceiling =================
def hearth(FX,BY,YW,MZ,H,w2=.50,W=.99,spring=.60,rise=.25):
    Y=BY-.07; top=MZ-.06; r=.09; arch=lambda x:spring+rise*math.sqrt(max(0,1-(x/w2)**2)); xs=w2*np.sin(np.linspace(-math.pi/2,math.pi/2,29))
    v=[(FX+x,Y,arch(x)) for x in xs]+[(FX+x,Y,top) for x in xs]; m=len(xs); emit('whitewash',v,[(i,i+1,m+i+1,m+i) for i in range(m-1)],scale=1.5,face=(0,-1,0))
    for s in (1,-1): emit('whitewash',[(FX+s*w2,Y,0),(FX+s*(W-r),Y,0),(FX+s*(W-r),Y,top),(FX+s*w2,Y,spring),(FX+s*w2,Y,top)],[(0,1,2,3),(3,2,4)],scale=1.5,face=(0,-1,0))
    for s in (1,-1):
        P=[(FX+s*(W-r+r*math.sin(a)),Y+r-r*math.cos(a)) for a in np.linspace(0,math.pi/2,7)]+[(FX+s*W,YW)]; k=len(P); emit('whitewash',[(x,y,z) for z in (0,top) for x,y in P],[(i,i+1,k+i+1,k+i) for i in range(k-1)],scale=1.5,face=(s,-.3,0))
    O=[(-w2,0),(-w2,spring)]+[(x,arch(x)) for x in xs[1:-1]]+[(w2,spring),(w2,0)]; k=len(O)            # the thickness of the arch, seen from inside
    L_=[(FX+x,y,z) for y in (Y,BY+.02) for x,z in O]
    for i in range(k-1): (x0,z0),(x1,z1)=O[i],O[i+1]; emit('whitewash',[L_[i],L_[i+1],L_[k+i+1],L_[k+i]],[(0,1,2,3)],scale=1.5,smooth=False,face=(-(x0+x1),0,.25-(z0+z1)/2 if z1>spring-1e-6 or z0>spring-1e-6 else 0))
    box('whitewash',(FX,(BY+YW)/2+.01,MZ-.036),(2*W-.004,YW-BY-.02,.070),0)      # the top of the body behind the shelf
    box('stainwood',(FX,BY-.13,MZ-.035),(2.16,.36,.07),.014,scale=1.2)
    for s in (1,-1): box('stainwood',(FX+s*.80,BY-.16,MZ-.115),(.075,.22,.09),.012)
    rows=[]; Z=np.r_[np.linspace(0,1,15)**1.15*(3.35-MZ)+MZ,H]
    for z in Z:
        t=min(1,(z-MZ)/(3.35-MZ)); q=(1-t)**1.9; a,b=.44+.49*q,.27+.09*q; rows.append([(FX+a*math.copysign(abs(math.cos(o))**.72,math.cos(o)),YW-b*math.sin(o)**.72,z) for o in np.linspace(0,math.pi,33)])
    k=33; emit('whitewash',[p for q in rows for p in q],[(i*k+j,i*k+j+1,(i+1)*k+j+1,(i+1)*k+j) for i in range(len(rows)-1) for j in range(k-1)],scale=1.5,face=(0,-1,.2))
# ================= furniture. Local x = width, -y = front =================
def turned(m,x,y,z0,z1,r,M,seg=12):         # a turned leg or post
    h=z1-z0; lathe(m,[(r*.55,z0),(r*.75,z0+.04*h),(r*.62,z0+.10*h),(r*.95,z0+.50*h),(r*.70,z0+.72*h),(r*1.05,z0+.78*h),(r*.70,z0+.84*h),(r,z0+.90*h),(r,z1)],M@T(x,y,0),seg)
def settle(M,w=2.20,d=.66):                 # wooden sofa with a box for bedding under the seat
    m='greypaint'
    for x in (-w/2+.05,w/2-.05): box(m,(x,-d/2+.035,.36),(.06,.06,.72),.008,M); box(m,(x,d/2-.035,.50),(.06,.06,1.0),.008,M); box(m,(x,0,.26),(.035,d-.10,.32),.004,M); lathe(m,[(.001,.07),(.022,.055),(.030,.03),(.018,.005),(.026,0)],M@T(x,d/2-.035,1.0),12)
    box(m,(0,-d/2+.03,.262),(w-.14,.03,.33),.003,M); box(m,(0,0,.435),(w-.06,d-.02,.03),.006,M); box(m,(0,d/2-.03,.26),(w-.14,.02,.32),0,M)
    for i in range(3): x=(i-1)*(w-.22)/3; f=M@T(x,-d/2+.015,.26); [box(m,(0,-.004,q*.115),((w-.22)/3-.06,.014,.024),0,f) for q in (1,-1)]; [box(m,(q*((w-.22)/6-.042),-.004,0),(.024,.014,.206),0,f) for q in (1,-1)]
    Q=M@T(0,d/2-.045,0,rx=-.10)
    box(m,(0,0,.545),(w-.12,.028,.05),.006,Q)
    N=30; v=[(x,y,z) for y in (-.018,.018) for x,z in [((i/N-.5)*(w-.12),.8825) for i in range(N+1)]+[((i/N-.5)*(w-.12),.955+.075*max(0,math.cos((i/N-.5)*math.pi))**.8*(1+.10*math.cos((i/N-.5)*6*math.pi))) for i in range(N+1)]]; K_=N+1
    fs=[]
    for i in range(N): fs+=[(i,i+1,K_+i+1,K_+i),(2*K_+i+1,2*K_+i,3*K_+i,3*K_+i+1),(K_+i,K_+i+1,3*K_+i+1,3*K_+i),(i+1,i,2*K_+i,2*K_+i+1)]
    emit(m,v,fs,M=Q,smooth=False)
    for i in range(17): box(m,((i-8)*(w-.24)/16,0,.73),(.032 if i%4 else .055,.016,.33),.004,Q)
    for s in (1,-1):
        x=s*(w/2-.05); arm(m,[M@Vector((x,y,z)) for y,z in ((d/2-.05,.745),(.12,.735),(-.12,.725),(-d/2+.05,.735),(-d/2-.01,.730),(-d/2-.03,.705))],[.024,.024,.027,.030,.028,.021],3)
        for y in (-.16,0,.16): turned(m,x,y,.45,.73,.017,M,10)
    for i in range(2): soft('ticking',((i-.5)*(w-.16)/2,-.025,.50),((w-.16)/2-.008,d-.12,.105),.040,.014,M,12,.001,uvfit=False,scale=.42)
def gustavian(M):                           # armchair with a padded back, straight fluted legs and open arms
    m='greypaint'; w,d=.60,.56
    for x in (-w/2+.03,w/2-.03):
        lathe(m,[(.012,0),(.014,.02),(.022,.33),(.027,.345),(.021,.355),(.028,.37),(.028,.44)],M@T(x,-d/2+.03,0),14,rib=.05); box(m,(x,-d/2+.03,.405),(.058,.058,.075),.005,M)
        tube(m,[M@Vector((x*.94,d/2+.05,0)),M@Vector((x*.96,d/2-.01,.22)),M@Vector((x*.96,d/2-.03,.42))],[.016,.021,.024],10)
    for y in (-d/2+.03,d/2-.03): box(m,(0,y,.405),(w-.06,.035,.065),.006,M)
    for x in (-w/2+.03,w/2-.03): box(m,(x,0,.405),(.035,d-.06,.065),.006,M)
    soft('ticking',(0,-.005,.465),(w-.03,d-.04,.095),.040,.028,M,14,scale=.42)
    B=M@T(0,d/2-.035,.42,rx=-.17);
    P=[(-.235,0,.0),(-.235,0,.20),(-.232,0,.42),(-.20,0,.53),(-.11,0,.585),(0,0,.60),(.11,0,.585),(.20,0,.53),(.232,0,.42),(.235,0,.20),(.235,0,.0)]; tube(m,bend([B@Vector(p) for p in P],4),.021,10); tube(m,[B@Vector(p) for p in ((-.235,0,.13),(0,0,.125),(.235,0,.13))],.018,8)
    n=12; v=[];uv=[];f=[]
    for sg in (-1,1):
        for i in range(n+1):
            for j in range(n+1): a,b=i/n*2-1,j/n; top=.42+.165*math.sqrt(max(0,1-(abs(a)*.93)**2.6)); x=a*.222; z=.14+(top-.14)*b; bul=(1-a**4)*(1-(2*b-1)**4); v.append((x,sg*(.012+.024*bul),z)); uv.append((x/.42,z/.42))
    N=(n+1)**2
    for k in (0,1):
        for i in range(n):
            for j in range(n): q=[k*N+i*(n+1)+j,k*N+(i+1)*(n+1)+j,k*N+(i+1)*(n+1)+j+1,k*N+i*(n+1)+j+1]; f.append(q if k==0 else q[::-1])
    emit('ticking',v,f,uv=uv,M=B,fix=False)
    for s in (1,-1):
        A=[B@Vector((s*.236,-.01,.27)),M@Vector((s*.275,.10,.665)),M@Vector((s*.285,-.06,.655)),M@Vector((s*.280,-.19,.650)),M@Vector((s*.272,-.225,.632))]; arm(m,A,[.016,.019,.021,.023,.018],4); tube(m,[M@Vector((s*.280,-.155,.645)),M@Vector((s*.262,-.10,.56)),M@Vector((s*.272,-.09,.43))],[.017,.014,.018],8); soft('ticking',(s*.283,-.03,.679),(.046,.17,.030),.014,.004,M,6,scale=.42)
    lathe(m,[(.001,-.02),(.024,-.014),(.030,0),(.024,.014),(.001,.02)],B@T(0,-.012,.615,rx=math.pi/2),14)
def stool(M):                               # small painted stool
    m='redpaint'; loft(m,[rrect(.42-q,.27-q,z,.05,5) for q,z in ((.012,.335),(0,.342),(0,.362),(.012,.370))],M); box(m,(0,0,.318),(.30,.17,.034),.006,M)
    for x in (1,-1):
        for y in (1,-1): tube(m,[M@Vector((x*.175,y*.115,0)),M@Vector((x*.158,y*.100,.12)),M@Vector((x*.145,y*.088,.20)),M@Vector((x*.130,y*.075,.34))],[.013,.018,.014,.018],10)
    tube(m,[M@Vector((-.155,0,.13)),M@Vector((0,0,.13)),M@Vector((.155,0,.13))],[.010,.014,.010],8)
    for x in (1,-1): tube(m,[M@Vector((x*.157,-.100,.13)),M@Vector((x*.157,.100,.13))],.010,8)
def moraclock(M):                           # tall clock from Mora: narrow waist, round belly, round head
    m='clockpaint'; W=[(.0,.44,.27),(.09,.44,.27),(.10,.40,.24),(.14,.37,.22),(.40,.36,.21),(.70,.395,.225),(.95,.375,.215),(1.20,.285,.18),(1.42,.205,.15),(1.52,.20,.145),(1.56,.25,.165),(1.585,.27,.175)]
    Z=np.r_[0,.089,.10,np.linspace(.14,1.52,24),1.56,1.585]; col=lambda k:np.interp(Z,[q[0] for q in W],[q[k] for q in W]); loft(m,[rrect(a,b,z,.030,4,y=.135-b/2) for z,a,b in zip(Z,col(1),col(2))],M,scale=.9)
    cy,cz=.055,1.80; F=M@T(0,cy,cz,rx=math.pi/2)                    # z of F = towards the front
    lathe(m,[(.001,-.085),(.225,-.085),(.235,-.07),(.235,.07),(.248,.080),(.248,.098),(.225,.110),(.205,.104)],F,40); lathe('brass',[(.205,.102),(.200,.114),(.186,.112),(.182,.104)],F,40); lathe('ceramic',[(.001,.103),(.184,.103)],F,40)
    for i in range(12): a=i*math.pi/6; box('iron',(0,.152,.105),(.007 if i%3 else .012,.034,.002),0,F@T(rz=a))
    lathe('iron',[(.118,.105),(.121,.105)],F,36)
    for a,l,w in ((.75,.085,.010),(-1.1,.135,.007)): box('iron',(0,l/2-.01,.108),(w,l,.002),0,F@T(rz=a))
    lathe('brass',[(.001,.114),(.010,.112),(.012,.104)],F,12)
    G=M@T(0,-.092,.78,rx=math.pi/2); lathe('brass',[(.072,-.012),(.076,.004),(.066,.012),(.056,.004)],G,28); lathe('iron',[(.001,.0),(.060,.0)],G,28); lathe('brass',[(.001,.010),(.026,.009),(.034,.003)],G@T(.012,-.006,0),20)
    for s in (1,-1): tube('brass',[M@Vector((s*x,.01,z)) for x,z in ((0,2.150),(.045,2.125),(.080,2.090),(.105,2.060),(.135,2.062),(.140,2.040),(.120,2.028))],[.014,.018,.017,.015,.013,.010,.005],8)
    lathe('brass',[(.030,2.03),(.022,2.05),(.012,2.10),(.024,2.135),(.028,2.16),(.016,2.185),(.004,2.21),(.001,2.215)],M@T(0,.01,0),16)
# ================= on the tables =================
def cup(x,y,z,rz):                          # glögg with raisins and an almond
    lathe('ceramic',[(.001,0),(.020,0),(.021,.004),(.016,.010),(.026,.022),(.034,.045),(.036,.066),(.0345,.068),(.033,.066),(.031,.045)],T(x,y,z),24); lathe('waxred',[(.0352,.050),(.0362,.052),(.0366,.057),(.0360,.059)],T(x,y,z),24); lathe('glogg',[(.001,.057),(.0325,.057)],T(x,y,z),20)
    M=T(x,y,z,rz=rz); tube('ceramic',[M@Vector((.033+.020*math.sin(t),0,.041+.017*math.cos(t))) for t in np.linspace(0,math.pi,10)],.0036,6)
    for i in range(5): lathe('raisin',[(.0004,-.004),(.0045,-.001),(.004,.003),(.0004,.005)],T(x+.017*math.cos(i*2.4+rz),y+.017*math.sin(i*2.4+rz),z+.0575,rx=i),6)
    for i in range(2): lathe('almond',[(.0004,-.010),(.004,-.005),(.0055,.002),(.0004,.010)],T(x+.010*math.cos(i*3+rz),y+.010*math.sin(i*3+rz),z+.0580,rz=i*1.3,rx=math.pi/2),8)
def heart(x,y,z,s,rz,tilt=0):               # gingerbread with icing
    H_=lambda t,k:(k*s*16*math.sin(t)**3/17,k*s*(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t)+2.5)/17); M=T(x,y,z,rz=rz,rx=tilt); A=np.linspace(0,2*math.pi,29)[:-1]
    loft('cookie',[[(*H_(t,k),h) for t in A] for k,h in ((.97,0),(1,.002),(1,.005),(.95,.007))],M); tube('ceramic',[M@Vector((*H_(t,.80),.0075)) for t in np.linspace(0,2*math.pi,25)],.0011,4)
def saffronbun(x,y,z,s,rz):                 # lussekatt: an S with a raisin in each curl
    M=T(x,y,z,rz=rz); P=[]
    for k in np.linspace(-1,1,45): a=abs(k); th=max(0,a-.16)/.84*1.95*math.pi; rr=.0215*(1-.66*max(0,a-.3)/.7); sg=1 if k>0 else -1; P.append((sg*rr*math.sin(th)*s,sg*(.0235-rr*math.cos(th)+(.0215-.0235)*(1-min(1,a/.16)))*s,.0095*s))
    tube('saffron',P,[.0080*s*(.70+.30*math.cos(abs(k)*1.3)) for k in np.linspace(-1,1,45)],8,M); [lathe('raisin',[(.0004,-.003),(.0042,0),(.0004,.005)],M@T(0,sg*.0235*s,.0165*s),6) for sg in (1,-1)]
def plate(x,y,z,r): lathe('ceramic',[(.001,0),(r*.77,0),(r*.96,.012),(r,.018),(r*.77,.008),(.001,.006)],T(x,y,z),32); lathe('ceramicblue',[(r*.935,.0170),(r*.900,.0155)],T(x,y,z),32)
def pot(x,y,z,m='ceramic',s=1.): lathe(m,[(.001,0),(.048*s,0),(.062*s,.085*s),(.067*s,.09*s),(.067*s,.105*s),(.060*s,.105*s),(.056*s,.084*s),(.050*s,.084*s)],T(x,y,z),22); lathe('soil',[(.0575*s,.087*s),(.03*s,.090*s),(.001,.091*s)],T(x,y,z),18)
def blade(m,p,a,l,w,el,droop,n=6):          # a long narrow leaf or petal
    d=V(math.cos(a)*math.cos(el),math.sin(a)*math.cos(el),math.sin(el)); sd=V(-math.sin(a),math.cos(a),0); v=[];f=[]
    for k in range(n+1): u=k/n; q=p+d*l*u-V(0,0,l*droop*u*u); h=w*math.sin(math.pi*min(1,.12+.88*u))**.7; v+=[q-sd*h,q-V(0,0,h*.35),q+sd*h]
    for k in range(n): o=k*3; f+=[(o,o+1,o+4,o+3),(o+1,o+2,o+5,o+4)]
    emit(m,v,f,face=(0,0,1),fix=False)      # upwards: the light is stored for the side that faces out
def poinsettia(x,y,z):                      # brown stems up from the soil, each with a star of red leaves over a collar of green ones
    lathe('ceramic',[(.001,0),(.07,0),(.095,.14),(.10,.15),(.09,.15),(.085,.10),(.080,.10)],T(x,y,z),26); lathe('soil',[(.0865,.112),(.05,.117),(.001,.120)],T(x,y,z),20)
    for k in range(6):
        a=k*1.2566+.3; r,h,s=(.082,.262+.014*(k%2),.90) if k<5 else (.0,.325,1.12); q=V(x+r*math.cos(a),y+r*math.sin(a),z+h); b=V(x+.016*math.cos(a),y+.016*math.sin(a),z+.112)
        tube('twig',bend([b,(b+q)/2+V(-.010*math.cos(a),-.010*math.sin(a),.012),q],4),np.linspace(.0065,.0040,9),7)
        for i in range(5): g=a+i*1.2566+.6; blade('leaf',q-V(0,0,.030+.012*(i%2)),g,.105*s,.029*s,.10,.45)
        for i in range(6): blade('poinsettia',q-V(0,0,.004),a+i*1.0472,.100*s,.029*s,.22,.40)
        for i in range(5): blade('poinsettia',q+V(0,0,.004),a+i*1.2566+.5,.066*s,.021*s,.62,.35)
        for i in range(5): g=i*1.2566; lathe('saffron',[(.0005,-.003),(.0042,.001),(.0036,.005),(.0005,.007)],T(q[0]+.007*math.cos(g),q[1]+.007*math.sin(g),q[2]+.007),6)
def hyacinth(x,y,z,m,s=1.,ph=0.):
    pot(x,y,z,'ceramicblue' if ph>1 else 'ceramic'); zb=z+.088
    for i in range(6): a=ph+i*1.047; blade('leaf',V(x+.016*math.cos(a),y+.016*math.sin(a),zb),a,.15*s,.013,1.18,.22)
    tube('leaf',[(x,y,zb),(x+.003,y,zb+.10*s),(x+.004,y+.002,zb+.19*s)],[.007,.006,.004],7)
    for i in range(44):
        t=i/43; a=i*2.39996; r=.030*(1-.55*t)*min(1,.6+t*3); c=T(x+.004+r*math.cos(a),y+r*math.sin(a),zb+(.075+.135*t)*s)@Matrix.Rotation(a,4,'Z')@Matrix.Rotation(1.25-.5*t,4,'Y'); lathe(m,[(.003,-.010),(.004,-.002),(.0125,.006),(.0105,.0075),(.002,.002)],c,6)
def amaryllis(x,y,z):
    pot(x,y,z,'ceramic',1.12); zb=z+.098; lathe('almond',[(.034,-.01),(.036,.012),(.016,.034),(.012,.04)],T(x,y,zb),14); ht=.40; P=[(x,y,zb+.03),(x+.006,y-.004,zb+.20),(x+.010,y-.006,zb+ht)]; tube('leaf',P,[.012,.011,.010],10)
    for i,l in enumerate((.30,.26,.32,.24)): blade('leaf',V(x,y,zb+.03),.6+i*1.57,l,.017,1.15,.42,8)
    c0=V(*P[-1])
    for k in range(4):
        a=.5+k*1.57; d=V(math.cos(a)*.93,math.sin(a)*.93,.36); d/=np.linalg.norm(d); sx=V(-math.sin(a),math.cos(a),0); sy=np.cross(d,sx); b=c0+d*.045; tube('leaf',[c0,b],[.006,.008],6)
        for q in range(6):
            o=q*math.pi/3+k; e=sx*math.cos(o)+sy*math.sin(o); g=np.cross(d,e); v=[];f=[]; w=.026 if q%2 else .021
            for i in range(7): u=i/6; p=b+d*(.085*u-.030*u**3)+e*(.006+.075*u**1.8); h=w*math.sin(math.pi*min(1,.10+.90*u))**.75; v+=[p-g*h,p+e*h*.22,p+g*h]
            for i in range(6): r=i*3; f+=[(r,r+1,r+4,r+3),(r+1,r+2,r+5,r+4)]
            emit('poinsettia',v,f)
        for q in range(4): o=q*1.6; tube('almond',[b,b+d*.075+(sx*math.cos(o)+sy*math.sin(o))*.008-V(0,0,.004)],[.0012,.0012],4)
def sealed(w,d,h,M):                        # red string round plain paper, with a wax seal where it crosses
    t=.0022
    for q in (-.006,.006): box('ribbonred',(0,q,h/2),(w+2*t,.0045,h+2*t),0,M); box('ribbonred',(q,0,h/2),(.0045,d+2*t,h+2*t),0,M)
    for s in (1,-1): tube('ribbonred',[M@Vector((s*(.004+.052*math.sin(a)),.030*math.sin(2*a)*.9-.012*math.sin(a),h+.004+.012*math.sin(a))) for a in np.linspace(0,math.pi,12)],.0022,5); tube('ribbonred',[M@Vector((s*.004,0,h+.004)),M@Vector((s*.035,-.045,h+.005)),M@Vector((s*.050,-.085,h+.003))],.0022,5)
    lathe('waxred',[(.001,.009),(.012,.009),(.014,.0115),(.019,.010),(.021,.004),(.020,.001)],M@T(0,0,h),18,rib=.05)
