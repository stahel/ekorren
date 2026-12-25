"""The loop of gold thread that each ornament hangs from, over the nearest twig above it. Run by tree.py, after the needles are in their final places."""
THREAD=.0007                                                            # radius of the thread
cords=Acc(); TW=[]; TWG=[]
for i,(v,p,R,s) in enumerate(INST): q=p+CURVE[v]@R.T*s; TW.append(q); TWG.append(np.full(len(q),ITAG[i]))
for P,g in [*((P,0) for P in BOUGHS),*((l.P,k) for k,l in enumerate(LM.values(),1))]:
    q=np.concatenate([a+(b-a)*np.linspace(0,1,12)[:,None] for a,b in zip(P[:-1],P[1:])]); TW.append(q); TWG.append(np.full(len(q),g))
TW=np.concatenate(TW); TWG=np.concatenate(TWG); full=lambda o:inside(o['c']-V(0,0,.3*o['s'] if o['k']=='drop' else 0),o['s']); full0=[full(o) for o in ORN]; lean=[]; high=[]
for o in ORN:                                                           # each one moves the last bit sideways, to hang straight below its twig
    s=o['s']; eye=V(0,0,.29*s if o['k']!='wstar' else -.06*s); q=TW-o['p']-eye; f=np.hypot(q[:,0],q[:,1]); near=np.flatnonzero((TWG==o['g'])&(q[:,2]>.014)&(q[:,2]<.11)&(f<.045))
    if not len(near): near=np.array([int(np.where((TWG==o['g'])&(q[:,2]>.006),f*3+q[:,2],9).argmin())])
    near=near[np.argsort(f[near]*2+q[near,2])[:60]]; body=o['c']-V(0,0,.3*s if o['k']=='drop' else 0); others=[x['c'] for x in ORN if x is not o]; gap=lambda c:min(np.linalg.norm(c-x) for x in others)
    i=min(near,key=lambda i:inside(body+q[i]*[1,1,0],s)*.03+f[i]*2+q[i,2]+(9 if gap(o['c']+q[i]*[1,1,0])<.17 else 0)); move=q[i]*[1,1,0]*min(1,.045/max(f[i],1e-9)); o['p']=o['p']+move; o['c']=o['c']+move
    top=o['p']+eye; e=TW[i]; lean.append(np.linalg.norm((e-top)[:2])); high.append(q[i,2]); out=nrm((top-TC)*[1,1,0]); side=np.cross(V(0,0,1),out); w=min(.0045,.16*q[i,2]+.0012)
    P=[top,top+(e-top)*.35+side*w*.55,top+(e-top)*.8+side*w,e+side*w*.75+V(0,0,.0022),e+V(0,0,.0036),e-side*w*.75+V(0,0,.0022),top+(e-top)*.8-side*w,top+(e-top)*.35-side*w*.55,top]
    cords.tube(P,[THREAD]*len(P),4,1,tag=o['g'])
CO_=cords.obj('cords','brass'); sag_uv(CO_,cords)
print('twigs through ornaments, before and after the move: mean %.2f %.2f, most %.0f %.0f'%(np.mean(full0),np.mean([full(o) for o in ORN]),max(full0),max(map(full,ORN))))
print('cords: %d, height median %.3f max %.3f, sideways median %.4f max %.4f'%(len(ORN),np.median(high),max(high),np.median(lean),max(lean)))
