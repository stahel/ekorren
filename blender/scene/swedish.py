"""What makes it a Swedish Christmas: an electric advent candlestick in each window, a goat of straw, and a mat under the tree.
Run by room.py, whose tools it uses (box, tube, lathe, emit, T ...). Adds to GIFTS, which the animals walk round, and to ADVENT, the lights"""
sw=np.random.default_rng(24)
# ---- seven lights on two sloping arms. c: middle of the window's lower edge, u: along the wall, n: into the room ----
ADVENT=[]
def candlestick(c,u,n):
    """an upside-down V: two red arms on small feet, open in the middle"""
    M=Matrix(((u[0],n[0],0,c[0]+n[0]*.066),(u[1],n[1],0,c[1]+n[1]*.066),(0,0,1,c[2]+.0025),(0,0,0,1))); S,RUN,RISE,TH,DP=.082,.264,.199,.032,.044; k=RISE/RUN; up=TH*math.hypot(1,k); zb=.020; top=zb+RISE+up
    bm=bmesh.new(); P=[(-RUN-up/k/2,zb),(-RUN+up/k/2,zb),(0,top-up),(RUN-up/k/2,zb),(RUN+up/k/2,zb),(0,top)]; P=[(x,z) if z>zb else (x,zb) for x,z in P]; P[1]=(-(top-up-zb)/k,zb); P[3]=((top-up-zb)/k,zb); P[0]=(-(top-zb)/k,zb); P[4]=((top-zb)/k,zb)
    A=[[bm.verts.new((x,y,z)) for x,z in P] for y in (-DP/2,DP/2)]; bm.faces.new(A[0]); bm.faces.new(A[1][::-1]); [bm.faces.new((A[0][(q+1)%6],A[0][q],A[1][q],A[1][(q+1)%6])) for q in range(6)]; bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.003,segments=2,affect='EDGES',profile=.6); bmout('redpaint',bm,M=M)
    for s in (1,-1): box('redpaint',(s*(P[3][0]+P[4][0])/2,0,.011),(.080,.104,.022),.004,M)
    for i in range(-3,4):
        x=i*S; z=top-abs(x)*k+.002; lathe('logend',[(.001,-.022),(.021,-.022),(.0235,.010),(.0215,.0125),(.010,.0125)],M@T(x,0,z),20,su=.3,sv=2)
        lathe('wax',[(.001,.112),(.0065,.112),(.0092,.108),(.0098,.010)],M@T(x,0,z),14); lathe('flame',[(.0006,.036),(.0028,.030),(.0062,.017),(.0070,.009),(.0052,.001),(.0035,0)],M@T(x,0,z+.112),12); p=M@Vector((x,0,z+.133)); ADVENT.append((p.x,p.y,p.z))
candlestick((1.36,Y1,WB[2]),(1,0,0),(0,-1,0)); candlestick((X0,(WL[0]+WL[1])/2,WL[2]),(0,1,0),(1,0,0))

# ---- the goat, julbock: bundles of straw tied with red ribbon. Local x = forward ----
GX,GY,GR=.36,2.14,math.radians(-168); GM=T(GX,GY,0,rz=GR)
def path(P,n):          # a smooth line through a few points
    P=np.asarray(P,float); Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); o=[]
    for t in np.linspace(0,len(P)-1-1e-6,n):
        i=int(t); f=t-i; a,b,c,d=Q[i:i+4]; o.append(.5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3))
    return np.array(o)
# The straws are far too thin to get light of their own from the bake. It falls on a smooth hull round them, which only bake.py sees, and they borrow it from there
def hull(P,R,ends=(.002,.002)):
    P=np.array(P,float); R=np.broadcast_to(R,(len(P),)); a=P[0]-P[1]; b=P[-1]-P[-2]; Q=np.vstack([P[0]+a/np.linalg.norm(a)*ends[0],P[1:-1],P[-1]+b/np.linalg.norm(b)*ends[1]]); tube('strawhull',Q,R,14,GM,capm='strawhull')
def bundle(P,R,n,ties=(),loose=(.010,.010),k=9,flare=.0):
    """n straws around a solid middle. ties: where it is tied (0-1), which pulls it in; loose: how far the straws stick out at either end; flare: how much they spread at the far end"""
    P=path(P,k); R=np.interp(np.linspace(0,1,k),np.linspace(0,1,len(np.atleast_1d(R))),np.atleast_1d(R)); u=np.linspace(0,1,k); L=np.linalg.norm(np.diff(P,axis=0),axis=1).sum()
    for t in ties: R=R*(1-.20*np.exp(-((u-t)*L/.022)**2))
    Tn=np.gradient(P,axis=0); Tn/=np.linalg.norm(Tn,axis=1)[:,None]; a0=np.cross(Tn[0],V(0,1,0) if abs(Tn[0][1])<.9 else V(1,0,0)); A=[];a=a0
    for t in Tn: a=a-t*(a@t); a=a/np.linalg.norm(a); A.append(a)
    A=np.array(A); B=np.cross(Tn,A); tube('strawcore',P,R*.88,14,GM,us=6,vs=6,capm='straw'); hull(P,R+.0065+flare*u**3,(loose[0]+.002,loose[1]+.002))
    keep=sorted({0,k-1,k-2,*[q for t in ties for q in (int(t*(k-1)),int(t*(k-1))+1)]}) if flare else list(range(k))      # the straws of the legs bend only at the ties and near the end
    for i in range(n):
        g=2*math.pi*(i+sw.uniform(-.35,.35))/n; r=R*sw.uniform(.88,1.02); tw=sw.uniform(-.10,.10); an=g+tw*u; Q=P+(A*np.cos(an)[:,None]+B*np.sin(an)[:,None])*(r+flare*u**3*sw.uniform(.3,1))[:,None]
        Q[0]-=Tn[0]*sw.uniform(0,loose[0]); Q[-1]+=Tn[-1]*sw.uniform(0,loose[1]); tube('straw',Q[keep],sw.uniform(.0024,.0034),3,GM,us=.3,vs=5)
    for t in ties:
        p=np.array([np.interp(t,u,P[:,c]) for c in range(3)]); i=min(k-1,int(round(t*(k-1)))); r=np.interp(t,u,R)*1.02+.002
        for o in (-.0045,.0,.0045): tube('strawribbon',[p+Tn[i]*o+(A[i]*math.cos(q)+B[i]*math.sin(q))*r for q in np.linspace(0,2*math.pi,17)],.0030,4,GM)
bundle([(-.185,0,.285),(-.08,0,.277),(.06,0,.280),(.150,0,.296),(.196,0,.318)],[.058,.062,.064,.063,.062,.060,.054,.040,.005],58,(.14,.46,.74),(.016,.002),k=13)
for x,s,lean in ((.125,1,.018),(.125,-1,.018),(-.135,1,-.022),(-.135,-1,-.022)): bundle([(x,s*.030,.285),(x+lean*.4,s*.038,.15),(x+lean,s*.046,.004)],[.030,.024,.026],26,(.42,.80),(0,.0),flare=.004)
bundle([(.095,0,.290),(.165,0,.362),(.205,0,.440)],[.034,.044,.034],34,(.55,),(0,.006))
bundle([(.165,0,.452),(.225,0,.447),(.300,0,.418)],[.030,.034,.021],30,(.42,.86),(.008,.010))
for s in (1,-1):       # horns: three plaited strands each, up, back and round
    H_=path([(.195,s*.016,.468),(.185,s*.026,.535),(.120,s*.040,.590),(.040,s*.054,.575),(.005,s*.064,.510),(.030,s*.072,.455)],46); t=np.linspace(0,1,46); Tn=np.gradient(H_,axis=0); Tn/=np.linalg.norm(Tn,axis=1)[:,None]; A=np.cross(Tn,V(0,1,0)); A/=np.linalg.norm(A,axis=1)[:,None]; B=np.cross(Tn,A)
    for j in range(3): w=t*2*math.pi*7+j*2*math.pi/3; tube('straw',H_+(A*np.cos(w)[:,None]+B*np.sin(w)[:,None])*(.0074*(1-.45*t))[:,None],.0074*(1-.45*t),5,GM,us=1,vs=5)
    for q in (.03,.97): i=int(q*45); tube('strawribbon',[H_[i]+(A[i]*math.cos(g)+B[i]*math.sin(g))*(.0155*(1-.45*q)) for g in np.linspace(0,2*math.pi,13)],.0028,4,GM)
    hull(H_[::3],.0165*(1-.45*t[::3])+.002)
    tube('straw',path([(.185,s*.026,.462),(.165,s*.058,.462),(.140,s*.078,.448)],5),[.007,.010,.009,.006,.002],6,GM,vs=5)      # ears
for i in range(26):    # beard and tail
    a,b=sw.uniform(-1,1,2); tube('straw',path([(.280+.010*a,.010*b,.410),(.278+.014*a,.013*b,.375),(.262+.022*a,.020*b,.330+.018*sw.random())],5),[.0024,.0024,.0022,.0020,.0014],3,GM,vs=5)
for i in range(34):
    a,b=sw.uniform(-1,1,2); tube('straw',path([(-.165,.014*b,.310+.010*a),(-.215,.024*b,.345+.020*a),(-.245-.02*sw.random(),.045*b,.400+.030*a)],5),[.0026,.0026,.0024,.0022,.0014],3,GM,vs=5)
hull(path([(.279,0,.415),(.277,0,.375),(.262,0,.325)],5),[.017,.018,.021,.024,.026]); hull(path([(-.165,0,.312),(-.215,0,.348),(-.255,0,.415)],5),[.020,.026,.034,.044,.052])
GIFTS.append([GX+.03*math.cos(GR),GY+.03*math.sin(GR),.56,.20,GR,.58])

# ---- the mat under the tree. Its size is also in demo/floor.js, for the paws ----
MR,MH=1.15,.010; v=[];uv=[];f=[]; RS=[0,.3,.6,.85,1.0,1.07,1.12,1.15]; sg=96
for r in RS:
    for j in range(sg): a=2*math.pi*j/sg; v.append((TX+r*math.cos(a),TY+r*math.sin(a),MH if r<=1.12 else .001)); uv.append((.5+.5*r/MR*math.cos(a),.5+.5*r/MR*math.sin(a)))
for i in range(1,len(RS)-1):
    for j in range(sg): q=i*sg; k=(j+1)%sg; f.append((q+j,q+sg+j,q+sg+k,q+k))
f+=[(sg+j,sg+(j+1)%sg,0) for j in range(sg)]
emit('treemat',v,f,uv=uv,face=(0,0,1))
for i in range(420): a=2*math.pi*i/420; b=a+sw.uniform(-.004,.004); tube('matfringe',[(TX+(MR-.006)*math.cos(a),TY+(MR-.006)*math.sin(a),.005),(TX+(MR+.045)*math.cos(b),TY+(MR+.045)*math.sin(b),.0035)],[.0040,.0026],3)
