"""The cat's form, built with the sculpting tools of ../shape.py.
Blender coords: Z up, cat faces -Y, feet on z=0. The shoulders are about 0.8 high; the demo scales it down."""
import os,sys,numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import shape as S
from shape import V,rx,ry,rz,cone,ell,lock,catmull

S.VOX=.0055; S.LO=np.array([-.45,-1.22,-.03]); S.HI=np.array([.45,1.74,1.42])
HEAD=V(0,-.80,.950)
EYE=V(.071,-.916,.968); EYE_R=.056
LOOK=lambda s: rz(s*.025)                              # focus almost straight ahead
SLIT=lambda s: LOOK(s)@ry(s*-.30)                      # the opening between the lids: its inner corner is the lower one
SLIT_W,SLIT_H,LID_Y=.041,.026,.0120                    # half width and height of the opening: narrow and evil, with a heavy upper lid that cuts it off here
OPEN=lambda s: EYE*V(s,1,1)+SLIT(s)@V(s*-.005,-EYE_R*1.05,-.002)     # the middle of the opening, a little towards the nose so that the eyeball fills it
NOSE=V(0,-1.026,.916)
EAR=V(.102,-.770,1.058)
EAR_R=lambda s: rz(s*-.34)@ry(s*.34)@rx(-.03)          # turned out sideways: a cat in a bad mood
FL=dict(shoulder=V(.130,-.40,.56), elbow=V(.150,-.32,.38), wrist=V(.138,-.415,.135), toe=V(.138,-.53,.035))
HL=dict(hip=V(.125,.42,.56), knee=V(.170,.25,.37), ankle=V(.150,.50,.19), ball=V(.150,.42,.045), toe=V(.150,.31,.030))
TAIL=np.array([[0,.55,.69],[0,.74,.68],[0,.92,.59],[0,1.09,.50],[0,1.26,.47],[0,1.42,.52],[0,1.53,.64]])
TAIL_R=np.array([.075,.075,.078,.080,.080,.076,.060])
TAILC=catmull(TAIL,41); TAILCR=np.interp(np.linspace(0,len(TAIL)-1,41),np.arange(len(TAIL)),TAIL_R)

def define():
    S.prims.clear()
    # a stout body: deep chest, round belly
    cone([(0,-.42,.60),(0,-.20,.61),(0,.05,.60),(0,.26,.605),(0,.43,.60)],[.222,.235,.245,.235,.215],.06,'body',(0,1,-.05))
    ell((0,-.47,.55),(.165,.15,.20),.07,'body',(0,.5,-.8))
    ell((0,.08,.50),(.225,.36,.185),.07,'body',(0,1,-.1))
    cone([(0,-.46,.68),(0,-.74,.90)],[.200,.158],.09,'body',(0,.75,-.55))
    # head, in the proportions of a real tomcat: broad skull, full cheeks, short straight muzzle
    ell(HEAD,(.162,.170,.146),.05,'head',(0,1,.1))
    cone([(0,-.885,.996),(0,-.940,.960),(0,-.996,.926)],[.048,.032,.026],.040,'head',(0,.6,.7))       # bridge of the nose
    ell((0,-.862,1.022),(.092,.062,.052),.05,'head',(0,.8,.6))                                           # rounded forehead, with a dip below it
    ell((0,-.948,.890),(.074,.070,.052),.04,'head',(0,1,0))
    ell((0,-.966,.842),(.052,.044,.029),.032,'head',(0,1,-.2))                                           # chin
    ell(NOSE+V(0,.016,.002),(.021,.020,.013),.010,'nose',(0,1,0)); ell(NOSE+V(0,.018,-.010),(.012,.018,.012),.008,'nose',(0,1,0))
    for s in (1,-1):
        M=np.array([s,1,1])
        ell(V(.039,-.976,.883)*M,(.048,.046,.037),.016,'head',(s*.8,1,-.2))                              # whisker pad
        ell(V(.098,-.852,.902)*M,(.083,.105,.085),.05,'head',(s*.6,1,-.5))                               # cheek and jowl
        ell(EYE*M,[EYE_R*1.16]*3,.030,'head',(s*.5,1,.3))                                                # eyelids, over the eyeball
        ell(V(.070,-.918,1.022)*M,(.050,.028,.015),.034,'head',(s*.4,.6,.7),ry(s*-.22))                  # brow
        R=EAR_R(s)                                                                                       # ear: a thin triangle, broad at the base
        for z,w,h,d in ((.000,.080,.046,.028),(.036,.065,.046,.018),(.072,.047,.039,.012),(.103,.028,.030,.009),(.124,.015,.022,.007)): ell(EAR*M+R@V(0,0,z),(w,d,h),.022,'ear',(s*.3,.1,1),R)
        f={k:v*M for k,v in FL.items()}; h={k:v*M for k,v in HL.items()}
        ell(f['shoulder']+V(-s*.005,.0,-.01),(.085,.125,.165),.06,'leg',(0,.3,-1))
        cone([f['shoulder']+V(0,0,-.05),f['elbow']],[.098,.078],.04,'leg')
        cone([f['elbow'],f['wrist']],[.074,.058],.03,'leg')
        cone([f['wrist'],f['wrist']+V(0,-.045,-.080)],[.058,.062],.03,'paw')
        ell(f['wrist']+V(0,-.060,-.087),(.068,.070,.045),.03,'paw',(0,-1,-.2))
        for a in (-.45,-.15,.15,.45):
            b=f['wrist']+V(np.sin(a)*.070,-.075,-.098); cone([b,b+V(np.sin(a)*.035,-.045,-.002)],[.030,.028],.010,'paw')
        ell(V(.120,.38,.50)*M,(.115,.205,.215),.06,'leg',(0,.4,-.9),rx(.25))
        cone([V(.135,.34,.46)*M,h['knee']],[.130,.092],.05,'leg',(0,.3,-1))
        cone([h['knee']+V(0,.02,-.02),h['ankle']],[.092,.062],.04,'leg')
        cone([h['ankle'],h['ball']+V(0,0,.015)],[.056,.058],.03,'paw')
        ell(h['ball']+V(0,-.010,0),(.066,.080,.044),.03,'paw',(0,-1,-.2))
        for a in (-.42,-.14,.14,.42):
            b=h['ball']+V(np.sin(a)*.066,-.045,-.010); cone([b,b+V(np.sin(a)*.03,-.050,-.002)],[.029,.027],.010,'paw')
    ell((0,-.545,.66),(.150,.115,.190),.10,'body',(0,.25,-.95),rx(-.35))                                    # chest
    e=TAILC[-1]-TAILC[-3]; e/=np.linalg.norm(e)
    cone(np.vstack([TAILC,TAILC[-1]+e*.045]),np.r_[TAILCR,.030],.05,'tail')
define()
MOUTH=[(0,.900),(0,.872),(.014,.861),(.032,.857),(.051,.859),(.069,.868)]      # x, z: from the nose down, then out along the whisker pads and up at the corners
HINGE=V(0,-.887,.868)
def lip_depth(p):
    """Distance below the smile, measured vertically before enlarging the head."""
    return np.interp(abs(p[...,0]), *zip(*MOUTH[1:]))-p[...,2]

def grid():
    F=S.build_grid([(EAR*V(s,1,1)+EAR_R(s)@V(0,-.020,z),(w,.017,h),.010,EAR_R(s)) for s in (1,-1) for z,w,h in ((.018,.060,.044),(.056,.044,.040),(.090,.026,.030))])
    n=np.array(F.shape)
    def cut(lo,hi,d,k):                                # carve the shape with distance function d out of a box
        i0=np.clip(np.floor((lo-S.LO)/S.VOX).astype(int),0,n-1); i1=np.clip(np.ceil((hi-S.LO)/S.VOX).astype(int)+1,1,n); sl=tuple(slice(x,y) for x,y in zip(i0,i1))
        P=np.stack(np.meshgrid(*[S.LO[i]+np.arange(i0[i],i1[i])*S.VOX for i in range(3)],indexing='ij'),-1); F[sl]=-S.smin(-F[sl],d(P).astype(np.float32),k)
    for s in (1,-1):
        c=EYE*V(s,1,1); R=SLIT(s); f=OPEN(s)
        cut(f-.08,f+.08,lambda P:np.maximum(S.dist(dict(kind='ell',c=f,r=np.array([SLIT_W,.034,SLIT_H]),R=R),P),((P-f)@R)[...,2]-LID_Y),.006)
        cut(c-.08,c+.08,lambda P:np.linalg.norm(P-c,axis=-1)-EYE_R*1.0,.004)
    fld=S.Field(F)
    def front(x,z):                                    # the skin at x, z seen from ahead
        y=np.arange(-1.15,-.80,.002); v=fld(np.stack([np.full_like(y,x),y,np.full_like(y,z)],-1)); return V(x,y[np.argmax(v<0)],z)
    M=[front(*q) for q in MOUTH]; N=front(.0125,.909)
    for s in (1,-1):
        L=np.array(M)*V(s,1,1); pr=dict(kind='cone',pts=L,rad=np.array([.003,.004,.0055,.006,.005,.003])); cut(L.min(0)-.03,L.max(0)+.03,lambda P:S.dist(pr,P),.010)
        c=N*V(s,1,1); cut(c-.03,c+.03,lambda P:S.dist(dict(kind='ell',c=c,r=np.array([.0055,.010,.0045]),R=np.eye(3)),P),.004)
    return F

PIV=V(0,-.62,.82)
def H(p,amt=.09):
    """Cartoon head: enlarged around the neck, fading in smoothly"""
    p=np.atleast_2d(np.asarray(p,float)); t=np.clip(((p-V(0,-.58,.74))@V(0,-.66,.75))/.16,0,1); t=t*t*(3-2*t)
    return p+(p-PIV)*(amt*t)[:,None]
h1=lambda p:H(p)[0]
