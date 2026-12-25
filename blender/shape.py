"""Squirrel form: a signed-distance 'sculpt' built from blended primitives.
Blender coords: Z up, squirrel faces -Y, feet on z=0. All numpy."""
import numpy as np

VOX = 0.005
LO = np.array([-0.42, -0.86, -0.03]); HI = np.array([0.42, 1.36, 1.56])
V = lambda *a: np.array(a, dtype=np.float64)

# ---------- landmarks shared with rig + texture ----------
EYE = V(0.108, -0.618, 0.664); EYE_R = 0.047
HY = -0.065   # pulls the hindquarters forward for a compact body
NOSE = V(0, -0.752, 0.592)
EAR = V(0.098, -0.455, 0.775)
HEAD = V(0, -0.50, 0.635)
FL = dict(shoulder=V(.105,-.215,.36), elbow=V(.140,-.135,.205), wrist=V(.128,-.225,.062), toe=V(.128,-.315,.022))
HL = dict(hip=V(.115,.265+HY,.33), knee=V(.190,.095+HY,.225), ankle=V(.170,.315+HY,.085), ball=V(.170,.155+HY,.026), toe=V(.172,.075+HY,.020))
TAIL = np.array([[0,.40,.36],[0,.56,.35],[0,.72,.42],[0,.825,.575],[0,.83,.76],[0,.785,.93],[0,.80,1.08],[0,.89,1.19],[0,1.02,1.21]]) + [0,HY,0]
TAIL_R = np.array([.070,.100,.140,.175,.200,.200,.170,.120,.060])

def catmull(P, n):
    P = np.asarray(P, float); Q = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]])
    out = []
    for s in np.linspace(0, len(P)-1, n):
        i = min(int(s), len(P)-2); t = s-i; a,b,c,d = Q[i:i+4]
        out.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    return np.array(out)

TAILC = catmull(TAIL, 41)
TAILCR = np.interp(np.linspace(0, len(TAIL)-1, 41), np.arange(len(TAIL)), TAIL_R)

# ---------- primitives ----------
prims = []   # dict(kind,k,tag,flow,...)
def cone(pts, rad, k=.03, tag='body', flow=None, sx=1.0):
    pts = np.array(pts, float); rad = np.array(rad, float)
    f = pts[-1]-pts[0] if flow is None else np.array(flow, float)
    prims.append(dict(kind='cone', pts=pts, rad=rad, k=k, tag=tag, flow=f/(np.linalg.norm(f)+1e-9)))
def ell(c, r, k=.05, tag='body', flow=(0,1,0), rot=None):
    f = np.array(flow, float)
    prims.append(dict(kind='ell', c=np.array(c,float), r=np.array(r,float), k=k, tag=tag,
                      flow=f/np.linalg.norm(f), R=np.eye(3) if rot is None else rot))
def rx(a): c,s=np.cos(a),np.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def ry(a): c,s=np.cos(a),np.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def lock(base, direction, length, r, bend=(0,0,0), k=.018, tag='body'):
    base=np.array(base,float); d=np.array(direction,float); d/=np.linalg.norm(d); b=np.array(bend,float)
    ts=np.linspace(0,1,6)
    cone([base+d*length*t+b*length*t*t for t in ts], [r*(1-t)**.75*(1+.5*t)+.006 for t in ts], k, tag)

def dist(pr, P):
    if pr['kind']=='ell':
        q=(P-pr['c'])@pr['R']; r=pr['r']
        k0=np.linalg.norm(q/r,axis=-1); k1=np.linalg.norm(q/(r*r),axis=-1)
        return k0*(k0-1)/np.maximum(k1,1e-6)
    best=None
    for a,b,ra,rb in zip(pr['pts'][:-1],pr['pts'][1:],pr['rad'][:-1],pr['rad'][1:]):
        ab=b-a; t=np.clip(((P-a)@ab)/(ab@ab),0,1)
        d=np.linalg.norm(P-a-t[...,None]*ab,axis=-1)-(ra+(rb-ra)*t)
        best=d if best is None else np.minimum(best,d)
    return best

def define():
    rng=np.random.default_rng(7)
    prims.clear()
    # torso: arched spine, pear-shaped haunches
    cone([(0,-.235,.375),(0,-.10,.40),(0,.04,.415),(0,.15,.39),(0,.265,.355)],[.152,.162,.180,.198,.165],.05,'body',(0,1,-.05))
    ell((0,-.255,.345),(.140,.13,.145),.06,'body',(0,.8,-.6))
    # neck
    cone([(0,-.25,.40),(0,-.42,.575)],[.142,.138],.07,'body',(0,.7,-.6))
    # head
    ell(HEAD,(.182,.188,.166),.06,'head',(0,1,.1))
    ell((0,-.60,.655),(.128,.10,.098),.06,'head',(0,.6,.6))          # forehead / bridge
    ell((0,-.672,.585),(.070,.085,.056),.055,'head',(0,1,.2))          # muzzle
    ell((0,-.640,.530),(.055,.072,.034),.035,'head',(0,1,-.1))         # chin
    for s in (1,-1):
        S=np.array([s,1,1])
        ell(V(.092,-.585,.565)*S,(.084,.090,.070),.05,'head',(s*.5,1,-.1))   # cheek
        ell(V(.030,-.705,.565)*S,(.036,.040,.028),.022,'head',(s*.6,1,0))    # whisker pad
        # cheek fluff
        lock(V(.125,-.53,.565)*S,V(.50,.85,-.05)*S,.120,.045,V(-.1,.0,-.25)*S,.03,'head')
        lock(V(.112,-.51,.535)*S,V(.45,.90,-.22)*S,.105,.042,V(-.1,.0,-.1)*S,.03,'head')
        lock(V(.125,-.50,.61)*S,V(.50,.85,.05)*S,.105,.040,V(-.1,.0,-.2)*S,.03,'head')
        # ears: flattened petals with tall tufts (red squirrel)
        R=rz(s*-.45)@ry(s*.20)@rx(-.18)
        ell(EAR*S+V(0,0,.035),(.052,.026,.092),.022,'ear',(s*.15,.15,1),R)
        top=EAR*S+V(s*.022,.018,.095)
        lock(top,V(s*.18,.22,1),.150,.026,V(s*.05,.30,0),.02,'ear')
        lock(top+V(s*.012,.004,-.02),V(s*.45,.20,1),.115,.021,V(s*.05,.25,0),.016,'ear')
        lock(top+V(-s*.014,.004,-.015),V(-s*.12,.22,1),.105,.021,V(0,.25,0),.016,'ear')
        # front leg
        f={k:v*S for k,v in FL.items()}
        ell(f['shoulder']+V(s*.004,.005,-.03),(.062,.082,.105),.045,'leg',(0,.3,-1))
        cone([f['shoulder']+V(0,0,-.04),f['elbow']],[.070,.052],.035,'leg')
        cone([f['elbow'],f['wrist']],[.051,.036],.02,'leg')
        ell(f['wrist']+V(0,-.028,-.030),(.041,.050,.030),.022,'paw',(0,-1,-.2))
        for i,a in enumerate((-.42,-.14,.14,.42)):
            b=f['wrist']+V(np.sin(a)*.040,-.050,-.034); L=.050-.012*abs(a)*2
            e=b+V(np.sin(a)*L,-np.cos(a)*L,-.006)
            cone([b,(b+e)/2+V(0,0,.006),e],[.0165,.0180,.0155],.007,'paw')
        # hind leg
        h={k:v*S for k,v in HL.items()}
        ell(V(.132,.225+HY,.275)*S,(.095,.158,.158),.05,'leg',(0,.55,-.8),rx(.35))
        cone([V(.140,.20+HY,.26)*S,h['knee']+V(-s*.012,.03,-.01)],[.105,.066],.04,'leg',(0,.3,-1))
        cone([h['knee']+V(-s*.008,.02,-.02),h['ankle']],[.062,.042],.03,'leg')
        cone([h['ankle'],h['ball']+V(0,0,.008)],[.039,.042],.02,'paw')
        for i,a in enumerate((-.40,-.13,.13,.40)):
            b=h['ball']+V(np.sin(a)*.042,-.012,0); L=.066-.014*abs(a)*2
            e=b+V(np.sin(a)*L,-np.cos(a)*L,-.006)
            cone([b,(b+e)/2+V(0,0,.007),e],[.0185,.0200,.0170],.008,'paw')
    # chest ruff
    for x,z,l in ((0,.445,.14),(.055,.425,.12),(-.055,.425,.12),(.03,.375,.12),(-.03,.375,.12),(0,.335,.10)):
        lock((x,-.335,z),(x*2.2,-.42,-.9),l,.045,(0,.25,-.1),.032,'body')
    # crown tuft
    for x,l in ((0,.085),(.024,.065),(-.024,.065)):
        lock((x,-.535,.775),(x*4,.7,.75),l,.022,(0,.3,-.3),.018,'head')
    # tail: one smooth plume, the strands of squirrel-fur.js make it bushy
    e=TAILC[-1]-TAILC[-3]; e/=np.linalg.norm(e); q=np.linspace(0,1,41)
    cone(np.vstack([TAILC,TAILC[-1]+e*.05,TAILC[-1]+e*.10]),np.r_[TAILCR*(1.0+.10*np.sin(np.pi*q)),.040,.012],.035,'tail')
    # flow for tail is resolved per point from the nearest centreline tangent (texture stage)
define()

def smin(a,b,k):
    h=np.maximum(k-np.abs(a-b),0)/k
    return np.minimum(a,b)-h*h*k*.25

def build_grid(hollows=None):
    """hollows: (centre, radii, blend, rotation) of each ellipsoid to carve out; without it, the squirrel's"""
    n=np.ceil((HI-LO)/VOX).astype(int)+1
    ax=[LO[i]+np.arange(n[i])*VOX for i in range(3)]
    F=np.full(n,.2,np.float32)
    for pr in prims:
        m=.10
        if pr['kind']=='ell': a=pr['c']-pr['r'].max(); b=pr['c']+pr['r'].max()
        else: a=(pr['pts']-pr['rad'][:,None]).min(0); b=(pr['pts']+pr['rad'][:,None]).max(0)
        i0=np.clip(np.floor((a-m-LO)/VOX).astype(int),0,n-1); i1=np.clip(np.ceil((b+m-LO)/VOX).astype(int)+1,1,n)
        sl=tuple(slice(x,y) for x,y in zip(i0,i1))
        P=np.stack(np.meshgrid(*[ax[i][sl[i]] for i in range(3)],indexing='ij'),-1)
        F[sl]=smin(F[sl],dist(pr,P).astype(np.float32),pr['k'])
    # carve eye sockets and ear cups
    def carve(c,r,k,R=np.eye(3)):
        r=np.array(r,float); a=c-r.max()-.04; b=c+r.max()+.04
        i0=np.clip(np.floor((a-LO)/VOX).astype(int),0,n-1); i1=np.clip(np.ceil((b-LO)/VOX).astype(int)+1,1,n)
        sl=tuple(slice(x,y) for x,y in zip(i0,i1))
        P=np.stack(np.meshgrid(*[ax[i][sl[i]] for i in range(3)],indexing='ij'),-1)
        d=dist(dict(kind='ell',c=c,r=r,R=R),P).astype(np.float32)
        F[sl]=-smin(-F[sl],d,k)
    for h in hollows or (): carve(*h)
    if hollows is not None: return F
    for s in (1,-1):
        S=np.array([s,1,1])
        carve(EYE*S,[EYE_R*.99]*3,.022)
        R=rz(s*-.45)@ry(s*.20)@rx(-.18)
        carve(EAR*S+V(0,0,.042)+R@V(0,-.028,0),(.033,.021,.068),.012,R)
    return F

class Field:
    def __init__(s,F): s.F=F; s.n=np.array(F.shape)
    def __call__(s,P):
        g=np.clip((np.asarray(P)-LO)/VOX,0,s.n-1.001); i=g.astype(int); f=(g-i).astype(np.float32); F=s.F
        x,y,z=i[:,0],i[:,1],i[:,2]; fx,fy,fz=f.T
        c=lambda a,b,d:F[x+a,y+b,z+d]
        return ((c(0,0,0)*(1-fx)+c(1,0,0)*fx)*(1-fy)+(c(0,1,0)*(1-fx)+c(1,1,0)*fx)*fy)*(1-fz)+\
               ((c(0,0,1)*(1-fx)+c(1,0,1)*fx)*(1-fy)+(c(0,1,1)*(1-fx)+c(1,1,1)*fx)*fy)*fz
    def grad(s,P,e=VOX*1.2):
        P=np.asarray(P); g=np.stack([s(P+e*np.eye(3)[i])-s(P-e*np.eye(3)[i]) for i in range(3)],-1)
        return g/(np.linalg.norm(g,axis=1)[:,None]+1e-9)
