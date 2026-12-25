"""Long strings of lights and glitter garlands that hang free between the branches. Run by tree.py before trim.py, which lays the short wires and the garlands that
rest on the branches. Both wind down the outside of the tree from one twig to the next, the garland half a turn after the lights, and dip in between.
They stop where the squirrel, its camera or a leap needs the room, and a new piece starts on the other side."""
TURNS=.46                                                               # height between two turns
WIRE=dict(top=3.32,end=.72,first=.9,span=(.20,.52),like=.36,dip=(.13,.20)); ROPE=dict(top=3.22,end=.66,first=.9+math.pi,span=(.24,.62),like=.44,dip=(.17,.24))      # from which height to which, where the first turn starts, how far apart the twigs may be, and best are; how deep it dips, in shares of that
IN=.52,.30,.74                                                         # a second string and garland wind deeper inside: how far out, in shares of the way to the outline: best, least, most
WIRE_IN=dict(WIRE,first=2.3,end=.95,span=(.14,.46),like=.28,out=IN); ROPE_IN=dict(ROPE,first=2.3+math.pi,end=.95,span=(.16,.50),like=.32,out=IN)
LAMP_STEP=.21; LAMPS_ALL=370                                           # metres between the lamps on a string; lamps on the whole tree: the ones closest to another lamp make way
RESTING=.55                                                             # share of the garlands on the branches that stays
COLOURED=4                                                              # on the long strings, one lamp in this many is red, green, blue or amber; all others are warm white
SOCK=.022                                                               # length of a socket: how far a lamp sits above its wire. demo/main.js knows it too (SOCK)
sr=np.random.default_rng(55); SO=1.4
def tinsel_ok(p,k,g=0): return (open_to_player(p,.10+g,.14+g,.05+g) and (open_to_others(p,list(LM)[k-1],.045,.022) if k else open_to_sag(p,.045,.022)) and G_BODY.find(p)[2]>.095+g and G_CAM.find(p)[2]>.14+g and G_SEE.find(p)[2]>.05+g)
KO=[(o['c'],o['s']) for o in ORN]; KOT=tree_of([c for c,_ in KO]); clear_orn=lambda p:(lambda f:f[2]>KO[f[1]][1]+.022)(KOT.find(p))
EZ=np.linspace(.3,HT,74); EA=np.linspace(-math.pi,math.pi,49); EN=np.array([[max(.16,env(z,a)) for a in EA] for z in EZ])
def env_(z,a): i=np.clip(np.searchsorted(EZ,z),0,len(EZ)-1); j=np.clip(np.round((a+math.pi)/(2*math.pi)*48).astype(int),0,48); return EN[i,j]
no_leap=lambda p,d:KA.find(p)[2]>d
wire_free=lambda p:open_to_player(p,.055,.10,.03) and open_to_sag(p,.055,.03) and no_leap(p,.055) and clear_orn(p)
HOOK=np.array([p+R[:,0]*.27*s+V(0,0,.008) for (_,p,R,s),g in zip(INST,ITAG) if not g and R[2,2]>.2]); HA=np.arctan2(HOOK[:,1]-TC[1],HOOK[:,0]-TC[0]); HF=rad(HOOK)/env_(HOOK[:,2],HA)      # twigs to hang from
def hung_between(a,b,dip):                                              # round the tree rather than straight through it
    qa,qb=a-TC,b-TC; ta,tb=math.atan2(qa[1],qa[0]),math.atan2(qb[1],qb[0]); tb=ta+(tb-ta+math.pi)%(2*math.pi)-math.pi; ra,rb=math.hypot(*qa[:2]),math.hypot(*qb[:2]); L=np.linalg.norm(b-a); t=np.linspace(0,1,max(6,int(L/.025))); r=ra+(rb-ra)*t+.12*L*t*(1-t); h=ta+(tb-ta)*t
    return np.stack([TC[0]+r*np.cos(h),TC[1]+r*np.sin(h),a[2]+(b[2]-a[2])*t-4*dip*L*t*(1-t)],1)
def wind(top,end,first,span,like,dip,free,out=(.98,.80,1.06)):
    """The cheapest way down, piece by piece (dynamic programming along the helix)"""
    last=first+2*math.pi*(top-end)/TURNS; hz=lambda a:top-TURNS*(a-first)/(2*math.pi)+.05*np.sin(a*.83+first); N=[]; seen=set()
    for i in sr.permutation(np.flatnonzero((HF>out[1])&(HF<out[2]))):
        a=(HA[i]-first)%(2*math.pi)+first
        while a<last:
            dz=HOOK[i,2]-hz(a); c=(int(a/.09),int(HOOK[i,2]/.05))
            if abs(dz)<.17 and c not in seen and free(HOOK[i]): seen.add(c); N.append((a,i,.5*(dz/.08)**2+5*abs(HF[i]-out[0])))
            a+=2*math.pi
    N.sort(); A=np.array([n[0] for n in N]); P=HOOK[[n[1] for n in N]]; C=np.array([n[2] for n in N]); best=C+(A-first)*30; prev=np.full(len(N),-1); arc={}
    for j in range(1,len(N)):
        k=int(np.searchsorted(A,A[j]-.03)); 
        if k: m=int((best[:k]-A[:k]*30).argmin()); c=best[m]+(A[j]-A[m])*30+4+C[j]; 
        if k and c<best[j]: best[j]=c; prev[j]=-2-m
        i=np.arange(np.searchsorted(A,A[j]-1.6),k); d=np.linalg.norm(P[i]-P[j],axis=1); i=i[(d>span[0])&(d<span[1])]; c=best[i]+C[j]+.6+((np.linalg.norm(P[i]-P[j],axis=1)-like)/.13)**2*.5
        for q in np.argsort(c)[:14]:
            if c[q]>=best[j]: break
            G=hung_between(P[i[q]],P[j],sr.uniform(*dip))
            if all(free(x) for x in G[1:-1]): best[j]=c[q]; prev[j]=i[q]; arc[j]=G; break
    j=int((best+(last-A)*30).argmin()); got=[[]]
    while j>=0:
        if prev[j]>=0: got[-1].append(arc[j]); j=prev[j]
        else: got.append([]); j=-2-prev[j] if prev[j]<-1 else -1
    return [np.concatenate([g[:-1] for g in q[::-1][:-1]]+[q[0]]) for q in got[::-1] if len(q)>1]
long=lambda P:np.linalg.norm(np.diff(P,axis=0),axis=1).sum()
STRANDS=wind(**WIRE,free=wire_free); outer=len(STRANDS); KS=tree_of(np.concatenate(STRANDS)); STRANDS+=wind(**WIRE_IN,free=lambda p:wire_free(p) and KS.find(p)[2]>.10); SB=[]; HUE=[]; nc=0; KB=tree_of(np.array(B))
for P in STRANDS:
    S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    for x in np.arange(.02,S[-1],LAMP_STEP):
        p=np.array([np.interp(x,S,P[:,k]) for k in range(3)])+V(0,0,SOCK)
        if P_BODY.find(p)[2]>.075 and P_CAM.find(p)[2]>.11 and G_BODY.find(p)[2]>.065 and no_leap(p,.07) and KOT.find(p)[2]>KO[KOT.find(p)[1]][1]+.028 and not (SB and min(np.linalg.norm(p-q) for q in SB)<.08): SB.append(p); HUE.append(1+(nc//COLOURED)%4 if nc%COLOURED==0 else 0); nc+=1
LD=np.linalg.norm(np.array(B)[:,None]-np.array(B+SB)[None],axis=2); LD[np.arange(len(B)),np.arange(len(B))]=9; drop_=set()
while True:                                                             # so that the light stays spread through the whole tree
    n_=LD.min(1); i=int(n_.argmin())
    if n_[i]>.06 and len(B)+len(SB)-len(drop_)<=LAMPS_ALL: break
    drop_.add(i); LD[i,:]=9; LD[:,i]=9
B,BTAG,BI=([x for i,x in enumerate(X) if i not in drop_] for X in (B,BTAG,BI))
KS=tree_of(np.concatenate(STRANDS)); rope_free=lambda p:tinsel_ok(p,0) and clear_orn(p) and no_leap(p,.085) and KS.find(p)[2]>.05
GARLANDS=wind(**ROPE,free=rope_free); outer_g=len(GARLANDS); KG=tree_of(np.concatenate(GARLANDS)); GARLANDS+=wind(**ROPE_IN,free=lambda p:rope_free(p) and KG.find(p)[2]>.12)
print('strands: %d outside, metres %s, inside %s, lamps on them %d, lamps in all %d'%(outer,[round(float(long(P)),1) for P in STRANDS[:outer]],[round(float(long(P)),1) for P in STRANDS[outer:]],len(SB),len(B)+len(SB)))
print('hanging garlands: %d outside, metres %s, inside %s'%(outer_g,[round(float(long(P)),1) for P in GARLANDS[:outer_g]],[round(float(long(P)),1) for P in GARLANDS[outer_g:]]))
