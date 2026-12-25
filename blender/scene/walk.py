"""Where the squirrel can go in the tree: the limbs, the climbs between them, and the space kept clear for the squirrel and its camera. Run by tree.py, which
defines TC, trunkP, tr, V, nrm and g2."""
from mathutils.kdtree import KDTree
SCALE=.19                                                              # squirrel size in the scene
#      azimuth, height, length
LIMB=dict(A=(200,.98,1.15),B=(262,1.30,1.12),C=(308,1.40,1.08),D=(20,1.76,1.00),E=(65,1.86,.98),F=(146,2.02,1.20),G=(187,1.62,1.05),H=(226,1.33,1.10),
    I=(240,2.32,.94),J=(320,2.48,.88),K=(15,2.78,.78),M=(100,2.92,.72),N=(155,3.22,.62),O=(240,3.36,.56))
LR=lambda u:.030-.015*u
Zv=V(0,0,1); axis=lambda z:np.array([np.interp(z,trunkP[:,2],trunkP[:,k]) for k in range(3)])
azv=lambda a:V(math.cos(math.radians(a)),math.sin(math.radians(a)),0)
class Limb:
    def __init__(s,az,z,L,bend):
        s.az,s.z,s.L=az,z,L; s.f=min(1,.65*tr(z)/LR(0)); h=azv(az); q=np.cross(Zv,h); s.h=h           # f: limbs near the top are thinner, like the trunk
        s.P=np.array([axis(z)*[1,1,0]+h*L*u+q*bend*math.sin(u*3.4)+V(0,0,z-.06+.10*u-.04*u*u) for u in np.linspace(0,1,14)])
    def R(s,u): return LR(u)*s.f
    def at(s,u): return np.array([np.interp(u*13,range(14),s.P[:,k]) for k in range(3)])
    def top(s,r): u=r/s.L; return s.at(u)+Zv*(s.R(u)-.002)
    def dir(s,r): u=r/s.L; return nrm(s.at(min(1,u+.06))-s.at(max(0,u-.06)))
LM={k:Limb(*v,0 if k=='F' else (.05 if i%2 else -.05)) for i,(k,v) in enumerate(LIMB.items())}
def surf(z,az): a=axis(z); return a+azv(az)*(tr(z)-.002)
TOPZ=3.72; TOP=type('Top',(),dict(az=LIMB['O'][0]+230,z=TOPZ-.055))         # where the last climb ends, under the star
def trunk_path(a,b,cw=1,r0=.21,side=1):
    """Off limb a, then up and around the trunk to just beside limb b. Each part gives (position, up, forward), with its camera offset"""
    A,B=LM[a],LM.get(b,TOP); z0=A.z+.075; z1=B.z+.055; a0=A.az; a1=a0+(((B.az-a0)*cw)%360-34)*cw; p0=A.top(r0); p2=surf(z0,a0); c=p2*[1,1,0]+Zv*(p0[2]+.004)+A.h*.012
    def turn(u):
        p=p0*(1-u)**2+c*2*u*(1-u)+p2*u*u; f=(c-p0)*(1-u)+(p2-c)*u; f=nrm(f); s=nrm(np.cross(A.h,Zv)); return p,np.cross(s,f)*(1 if np.cross(s,f)@(Zv+A.h)>0 else -1),f
    look=lambda u,p,f:azv(a0-44*cw*side)*.62+Zv*.08
    e=lambda u:u*u*(3-2*u)
    pt=lambda u:surf(z0+(z1-z0)*(u+.12*math.sin(math.pi*u)),a0+(a1-a0)*e(u))
    def spiral(u): az=a0+(a1-a0)*e(u); return pt(u),azv(az),pt(min(1,u+.02))-pt(max(0,u-.02))
    around=lambda u,p,f:azv(a0+(a1-a0)*e(u)-44*cw*side+8*cw*u)*(.62-.02*u)+Zv*(.10-.14*math.sin(math.pi*u))
    return turn,look,spiral,around,a1
def tree_of(P):
    k=KDTree(len(P)); [k.insert(Vector(p),i) for i,p in enumerate(P)]; k.balance(); return k
# ---------------- where the player can go: along every limb, both ways, and up or down the trunk between these limbs ----------------
LINKS=[('A','B',1),('B','C',1),('D','E',1),('E','F',1),('A','H',1),('G','F',-1),('F','I',1),('I','J',1),('K','M',1),('N','O',1),('O','top',1)]
BLOCKS=(1.56,2.66,3.08)                                                 # heights where the branches close the trunk: no lane may cross these,
LEAPS=[('C','D'),('H','G'),('J','K'),('M','N')]                         # and these leaps, which lead past them, are kept clear
RMIN,RMAX=.21,.91                                                       # closest to the trunk (metres), furthest out (share of the limb)
BACK,SIDE,UPW=.34,-.42,.17                                              # chase camera; one side of the limb both ways, so turning round barely moves it
LOW=dict(H=.05)                                                         # limbs with another limb close above: lower camera
SAG=.17; SAG0=.40                                                      # how far a limb sags with the squirrel at RMAX (metres); where along the limb it starts to give
def sag_at(u,L): return SAG*min(1,L)*(.05*u+.95*min(1,max(0,(u-SAG0)/(RMAX-SAG0)))**2)
LANES=[]; pb=[]; pc=[]; ps=[]
def player_at(p,up,f,cam):
    m=p+up*.078; pb.extend((m,m+f*.085+up*.03,m-f*.065+up*.075)); c=m+cam; pc.append(c)
    for T in (m,m+f*.07+up*.04,m-f*.05+up*.09): ps.extend(c+(T-c)*t for t in np.linspace(.12,.88,9))
for k,l in LM.items():
    q=np.cross(Zv,l.h)
    for r in np.arange(RMIN,RMAX*l.L+.02,.03):
        for s in (1,-1): player_at(l.top(r),Zv,l.dir(r)*s,-l.h*s*BACK+q*SIDE+Zv*LOW.get(k,UPW))
for a,b,cw in LINKS:
    if b=='top': below_top=len(ps)
    turn,look,spiral,around,_=trunk_path(a,b,cw); rows=[(*turn(u),look(u,0,0)) for u in np.linspace(0,1,9)[:-1]]+[(*spiral(u),around(u,0,0)) for u in np.linspace(0,1,24)]
    LANES.append((a,b,rows))
    for p,up,f,c in rows:
        for s in (1,-1): player_at(p,nrm(up),nrm(f)*s,c)
for a,b in LEAPS:
    A,B=LM[a],LM[b]
    for ra in np.arange(.38,.80*A.L,.07):
        for rb in np.arange(.32,.78*B.L,.07):
            p=A.top(ra)-Zv*sag_at(ra/A.L,A.L); q=B.top(rb); d=math.hypot(*(q-p)[:2])
            if not .16<d<.85: continue
            h=.08+.13*d+max(0,q[2]-p[2])*.35; pb.extend(p*(1-t)+q*t+Zv*(4*h*t*(1-t)+.07) for t in np.linspace(.08,.92,10))
G_OF={}; gb=[]; gs=[]; gc=[]                                                            # the same for sagging limbs: the bent limb, and the squirrel and its camera lower down
for k,l in LM.items():
    q=np.cross(Zv,l.h); nb,ns=len(gb),len(gs)
    for u in np.arange(.5,RMAX+.01,.05):
        d=sag_at(u,l.L); r=u*l.L; m=l.top(r)+Zv*(.078-d); gb.append(m)
        for x in np.linspace(.4,1,13): y=x/u; gb.append(l.at(x)-Zv*d*(y**3 if y<1 else 3*y-2))
        for s in (1,-1): c=m-l.h*s*BACK+q*SIDE+Zv*LOW.get(k,UPW); gc.append(c); gs.extend(c+(e-c)*t for e in (m,m+l.h*s*.10+Zv*.02,m-l.h*s*.05+Zv*.08) for t in np.linspace(0,.88,18))
    G_OF[k]=tree_of(gb[nb:]),tree_of(gs[ns:])
G_BODY,G_SEE,G_CAM=tree_of(gb),tree_of(gs),tree_of(gc)
def open_to_sag(p,rb,rs): return G_BODY.find(p)[2]>rb and G_SEE.find(p)[2]>rs and G_CAM.find(p)[2]>.10
def open_to_others(p,k,rb,rs): return all(b.find(p)[2]>rb and s.find(p)[2]>rs for j,(b,s) in G_OF.items() if j!=k)   # for what hangs on limb k itself
P_BODY,P_CAM,P_SEE=tree_of(pb),tree_of(pc),tree_of(ps); B_SEE=tree_of(ps[:below_top])      # B_SEE: the player's view everywhere below the last climb
def open_to_player(p,rb,rc,rs): return P_BODY.find(p)[2]>rb and P_CAM.find(p)[2]>rc and P_SEE.find(p)[2]>rs
def ground_lane(boughs):
    """From the basket up the trunk to limb A, for a squirrel that fell to the floor. The boughs leave no straight way up, so look for the widest one"""
    A=LM['A']; S=tree_of(np.concatenate([a+(b-a)*np.linspace(0,1,10)[:,None] for P in [*boughs,*(l.P for l in LM.values())] for a,b in zip(P[:-1],P[1:])]))
    zs=np.arange(.30,A.z+.056,.02); az=np.arange(0,360,5); n=len(az)
    room=np.array([[S.find(surf(z,a)+azv(a)*.055)[2] for a in az] for z in zs]); cost=1+(.075/np.maximum(room,.012))**3
    D=np.where(np.arange(len(zs))[:,None]==0,cost,1e9).astype(float)*np.ones((1,n)); prev={}
    for _ in range(6*len(zs)):                                          # relax until nothing changes
        old=D.copy()
        for i in range(len(zs)):
            for di,dj,l in ((-1,0,1),(-1,1,1.3),(-1,-1,1.3),(0,1,.55),(0,-1,.55),(1,0,1.4)):
                if not 0<=i+di<len(zs): continue
                E=np.roll(D[i+di],dj)+cost[i]*l; m=E<D[i]-1e-9; D[i][m]=E[m]
                for j in np.flatnonzero(m): prev[i,j]=(i+di,(j-dj)%n)
        if np.allclose(old,D): break
    ends=[(len(zs)-1,int(round((A.az+s*35)/5))%n) for s in (1,-1)]; q=min(ends,key=lambda e:D[e]); W=[q]
    while q in prev and len(W)<400: q=prev[q]; W.append(q)
    W=W[::-1]; z=np.array([zs[i] for i,_ in W]); a=np.degrees(np.unwrap(np.radians([az[j] for _,j in W]))); tight=min(room[i,j] for i,j in W)
    for _ in range(3): z[1:-1]=(z[:-2]+2*z[1:-1]+z[2:])/4; a[1:-1]=(a[:-2]+2*a[1:-1]+a[2:])/4
    p=np.array([surf(u,v) for u,v in zip(z,a)]); up=[azv(v) for v in a]
    def view(s): return np.mean([min(S.find(p[i]+(azv(a[i]+s)*.62+Zv*.10)*t)[2] for t in (.3,.5,.7,.9)) for i in range(len(p))])
    s=max((44,-44,20,-20),key=view); print('from the floor: %d steps, narrowest %.3f m, azimuth %d to %d, camera at %d'%(len(p),tight,a[0],a[-1],s))
    return p,up,[azv(v+s)*.62+Zv*.10 for v in a]
def play_json(boughs):
    P=lambda X:[[round(float(v),4) for v in (p[0],p[2],-p[1])] for p in X]
    return dict(blocks=BLOCKS,rmin=RMIN,rmax=RMAX,sag=[SAG,SAG0],cam=[BACK,SIDE],limbs={k:dict(L=l.L,up=LOW.get(k,UPW),p=P(l.P),r=[round(l.R(u),4) for u in np.linspace(0,1,14)]) for k,l in LM.items()},
        lanes=[dict(a=a,b=b if b in LM else None,p=P([r[0] for r in R]),up=P([nrm(r[1]) for r in R]),cam=P([r[3] for r in R])) for a,b,R in LANES],ground=dict(zip(('p','up','cam'),map(P,ground_lane(boughs)))),boughs=[P(b) for b in boughs])
