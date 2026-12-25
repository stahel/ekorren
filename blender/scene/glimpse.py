"""Thins the needles around the first limbs a little, so that the cat can be seen when it stands below and looks up. Of the sprays between the camera and the cat,
those that hide it the most go. Run by tree.py last of all, and it uses no random numbers, so the rest of the tree stays as it is."""
GLIMPSE='A','B'                                                         # the lowest limb, which the squirrel climbs to from the floor, and the one where the game starts
GLIMPSES=60                                                             # how many sprays go
GL_BARE=0.6                                                             # but none where less than this is left within 13 cm (1 is one full-size spray)
Gp=np.array([p for _,p,_,_ in INST]); Gx=np.array([R[:,0]*.30*s for _,_,R,s in INST]); Gs=np.array([q[3]**2 for q in INST]); Gm=Gp+Gx*.5; Gt=tree_of(Gm); Gn=[[i for _,i,_ in Gt.find_range(p,.13)] for p in Gm]; Gl=np.array([Gs[n].sum() for n in Gn])
rays=[]                                                                 # from the camera to the cat's face and chest, for places along the limbs, both ways, and where the cat may stand
for k in GLIMPSE:
    l=LM[k]; q=np.cross(Zv,l.h)
    for r in np.arange(.40,.86,.09)*l.L:
        for s in (1,-1):
            m=l.top(r)+Zv*.078; c=m-l.h*s*BACK+q*SIDE+Zv*UPW; f=nrm((m-c)*[1,1,0]); w=np.cross(Zv,f)
            for d in (.38,.48,.58):
                for e in (-.33,-.24,.20,.31):
                    t=m+f*d+w*e
                    if .60<math.hypot(*(t-TC)[:2])<1.1: rays+=[(c,V(*t[:2],z)) for z in (.62,.70,.78)]
hides=np.zeros((len(rays),len(INST)),bool)                              # which spray is in the way of which line of sight
for i,(a,b) in enumerate(rays):
    for u in (.25,.5,.75,1): P=Gp+Gx*u; t=np.clip((P-a)@(b-a)/((b-a)@(b-a)),.12,.95); hides[i]|=np.linalg.norm(P-a-t[:,None]*(b-a),axis=1)<.045
Ge=tree_of(np.array([t[0] for t in TIPS])); stays=np.array([k is None or Ge.find(p+x)[2]<.004 for k,p,x in zip(IKEEP,Gp,Gx)]); stays[[i for i in BI if i>=0]]=True; stays[[o['held'] for o in ORN if o['held']>=0]]=True      # what carries a lamp or an ornament, or ends a branch
gone=np.zeros(len(INST),bool)
while gone.sum()<GLIMPSES:
    sc=np.where(stays|gone|(Gl<GL_BARE),0,((hides&~gone)/np.maximum(1,(hides&~gone).sum(1))[:,None]).sum(0)); i=int(sc.argmax())      # a line of sight that is almost open counts the most
    if sc[i]<=0: break
    gone[i]=True; Gl[Gn[i]]-=Gs[i]
print('a glimpse of the cat: %d sprays gone, %.1f -> %.1f in the way of each line of sight'%(gone.sum(),hides.sum(1).mean(),(hides&~gone).sum(1).mean()))
INST,ITAG,IKEEP=([x for x,g in zip(X,gone) if not g] for X in (INST,ITAG,IKEEP)); FC=FC[~gone]      # not FT: the outline of the tree, which the shade is measured from, stays
