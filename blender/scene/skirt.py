"""Opens up the lowest part of the tree: takes away some of its branches, side twigs and needle sprays, the most crowded first. Run by tree.py
after the lights and ornaments are in place, and it uses no random numbers, so the rest of the tree stays as it is. What hung on a branch goes with it."""
LOWEST=1.15,1.75                                                        # full effect below the first height, none above the second
SPARE=.48                                                               # share of the main branches that goes
SPARE_TWIGS=.30                                                         # share of the side twigs on the ones that stay, and on the walkable limbs
CROWD_LOW=3.4                                                           # the most sprays within 13 cm of one another
low=lambda z:float(np.interp(z,LOWEST,[1,0]))
Mp=np.array([p+R[:,0]*.15*s for _,p,R,s in INST]); Ms=np.array([q[3]**2 for q in INST]); Mt=tree_of(Mp); Mn=[[i for _,i,_ in Mt.find_range(p,.13)] for p in Mp]; Ml=np.array([Ms[n].sum() for n in Mn]); away=np.zeros(len(INST),bool)
def lose(ix):
    for i in ix:
        if not away[i]: away[i]=True; Ml[Mn[i]]-=Ms[i]
hung={*BI,*(o['held'] for o in ORN if o['held']>=0)}; cut=[]
# whole branches
Bp=[np.array([np.interp(np.arange(0,1,.05/max(.05,b['L'])),np.linspace(0,1,len(P)),P[:,k]) for k in range(3)]).T for P,b in zip(BOUGHS,BO_)]; Bt=tree_of(np.concatenate(Bp)); Bo=np.concatenate([np.full(len(q),i) for i,q in enumerate(Bp)])
Bn=[np.array([j for x in q for _,j,_ in Bt.find_range(x,.17) if Bo[j]!=i],int) for i,q in enumerate(Bp)]; dead=np.zeros(len(BOUGHS),bool)
near_=np.array([low(b['z'])*(abs(b['z']-BLOCKS[0])>.09) for b in BO_]); want=int(round(near_.sum()*SPARE)); mine=[np.flatnonzero(OWNB==i) for i in range(len(BOUGHS))]
for _ in range(want):
    sc=[-1 if dead[i] or near_[i]<=0 else near_[i]*((~dead[Bo[Bn[i]]]).sum()/len(Bp[i])+.6*(Ml[mine[i]].mean() if len(mine[i]) else 0)) for i in range(len(BOUGHS))]; i=int(np.argmax(sc)); dead[i]=True; lose(mine[i]); cut.append(BO_[i]['wood'])
nt=0; TW_=[(low(t[0][0][2]),w,b) for t,w,b in zip(SIDE_,SIDE_W,SIDE_B)]+[(low(t[0][0][2]),w,-1) for t,w in zip(LSIDE,LSIDE_W)]; tw=[np.flatnonzero(OWNT==n) for n in range(len(TW_))]; tl=np.array([t[0] for t in TW_])
for n,(_,w,b) in enumerate(TW_):
    if b>=0 and dead[b]: cut.append(w); tl[n]=0
    elif hung&set(tw[n].tolist()) or not len(tw[n]): tl[n]=0
for _ in range(int(round(sum(z for z,_,b in TW_ if b<0 or not dead[b])*SPARE_TWIGS))):
    sc=[t*Ml[w].mean() if t>0 else -1 for t,w in zip(tl,tw)]; n=int(np.argmax(sc))
    if sc[n]<=0: break
    tl[n]=0; lose(tw[n]); cut.append(TW_[n][1]); nt+=1
# single sprays, but none that carries something or ends a twig
free_=np.array([k is not None for k in IKEEP])&~away&(Mp[:,2]<LOWEST[1]); free_[list(hung)]=False; free_[[i for i in TIDX if i>=0]]=False; left={}
for n,w in enumerate(tw):
    if len(w): free_[w[-1]]=False
most=np.array([(CROWD_LOW+(5.6-CROWD_LOW)*(1-low(p[2])))*(1.7 if math.hypot(p[0]-TC[0],p[1]-TC[1])<.32 and abs(p[2]-BLOCKS[0])<.10 else 1) for p in Mp]); na=int(away.sum())
while True:
    over=np.where(free_&~away,Ml-most,-1); i=int(over.argmax())
    if over[i]<=0: break
    lose([i])
# carry it out: wood, sprays, lights, ornaments
vk=np.ones(len(wood.v),bool); fk=np.ones(len(wood.f),bool)
for v0,v1,f0,f1 in cut: vk[v0:v1]=False; fk[f0:f1]=False
vn=np.cumsum(vk)-1; wood.v,wood.n,wood.uv,wood.c,wood.t=([x for x,k in zip(X,vk) if k] for X in (wood.v,wood.n,wood.uv,wood.c,wood.t)); wood.f=[tuple(int(vn[j]) for j in f) for f,k in zip(wood.f,fk) if k]; wood.o=len(wood.v)
nb,no=len(B),len(ORN); keepB=[k for k,i in enumerate(BI) if not away[i]]; to=np.cumsum(~away)-1
B=[B[k] for k in keepB]; BTAG=[BTAG[k] for k in keepB]; BI=[int(to[BI[k]]) for k in keepB]; ORN=[o for o in ORN if o['held']<0 or not away[o['held']]]
for o in ORN: o['held']=int(to[o['held']]) if o['held']>=0 else -1
for q in [q for q,g in zip(INST,away) if g]: np.add.at(room_,cells(pts_of(*q)),-1)      # only what went is counted off, so that nothing higher up is weighed anew
for P in [P for P,d in zip(BOUGHS,dead) if d]:
    for a,b in zip(P[:-1],P[1:]): np.add.at(room_,cells(a+(b-a)*np.linspace(0,1,max(2,int(np.linalg.norm(b-a)/CELL)))[:,None]),-1)
np.maximum(room_,0,out=room_)
INST,ITAG,IKEEP=([x for x,g in zip(X,away) if not g] for X in (INST,ITAG,IKEEP)); BOUGHS=[P for P,d in zip(BOUGHS,dead) if not d]
FT=FT[~away]; FC=FC[~away]
print('the lowest part: %d of %d branches gone, %d more side twigs, %d + %d sprays, %d lights, %d ornaments; %d sprays left'%(dead.sum(),(near_>0).sum(),nt,na,away.sum()-na,nb-len(B),no-len(ORN),len(INST)))
