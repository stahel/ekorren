"""Branches that grow out of the wood they sit on, instead of being stuck into it. Run by tree.py. It uses no random numbers from
the tree, so changing anything here leaves the branches, needles, ornaments and lights where they are.
Every joint has a collar: the branch swells towards its foot, and its skin turns in a rounded corner until it lies flat on the parent's
bark. The collar is wider below, where a branch carries its weight."""
WIDE,TALL,SWELL=1.20,1.35,.22                                          # the rounded corner: how far it spreads over the parent and along the branch (times the branch's radius); how much thicker the branch is just outside it
BELOW,LEAN=.80,.74                                                      # how much wider the collar is underneath; how far a steep branch may stretch it (1 = not at all)
def on_trunk(p): return axis(p[2]),V(0,0,1),tr(p[2])                    # the parent near p: a point in its middle, its direction, its radius
def on_limb(l):
    def f(p): u=min(1,max(0,float((p-l.P[0])@l.h)/l.L)); c=l.at(u); d=nrm(l.at(min(1,u+.04))-l.at(max(0,u-.04))); return c+d*float((p-c)@d),d,l.R(u)
    return f
def grown(w,P,R,seg,vs,col=(1,1,1),tag=0,parent=on_trunk,rings=5,num=[0]):
    """Like Acc.tube, for a branch whose first points lie inside its parent. rings: of points in the rounded corner"""
    P=np.asarray(P,float); R=np.asarray(R,float); S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; num[0]+=1; jr=np.random.default_rng(num[0])
    at=lambda s:np.array([np.interp(s,S,P[:,k]) for k in range(3)])
    def height(p): c,A,r=parent(p); q=p-c; return np.linalg.norm(q-A*(q@A))-r
    x=np.linspace(0,min(S[-1],.30),160); H=np.array([height(at(s)) for s in x]); inside=np.flatnonzero(H<0)
    if not len(inside) or inside[-1]>110: return w.tube(P,R,seg,vs,col,tag=tag)
    x=x[inside[-1]:]; H=np.maximum.accumulate(H[inside[-1]:]); s_at=lambda h:float(np.interp(h,H,x)); s0=s_at(0); r0=float(np.interp(s0,S,R))*(1+SWELL)
    E=at(s0); T=nrm(at(s0+.03)-at(s0)); a=nrm(np.cross(T,V(0,0,1) if abs(T[2])<.9 else V(1,0,0))); b=np.cross(T,a); rh=min(TALL*r0,.3*H[-1]); k1,k2,f1,f2=jr.uniform(.05,.14),jr.uniform(.04,.10),*jr.uniform(0,6.28,2); L=0; o=w.o
    def row(p,n,v):
        for j in range(seg+1): w.v.append(p[j%seg]); w.n.append(n[j%seg]); w.uv.append((j/seg,v*vs)); w.c.append(col_); w.t.append((tag,0))
    rows=0; last=None
    for i in range(rings):                                              # from the parent's skin out to where the branch runs free
        t=.32+(math.pi/2-.32)*i/(rings-1); h=rh*(1-math.cos(t)) if i else -.003;         # it dives into the bark at a slight angle: lying flat, the straight lines between its points would cut into the round trunk
        e=at(s_at(max(0,h))); c,A,rp=parent(e); N=e-c; N=nrm(N-A*(N@A)); B=np.cross(A,N); TN=max(LEAN,T@N); p=[]; n=[]
        for j in range(seg):
            u=2*math.pi*j/seg; d=a*math.cos(u)+b*math.sin(u); q=d*r0-T*(d@N)*r0/TN; va,vb=q@A,q@B; g=math.hypot(va,vb); wa,wb=va/g,vb/g; low=max(0,-(A*wa+B*wb)[2])
            out=WIDE*r0*(1-math.sin(t)); sp=out*(1+BELOW*low**2+k1*math.cos(2*u+f1)+k2*math.cos(3*u+f2)); y=math.asin(max(-.96,min(.96,vb/(rp+h)))); z=va+wa*sp-(rp+h)*(1-math.cos(y))*(T@A)/TN; y+=wb*sp/(rp+h)
            c1,_,r1=parent(e+A*z); side=N*math.cos(y)+B*math.sin(y); p.append(c1+side*(r1+h)); away=A*wa+(B*math.cos(y)-N*math.sin(y))*wb; n.append(nrm(away*math.sin(t)*TALL+side*math.cos(t)*WIDE) if i<rings-1 else d)
        if last is not None: L+=np.mean([np.linalg.norm(x_-y_) for x_,y_ in zip(p,last)])
        last=p; dark=.80+.20*math.sin(t); col_=tuple(x_*dark for x_ in col); row(p,n,L); rows+=1
    col_=col; s1=s_at(rh+r0*math.sqrt(max(0,1-float(T@N)**2)))+.25*r0; s1=min(s1,.6*S[-1]); Q=[s1,*(s1+r0*k for k in (1.6,4.2))]; Q=Q[:1]+[s for s in Q[1:] if s<S[-1]-r0]; Q+=[s for s in S if s>Q[-1]+1.2*r0]
    if Q[-1]<S[-1]: Q.append(S[-1])
    C=np.array([at(s) for s in Q]); D=np.gradient(C,axis=0) if len(C)>1 else np.array([T]); prev_=np.mean(last,axis=0)
    for s,p,d_ in zip(Q,C,D):
        d_=nrm(d_); a=nrm(a-d_*(a@d_)); b=np.cross(d_,a); r=float(np.interp(s,S,R))*(1+SWELL*math.exp(-(s-s1)/(2.6*r0))); n=[a*math.cos(2*math.pi*j/seg)+b*math.sin(2*math.pi*j/seg) for j in range(seg)]
        L+=np.linalg.norm(p-prev_); prev_=p; row([p+m*r for m in n],n,L); rows+=1
    for i in range(rows-1):
        for j in range(seg): q=o+i*(seg+1)+j; w.f.append((q,q+1,q+seg+2,q+seg+1))
    w.o+=rows*(seg+1)
def flared(w,P,R,seg,vs,col,rp,tag=0):
    """A twig on a thin branch: only its foot widens. rp: the branch's radius"""
    P=np.asarray(P,float); d=np.linalg.norm(P[1]-P[0]); t=min(.7,2.2*rp/d)
    w.tube([P[0],P[0]+(P[1]-P[0])*t,*P[1:]],[R[0]*2.1,*R],seg,vs,col,tag=tag)
