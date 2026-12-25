"""Furnished living room (metres, Z up). Produces WORK/room.blend with one mesh per material, UV0 textures + UV1 lightmap."""
import bpy,bmesh,sys,os,json,math,numpy as np
from mathutils import Matrix,Vector,Euler
HERE=os.path.dirname(os.path.abspath(__file__)); WORK=os.environ['WORK']
bpy.ops.wm.read_factory_settings(use_empty=True); rng=np.random.default_rng(21); V=lambda *a:np.array(a,float)
STORE={}   # material -> list of (verts, faces, uv per corner, smooth)
def emit(mat,v,f,uv=None,M=None,smooth=True,scale=1.,grain=None,face=None,fix=True):
    """uv: per-vertex array or None (box projection, `scale` metres per tile; grain = axis the texture's V follows)"""
    v=np.asarray(v,float); fl=[list(map(int,q)) for q in f]; cu=[]
    if uv is None:
        for q in fl:
            P=v[q]; n=np.zeros(3)
            for i in range(len(q)): n+=np.cross(P[i],P[(i+1)%len(q)])
            k=int(np.argmax(abs(n))); ax=[a for a in range(3) if a!=k]
            if grain is not None and grain in ax: vv=grain; uu=[a for a in ax if a!=grain][0]
            else: uu,vv=ax
            off=v.mean(0)[k]*.37; cu.append(np.stack([P[:,uu]/scale+off,P[:,vv]/scale+off],1))
    else:
        uv=np.asarray(uv,float); cu=[uv[q] for q in fl]
    if M is not None: v=v@np.array(M.to_3x3()).T+np.array(M.translation)
    if face is not None:                    # open sheet: make it face a given direction
        n=sum(np.cross(v[q[1]]-v[q[0]],v[q[2]]-v[q[0]]) for q in fl)
        if n@np.array(face,float)<0: fl=[q[::-1] for q in fl]; cu=[c[::-1] for c in cu]
    elif fix and smooth and len(fl)>2 and mat not in ('curtain','leaf','poinsettia','rug','floor','ceiling','throw','treemat'):   # solids: outward normals whatever the transform's handedness
        bm=bmesh.new(); bv=[bm.verts.new(p) for p in v]; idx=[]
        for i,q in enumerate(fl):
            try: bm.faces.new([bv[k] for k in q]); idx.append(i)
            except ValueError: pass
        bm.normal_update(); bm.faces.ensure_lookup_table(); old=[g.normal.copy() for g in bm.faces]
        bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-7) if 0 else None
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
        for i,g,o in zip(idx,bm.faces,old):
            if g.normal.dot(o)<0: fl[i]=fl[i][::-1]; cu[i]=cu[i][::-1]
        bm.free()
    STORE.setdefault(mat,[]).append((v,fl,cu,smooth))
def T(x=0,y=0,z=0,rz=0,rx=0,ry=0): return Matrix.Translation((x,y,z))@Euler((rx,ry,rz)).to_matrix().to_4x4()
def bmout(mat,bm,**k): bm.verts.index_update(); emit(mat,[v.co[:] for v in bm.verts],[[v.index for v in f.verts] for f in bm.faces],**k); bm.free()
def box(mat,c,s,b=.004,M=None,seg=2,scale=1.,grain='auto'):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); [setattr(v,'co',Vector((v.co.x*s[0],v.co.y*s[1],v.co.z*s[2]))) for v in bm.verts]
    if b: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(b,min(s)*.45),segments=seg,affect='EDGES',profile=.6)
    vs=[(v.co.x+c[0],v.co.y+c[1],v.co.z+c[2]) for v in bm.verts]; bm.verts.index_update(); fs=[[v.index for v in f.verts] for f in bm.faces]; bm.free()
    emit(mat,vs,fs,M=M,scale=scale,grain=int(np.argmax(s)) if grain=='auto' else grain)
def soft(mat,c,s,r=.06,bulge=0.,M=None,n=10,wr=.0,scale=.35,tilt=None,uvfit=False):
    if mat=='armchair': scale=.15
    """upholstered block: rounded box with crowned faces and faint wrinkles"""
    h=np.array(s)/2.; r=min(r,h.min()*.98); vs={};V_=[];F=[];UV=[]
    g=np.linspace(-1,1,n+1); g=np.sign(g)*abs(g)**.75
    def vid(p):
        k=tuple(np.round(p,5)); 
        if k not in vs: vs[k]=len(V_); V_.append(p)
        return vs[k]
    for ax in range(3):
        for sg in (-1,1):
            u,w=[a for a in range(3) if a!=ax]
            for i in range(n):
                for j in range(n):
                    q=[]
                    for a,b in ((i,j),(i+1,j),(i+1,j+1),(i,j+1)):
                        p=np.zeros(3); p[ax]=sg; p[u]=g[a]; p[w]=g[b]; q.append(vid(p))
                    if (sg>0)!=(ax==1): F.append(q)
                    else: F.append(q[::-1])
    A=np.array(V_); P=A*h; core=np.clip(P,-(h-r),h-r); d=P-core; L=np.linalg.norm(d,axis=1)[:,None]; P=core+d/np.maximum(L,1e-9)*np.where(L>0,r,0)
    B=np.ones_like(A)
    for ax in range(3):
        u,w=[a for a in range(3) if a!=ax]; P[:,ax]+=np.sign(A[:,ax])*(abs(A[:,ax])>.99)*bulge*(1-A[:,u]**2)*(1-A[:,w]**2)*(1 if ax==int(np.argmin(s)) else .35)
    if wr: ph=rng.uniform(0,6,3); P+=wr*np.stack([np.sin(P[:,1]*31+ph[0]+P[:,2]*17),np.sin(P[:,0]*27+ph[1]),np.sin(P[:,0]*23+P[:,1]*29+ph[2])],1)
    uv=None
    if uvfit: k=int(np.argmin(s)); u,w=[a for a in range(3) if a!=k]; uv=np.stack([A[:,u]*uvfit,A[:,w]*uvfit],1)
    emit(mat,P+np.array(c),F,uv=uv,M=M,scale=scale)
def pillow(mat,c,w,h,t,M,uvs=1.2):
    n=16; g=np.linspace(-1,1,n+1); v=[];uv=[];f=[]
    for sg in (1,-1):
        for a in g:
            for b in g:
                e=max(0,(1-a**4)*(1-b**4))**.55; pin=1-.07*(abs(a*b))**0*(1-abs(a))*(abs(b)>.0)*0-.06*((1-a*a)*b*b if 1 else 0); pin2=1-.06*(1-b*b)*a*a
                v.append((a*w/2*pin2,b*h/2*pin,sg*t/2*e+.004*math.sin(a*9+b*5+c[0]*9)*e)); uv.append((a*uvs,b*uvs))
    N=(n+1)**2
    for k in (0,1):
        for i in range(n):
            for j in range(n): q=[k*N+i*(n+1)+j,k*N+(i+1)*(n+1)+j,k*N+(i+1)*(n+1)+j+1,k*N+i*(n+1)+j+1]; f.append(q if k==0 else q[::-1])
    emit(mat,v,f,uv=uv,M=T(*c)@M,fix=False)
def lathe(mat,prof,M,seg=32,su=1,sv=1.,rib=None):
    v=[];uv=[];f=[]; L=0
    for i,(r,z) in enumerate(prof):
        if i: L+=math.hypot(r-prof[i-1][0],z-prof[i-1][1])
        for j in range(seg+1):
            u=2*math.pi*j/seg; rr=r*(1+(rib*math.cos(u*seg/2) if rib else 0)); v.append((rr*math.cos(u),rr*math.sin(u),z)); uv.append((su*j/seg,L*sv))
    for i in range(len(prof)-1):
        for j in range(seg): a=i*(seg+1)+j; f.append((a,a+1,a+seg+2,a+seg+1))
    flat=max(p[1] for p in prof)-min(p[1] for p in prof)<1e-6
    emit(mat,v,f,uv=uv,M=M,face=(M.to_3x3()@Vector((0,0,1))) if flat else None)
def tube(mat,P,R,seg=10,M=None,us=1,vs=2.,capm=None):
    P=np.asarray(P,float); R=np.broadcast_to(R,(len(P),)); Tn=np.gradient(P,axis=0); Tn/=np.linalg.norm(Tn,axis=1)[:,None]+1e-9; a=np.cross(Tn[0],V(0,0,1) if abs(Tn[0][2])<.9 else V(1,0,0)); v=[];uv=[];f=[];L=0
    for i,p in enumerate(P):
        a=a-Tn[i]*(a@Tn[i]); a/=np.linalg.norm(a); b=np.cross(Tn[i],a); L+=np.linalg.norm(P[i]-P[i-1]) if i else 0
        for j in range(seg+1): u=2*math.pi*j/seg; v.append(p+R[i]*(a*math.cos(u)+b*math.sin(u))); uv.append((us*j/seg,L*vs))
    for i in range(len(P)-1):
        for j in range(seg): q=i*(seg+1)+j; f.append((q,q+1,q+seg+2,q+seg+1))
    emit(mat,v,f,uv=uv,M=M)
    if capm:
        for i,s in ((0,1),(len(P)-1,-1)): o=i*(seg+1); emit(capm,v[o:o+seg],[list(range(seg))[::-s]],uv=[(.5+.12*math.cos(2*math.pi*j/seg),.5+.12*math.sin(2*math.pi*j/seg)) for j in range(seg)],M=M)
def quad(mat,p,uv=((0,0),(1,0),(1,1),(0,1)),n=1): emit(mat,p,[(0,1,2,3)],uv=uv,smooth=False)
def extrude(mat,prof,a,b,out,scale=1.,grain=None):
    """run a moulding profile (out,z) from a to b along a wall"""
    a,b,out=map(lambda q:np.array(q,float),(a,b,out)); v=[];f=[]; n=len(prof)
    for p in (a,b): v+=[p+out*o+V(0,0,z) for o,z in prof]
    d=np.cross(out,V(0,0,1))@(b-a)
    for i in range(n-1): q=(i,i+1,n+i+1,n+i); f.append(q if d<0 else q[::-1])
    emit(mat,v,f,smooth=False,scale=scale,grain=int(np.argmax(abs(b-a))),face=out)
exec(open(HERE+'/country.py').read())
# ================= architecture =================
X0,X1,Y0,Y1,H=-4.,4.,-3.6,3.6,4.6
emit('floor',[(X0,Y0,0),(X1,Y0,0),(X1,Y1,0),(X0,Y1,0)],[(0,1,2,3)],uv=[(X0/1.5,Y0/1.5),(X1/1.5,Y0/1.5),(X1/1.5,Y1/1.5),(X0/1.5,Y1/1.5)])
emit('ceiling',[(X0,Y0,H),(X1,Y0,H),(X1,Y1,H),(X0,Y1,H)],[(3,2,1,0)],scale=2)
WT=.36                     # one repeat of the wallpaper, in metres
def wall(p0,p1,inn,holes):   # vertical wall with rectangular openings (s0,s1,z0,z1) along its length
    p0,p1,inn=V(*p0),V(*p1),V(*inn); L=np.linalg.norm(p1-p0); d=(p1-p0)/L; ss=sorted({0,L,*[h[0] for h in holes],*[h[1] for h in holes]}); zs=sorted({0,H,*[h[2] for h in holes],*[h[3] for h in holes]})
    v=[];f=[];uv=[]
    for a,b in zip(ss,ss[1:]):
        for c,e in zip(zs,zs[1:]):
            m=((a+b)/2,(c+e)/2)
            if any(h[0]<m[0]<h[1] and h[2]<m[1]<h[3] for h in holes): continue
            o=len(v); q=[p0+d*a+V(0,0,c),p0+d*b+V(0,0,c),p0+d*b+V(0,0,e),p0+d*a+V(0,0,e)]; v+=q; uv+=[(a/WT,c/WT),(b/WT,c/WT),(b/WT,e/WT),(a/WT,e/WT)]; n=np.cross(q[1]-q[0],q[2]-q[0]); f.append((o,o+1,o+2,o+3) if n@inn>0 else (o+3,o+2,o+1,o))
    emit('wallpaint',v,f,uv=uv,smooth=False)
WB=(1.0,2.9,.55,3.45)      # back window in x
WL=(-1.5,.3,.55,3.45)      # left window in y
wall((X0,Y1,0),(X1,Y1,0),(0,-1,0),[(WB[0]-X0,WB[1]-X0,WB[2],WB[3])]); wall((X0,Y0,0),(X0,Y1,0),(1,0,0),[(WL[0]-Y0,WL[1]-Y0,WL[2],WL[3])]); wall((X1,Y0,0),(X1,Y1,0),(-1,0,0),[]); wall((X0,Y0,0),(X1,Y0,0),(0,1,0),[])
base=[(0,.20),(.012,.20),(.018,.185),(.018,.165),(.024,.155),(.024,0)]; crown=[(0,H-.105),(.010,H-.105),(.016,H-.090),(.018,H-.060),(.045,H-.020),(.050,H)]
def runs(prof,skipb=(),skipl=()):
    def seg(lo,hi,sk): 
        cur=lo
        for a,b in sorted(sk): yield cur,a; cur=b
        yield cur,hi
    for a,b in seg(X0,X1,skipb): extrude('trim',prof,(a,Y1,0),(b,Y1,0),(0,-1,0))
    for a,b in seg(Y0,Y1,skipl): extrude('trim',prof,(X0,a,0),(X0,b,0),(1,0,0))
    extrude('trim',prof,(X1,Y0,0),(X1,Y1,0),(-1,0,0)); extrude('trim',prof,(X0,Y0,0),(X1,Y0,0),(0,1,0))
runs(base,[(-3.98,-2.13),(-1.99,-.01)],[]); runs(crown)
def frame(p,u,n,w,h,t=.028,d=.014,mat='trim'):  # raised picture-frame moulding, centre p, along u, normal n
    p,u,n=map(lambda q:V(*q),(p,u,n)); z=V(0,0,1); M=Matrix(((u[0],n[0],0,p[0]),(u[1],n[1],0,p[1]),(0,0,1,p[2]),(0,0,0,1)))
    for s in (1,-1): box(mat,(0,d/2,s*(h/2-t/2)),(w-2*t+.002,d-.0008,t),.004,M); box(mat,(s*(w/2-t/2),d/2,0),(t,d,h),.004,M)
window(((WB[0]+WB[1])/2,Y1,WB[2]),(1,0,0),(0,-1,0),WB[1]-WB[0],WB[3]-WB[2]); window((X0,(WL[0]+WL[1])/2,WL[2]),(0,1,0),(1,0,0),WL[1]-WL[0],WL[3]-WL[2])
# ================= fireplace  x -2.1..0.1 =================
FX=-1.0; BY=3.22
# firebox
w2,zt=.50,.86
for q in ([(FX-w2,BY-.03,0),(FX-w2*.8,Y1-.015,0),(FX-w2*.8,Y1-.015,zt),(FX-w2,BY-.03,zt)],[(FX+w2*.8,Y1-.015,0),(FX+w2,BY-.03,0),(FX+w2,BY-.03,zt),(FX+w2*.8,Y1-.015,zt)],[(FX-w2*.8,Y1-.015,0),(FX+w2*.8,Y1-.015,0),(FX+w2*.8,Y1-.015,zt),(FX-w2*.8,Y1-.015,zt)],[(FX-w2,BY-.03,zt),(FX-w2*.8,Y1-.015,zt),(FX+w2*.8,Y1-.015,zt),(FX+w2,BY-.03,zt)],[(FX-w2,BY-.03,.055),(FX+w2,BY-.03,.055),(FX+w2*.8,Y1-.015,.055),(FX-w2*.8,Y1-.015,.055)]): emit('soot',q,[(0,1,2,3)],scale=.9,smooth=False)
MZ=1.38; hearth(FX,BY,Y1,MZ,H)
box('hearth',(FX,BY-.30,.03),(1.95,.62,.06),.01,scale=1.2)
# grate, logs, embers, flames
def logp(a,b,r): a,b=V(*a),V(*b); tube('log',[a+(b-a)*t+V(0,0,.006*math.sin(t*7+a[0]*9)) for t in np.linspace(0,1,7)],[r*(1+.05*math.sin(i*2.1+a[1]*30)) for i in range(7)],14,us=2,vs=3,capm='logend')
logp((FX-.33,BY+.10,.110),(FX+.31,BY+.13,.110),.055); logp((FX-.30,BY+.25,.115),(FX+.33,BY+.23,.115),.06); logp((FX-.24,BY+.10,.215),(FX+.27,BY+.27,.225),.05)
for i in range(46): a=rng.uniform(-.26,.26);b=rng.uniform(.05,.31); s=rng.uniform(.012,.03); box('ember',(FX+a,BY+b,.07+s*.4),(s*1.4,s,s),.004,T(0,0,0),1)
# ---- mantel dressing (front 14 cm kept clear for the squirrel) ----
def candle(x,y,z,h,r,m='wax',lit=True):
    lathe(m,[(.001,h-.004),(r*.7,h-.006),(r*.93,h),(r,h-.006),(r,0)],T(x,y,z),20)
    tube('iron',[(x,y,z+h-.004),(x+.002,y,z+h+.012)],.0014,5)
    if lit: lathe('flame',[(.0006,.046),(.0022,.036),(.0052,.020),(.0060,.012),(.0042,.004),(.0008,0)],T(x+.002,y,z+h+.010),10); CANDLES.append((x,y,z+h+.03))
CANDLES=[]
def stick(x,y,z,h):
    lathe('brass',[(.045,0),(.046,.006),(.030,.012),(.010,.022),(.008,.05),(.014,.06),(.008,.07),(.0075,h-.03),(.015,h-.02),(.018,h),(.012,h)],T(x,y,z),20); candle(x,y,z+h-.004,.16,.0105)
yb=BY-.055
for x,h in ((FX-.92,.20),(FX-.80,.14),(FX+.80,.14),(FX+.92,.20)): stick(x,yb,MZ,h)
def cone_tree(x,y,z,h,m='leaf'):
    lathe('walnut',[(.03,0),(.03,.012),(.008,.014),(.008,.05)],T(x,y,z),12)
    for i in range(5): t=i/5; r=h*.30*(1-t)+.008; lathe(m,[(r*.45,h*.17*i+.09*1+h*.19*0),(r,h*.16*i+.045),(r*.96,h*.16*i+.04),(.004,h*.16*i+.045)][::-1],T(x,y,z),18,rib=.09)
cone_tree(FX-.50,yb,MZ,.30); cone_tree(FX-.35,yb,MZ,.21); cone_tree(FX+.40,yb,MZ,.25); 
for x,m,r in ((FX+.56,'waxred',.035),(FX+.66,'wax',.030),(FX-.64,'wax',.032)): candle(x,yb,MZ,.10 if m=='waxred' else .07,r,m)
# stockings
def stocking(x,m):
    pts=np.array([(0,0),(0,-.10),(0,-.20),(.012,-.265),(.055,-.315),(.115,-.335),(.140,-.340),(.154,-.342),(.158,-.342)]); r=[.052,.050,.048,.056,.050,.040,.030,.015,.002]; P=[(x+a,BY-.345+.012*0,MZ-.09+b) for a,b in pts]
    tube(m,P,r,16,us=3,vs=9); lathe('pillowcream',[(.052,.055),(.063,.05),(.066,.0),(.062,-.045),(.050,-.05)],T(x,BY-.345,MZ-.10),20,su=3,sv=8); tube('ribbonred',[(x-.045,BY-.33,MZ-.05),(x-.05,BY-.315,MZ-.02)],.004,6)
for x,m in ((FX-.74,'stocking'),(FX-.50,'stocking2'),(FX+.40,'stocking'),(FX+.66,'stocking2')): stocking(x,m)
# overmantel painting
def picture(c,u,n,w,h,m,fm='brass',part=1.):       # part: how much of the picture's width shows
    u,n=V(*u),V(*n); M=Matrix(((u[0],n[0],0,c[0]),(u[1],n[1],0,c[1]),(0,0,1,c[2]),(0,0,0,1)))
    q=[M@Vector(p) for p in ((-w/2,.012,-h/2),(w/2,.012,-h/2),(w/2,.012,h/2),(-w/2,.012,h/2))]; vs=[V(*a) for a in q]; f=(0,1,2,3) if np.cross(vs[1]-vs[0],vs[2]-vs[0])@n>0 else (3,2,1,0); uv=[(1-part,0),(1,0),(1,1),(1-part,1)]; emit(m,vs,[f],uv=uv,smooth=False)
    frame(c,tuple(u),tuple(n),w+.09,h+.09,.05,.035,fm)
# fire tools + log basket
bx,by=FX+1.32-.05,BY-.30
lathe('wicker',[(.17,.0),(.20,.02),(.215,.16),(.225,.30),(.215,.31),(.205,.30),(.19,.03),(.001,.02)],T(bx,by,0),32,su=5,sv=5)
for i in range(7): a=i*2.3; logp((bx+.07*math.cos(a)-.02,by+.07*math.sin(a),.05),(bx+.11*math.cos(a),by+.10*math.sin(a),.42+.05*math.sin(i*3)),.036)
for i,x in enumerate((-1.20,-1.28)): tube('iron',[(FX+x,BY-.10,.04),(FX+x+.02,BY-.02,.72)],.007,8); lathe('brass',[(.001,-.02),(.014,-.012),(.016,0),(.012,.014),(.001,.022)],T(FX+x+.02,BY-.02,.74),12)
# ================= built-in bookcase, x -3.98..-2.12 =================
bxl,bxr=-3.98,-2.13; bw=bxr-bxl; bc=(bxl+bxr)/2; D=.36; bt=3.30
box('stainwood',(bc,Y1-.01,bt/2),(bw,.02,bt),0); 
for x in (bxl+.02,bc,bxr-.02): box('stainwood',(x,Y1-D/2,bt/2),(.04,D,bt),.004)
box('stainwood',(bc,Y1-D/2-.03,.86),(bw+.02,D+.06,.04),.008); box('stainwood',(bc,Y1-D/2-.01,bt+.02),(bw+.06,D+.06,.06),.012); box('stainwood',(bc,Y1-D/2-.02,bt+.08),(bw+.12,D+.10,.05),.015); box('stainwood',(bc,Y1-D/2+.02,.05),(bw,D-.03,.10),0)
cw=bw/4
for i in range(4): cx=bxl+cw*(i+.5); box('stainwood',(cx,Y1-D-.008,.475),(cw-.02,.022,.72),.004); frame((cx,Y1-D-.018,.475),(1,0,0),(0,-1,0),cw-.10,.60,.02,.010,'stainwood'); lathe('brass',[(.006,0),(.006,.014),(.013,.02),(.013,.028),(.001,.032)],T(cx+(.16 if i%2==0 else -.16),Y1-D-.018,.56,rx=math.pi/2),14)
SZ=[.88,1.36,1.82,2.26,2.70]; 
for z in SZ[1:]: box('stainwood',(bc,Y1-D/2,z-.014),(bw-.04,D-.02,.028),.003)
def book(x,y,z,w,h,d,lean=0,flat=False,rz=0,M0=None):
    i=int(rng.integers(32)); u0,u1=(i+.06)/32,(i+.94)/32; M=M0 or T(x,y,z,rz,0,lean)
    v=[(-w/2,-d/2,0),(w/2,-d/2,0),(w/2,d/2,0),(-w/2,d/2,0),(-w/2,-d/2,h),(w/2,-d/2,h),(w/2,d/2,h),(-w/2,d/2,h)]
    emit('books',[v[0],v[1],v[5],v[4]],[(0,1,2,3)],uv=[(u0,.02),(u1,.02),(u1,.98),(u0,.98)],M=M,smooth=False); um=(u0*.7+u1*.3); c=[(um,.03),(um+.004,.03),(um+.004,.04),(um,.04)]
    for q in ((1,2,6,5),(3,0,4,7)): emit('books',[v[k] for k in q],[(0,1,2,3)],uv=c,M=M,smooth=False)
    t=.006; emit('paper',[(-w/2+.003,-d/2+t,h-t),(w/2-.003,-d/2+t,h-t),(w/2-.003,d/2-t,h-t),(-w/2+.003,d/2-t,h-t)],[(0,1,2,3)],M=M,smooth=False)
    if flat: emit('paper',[(w/2-.002,-d/2+t,t),(w/2-.002,d/2-t,t),(w/2-.002,d/2-t,h-t),(w/2-.002,-d/2+t,h-t)],[(0,1,2,3)],M=M,smooth=False)
def vase(x,y,z,s,m): lathe(m,[(.001,0),(.05*s,0),(.085*s,.05*s),(.10*s,.11*s),(.08*s,.18*s),(.04*s,.23*s),(.035*s,.27*s),(.05*s,.30*s),(.043*s,.30*s),(.03*s,.26*s)],T(x,y,z),28)
for si,z in enumerate(SZ):
    for side,(a,b) in enumerate(((bxl+.05,bc-.03),(bc+.03,bxr-.05))):
        x=a; gap=(si*3+side)%4
        stop=b-(.26 if gap in (1,2) else .34 if gap==3 else .10)
        while x<stop-.02:
            w=rng.uniform(.020,.046); h=rng.uniform(.22,.33) if si else rng.uniform(.26,.36); 
            if x+w>stop: break
            book(x+w/2,Y1-D+.05+.11+rng.uniform(0,.015),z,w,h,.22); x+=w+.0012
        if gap==0: book(x+.045,Y1-D+.16,z,.030,.27,.20,lean=-.20)
        if gap==3:
            zz=z
            for k in range(4): th=rng.uniform(.022,.038); w_=.24-.02*k; f=T((x+b)/2+.01,Y1-.20,zz,rz=rng.uniform(-.08,.08))@Matrix.Translation((-w_/2,0,th/2))@Matrix.Rotation(math.pi/2,4,'Y'); book(0,0,0,th,w_,.17,M0=f); zz+=th+.001
        if gap in (1,2):
            c=(x+b)/2+.02
            if gap==1: vase(c,Y1-.20,z,.85,('ceramicblue','ceramic')[si%2])
            else:
                zz=z
                for k in range(3): th=rng.uniform(.025,.04); book(0,0,0,.17,.0,.0,M0=None) if 0 else None; box('books',(c,Y1-.20,zz+th/2),(.17,.23,th),.003,scale=60); zz+=th+.001
                lathe('brass',[(.001,.0),(.03,0),(.034,.01),(.012,.03),(.05,.07),(.058,.10),(.05,.10),(.01,.05)],T(c,Y1-.20,zz),20)
# ================= seating =================
def leg(m,x,y,h,r,M): lathe(m,[(r*.55,0),(r*.7,.01),(r,h)],M@T(x,y,0),14)
S=T(-3.42,.15,0,rz=math.pi/2)      # sofa: local x = width, -y = front; faces +X
settle(S)
for x,m,a,h in ((-.78,'pillowred',.25,.40),(-.46,'pillowcream',-.12,.38),(.74,'pillowcheck',-.22,.40),(.46,'pillowcream',.15,.36)): pillow(m,(0,0,0),h,h,.15,S@T(x,.262,.548+h/2*.94,rz=a*.6,rx=math.radians(70)),1.4)
# knitted throw over the sofa arm and seat
def drape(m,path,w,M,ns=40,nw=26,uvs=3.):
    path=np.array(path,float); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]; v=[];uv=[];f=[]
    for k in range(2):
        for i in range(ns+1):
            s=L[-1]*i/ns; p=np.array([np.interp(s,L,path[:,c]) for c in range(3)]); q=np.array([np.interp(min(L[-1],s+.02),L,path[:,c]) for c in range(3)])-np.array([np.interp(max(0,s-.02),L,path[:,c]) for c in range(3)]); q/=np.linalg.norm(q)+1e-9; nn=np.cross(V(0,1,0),q); nn*=-1
            for j in range(nw+1): b=(j/nw-.5)*w; rr=.010*math.sin(j*1.5+i*.12)+.006*math.sin(j*.7+i*.35); v.append(p+V(0,b*(1+.05*math.sin(i*.4)),0)+nn*(rr+(0 if k==0 else -.012))); uv.append((j/nw*uvs*w/.4,s*uvs/.4))
        o=k*(ns+1)*(nw+1)
        for i in range(ns):
            for j in range(nw): a=o+i*(nw+1)+j; q_=(a,a+1,a+nw+2,a+nw+1); f.append(q_[::-1] if k==0 else q_)
    emit(m,v,f,uv=uv,M=M)
drape('throw',[(1.118,0,.30),(1.115,0,.60),(1.105,0,.735),(1.055,0,.782),(1.000,0,.760),(.978,0,.68),(.955,0,.592),(.86,0,.578),(.66,0,.582),(.50,0,.580)],.44,S@T(0,-.06,0))
C=T(-3.28,-2.62,0,rz=math.radians(90+22))     # armchair in the corner past the sofa, turned a little to the fire (front = local -y)
gustavian(C); pillow('pillowcheck',(0,0,0),.34,.34,.12,C@T(0,.193,.660,rx=math.radians(70)),1.3)
O=T(.10,-.62,0,rz=math.radians(-28)); stool(O)
# ================= rug, tables =================
RG=(-1.25,.55); rw,rh=3.6,2.4; n=24; v=[];uv=[];f=[]
for j in range(n+1):
    for i in range(n+1): a,b=i/n,j/n; e=min(a,1-a,b,1-b); v.append((RG[0]+(a-.5)*rw,RG[1]+(b-.5)*rh,.014 if e>0 else .001)); uv.append((a,b))
for j in range(n):
    for i in range(n): q=j*(n+1)+i; f.append((q,q+1,q+n+2,q+n+1))
emit('rug',v,f,uv=uv)
for s in (1,-1):
    for i in range(150): y=RG[1]+(i/149-.5)*(rh-.02); tube('pillowcream',[(RG[0]+s*(rw/2-.005),y,.008),(RG[0]+s*(rw/2+.055),y+rng.uniform(-.008,.008),.004)],[.004,.0025],4)
K=T(-1.55,.45,.014); 
box('walnut',(0,0,.415),(.68,1.18,.045),.018,K,3,1.0); box('walnut',(0,0,.375),(.58,1.06,.045),.006,K); box('walnut',(0,0,.14),(.56,1.04,.022),.006,K)
for x in (-.27,.27):
    for y in (-.51,.51): lathe('walnut',[(.016,0),(.020,.02),(.026,.10),(.018,.13),(.030,.16),(.030,.30),(.020,.32),(.030,.35),(.030,.38)],K@T(x,y,0),16)
kz=.4375+.014
def flatbook(M,w,d,h): 
    book(0,0,0,h,d,w,M0=M@Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Rotation(math.pi/2,4,'X')) if 0 else None
    box('books',(0,0,h/2),(w,d,h),.003,M,2,60); box('paper',(.004,0,h/2),(w-.002,d-.010,h-.010),0,M)
z=kz
for w_,d_,h_,a in ((.20,.28,.034,.2),(.18,.25,.028,-.1),(.15,.21,.024,.35)): flatbook(T(-1.62,.80,z,rz=a),w_,d_,h_); z+=h_+.001
plate(-1.40,.44,kz,.13)
for i in range(7): a=i*1.047; q=i>0; heart(-1.40+.066*math.cos(a)*q,.44+.066*math.sin(a)*q,kz+.0095+.0065*(i%2)+.006*(not q),.030+.004*(i%3==0),a+1.2,.10*q)
plate(-1.70,.53,kz,.115)
for i,(x,y,a) in enumerate(((-.052,.006,.12),(-.002,-.006,.05),(.050,.004,.15),(-.004,.004,1.35))): saffronbun(-1.70+x,.53+y,kz+.010+.015*(i==3),1.02,a)
amaryllis(-1.35,.84,kz); cup(-1.71,.30,kz,.8); cup(-1.38,.16,kz,2.6); cup(-1.62,.20,kz,4.)
lathe('brass',[(.001,0),(.10,0),(.11,.012),(.104,.014),(.001,.008)],T(-1.56,-.05,kz),32)
for x,y,h,r,m in ((-1.58,-.02,.13,.034,'wax'),(-1.50,-.07,.09,.030,'waxred'),(-1.60,-.10,.065,.028,'wax')): candle(x,y,kz+.010,h,r,m)
# side tables + lamps
def lamp(x,y,z,s=1.,m='ceramicblue'):
    lathe(m,[(.001,0),(.06*s,0),(.065*s,.012),(.05*s,.02),(.085*s,.08*s),(.095*s,.15*s),(.07*s,.23*s),(.03*s,.29*s),(.022*s,.31*s)],T(x,y,z),28); tube('brass',[(x,y,z+.30*s),(x,y,z+.44*s)],.007,8)
    lathe('shade',[(.17*s,.36*s),(.115*s,.62*s),(.113*s,.62*s),(.168*s,.36*s)],T(x,y,z),40); LAMPS.append((x,y,z+.48*s)); lathe('brass',[(.004,.62*s),(.010,.64*s),(.001,.665*s)],T(x,y,z),10)
LAMPS=[]
def rtable(x,y,r,h): lathe('walnut',[(.001,h),(r-.01,h),(r,h-.008),(r,h-.022),(r-.015,h-.03),(.03,h-.04),(.022,h-.10),(.035,h*.5),(.022,h*.30),(.045,h*.18),(.05,.10),(.001,.09)],T(x,y,0),40); [tube('walnut',[(x+.03*math.cos(a),y+.03*math.sin(a),.13),(x+r*.5*math.cos(a),y+r*.5*math.sin(a),.10),(x+r*.85*math.cos(a),y+r*.85*math.sin(a),.014)],[.022,.018,.014],10) for a in (.5,2.6,4.7)]
rtable(-3.45,1.72,.27,.60); lamp(-3.45,1.72,.60); rtable(-3.46,-1.86,.24,.56); cup(-3.36,-1.92,.56,1.); flatbook(T(-3.52,-1.78,.56,rz=.5),.15,.21,.03)
# floor lamp behind armchair
fx,fy=-3.62,-3.20; lathe('brass',[(.001,.025),(.13,.022),(.15,.010),(.15,0)],T(fx,fy,0),32); tube('brass',[(fx,fy,.02),(fx,fy,1.62)],.011,12); lathe('shade',[(.235,1.40),(.15,1.72),(.147,1.72),(.232,1.40)],T(fx,fy,0),44); LAMPS.append((fx,fy,1.54))
# sideboard on right wall
B=T(3.70,-.75,0,rz=-math.pi/2)   # local -y = front -> faces -X
box('walnut',(0,0,.50),(1.70,.46,.66),.01,B); box('walnut',(0,-.0,.85),(1.78,.52,.04),.012,B)
for i in range(4): x=-.64+.427*i; box('walnut',(x,-.235,.40),(.40,.022,.42),.005,B); frame_M=B; box('walnut',(x,-.235,.725),(.40,.022,.17),.005,B); lathe('brass',[(.006,0),(.006,.014),(.013,.02),(.013,.028),(.001,.032)],B@T(x,-.246,.725,rx=math.pi/2),14); lathe('brass',[(.006,0),(.006,.014),(.013,.02),(.013,.028),(.001,.032)],B@T(x+(.15 if i%2==0 else -.15),-.246,.46,rx=math.pi/2),14)
for x in (-.78,.78):
    for y in (-.17,.17): leg('walnut',x,y,.18,.03,B)
P=B@Vector((-.60,0,.87)); lamp(P.x,P.y,P.z,1.05,'ceramic')
poinsettia(FX,BY-.165,MZ); P=B@Vector((.05,.04,.87)); vase(P.x,P.y,P.z,1.0,'ceramicblue')
for i in range(9): a=i*.7; tube('leaf',[(P.x+.02*math.cos(a),P.y+.02*math.sin(a),P.z+.24),(P.x+.05*math.cos(a),P.y+.05*math.sin(a),P.z+.42),(P.x+.13*math.cos(a),P.y+.13*math.sin(a),P.z+.52+.05*math.sin(i*2))],[.004,.003,.001],5); [lathe('poinsettia',[(.001,-.008),(.008,0),(.001,.008)],T(P.x+(.05+.03*k)*math.cos(a+.2*k),P.y+(.05+.03*k)*math.sin(a+.2*k),P.z+.38+.05*k),8) for k in range(3)]
P=B@Vector((.46,.02,.87)); hyacinth(P.x,P.y,P.z,'hyacinth',1.,.4)
picture((X1-.001,-.75,2.02),(0,-1,0),(-1,0,0),1.15,.85,'paint0','brass')
moraclock(T(X1-.135*1.2-.004,-2.62,0,rz=-math.pi/2)@Matrix.Scale(1.2,4))

picture((X1-.001,1.17,2.32),(0,-1,0),(-1,0,0),.48,.48,'paint2','darkwood'); picture((X1-.001,1.17,1.56),(0,-1,0),(-1,0,0),.48,.48,'paint1','darkwood',.714)
# front wall: panelled door, console, painting
box('trim',(1.9,Y0+.02,1.20),(1.02,.04,2.40),.004); [box('trim',(1.9+s*.56,Y0+.03,1.22),(.12,.06,2.44),.01) for s in (1,-1)]; box('trim',(1.9,Y0+.03,2.49),(1.30,.08,.14),.012)
for z,h in ((.52,.70),(1.62,1.20)): [frame((1.9+s*.22,Y0+.04,z),(1,0,0),(0,1,0),.34,h,.03,.014) for s in (1,-1)]
lathe('brass',[(.012,0),(.012,.03),(.026,.045),(.028,.06),(.001,.075)],T(1.48,Y0+.04,1.02,rx=-math.pi/2),18)
box('darkwood',(-1.4,Y0+.24,.78),(1.7,.38,.045),.01); [box('darkwood',(-1.4+sx*.78,Y0+.24+sy*.14,.38),(.05,.05,.76),.006) for sx in (1,-1) for sy in (1,-1)]; box('darkwood',(-1.4,Y0+.24,.70),(1.6,.32,.10),.006); picture((-1.4,Y0+.001,1.90),(-1,0,0),(0,1,0),1.4,1.0,'paint1','brass'); lamp(-2.0,Y0+.24,.80); vase(-.9,Y0+.24,.80,1.1,'ceramic'); hyacinth(-1.25,Y0+.22,.80,'hyacinth',1.,0.); hyacinth(-1.42,Y0+.27,.80,'hyacinthpink',.9,1.4)
# chandelier: a turned brass stem with eight straight arms
cz=3.05; ccx,ccy=-1.1,.2; CH=[]; tube('brass',[(ccx,ccy,H-.02),(ccx,ccy,cz+.20)],.009,14); lathe('brass',[(.06,0),(.055,-.03),(.001,-.035)],T(ccx,ccy,H),28)
lathe('brass',[(max(.001,p[0]),p[2]) for p in bend([V(r,0,z) for r,z in ((.001,-.150),(.017,-.140),(.012,-.118),(.030,-.095),(.052,-.060),(.050,-.030),(.026,-.004),(.036,.012),(.036,.036),(.020,.056),(.014,.100),(.022,.130),(.012,.165),(.008,.215))],3)],T(ccx,ccy,cz),28)
for i in range(8):
    a=i*math.pi/4; u=V(math.cos(a),math.sin(a),0); o=V(ccx,ccy,cz); c=o+u*.44+V(0,0,.045); tube('brass',[o+u*.025+V(0,0,.024),o+u*.44+V(0,0,.024)],.0075,12)
    lathe('brass',[(.001,-.034),(.007,-.031),(.0125,-.022),(.0125,-.018),(.008,-.008),(.010,.000),(.030,.007),(.034,.014),(.033,.017),(.012,.012)],T(*c),20)
    lathe('wax',[(.001,.101),(.009,.100),(.010,.096),(.010,0)],T(c[0],c[1],c[2]+.01),14); lathe('flame',[(.0008,.055),(.005,.036),(.011,.018),(.010,.006),(.005,0)],T(c[0],c[1],c[2]+.11),12); CH.append((c[0],c[1],c[2]+.135))
# ================= tree collar + gifts =================
TX,TY=1.9,1.75
lathe('wicker',[(.33,0),(.35,.01),(.34,.10),(.30,.24),(.29,.27),(.275,.27),(.28,.24),(.10,.22),(.09,.21)],T(TX,TY,0),44,su=8,sv=5)
def gift(x,y,w,d,h,rz,m,rb):
    M=T(x,y,0,rz=rz); g=.36; box(m,(0,0,h/2),(w,d,h),.004,M,2,g)
    if m=='wrap_kraft': return sealed(w,d,h,M)
    t=.0015; rwid=.032; box(rb,(0,0,h/2),(w+2*t,rwid,h+2*t),0,M); box(rb,(0,0,h/2),(rwid,d+2*t,h+2*t),0,M)
    for k in range(6):
        a=k*math.pi/3+.3; L=.075; n=12; v=[];f=[]
        for i in range(n+1):
            t_=i/n*math.pi; r=L*math.sin(t_); z=h+.004+.055*math.sin(t_)*math.sin(t_/1.0) +.03*(1-math.cos(2*t_))*.5; rr=r if 1 else 0; q=V(math.cos(a),math.sin(a),0)*(L*.5*(1-math.cos(2*t_)))+V(0,0,h+.004+.045*math.sin(2*t_)*.5+.028*math.sin(t_)); sd=V(-math.sin(a),math.cos(a),0)*.015*(.45+.55*math.sin(t_)); v+=[q-sd,q+sd]
        for i in range(n): f.append((2*i,2*i+1,2*i+3,2*i+2))
        emit(rb,v,f,M=M)
GIFTS=[]                                # x, y, width, depth, turn, height: a fallen squirrel runs round them
for g in ((1.02,.62,.34,.28,.22,.3,'wrap_kraft','ribbon'),(1.42,.38,.26,.26,.30,-.2,'wrap_snow','ribbonred'),(1.80,.30,.42,.30,.16,.1,'wrap_stripe','ribbon'),(1.86,.32,.22,.18,.0001,.5,'wrap_gold','ribbonred'),(2.28,.42,.28,.24,.26,.45,'wrap_dot','ribbon'),(2.70,.62,.36,.30,.20,-.35,'wrap_gold','ribbonred'),(.72,1.02,.24,.24,.16,.7,'wrap_dot','ribbon'),(3.10,.98,.26,.34,.30,.2,'wrap_snow','ribbon'),(.60,1.45,.30,.22,.24,-.15,'wrap_stripe','ribbon'),(1.55,.12,.18,.14,.09,.8,'wrap_gold','ribbonred')):
    if g[4]>.01: gift(*g); GIFTS.append([g[0],g[1],g[2],g[3],g[5],g[4]])
exec(open(HERE+'/swedish.py').read())
# ================= build meshes =================
MT=json.load(open(HERE+'/materials.json')); tot=0
bpy.context.scene['lights']=json.dumps(dict(lamps=LAMPS,candles=CANDLES,chand=CH,fire=[FX,BY+.18,.33],mantel=MZ,gifts=GIFTS,advent=ADVENT,stars=STARS))
for m,L in STORE.items():
    assert m in MT,m
    v=np.vstack([a[0] for a in L]); f=[];cu=[];sm=[];o=0
    for a in L: f+=[[i+o for i in q] for q in a[1]]; cu+=a[2]; sm+=[a[3]]*len(a[1]); o+=len(a[0])
    me=bpy.data.meshes.new(m); me.from_pydata(v.tolist(),[],f); me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.vstack(cu).astype(np.float32).ravel()); me.uv_layers.new(name='Light')
    me.polygons.foreach_set('use_smooth',sm); me.update(); assert not me.validate(),m
    me.materials.append(bpy.data.materials.new(m)); ob=bpy.data.objects.new(m,me); bpy.context.collection.objects.link(ob); me.set_sharp_from_angle(angle=math.radians(180 if m in ('straw','strawribbon','matfringe') else 38)); t=sum(len(p.vertices)-2 for p in me.polygons); tot+=t      # 180: threads share points all round
    if t>15000: print(m,t)
print('room tris',tot,'meshes',len(STORE))
bpy.ops.wm.save_as_mainfile(filepath=WORK+'/room.blend',compress=True)
