"""Wires between the fairy lights, and tinsel garlands. Run by tree.py, after the ornaments. It has its own random numbers,
so changing anything here leaves the branches, needles, ornaments and lights where they are."""
rt=np.random.default_rng(77); up=V(0,0,1)
# ---------------- light strings ----------------
# Each light sits in a socket. The shortest gaps are wired first, at most two wires per light, which leaves a few long strings.
WR=.0019; WMAX=.30                                                      # wire radius, longest gap that gets a wire
mesh('socket__body',*lathe([(.0001,-SOCK-.0040),(.0038,-SOCK-.0040),(.0048,-SOCK-.0028),(.0048,-SOCK+.0030),(.0040,-SOCK+.0042),(.0050,-SOCK+.0062),(.0069,-SOCK+.0092),(.0073,-.0050),(.0073,-.0030),(.0082,-.0026),(.0082,.0010),(.0072,.0024),(.0056,.0026),(.0001,.0026)],12)[:2],None,None,None,'socket')
WS=[p-up*SOCK for p in B]; WN=[[] for _ in B]; root=list(range(len(B))); wires=Acc(); nw=0
def find(i):
    while root[i]!=i: root[i]=root[root[i]]; i=root[i]
    return i
def wire_ok(P,k):
    for p in P[1:-1]:
        if not (open_to_player(p,.040,.09,.02)): return False
        if k and not open_to_others(p,list(LM)[k-1],.045,.022) or not k and not open_to_sag(p,.045,.022): return False
        if math.hypot(p[0]-TC[0],p[1]-TC[1])<tr(p[2])+.01: return False
    return True
def drape(a,b,n=11):
    d=np.linalg.norm(b-a); s=nrm(np.cross(b-a,up)+1e-9)*rt.uniform(-.05,.05)*d; w=rt.uniform(.05,.11)*d
    return np.array([a+(b-a)*t+(s*math.sin(t*5)-up*w)*4*t*(1-t) for t in np.linspace(0,1,n)])
def lay(P,ta,tb):                                                       # a wire from a light on a sagging limb to one that stays put follows the limb less and less
    t=np.linspace(0,1,len(P)); g=ta or tb
    tag=0 if not g else g if ta==tb else [g-1+max(.02,(1-x) if ta else x) for x in t]
    wires.tube(P,[WR]*len(P),6,1,tag=tag)
Bs=np.array(B); D_=np.linalg.norm(Bs[:,None]-Bs[None],axis=2); I,J=np.where(np.triu(D_<WMAX,1))
for i,j in sorted(zip(I,J),key=lambda e:D_[e]):
    if len(WN[i])>1 or len(WN[j])>1 or find(i)==find(j) or (BTAG[i] and BTAG[j] and BTAG[i]!=BTAG[j]): continue
    for _ in range(3):
        P=drape(WS[i],WS[j])
        if wire_ok(P,BTAG[i] or BTAG[j]): lay(P,BTAG[i],BTAG[j]); WN[i].append(j); WN[j].append(i); root[find(i)]=find(j); nw+=1; break
for i in range(len(B)):                                                 # loose ends run back along their twig into the tree
    if len(WN[i])<2:
        _,p,R,s=INST[BI[i]]; m=(WS[i]+p)/2-up*.006; q=p-R[:,0]*.05; lay(np.array([WS[i]*(1-t)**2+m*2*t*(1-t)+q*t*t for t in np.linspace(0,1,5)]),BTAG[i],BTAG[i])
for P in STRANDS: lay(P,0,0)                                            # the long strings, from strands.py
HUE=[0]*len(B)+HUE; B+=SB; BTAG+=[0]*len(SB); BI+=[-1]*len(SB)
MORE=10                                                                 # so many more white lamps turn red (1), and as many blue (3): always the one furthest from every coloured lamp
hp=np.array(B); far=np.min(np.linalg.norm(hp[:,None]-hp[np.flatnonzero(HUE)][None],axis=2),axis=1)
for k in range(2*MORE): i=int(far.argmax()); HUE[i]=(1,3)[k%2]; far=np.minimum(far,np.linalg.norm(hp-hp[i],axis=1))
WI=wires.obj('wires','wire'); sag_uv(WI,wires)
print('wires',nw,'strings',len({find(i) for i in range(len(root))}),'wire tris',len(WI.data.polygons)*2)
# ---------------- tinsel ----------------
# Garlands wind down the tree and lie on it. REST holds the points they can lie on: along every spray of needles and every bough,
# with the limb they sag with (0 = none); a piece keeps to one limb and sags along. The route goes from one such point to the next, close by (dynamic programming along a descending helix), and
# round the squirrel, the camera and the ornaments. Then the garland settles like a slack rope: down onto what is under it,
# dipping in between. Where the next support is further than SPAN, it ends on a branch and a new piece starts.
PITCH=.17; SPAN=.20; LIMP=8.0; DS=.0125                                 # height between turns, longest free span, how much it dips, step along the rope
REST=[]; RG=[]
for (_,p,R,s),g in zip(INST,ITAG):
    if R[2,2]<.45: continue                                             # sprays that stand on edge carry nothing
    for t in np.linspace(.08,.98,10):
        c=p+R[:,0]*.30*s*t-R[:,2]*.035*s*t*t; w=(.135*(1-t)**.75+.030)*.72*s
        for y in np.arange(0,w,.022):
            for sd in ((1,-1) if y else (1,)): REST.append(c+R[:,0]*.7*y+R[:,1]*y*sd+up*.012); RG.append(g)
for P in BOUGHS:
    for a,b in zip(P[:-1],P[1:]):
        for t in np.arange(0,1,.02/max(.02,np.linalg.norm(b-a))): REST.append(a+(b-a)*t+up*.016); RG.append(0)
REST=np.array(REST); RAD=rad(REST); AZ=np.arctan2(REST[:,1]-TC[1],REST[:,0]-TC[0])
ZT,ZB=HT-.42,.62; hz=lambda th:ZT-PITCH*(th-.6)/(2*math.pi); TH1=.6+2*math.pi*(ZT-ZB)/PITCH
RF=RAD/env_(REST[:,2],AZ); pick=np.where((RF>.70)&(RF<1.04)&(REST[:,2]>.5))[0]; seen={}; keep_=[]
for i in rt.permutation(pick):                                          # one candidate per 3 cm cell, the highest is as good as any
    k=(*(REST[i]/.030).astype(int),RG[i])
    if k in seen: continue
    seen[k]=1
    if tinsel_ok(REST[i],RG[i],.008) and clear_orn(REST[i]): keep_.append(i)
nodes=[]                                                                # (angle along the helix, point, cost)
for i in keep_:
    a=(AZ[i]-.6)%(2*math.pi)+.6
    while a<TH1:
        dz=REST[i,2]-hz(a)
        if abs(dz)<PITCH*.42: nodes.append((a,i,.25*(dz/.10)**2+2.2*abs(RF[i]-.92)))
        a+=2*math.pi
nodes.sort(); TH=np.array([n[0] for n in nodes]); PT=REST[[n[1] for n in nodes]]; CO=np.array([n[2] for n in nodes]); RR=rad(PT); TG_=np.array([RG[n[1]] for n in nodes])
CUT,SKIP=7.0,120.                                                        # what a cut costs, and each radian without tinsel
best=CO+(TH-.6)*SKIP; prev=np.full(len(nodes),-1); lead=(np.inf,-1); done=0
for j in range(1,len(nodes)):
    i1=np.searchsorted(TH,TH[j]-.012)
    for m in range(done,i1): lead=min(lead,(best[m]-TH[m]*SKIP,m))
    done=max(done,i1)
    if lead[0]+CUT+TH[j]*SKIP+CO[j]<best[j]: best[j]=lead[0]+CUT+TH[j]*SKIP+CO[j]; prev[j]=lead[1]
    i=np.arange(np.searchsorted(TH,TH[j]-.9),i1); i=i[TG_[i]==TG_[j]]
    if not len(i): continue
    q=PT[j]-PT[i]; d=np.linalg.norm(q,axis=1); c=np.where(d<SPAN,.12+(d/.11)**2+(q[:,2]/.055)**2+((RR[j]-RR[i])/.07)**2,np.inf)
    c=c+best[i]; m=c.argmin()
    if c[m]+CO[j]<best[j]: best[j]=c[m]+CO[j]; prev[j]=i[m]
j=int((best+(TH1-TH)*SKIP).argmin()); route=[j]
while prev[j]>=0: j=prev[j]; route.append(j)
route=route[::-1]; legs=[(TG_[route[0]],[PT[route[0]]])]
for j in route[1:]:
    if TG_[j]==legs[-1][0] and np.linalg.norm(PT[j]-legs[-1][1][-1])<SPAN: legs[-1][1].append(PT[j])
    else: legs.append((TG_[j],[PT[j]]))
KR=tree_of([V(p[0],p[1],0) for p in REST])
def settle(P,k_):
    P=np.array(P); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; x=np.arange(0,L[-1],DS); G=np.array([np.interp(x,L,P[:,k]) for k in range(3)]).T
    for _ in range(10): G[1:-1,:2]=.25*G[:-2,:2]+.5*G[1:-1,:2]+.25*G[2:,:2]
    H=np.full(len(G),-9.)
    for i,p in enumerate(G):                                            # the highest support under or just above the route
        z=[REST[k][2] for _,k,_ in KR.find_range(V(p[0],p[1],0),.017) if RG[k]==k_ and -.10<REST[k][2]-p[2]<.028]
        if z: H[i]=max(z)
    z=np.maximum(H,G[:,2]); g=LIMP*DS*DS/2; low=G[:,2]-.12
    for _ in range(1500): z[1:-1]=np.maximum(np.maximum(H[1:-1],low[1:-1]),(z[:-2]+z[2:])/2-g)
    G[:,2]=z; return G,z-H<.004
TINSEL=[]; spans=[]
for tag,leg in legs:
    if len(leg)<4: continue
    G,on_=settle(leg,tag); ok=np.array([tinsel_ok(p,tag) and clear_orn(p) for p in G]); at_=[i for i in range(len(G)) if on_[i] and ok[i]]; run=[]
    for i in at_+[None]:                                                # keep only what hangs between two supports, close enough together
        if i is not None and (not run or ((i-run[-1])*DS<SPAN+.03 and ok[run[-1]:i].all())): run.append(i); continue
        if run and (run[-1]-run[0])*DS>.45: TINSEL.append((int(tag),G[run[0]:run[-1]+1:2])); spans+=[(b-a)*DS for a,b in zip(run[:-1],run[1:])]
        run=[i] if i is not None else []
# the ones that hang free take over from some of these: first from those close by, then from the shortest
if GARLANDS:
    KG=tree_of(np.concatenate(GARLANDS)); TINSEL.sort(key=lambda t:(np.mean([KG.find(p)[2]<.10 for p in t[1]])>.35,-len(t[1]))); full_=sum(len(t[1]) for t in TINSEL); n_=np.cumsum([len(t[1]) for t in TINSEL]); TINSEL=[t for t,c in zip(TINSEL,n_) if c<=full_*RESTING]+[(0,P[::1]) for P in GARLANDS]
print('tinsel',len(TINSEL),'pieces, metres',[round(len(t)*DS*2,1) for _,t in TINSEL],'total',round(sum(len(t) for _,t in TINSEL)*DS*2,1),'nodes',len(nodes),'longest free span',round(max(spans),3),'share lying',round(sum(s for s in spans if s<DS*1.5)/sum(spans),2))
