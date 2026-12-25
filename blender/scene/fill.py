"""Fills the holes. The squirrel's paths, and the view along them, keep the branches away and leave bare places in the middle of the tree. This looks at the
tree from all sides, finds where the room or the bare trunk shows, and grows the branches that cover the most of it. They may leave the trunk at any angle,
up or down. Run by tree.py after everything else on the tree is in its place, with its own random numbers, so the rest stays as it is."""
FILL=380                                                                # the most needle sprays that may be added
ENOUGH=2.5                                                              # when to stop: the least that a branch must cover for every spray on it
SPRAYS=2850                                                             # and then the sprays that sit closest together go, down to this many on the whole tree, but none that would open a new hole
FILL_Z=1.12,3.05                                                        # the heights between which holes are filled
NEARER=2.4                                                              # how many times closer than other branches these may come to the player's line of sight, where the game lets them fade away. They keep as far from the squirrel's way as all others
fr=np.random.default_rng(91); keep_rng,rng=rng,fr
class Loose:                                                            # the same as a KDTree, but everything seems further away
    def __init__(s,t,k): s.t,s.k=t,k
    def find(s,p): c,i,d=s.t.find(p); return c,i,d*s.k
strict=P_SEE,G_SEE; P_SEE,G_SEE=Loose(P_SEE,NEARER),Loose(G_SEE,NEARER)
LISTS=INST,ITAG,IKEEP,TIPS,TTAG,TIDX,SIDE_,SIDE_B,BOUGHS,ROOTS,BO_,wood.v,wood.f,wood.uv,wood.c,wood.n,wood.t
CL=.03; NW,NH=130,150; VIEWS=[(a,e) for a in np.arange(0,2*math.pi,2*math.pi/30) for e in np.radians([-8,12,32])]
MR=[(V(-math.sin(a),math.cos(a),0),V(-math.cos(a)*math.sin(e),-math.sin(a)*math.sin(e),math.cos(e)),V(math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e))) for a,e in VIEWS]; EYE=TC+V(0,0,2.)
def seen_in(P,least=1):                                                         # the picture cells that these points cover, numbered through all views; and in which there are at least so many in front of the trunk
    A=[];N=[]
    for k,(r,u,w) in enumerate(MR):
        q=P-EYE; x=((q@r)/CL+NW/2).astype(int); y=((q@u)/CL+NH/2).astype(int); ok=(x>=0)&(x<NW)&(y>=0)&(y<NH); c=k*NW*NH+y*NW+x; A.append(c[ok]); N.append(c[ok&(q[:,:2]@w[:2]>.05)])
    n,m=np.unique(np.concatenate(N),return_counts=True); return np.unique(np.concatenate(A)),n[m>=least]
def holes():
    allp=np.concatenate([pts_of(*q)[::2] for q in INST]); a,n=seen_in(allp,5);                                     # a stray needle or two does not cover the trunk
    F=np.zeros((len(MR),NH,NW),bool); F.flat[a]=True; N=np.zeros_like(F); N.flat[n]=True
    global INSIDE; H=np.zeros(F.shape); T=np.zeros(F.shape); z=np.arange(FILL_Z[0],FILL_Z[1],.01)
    for k,(r,u,w) in enumerate(MR):
        rows=[(np.flatnonzero(f)[[0,-1]] if f.any() else (NW//2,NW//2)) for f in F[k]]; rows=np.array(rows)
        for y in range(NH):
            b=rows[max(0,y-6):y+7]; lo,hi=np.median(b[:,0])+4,np.median(b[:,1])-4; h=EYE[2]+(y-NH/2)*CL/max(.3,u[2])
            if FILL_Z[0]<h<FILL_Z[1] and hi>lo: H[k,y,int(lo):int(hi)]=1
        for s in (-1,-.4,.4,1):
            for h in z: c=axis(h)-EYE; T[k,int(c@u/CL+NH/2),int((c@r+s*(tr(h)+.012))/CL+NW/2)]=4
    INSIDE=H.sum(); global MASK; MASK=np.concatenate([(H>0).ravel(),(T>0).ravel()]); return H*~F,T*~N
def report(t): h,u=holes(); print('%s: %.1f%% of the middle lets the room through, %.0f%% of the trunk shows'%(t,100*(h>0).sum()/HM,100*(u>0).sum()/TM))
ONES=INST; INST=INST[:1]; h_,t_=holes(); INST=ONES; TM=(t_>0).sum(); H1,T1=holes(); HM=INSIDE; report('before')
KO_=tree_of([o['c'] for o in ORN]); KM_=tree_of(np.array([p+R[:,0]*.15*s for _,p,R,s in INST])); KB=tree_of(np.array(B))
def fits_in(q): P=pts_of(*q); return len(KM_.find_range(q[1]+q[2][:,0]*.15*q[3],.13))<7 and all(np.linalg.norm(P-V(*KO_.find(P.mean(0))[0]),axis=1)>.055) and np.linalg.norm(P-V(*KB.find(P.mean(0))[0]),axis=1).min()>.010
def leaps():                                                            # the way through the air of every leap that is possible now, as in demo/player.js (reach): no new branch may cross one
    seg=lambda p,A,D,L:np.linalg.norm(A+D*np.clip(((p-A)*D).sum(1)/L,0,1)[:,None]-p,axis=1); lines=lambda Ps:(lambda A,D:(A,D,(D*D).sum(1)+1e-12))(np.concatenate([P[:-1] for P in Ps]),np.concatenate([P[1:]-P[:-1] for P in Ps]))
    W=lines(BOUGHS); LI={k:lines([l.P]) for k,l in LM.items()}; OC_=np.array([o['c'] for o in ORN]); OS_=np.array([o['s']+.04 for o in ORN]); out=[]
    for k,A in LM.items():
        others=[lines([l.P for j,l in LM.items() if j not in (k,m)]) for m in LM]
        for s in np.arange(RMIN,.9*A.L,.05):
            a=A.top(s)
            for (m,Bl),X in zip(LM.items(),others):
                if m==k: continue
                past=.42 if any((A.z-y)*(Bl.z-y)<0 for y in BLOCKS) else 0
                if s<past: continue
                opts=[]
                for r in np.arange(max(.30,past),.82*Bl.L,.05):
                    b=Bl.top(r); d=math.hypot(*(b-a)[:2]); dz=b[2]-a[2]
                    if .16<d<.98 and -1<dz<.42: opts.append((d+abs(dz)*.5+abs(r-.62)*.25,b,.08+.13*d+max(0,dz)*.35))
                for _,b,h in sorted(opts,key=lambda o:o[0]):
                    Q=[a+(b-a)*u+V(0,0,4*h*u*(1-u)+.07) for u in np.arange(1,12)/12]
                    if all(math.hypot(q[0]-TC[0],q[1]-TC[1])>.15 and seg(q,*W).min()>.052 and seg(q,*X).min()>.075 and (np.linalg.norm(OC_-q,axis=1)>OS_).all() for q in Q): out+=Q; break
    return np.array(out)
AIRWAY=leaps(); print('leaps kept clear:',len(AIRWAY)//11); KA=tree_of(AIRWAY)
CAND=[]
def catch(make,kind):                                                   # let a branch grow, note what it is made of, and take it away again
    n=[len(x) for x in LISTS]; o=wood.o
    if make():
        i0,t0=n[0],n[6]; rows=[[int(fr.integers(NV)),*q[1:]] for q in INST[i0:]]; tw=[]
        for P,r,a,b in SIDE_[t0:]:
            for _ in range(4):
                bent,new=swing(P,rows[a-i0:b-i0],fr.uniform(-.40,.45),fr.uniform(-.25,.25),fr.uniform(-.16,.22),fr.uniform(-.18,.18))
                if all(open_to_player(x,.052,.065,.036) and open_to_sag(x,.042,.030) for x in along_(bent)) and all(fits(p,R,s,False,k,0) for (_,p,R,s),k in zip(new,IKEEP[a:b])): P=bent; rows[a-i0:b-i0]=new; break
            tw.append((P,r))
        good=[fits_in(q) for q in rows]; rows=[q for q,g in zip(rows,good) if g]
        if len(rows)>=(3 if kind else 6) and np.mean(good)>.55:
            CAND.append(dict(rows=rows,tw=tw,keep=[(.062,.115,.028)]*len(rows),wood=[(kind,BOUGHS[-1],BO_[-1]) if not kind else (kind,SHOOT,None)],root=ROOTS[-1] if not kind else None))
    for x,k in zip(LISTS,n): del x[k:]
    wood.o=o
wood_of,grown=grown,lambda *a,**k:None                                  # no need for bark on what is only tried out
for _ in range(8000):
    z=fr.uniform(FILL_Z[0]-.05,FILL_Z[1]-.1); d=fr.uniform(-.85,.85); a=fr.uniform(0,2*math.pi); el=rise((z-Z0)/(HT-Z0)); L=slope(z,Lz(z),d)*fr.uniform(.42,1.0)
    P=stem(z,a,L,el+d)
    if P[-1][2]>.95 and all(KA.find(x)[2]>.060 for x in along_(P,30)): catch(lambda:bough(z,a,L,el+d,.9,.30),0)
def shoot():                                                            # a short young shoot straight from the trunk
    global SHOOT
    z=fr.uniform(*FILL_Z); a=fr.uniform(0,2*math.pi); h=V(math.cos(a),math.sin(a),0); b=axis(z)+h*tr(z)*.4; l=fr.uniform(.14,.30); d=nrm(h+V(0,0,fr.uniform(-.6,.9))); SHOOT=np.array([b,b+d*l*.5,b+d*l-V(0,0,.02)])
    if not all(open_to_player(x,.055,.075,.036) and open_to_sag(x,.045,.030) for x in (b+d*l*t for t in np.linspace(.35,1,6))): return False
    n=len(INST)
    for t,w in ((.35,.5),(.5,-.5),(.72,.25),(.95,0)): put(b+d*l*t,nrm(d+np.cross(V(0,0,1),h)*w),fr.uniform(.6,.9),fr.uniform(-.3,.3))
    return len(INST)>n+1
for _ in range(1600): catch(shoot,1)
grown=wood_of
for c in CAND: c['a'],c['n']=seen_in(np.concatenate([pts_of(*q)[::2] for q in c['rows']]),2); c['w']=len(c['rows'])+(3 if c['root'] else 1.5)
Hf,Tf=H1.ravel(),T1.ravel(); worth=lambda c:(Hf[c['a']].sum()+Tf[c['n']].sum())/c['w']; sc=np.array([worth(c) for c in CAND]); picked=[]; used=0
while used<FILL and len(sc) and sc.max()>0:
    i=int(sc.argmax()); w=worth(CAND[i])
    if w<sc[i]-1e-9: sc[i]=w; continue                                   # something chosen since then covers part of it
    c=CAND[i]; sc[i]=-1
    if w<ENOUGH: break
    if c['root'] and crowded(*c['root'],.30): continue
    M=[q[1]+q[2][:,0]*.15*q[3] for q in c['rows']]
    if picked and np.mean([sum(np.linalg.norm(m-x)<.12 for x in NEWM) for m in M])>3.0: continue
    if not picked: NEWM=[]
    NEWM+=M; picked.append(c); used+=len(c['rows']); Hf[c['a']]=0; Tf[c['n']]=0
    if c['root']: ROOTS.append(c['root'])
for c in picked:
    INST+=[tuple(q) for q in c['rows']]; ITAG+=[0]*len(c['rows']); IKEEP+=c['keep']; kind,P,b=c['wood'][0]
    for q in c['rows']: np.add.at(room_,cells(pts_of(*q)),1)
    if kind: grown(wood,P,[.0055,.004,.002],5,4,(.8,.8,.7),rings=4); continue
    n=len(P); r=(.006+.0135*b['L'])*.9; grown(wood,P,r*(.14+.86*(1-np.linspace(0,1,n))**.85),8,3); BOUGHS.append(P)
    for Q,rq in c['tw']: flared(wood,Q,np.linspace(rq,.0018,len(Q)),3,4,(.55,.6,.45),rq/.50)
new0=len(INST)-used; lit=0                                              # and lamps on the new branches
for i in fr.permutation(np.arange(new0,len(INST))):
    p=INST[i][1]+INST[i][2][:,0]*.15*INST[i][3]+V(0,0,.018)
    if clear(p,.08) and np.min(np.linalg.norm(np.array(B)-p,axis=1))>.24 and KO_.find(p)[2]>.07: B.append(p); BTAG.append(0); BI.append(int(i)); lit+=1
# thin out: the most crowded first. A lamp on a spray that goes, goes too; what carries an ornament or ends a twig or branch stays
Tm=np.array([p+R[:,0]*.15*s for _,p,R,s in INST]); Ts=np.array([q[3]**2 for q in INST]); Tk=tree_of(Tm); Tn=[[i for _,i,_ in Tk.find_range(p,.13)] for p in Tm]; Tl=np.array([Ts[n].sum() for n in Tn]); Tw=np.r_[OWNT[~away],np.full(used,-1)].astype(int)
stay=np.zeros(len(INST),bool); stay[[o['held'] for o in ORN if o['held']>=0]]=True; Te=tree_of(np.array([t[0] for t in TIPS]))
for i,(_,p,R,s) in enumerate(INST): stay[i]|=IKEEP[i] is None or Te.find(p+R[:,0]*.3*s)[2]<.004
spare={}
for n in set(Tw[Tw>=0].tolist()): w=np.flatnonzero(Tw==n); stay[w[-1]]=True; spare[n]=len(w)//2
holes(); over=np.zeros(MASK.size,np.int32); covers=[]                    # how many sprays cover each picture cell
for q in INST: a_,n_=seen_in(pts_of(*q)[::2]); c=np.r_[a_,n_+MASK.size//2]; c=c[MASK[c]]; covers.append(c); over[c]+=1
thin=np.zeros(len(INST),bool); most=np.array([float(np.interp(p[2],*CROWD)) for p in Tm]); goal=len(INST)-SPRAYS
while thin.sum()<goal:
    sc=np.where(stay|thin,-1,Tl/most); i=int(sc.argmax())
    if sc[i]<=0: break
    c=covers[i]
    if (Tw[i]>=0 and spare[Tw[i]]<1) or (len(c) and (over[c]<=1+(c>=MASK.size//2)).mean()>.015): stay[i]=True; continue
    thin[i]=True; Tl[Tn[i]]-=Ts[i]; over[c]-=1
    if Tw[i]>=0: spare[Tw[i]]-=1
to=np.cumsum(~thin)-1; kb=[k for k,i in enumerate(BI) if not thin[i]]; print('thinned out again: %d sprays and %d lamps gone, %d sprays left'%(thin.sum(),len(B)-len(kb),(~thin).sum()))
B=[B[k] for k in kb]; BTAG=[BTAG[k] for k in kb]; BI=[int(to[BI[k]]) for k in kb]
for o in ORN: o['held']=int(to[o['held']]) if o['held']>=0 else -1
for q in [q for q,g in zip(INST,thin) if g]: np.add.at(room_,cells(pts_of(*q)),-1)
np.maximum(room_,0,out=room_); INST,ITAG,IKEEP=([x for x,g in zip(X,thin) if not g] for X in (INST,ITAG,IKEEP))
P_SEE,G_SEE=strict; rng=keep_rng; FT=np.array([p+R[:,0]*.3*s for _,p,R,s in INST]); FC=np.array([p+R[:,0]*.15*s for _,p,R,s in INST])
report('after'); print('filled in: %d boughs, %d shoots, %d sprays and %d lamps, out of %d + %d candidates; steepest %s degrees'%(sum(not c['wood'][0][0] for c in picked),sum(c['wood'][0][0] for c in picked),used,lit,sum(not c['wood'][0][0] for c in CAND),sum(c['wood'][0][0] for c in CAND),np.degrees([math.asin(nrm(c['wood'][0][1][-1]-c['wood'][0][1][0])[2]) for c in picked]).round().astype(int).tolist()))
