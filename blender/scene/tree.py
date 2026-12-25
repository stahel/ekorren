"""Fir tree: writes WORK/tree.glb (wood, fronds x4 LOD, ornaments; build.sh pack makes demo/assets/tree.glb of it), demo/assets/tree.json (instances, route) and WORK/tree.blend"""
import bpy,sys,os,json,math,numpy as np
from mathutils import Matrix,Vector
HERE=os.path.dirname(os.path.abspath(__file__)); AS=os.path.join(HERE,'../../demo/assets/'); WORK=os.environ['WORK']
bpy.ops.wm.read_factory_settings(use_empty=True); rng=np.random.default_rng(12)
V=lambda *a:np.array(a,float); nrm=lambda v:v/(np.linalg.norm(v)+1e-12)
TC=V(1.9,1.75,0); HT=3.95; R0=1.50; Z0=.42
def mat(n):
    m=bpy.data.materials.get(n) or bpy.data.materials.new(n); return m
def mesh(name,v,f,uv=None,col=None,nor=None,material='x',smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata(np.asarray(v).tolist(),[],[list(map(int,q)) for q in f]); me.update()
    li=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',li)
    if uv is not None: me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.asarray(uv,np.float32)[li].ravel())
    if col is not None:
        c=np.ones((len(v),4),np.float32); c[:,:3]=col; a=me.color_attributes.new('Color','FLOAT_COLOR','POINT'); a.data.foreach_set('color',c.ravel())
    me.shade_smooth() if smooth else me.shade_flat()
    if nor is not None: me.normals_split_custom_set_from_vertices(np.asarray(nor).tolist())
    me.materials.append(mat(material)); o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); return o
class Acc:
    def __init__(s): s.v=[];s.f=[];s.uv=[];s.c=[];s.n=[];s.t=[];s.o=0
    def tube(s,P,R,seg,vs=1.0,col=(1,1,1),us=1,tag=0):          # tag: number of the walkable limb it hangs on, 0 = none
        P=np.asarray(P,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9
        a=np.cross(T[0],V(0,0,1) if abs(T[0][2])<.9 else V(1,0,0)); a=nrm(a); L=0
        for i,p in enumerate(P):
            a=nrm(a-T[i]*(a@T[i])); b=np.cross(T[i],a)
            if i: L+=np.linalg.norm(P[i]-P[i-1])
            for j in range(seg+1):
                u=2*math.pi*j/seg; d=a*math.cos(u)+b*math.sin(u); s.v.append(p+d*R[i]); s.n.append(d); s.uv.append((us*j/seg,L*vs)); s.c.append(col); s.t.append((tag[i] if np.ndim(tag) else tag,0))
        for i in range(len(P)-1):
            for j in range(seg): q=s.o+i*(seg+1)+j; s.f.append((q,q+1,q+seg+2,q+seg+1))
        s.o+=len(P)*(seg+1)
    def obj(s,n,m): return mesh(n,s.v,s.f,s.uv,np.array(s.c),s.n,m)
# ---------------- fronds ----------------
NV=6; TWIG=[]; CURVE=[]                                                 # how many shapes of spray there are; points along the twigs of each, roughly; the same following every bend
def frond(var,lod):
    r=np.random.default_rng(100+var); a=Acc(); nn=(78,45,27,11)[lod]; w=(.00115,.0017,.0027,.0050)[lod]; nl=(.0215,.022,.024,.030)[lod]   # needles per 11.5 cm, half width, length
    main=[V(x,.012*math.sin(x*9+var)*(1 if var%2 else -1),-.035*(x/.30)**2*(1,.3,.8,.5,1.1,.1)[var]) for x in np.linspace(0,.30,8)]; q0=np.random.default_rng(300+var); wide=(.16,.42,.30,.50,.24,.36)[var]
    twigs=[(np.array(main),.0022)]; mi=lambda t:np.array([np.interp(t*7,range(8),[m[k] for m in main]) for k in range(3)])
    n=8
    for i in range(n):
        t=.06+.80*i/(n-1); 
        for s in (1,-1):
            tt=min(.95,t+(.035 if s<0 else 0)); b=mi(tt); l=(.135*(1-tt)**.75+.030)*r.uniform(.85,1.12)*q0.uniform(.68,1.16); an=math.radians(r.uniform(44,56)+q0.uniform(-9,9))*s
            rise=wide*(1 if (i+(s>0))%2 else -.55)*q0.uniform(.35,1.25); d=nrm(V(math.cos(an),math.sin(an),r.uniform(-.10,.14)+rise)); bend=q0.uniform(-.034,.022)      # every other twig rises, the others dip
            twigs.append((np.array([b+d*l*q+V(.012*q*q,0,bend*q*q) for q in np.linspace(0,1,4)]),.0011))
        if i in (1,3,5) and q0.random()<.75:                                # and a few stand up from the top
            b=mi(t+.02); d=nrm(V(1,q0.uniform(-.45,.45),q0.uniform(.55,.95))); l=(.095*(1-t)+.030)*q0.uniform(.7,1.1); twigs.append((np.array([b+d*l*q+V(.018*q*q,0,-.012*q*q) for q in np.linspace(0,1,4)]),.0010))
    if lod==0: TWIG.append(np.concatenate([P[0]+(P[-1]-P[0])*np.linspace(.12,1,max(3,int(np.linalg.norm(P[-1]-P[0])/.013)))[:,None] if len(P)==4 else P for P,_ in twigs])); CURVE.append(np.concatenate([np.stack([np.interp(np.linspace(.15,.92,14)*(len(P)-1),range(len(P)),P[:,k]) for k in range(3)],1) for P,_ in twigs]))
    for P,rad in twigs: 
        if lod<3: a.tube(P,np.linspace(rad,rad*.45,len(P)),4 if lod==0 else 3,8,(.085,.085,.035))
    a.uv=[(0,-1)]*len(a.v); vs,fs,ns,cs,us=[],[],[],[],[]; o=a.o          # uv of the needles: across (-1..1), along (0..1); twigs lie at -1
    for ti,(P,rad) in enumerate(twigs):
        L=np.linalg.norm(np.diff(P,axis=0),axis=1).sum(); cnt=max(5,int(nn*L/.115)); 
        if ti==0: cnt=int(cnt*.8)
        for k in range(cnt):
            t=(k+r.random())/cnt*.99+.01; q=t*(len(P)-1); i=min(int(q),len(P)-2); p=P[i]+(P[i+1]-P[i])*(q-i); d=nrm(P[i+1]-P[i]); side=nrm(np.cross(V(0,0,1),d)); up=np.cross(d,side)
            ph=math.radians(r.normal(10,22) if r.random()<.62 else r.uniform(20,100)); sg=1 if k%2 else -1; rd=side*sg*math.cos(ph)+up*math.sin(ph)
            fw=.55+.9*t**4; dr=nrm(rd+d*fw); ln=nl*r.uniform(.8,1.12)*(1-.25*t**6); flat=nrm(np.cross(dr,nrm(np.cross(rd,d)+1e-6)+0)) ; wd=nrm(np.cross(dr,up*.9+rd*.35)); nz=nrm(np.cross(wd,dr)); nz=nz if nz[2]>-.2 else -nz
            b0=p+rd*rad*.5; m=b0+dr*ln*.45; tip=b0+dr*ln-V(0,0,ln*.06)
            sm=nrm(nz+up*.5+rd*.35); young=t>.80; h=r.normal(0,.10); base=V(.040,.112,.044)*(1+h); tipc=(V(.15,.29,.095) if young else V(.080,.195,.074))*(1+h)
            j=o+len(vs); 
            if lod>1: ring=[(0,1,.9)]                                              # sections: (along, width, tone); then the tip
            elif lod: ring=[(0,.45,.8),(.42,1,1)]
            else: ring=[(0,.42,.75),(.30,1,1),(.86,.80,1)]
            tilt=.55 if lod<2 else .25; bend=nz*ln*r.uniform(-.05,.09)
            for t,wt,tone in ring:
                c=b0+(tip-b0)*t+bend*4*t*(1-t); col_=(base+(tipc-base)*t)*tone
                for e in (1,-1): vs.append(c+wd*w*wt*e); ns.append(nrm(sm+wd*tilt*e)); cs.append(col_); us.append((e,t))
            vs.append(tip); ns.append(sm); cs.append(tipc); us.append((0,1)); q=len(ring)
            f_=[(j+2*k,j+2*k+2,j+2*k+3,j+2*k+1) for k in range(q-1)]+[(j+2*q-2,j+2*q,j+2*q-1)]
            fs+=f_ if np.cross(dr,wd)@nz<0 else [g[::-1] for g in f_]                # front = upper side
    a.v+=vs; a.f+=fs; a.n+=ns; a.c+=cs; a.uv+=us
    ob=a.obj(f'frond{var}_{lod}','needles'); return ob
FR=[[frond(v,l) for l in range(4)] for v in range(NV)]
print('frond tris',[sum(len(p.vertices)-2 for p in o.data.polygons) for o in FR[0]])
# ---------------- skeleton ----------------
wood=Acc(); INST=[]; TIPS=[]; BOUGHS=[]; ITAG=[]; TTAG=[]; IKEEP=[]; TIDX=[]; SIDE_=[]; LSIDE=[]; BO_=[]; SIDE_B=[]; SIDE_W=[]; LSIDE_W=[]            # ITAG, TTAG: the tags of INST and TIPS; IKEEP: what each spray must keep clear, None = leave it as it is; TIDX: the spray that ends in a tip; SIDE_, LSIDE: side branches of the boughs and of the walkable limbs, with their sprays
trunkP=np.array([TC+V(.018*math.sin(z*1.7),.015*math.cos(z*2.3)-.015,z) for z in np.linspace(0,HT,64)]); tr=lambda z:.013+.084*max(0,1-z/HT)**.9
TAPER=.13,.0055                                                         # the last stretch of the trunk (metres) narrows to this radius, to fit inside the spiral that holds the star (demo/win.js)
wood.tube(trunkP,[tr(p[2])*(1+.25*max(0,1-p[2]/.15))+(TAPER[1]-tr(HT))*max(0,1-(HT-p[2])/TAPER[0]) for p in trunkP],32,1.6,us=1)
Lz=lambda z:R0*max(0,1-(z-Z0)/(HT-Z0))**.82+.05
exec(open(HERE+'/walk.py').read())          # limbs and climbs, and what must stay clear of the squirrel and its camera
exec(open(HERE+'/joints.py').read())        # how a branch grows out of the wood it sits on
def frame(d,up=V(0,0,1),roll=0):
    x=nrm(d); y=nrm(np.cross(up,x)); z=np.cross(x,y); c,s=math.cos(roll),math.sin(roll); return np.stack([x,y*c+z*s,-y*s+z*c],1)
def put(p,d,s,roll=0,force=False,keep=(.062,.115,.028),tag=0):
    R=frame(d,roll=roll); tip=p+R[:,0]*.3*s
    if not fits(p,R,s,force,keep,tag): return
    INST.append((int(rng.integers(3)),p,R,s)); ITAG.append(tag); IKEEP.append(None if force else keep); return tip
def fits(p,R,s,force,keep,tag):
    tip=p+R[:,0]*.3*s
    if tip[2]<.10 or not (tag or slim(tip,1.12)): return False
    for t,w in ((.1,0),(.3,.05),(.3,-.05),(.5,.07),(.5,-.07),(.5,0),(.75,.045),(.75,-.045),(1,0)):
        x=p+R[:,0]*.3*s*t+R[:,1]*w*s
        if P_BODY.find(x)[2]<min(.052,keep[0]) or P_CAM.find(x)[2]<keep[1]*.5: return False   # needles only in the player's view fold away in the demo's shader
    if not tag and any(G_BODY.find(x)[2]<.075 or G_SEE.find(x)[2]<.03 for x in (p,p+R[:,0]*.15*s,tip)): return False
    return True
SAGS,LIFTS=.36,.30                          # how far a low branch sinks in the middle and rises again at the tip, in radians
def stem(z,az,L,el):
    """A main branch: leaves the trunk at angle el, sinks under its own weight and lifts at the tip. Higher up it is younger and straighter"""
    h=V(math.cos(az),math.sin(az),0); q=np.cross(h,V(0,0,1)); f=min(1,max(0,(z-Z0)/(HT-Z0))); g=SAGS*(1-f)**.8*min(1.15,.35+.75*L); n=9; P=[np.array([np.interp(z,trunkP[:,2],trunkP[:,k]) for k in range(3)])]
    for u in (np.arange(n-1)+.5)/(n-1): a=el+float(np.interp(u,[0,.18,.5,.78,1],[0,-.45*g,-g,-.55*g,LIFTS*(1-.4*f)])); P.append(P[-1]+(h*math.cos(a)+V(0,0,math.sin(a))+q*.10*math.cos(u*4+az*7))*L/(n-1))
    P=np.array(P); P[:,2]=np.where(P[:,2]<.40,.40-(.40-P[:,2])*.25,P[:,2]); return P
SLIM=[2.8,3.1,3.3,3.5,3.7,3.95],[.84,.66,.51,.34,.20,.08]      # the treetop is a slim point: heights, and how far out anything may grow there
slim=lambda p,k=1:p[2]<=SLIM[0][0] or math.hypot(p[0]-TC[0],p[1]-TC[1])<k*np.interp(p[2],*SLIM)
def seen_below(p,see): return see>=.03 or B_SEE.find(p)[2]>.040      # what may cross the view on the last climb still keeps out of it further down
def passes(P,see=.040):                              # the needles near the player's line of sight fold away, so keep the wood out of there too
    n=len(P); return all(map(slim,P)) and all(open_to_player(P[a]+(P[a+1]-P[a])*t,.058,.085,see) and seen_below(P[a]+(P[a+1]-P[a])*t,see) and open_to_sag(P[a]+(P[a+1]-P[a])*t,.050,.034) for a in range(n-1) for t in (0,.2,.4,.6,.8))
AIR=[2.0,3.1],[.9,.42]                       # heights, and how thickly the branches there are set with twigs and sprays: fewer towards the top
air=lambda z:float(np.interp(z,*AIR))
APART=(.095,.55); ROOTS=[(l.z-.06,math.radians(l.az)) for l in LM.values()]    # no two branches leave the trunk closer than this: metres up, radians round
def crowded(z,az,k=1): return any(((z-a)/(APART[0]*k))**2+(((az-b+math.pi)%(2*math.pi)-math.pi)/(APART[1]*k))**2<1 for a,b in ROOTS)
def bough(z,az,L,el,thick=1,close=1,see=.040):       # close: below 1, it may sit closer to the others
    if crowded(z,az,close): return False
    P=stem(z,az,L,el); n=len(P); r=(.006+.0135*L)*thick
    if not passes(P,see): return False
    i0=len(INST); twigs=[]
    at=lambda u:np.array([np.interp(u*(n-1),range(n),P[:,k]) for k in range(3)]); dr=lambda u:nrm(at(min(1,u+.05))-at(max(0,u-.05)))
    k=max(2,int(round(L/.092*air(z)))); small=float(np.interp(L,[.12,.5],[.55,1]))
    for i in range(k):
        for s in (1,-1):
            u=.17+.79*(i+(.5 if s>0 else 0)+rng.uniform(-.15,.15))/k; b=at(u); d=dr(u); sd=nrm(np.cross(V(0,0,1),d))*s
            l=(.50*L*(1-u)**.8+.09)*rng.uniform(.8,1.2)*(1 if L>.3 else .8); q=nrm(d*.72+sd*.75+V(0,0,rng.uniform(-.06,.12))); e=b+q*l-V(0,0,.10*l*l)
            pts=np.array([b+q*l*t-V(0,0,.12*l*l*t*t)+d*.10*l*t*t for t in np.linspace(0,1,3)])
            if not slim(pts[-1]) or not all(open_to_player(pts[0]+(pts[-1]-pts[0])*t,.052,.065,min(.036,see)) and seen_below(pts[0]+(pts[-1]-pts[0])*t,see) and open_to_sag(pts[0]+(pts[-1]-pts[0])*t,.042,.030) for t in np.linspace(0,1,14)): continue
            m=max(1,int(round(l/.135))); j0=len(INST)
            for j in range(m):
                t=(j+.35)/m; p=pts[0]+(pts[-1]-pts[0])*t; dd=nrm(pts[-1]-pts[0]); yaw=(1 if (j%2) else -1)*rng.uniform(.25,.7) if j<m-1 else rng.uniform(-.1,.1)
                c,sn=math.cos(yaw),math.sin(yaw); dy=V(dd[0]*c-dd[1]*sn,dd[0]*sn+dd[1]*c,dd[2]+rng.uniform(-.12,.10)); put(p,dy,rng.uniform(.72,1.02)*small,rng.uniform(-.35,.35))
            if len(INST)>j0: twigs.append((pts,r*(1-.5*u)*.50,j0,len(INST)))
    for t in np.arange(.42,.99,max(.13,.17/L)/air(z)): put(at(t)+V(0,0,.008),dr(t)+V(0,0,rng.uniform(.0,.22)),rng.uniform(.75,1.0)*small,rng.uniform(-.4,.4))
    tp=put(at(.93),dr(.97),.95*small,0)
    if len(INST)-i0<2+7*L*air(z): del INST[i0:],ITAG[i0:],IKEEP[i0:]; return False                     # no bare branches
    w0=len(wood.v),len(wood.f); grown(wood,P,r*(.14+.86*(1-np.linspace(0,1,n))**.85),8,3); BO_.append(dict(z=z,L=L,i=(i0,len(INST)),wood=(w0[0],len(wood.v),w0[1],len(wood.f)))); SIDE_B.extend([len(BOUGHS)]*len(twigs)); BOUGHS.append(P); ROOTS.append((z,az))
    SIDE_.extend(twigs)
    if tp is not None: TIPS.append((tp,at(1.),L)); TTAG.append(0); TIDX.append(len(INST)-1)
    return True
def grow(z,az,L,el):                       # where the walk is in the way, look for the nearest gap that is free
    for a in range(14):
        if bough(z+.012*a*(-1)**a,az+.055*a*(1 if (a//2)%2 else -1),L*(1-.025*a),el+.045*a*(-1)**(a//2)): return
def slope(z,L,d): return L*min(1.08,Lz(min(HT,z+L*math.sin(d)))/Lz(z))         # length of a branch tilted by d, so that the tree keeps its outline
AIRY=.95                                  # below this height the tree is kept open: fewer branches, and none that dive to the floor
HOLLOW=1.80,2.90                            # heights between which the gaps may be filled more closely
STEP=[.060,.047,.042,.040]                 # metres between two branches: low down to the top
TURN=2.6                                    # compass angle of the first one
GOLD=math.pi*(3-math.sqrt(5)); az=TURN; z=Z0; i=0      # scattered up the trunk, each one a golden angle round from the one below: evenly spread, and never in rings
def rise(f): return math.radians(np.interp(f,[0,.35,.75,1],[7,14,32,54]))
LAYER=.75                                   # how much the branches draw together in height: 0 = evenly spread, 1 = in rings
lay_=np.random.default_rng(41); LEV=[Z0-.15]; WOB=[]
while LEV[-1]<HT: LEV.append(LEV[-1]+float(np.interp(LEV[-1],[.4,2.2,3.9],[.31,.25,.17]))*lay_.uniform(.75,1.25))
WOB=[(lay_.uniform(0,6.28),lay_.uniform(.10,.24),lay_.uniform(0,6.28),lay_.uniform(.04,.12)) for _ in LEV]
def layer(z,az):
    """Draws a height towards the nearest layer. Every layer tilts and waves its own way round the tree, so that none becomes a ring"""
    at=[l+(b-a)*(w*math.sin(az+p)+v*math.sin(2*az+q)) for (l,a,b),(p,w,q,v) in zip(((LEV[k],LEV[max(0,k-1)],LEV[min(len(LEV)-1,k+1)]) for k in range(len(LEV))),WOB)]; c=min(at,key=lambda x:abs(x-z)); return z+(c-z)*LAYER
while z<HT-.45:
    f=(z-Z0)/(HT-Z0); short=i%5==4; L=Lz(z)*(rng.uniform(.50,.74) if short else rng.uniform(.88,1.07)); d=(1 if i%2 else -1)*rng.uniform(.02,.16)*(1-.6*f); d*=.4 if d<0 and z<AIRY else 1; a=az+rng.uniform(-.22,.22)
    grow(layer(z,a)+rng.uniform(-.02,.02),a,slope(z,L,d),rise(f)+d); az+=GOLD; z+=np.interp(f,[0,.12,.6,1],STEP); i+=1
# the treetop: a slim point. The last climb winds round the bare trunk there, so shoots from below it rise on the outside
for k in range(110):                        # they are thin, so they may cross the player's view there, unlike the other branches
    z0=rng.uniform(3.0,3.46); a=k*GOLD+rng.uniform(-.2,.2); e=math.radians(rng.uniform(52,74)); l=rng.uniform(.22,.46); q=stem(z0,a,l,e)[4:].mean(0)
    if sum(np.linalg.norm(p+R[:,0]*.15*s-q)<.13 for _,p,R,s in INST)<5: bough(z0,a,l,e,.8,.36,.004)
for k in range(9): put(trunkP[-1]-V(0,0,.04+.022*k),V(math.cos(k*2.4)*.42,math.sin(k*2.4)*.42,1),.24+.022*k,0)
for k in range(120):                        # short sprays straight from the thin trunk
    z=rng.uniform(3.25,3.88); a=k*GOLD; e=rng.uniform(.45,1.2); l=min(.30,np.interp(z+.10,*SLIM)*math.hypot(1,e))*rng.uniform(.75,1.05); put(axis(z),V(math.cos(a),math.sin(a),e),max(.22,l/.30),rng.uniform(-.3,.3))
# where the trunk is closed: the branches sit closer together, over a skirt of young shoots all round
for bz in BLOCKS:
    f=(bz-Z0)/(HT-Z0); n0=len(BOUGHS); i0=len(INST); n1=0
    for k in range(9):
        for t in range(12):
            if bough(bz+rng.uniform(-.05,.05),2*math.pi*(k+rng.uniform(-.35,.35))/9,Lz(bz)*rng.uniform(.45,.85),rise(f)+rng.uniform(-.25,.20),1.15,.62): break
    for k in range(46):
        a=k*GOLD+rng.uniform(-.1,.1); h=V(math.cos(a),math.sin(a),0); b=axis(bz+rng.uniform(-.045,.045))+h*tr(bz)*.4; l=rng.uniform(.13,.24)*(1-.3*f); d=nrm(h+V(0,0,rng.uniform(-.15,.35))); P=np.array([b,b+d*l*.5,b+d*l-V(0,0,.02)])
        if not all(open_to_player(x,.055,.075,.036) and open_to_sag(x,.045,.030) for x in (b+d*l*t for t in np.linspace(.35,1,6))): continue
        j0=len(INST)
        for t,w in ((.35,.5),(.5,-.5),(.72,.25),(.95,0)): put(b+d*l*t,nrm(d+np.cross(V(0,0,1),h)*w),rng.uniform(.6,.85),rng.uniform(-.3,.3))
        if len(INST)>j0+1: grown(wood,P,[.0055,.004,.002],5,4,(.8,.8,.7),rings=4); n1+=1
        else: del INST[j0:],ITAG[j0:],IKEEP[j0:]
    print('trunk closed at %.2f: %d boughs, %d shoots, %d sprays'%(bz,len(BOUGHS)-n0,n1,len(INST)-i0))
# walkable limbs: bare on top, needles to the sides
for li,(lk,l) in enumerate(LM.items(),1):
    grown(wood,l.P,np.r_[[l.R(u) for u in np.linspace(0,11/13,12)],.010*l.f,.002],20,2.2,tag=li); q=np.cross(V(0,0,1),l.h)
    for u in np.arange(.26,1.0,.07/air(l.z)):
        for sd in (1,-1): p=l.at(u)+q*sd*l.R(u)*.5-V(0,0,l.R(u)*.5); put(p,l.h*.75+q*sd*.85+V(0,0,-.20),.72*(1.10-.40*u),sd*.2,keep=(.045,.085,.014),tag=li)
    put(l.P[-1]-V(0,0,.012),l.h+V(0,0,-.12),.6,0,True,tag=li)
    for u in np.arange(.36,1.0,.085/air(l.z)):                         # side branches that fill out the tree where the limbs are
        for sd in (1,-1):
            b=l.at(u)+q*sd*l.R(u)*.6-V(0,0,l.R(u)*.4); d=nrm(l.h*.70+q*sd*rng.uniform(.65,.95)+V(0,0,rng.uniform(-.22,-.08))); n_=(.52*l.L*(1-u)**.8+.16)*rng.uniform(.85,1.15)
            pts=np.array([b+d*n_*t+l.h*.10*n_*t*t+V(0,0,.05*n_*t*t) for t in np.linspace(0,1,5)])
            if not all(open_to_player(x,.030,.17,.034) and open_to_others(x,lk,.05,.03) for x in (pts[0]+(pts[-1]-pts[0])*t for t in np.linspace(.15,1,14))): continue
            j0=len(INST); m=max(2,int(round(n_/.10)))
            for j in range(m):
                t=(j+.6)/m; p=pts[0]+(pts[-1]-pts[0])*t; dd=nrm(pts[-1]-pts[0]); w=(1 if j%2 else -1)*rng.uniform(.3,.75) if j<m-1 else 0; c,sn=math.cos(w),math.sin(w)
                last=put(p,V(dd[0]*c-dd[1]*sn,dd[0]*sn+dd[1]*c,dd[2]+rng.uniform(-.10,.12)),rng.uniform(.75,1.02),rng.uniform(-.3,.3),keep=(.05,.09,.014),tag=li)
            TIPS.append((pts[-1]+dd*.2,pts[-1],n_)); TTAG.append(li); TIDX.append(len(INST)-1 if last is not None else -1); LSIDE.append((pts,lk,li,j0,len(INST),sd,len(TIPS)-1))
    for k in range(5):                                        # snapped-off dead twigs near the trunk
        u=rng.uniform(.12,.5); sd=rng.choice((-1,1)); b=l.at(u); d=nrm(q*sd+l.h*.6+V(0,0,rng.uniform(-.7,-.1))); grown(wood,[b,b+d*.05,b+d*rng.uniform(.07,.14)+V(0,0,.01)],[.0045,.003,.0014],6,4,(.8,.78,.75),tag=li,parent=on_limb(l),rings=4)
# where the walk leaves the tree bare: branches that start above or below the gap and slope into it
gaps=[(z,a+rng.uniform(-.15,.15),d) for z in np.arange(.70,3.55,.09) for a in np.arange(0,2*math.pi,2*math.pi/28) for d in (-.7,-.5,-.25,.0,.25,.5,.7)]; rng.shuffle(gaps); n0=len(BOUGHS); i0=len(INST)
for need,close in ((5,1),(3,1),(5,.5),(3,.5),(2,.62)):            # round the longest bare limb, what is still open after two rounds may be filled more closely
    KN=tree_of(np.array([p+R[:,0]*.15*s for _,p,R,s in INST]))
    for z,a,d in gaps:
        if close==1 and abs(d)>.6 or close<1 and not HOLLOW[0]<z<HOLLOW[1] or z>2.7 and need<5: continue
        el=rise((z-Z0)/(HT-Z0)); L=slope(z,Lz(z),d)*rng.uniform(.80,1.0); z=layer(z,a); P=stem(z,a,L,el+d)
        if crowded(z,a,close) or P[-1][2]<.62 or sum(len(KN.find_range(p,.15))<6 for p in P[2:])<need or not passes(P): continue
        if bough(z,a,L,el+d,1,close): KN=tree_of(np.array([p+R[:,0]*.15*s for _,p,R,s in INST]))
print('sloping into gaps: boughs',len(BOUGHS)-n0,'fronds',len(INST)-i0)
# ---------------- turn every spray to where it runs into the others the least ----------------
lifted=0; lr=np.random.default_rng(78)                                   # first the side branches: no two leave at the same angle, and none is quite straight
def sight(p,R,s): return min(k.find(p+(R[:,0]*x+R[:,1]*y)*s)[2] for k in (P_SEE,P_BODY) for x,y in ((.3,0),(.2,.07),(.2,-.07),(.1,0)))
def aside(p,R1,s,R0,p0): return sight(p,R1,s)>=min(.075,sight(p0,R0,s)-.003)          # no spray may come closer to the player's line of sight than it was
def swing(P,rows,w,yaw,curl,wave,shift=0):
    """Turn a side branch round its foot by w up and yaw sideways, and curve it; its sprays go along"""
    d=nrm(P[-1]-P[0]); L=np.linalg.norm(P[-1]-P[0]); ax=nrm(np.cross(d,V(0,0,1))); M=np.array(Matrix.Rotation(yaw,3,'Z')@Matrix.Rotation(w,3,Vector(ax))); d1=M@d; a1=M@ax; u1=np.cross(a1,d1); o=P[0]+shift
    def at_(x): q=M@(x-P[0]); t=float(q@d1)/L; return o+q+(u1*curl+a1*wave)*L*(t*t-.45*t)
    def turn_(R,t): h=(u1*curl+a1*wave)*(2*t-.45); x=nrm(R[:,0]+h); y=nrm(R[:,1]-x*(x@R[:,1])); return np.stack([x,y,np.cross(x,y)],1)
    Q=np.array([at_(P[0]+(P[-1]-P[0])*t) for t in np.linspace(0,1,5 if len(P)>3 else 4)])
    return Q,[(v,at_(p),turn_(M@R,float((p-P[0])@d)/L),s) for v,p,R,s in rows]
along_=lambda Q,n=14:[np.array([np.interp(u*(len(Q)-1),range(len(Q)),Q[:,k]) for k in range(3)]) for u in np.linspace(0,1,n)]
for n,(P,r,a,b) in enumerate(SIDE_):
    for t in range(6):
        bent,new=swing(P,INST[a:b],(1 if (n+t)%2 else -.75)*lr.uniform(.12,.52)*(1-.1*t),lr.uniform(-.25,.25),lr.uniform(-.16,.22),lr.uniform(-.18,.18))
        if bent[-1][2]<.14 or not all(open_to_player(x,.052,.065,.036) and open_to_sag(x,.042,.030) for x in along_(bent)): continue
        if not all(fits(p,R,s,False,k,0) for (_,p,R,s),k in zip(new,IKEEP[a:b])): continue
        if not all(aside(q[1],q[2],q[3],o[2],o[1]) for q,o in zip(new,INST[a:b])): continue
        INST[a:b]=new; P=bent; lifted+=1; break
    w0=len(wood.v),len(wood.f); flared(wood,P,np.linspace(r,.0018,len(P)),3,4,(.55,.6,.45),r/.50); SIDE_W.append((w0[0],len(wood.v),w0[1],len(wood.f)))
varied=0
for P,lk,li,a,b,sd,it in LSIDE:
    l=LM[lk]
    for t in range(16):
        f=1-.05*t; bent,new=swing(P,INST[a:b],lr.uniform(-.62,.10)*f,sd*lr.uniform(-.42,.55)*f,lr.uniform(-.12,.30)*f,lr.uniform(-.28,.28)*f,l.h*lr.uniform(-.034,.034))
        if not all(open_to_player(x,.030,.17,.034) and open_to_others(x,lk,.05,.03) for x in along_(bent)[2:]): continue
        if not all(fits(p,R,s,False,k,li) for (_,p,R,s),k in zip(new,IKEEP[a:b])): continue
        if not all(aside(q[1],q[2],q[3],o[2],o[1]) for q,o in zip(new,INST[a:b])): continue
        INST[a:b]=new; P=bent; varied+=1; TIPS[it]=(TIPS[it][0]+bent[-1]-TIPS[it][1],bent[-1],TIPS[it][2]); break
    w0=len(wood.v),len(wood.f); q=lr.uniform(.72,1.15); grown(wood,P,np.linspace(.0065*q,.002,len(P)),5,3,(.7,.7,.6),tag=li,parent=on_limb(l),rings=4); LSIDE_W.append((w0[0],len(wood.v),w0[1],len(wood.f)))
print('side branches of the limbs varied: %d of %d'%(varied,len(LSIDE)))
print('side branches lifted or lowered: %d of %d'%(lifted,len(SIDE_)))
CELL=.017; GO=TC-V(2.1,2.1,.3); GN=np.array([248,248,280]); room_=np.zeros(GN.prod(),np.int16); vr=np.random.default_rng(77)      # how many twigs pass through each little cube
GS=np.array([GN[1]*GN[2],GN[2],1]); cells=lambda P:np.unique(np.minimum(np.maximum(((P-GO)/CELL).astype(np.int64),0),GN-1)@GS)
for P in [*BOUGHS,*(l.P for l in LM.values())]:
    for a,b in zip(P[:-1],P[1:]): np.add.at(room_,cells(a+(b-a)*np.linspace(0,1,max(2,int(np.linalg.norm(b-a)/CELL)))[:,None]),1)
pts_of=lambda v,p,R,s:p+TWIG[v]@R.T*s
for v,p,R,s in INST: np.add.at(room_,cells(pts_of(v,p,R,s)),1)
crowd=lambda:np.mean([np.mean(room_[cells(pts_of(*q))]>1) for q in INST]); c0=crowd(); ORIG=[q[2] for q in INST]
for sweep in range(2):
    for i in vr.permutation(len(INST)):
        if IKEEP[i] is None: continue
        v,p,R,s=INST[i]; np.add.at(room_,cells(pts_of(v,p,R,s)),-1); best=(1e9,v,R); limb=ITAG[i]>0
        for k in range(8):
            if k==0: v1,R1,lean=v,R,0. if sweep else 14.                     # the first time round, staying flat has to be worth it
            else:
                pi,ya,ro=vr.uniform(-.42,.10 if limb else .50),vr.uniform(-.38,.38),vr.uniform(-.45,.45) if limb else vr.normal(0,.50); O=ORIG[i]; v1=int(vr.integers(NV))
                d=nrm(O[:,0]*math.cos(ya)+O[:,1]*math.sin(ya)); d=nrm(d*math.cos(pi)+V(0,0,1)*math.sin(pi)); R1=frame(d,roll=float(np.clip(ro,-1.1,1.1))); lean=0.
            sc=float(np.minimum(room_[cells(pts_of(v1,p,R1,s))],4).sum())/len(TWIG[v1])*130+lean
            if sc<best[0] and (k==0 or fits(p,R1,s,False,IKEEP[i],ITAG[i]) and aside(p,R1,s,ORIG[i],p)): best=(sc,v1,R1)
        INST[i]=(best[1],p,best[2],s); np.add.at(room_,cells(pts_of(*INST[i])),1)
print('sprays that share their space: %.1f%% -> %.1f%% of their twigs'%(c0*100,crowd()*100))
# ---------------- thin out the sprays where too many are stacked ----------------
CROWD=[.6,1.8,2.6,3.2,3.9],[7,5.5,4.2,3.4,3.2]      # heights, and the most sprays within 13 cm of one another there: airier towards the top. The tips stay, no twig loses more than half of its sprays, and the trunk stays closed where it should be
MID=np.array([p+R[:,0]*.15*s for _,p,R,s in INST]); SZ=np.array([s*s for *_,s in INST]); KM=tree_of(MID); NEAR=[[i for _,i,_ in KM.find_range(p,.13)] for p in MID]; load=np.array([SZ[n].sum() for n in NEAR])
free_=np.array([k is not None for k in IKEEP]); free_[[i for i in TIDX if i>=0]]=False; twig_=np.full(len(INST),-1); left=[]
for a,b in [t[2:4] for t in SIDE_]+[t[3:5] for t in LSIDE]: free_[b-1]=False; twig_[a:b]=len(left); left.append((b-a)//2)
most=np.array([float(np.interp(p[2],*CROWD))*(1.7 if math.hypot(p[0]-TC[0],p[1]-TC[1])<.32 and min(abs(p[2]-b) for b in BLOCKS)<.10 else 1) for p in MID]); gone=np.zeros(len(INST),bool)
while True:
    over=np.where(free_&~gone,load-most,-1); i=int(over.argmax())
    if over[i]<=0: break
    if twig_[i]>=0 and left[twig_[i]]<1: free_[i]=False; continue
    gone[i]=True; load[NEAR[i]]-=SZ[i]
    if twig_[i]>=0: left[twig_[i]]-=1
OWNB=np.full(len(INST),-1); OWNT=OWNB.copy()                            # which branch and which side twig each spray sits on
for k,b in enumerate(BO_): OWNB[b['i'][0]:b['i'][1]]=k
for k,t in enumerate([(*t[:1],0,*t[2:4]) for t in SIDE_]+[(t[0],0,*t[3:5]) for t in LSIDE]): OWNT[t[2]:t[3]]=k      # the side twigs of the walkable limbs come after the others
OWNB,OWNT=OWNB[~gone],OWNT[~gone]
new_=np.cumsum(~gone)-1; TIDX=[int(new_[i]) if i>=0 else -1 for i in TIDX]; INST,ITAG,IKEEP=([x for x,g in zip(X,gone) if not g] for X in (INST,ITAG,IKEEP))
room_[:]=0
for P in [*BOUGHS,*(l.P for l in LM.values())]:
    for a,b in zip(P[:-1],P[1:]): np.add.at(room_,cells(a+(b-a)*np.linspace(0,1,max(2,int(np.linalg.norm(b-a)/CELL)))[:,None]),1)
for q in INST: np.add.at(room_,cells(pts_of(*q)),1)
print('thinned out: %d sprays gone, %d left'%(gone.sum(),len(INST)))
TIPS=[(INST[i][1]+INST[i][2][:,0]*.3*INST[i][3],b,n) if i>=0 else (t,b,n) for (t,b,n),i in zip(TIPS,TIDX)]
def sag_uv(o,acc):                          # which limb each point hangs on, as a second set of texture coordinates
    ix=np.empty(len(o.data.loops),int); o.data.loops.foreach_get('vertex_index',ix); o.data.uv_layers.new(name='Sag').data.foreach_set('uv',np.array(acc.t,np.float32)[ix].ravel()); o.data.uv_layers.active=o.data.uv_layers['UVMap']
# ---------------- envelope ----------------
FT=np.array([p+R[:,0]*.3*s for _,p,R,s in INST]); FC=np.array([p+R[:,0]*.15*s for _,p,R,s in INST]); rad=lambda P:np.hypot(P[:,0]-TC[0],P[:,1]-TC[1])
def env(z,az=None):
    m=abs(FT[:,2]-z)<.11
    if az is not None:
        a=np.arctan2(FT[:,1]-TC[1],FT[:,0]-TC[0]); m&=abs((a-az+math.pi)%(2*math.pi)-math.pi)<.42
    return np.percentile(rad(FT[m]),86) if m.sum()>3 else Lz(z)
clear=lambda p,d:P_BODY.find(p)[2]>.055+d*.25 and P_CAM.find(p)[2]>.05+d*.4 and G_BODY.find(p)[2]>.04+d*.25
# ---------------- lights + ornaments ----------------
out=[i for i in range(len(FT)) if FC[i,2]<HT-.1 and rad(FT[i:i+1])[0]>.42*env(FT[i,2])]; rng.shuffle(out); B=[]; BTAG=[]; BI=[]
top_=[i for i in range(len(FT)) if 3.40<FC[i,2]<HT-.08 and rad(FT[i:i+1])[0]>.25*env(FT[i,2])]; rng.shuffle(top_); tip_=[i for i in range(len(FT)) if FC[i,2]>=3.52 and rad(FC[i:i+1])[0]>.025]; rng.shuffle(tip_)      # the treetop first: it has few places for lights
for n,i in enumerate([*tip_,*top_[:60],*out]):
    p=FC[i]+V(0,0,.018); tip=n<len(tip_)
    if clear(p,-.03 if tip else .12) and (not B or np.min(np.linalg.norm(np.array(B)-p,axis=1))>(.085 if tip else .125)): B.append(p); BTAG.append(ITAG[i]); BI.append(i)
    if len(B)>=540: break
def lathe(prof,seg,rib=0):
    v=[];uv=[]
    for (r_,z_) in prof:
        for j in range(seg+1): u=2*math.pi*j/seg; rr=r_*(1+rib*abs(math.cos(u*6))-rib*.5); v.append((rr*math.cos(u),rr*math.sin(u),z_)); uv.append((j/seg,z_))
    f=[(i*(seg+1)+j,i*(seg+1)+j+1,(i+1)*(seg+1)+j+1,(i+1)*(seg+1)+j) for i in range(len(prof)-1) for j in range(seg)]; return v,f,uv
ball=[(math.sin(t),-1-math.cos(t)) for t in np.linspace(.001,math.pi-.001,16)]
cap=[(.001,.30),(.03,.30),(.045,.26),(.045,.20),(.03,.16),(.17,.15),(.19,.12),(.19,-.02),(.17,-.04)][::-1]
drop=[(.001,-2.6),(.05,-2.45),(.16,-2.1),(.45,-1.65),(.80,-1.25),(.95,-.95),(.86,-.6),(.55,-.28),(.22,-.05),(.16,0)]
def parts(name,items):
    for sub,(v,f,uv),m in items: mesh(name+'__'+sub,v,f,uv,None,None,m)
parts('ball',[('body',lathe(ball,28),'bauble')]); parts('drop',[('body',lathe(drop,36,.10),'bauble')]); parts('cap',[('body',lathe(cap,14),'brass')])
def star(name,R,r,t,m,k=5):
    v=[(0,-t,0),(0,t,0)]+[((R if i%2==0 else r)*math.sin(math.pi*i/k),0,(R if i%2==0 else r)*math.cos(math.pi*i/k)) for i in range(2*k)]; f=[]
    for i in range(2*k): a=2+i;b=2+(i+1)%(2*k); f+=[(0,b,a),(1,a,b)]
    mesh(name,v,f,[(q[0],q[2]) for q in v],None,None,m,smooth=False)
star('topstar',.17,.075,.035,'starGold'); star('wstar__body',1,.45,.22,'woodorn')
bulb=[(.0002,.0181),(.0017,.0177),(.0031,.0166),(.0043,.0147),(.0051,.0118),(.0053,.0086),(.0048,.0050),(.0040,.0022),(.0032,0)][::-1]; mesh('bulb__body',*lathe(bulb,14)[:2],None,None,None,'bulbGlow')
HIDES=.9                                    # how far ornaments keep out of the way between the player's camera and the squirrel, in shares of their size
ORN=[]; OS=1.25; kinds=[('ball','red',.046),('ball','gold',.042),('drop','gold',.030),('ball','blue',.040),('ball','red',.034),('ball','green',.040),('drop','red',.028),('wstar','wood',.045),('ball','champ',.036)]
BALL=np.array([q for q in np.stack(np.meshgrid(*[np.linspace(-1,1,11)]*3,indexing='ij'),-1).reshape(-1,3) if q@q<=1])
def inside(c,s): return int(room_[cells(c+BALL*(s+.006))].sum())/(s/.045)**2               # how many twigs run through an ornament there
cand=[(t,b,g,i) for (t,b,_),g,i in zip(TIPS,TTAG,TIDX)]+[(FT[i],FC[i],ITAG[i],i) for i in out[::2]]
for most,(t,b,g,held) in ((m,c) for m in (4,9,15,30) for c in cand):                        # the roomiest spots first
    if len(ORN)>=360: break
    k=kinds[rng.integers(len(kinds))]; s=k[2]*OS*rng.uniform(.92,1.15)          # OS: overall ornament size
    p,cut=min(((q,inside(q-V(0,0,s*(1.3 if k[0]=='drop' else 1)),s)) for q in (t*u+b*(1-u)-V(0,0,.030) for u in (.45,.55,.65,.75,.85,.95))),key=lambda q:q[1])      # hangs where it has the most room
    if cut>most: continue
    if p[2]<.50 or p[2]>HT-.3 or not clear(p-V(0,0,s),.17+s): continue
    c=p-V(0,0,s*(1.4 if k[0]=='drop' else 1))
    if P_SEE.find(c)[2]<s*HIDES: continue
    c=p-V(0,0,s)
    if any(np.linalg.norm(c-o['c'])<.19 for o in ORN): continue
    ORN.append(dict(c=c,p=p,k=k[0],col=k[1],s=s,a=rng.uniform(0,6.28),g=g,held=held))
# sprays in the way of an ornament bend aside, except the ones that carry something
OC=np.array([o['c']-V(0,0,.3*o['s'] if o['k']=='drop' else 0) for o in ORN]); OR=np.array([o['s']+.007 for o in ORN]); fixed=set(BI)|{o['held'] for o in ORN}; hit=lambda P,near:int((np.linalg.norm(P[:,None]-OC[near][None],axis=2)<OR[near]).sum()); h0=h1=0
for i,(v,p,R,s) in enumerate(INST):
    near=np.flatnonzero(np.linalg.norm(OC-(p+R[:,0]*.15*s),axis=1)<OR+.24)
    if not len(near): continue
    n0=hit(pts_of(v,p,R,s),near); h0+=n0
    if not n0 or IKEEP[i] is None or i in fixed: h1+=n0; continue
    best=(n0*8.,n0,v,R)
    for k in range(28):
        d=nrm(R[:,0]+R[:,1]*vr.uniform(-.75,.75)+V(0,0,vr.uniform(-.55,.10 if ITAG[i] else .55))); R1=frame(d,roll=vr.uniform(-.6,.6)); v1=int(vr.integers(NV)); pt=pts_of(v1,p,R1,s); n=hit(pt,near); sc=n*8+float(np.minimum(room_[cells(pt)],4).mean())
        if sc<best[0] and fits(p,R1,s,False,IKEEP[i],ITAG[i]) and aside(p,R1,s,R,p): best=(sc,n,v1,R1)
    INST[i]=(best[2],p,best[3],s); h1+=best[1]
print('twig points inside ornaments: %d -> %d'%(h0,h1))
print('bulbs',len(B),'ornaments',len(ORN))
exec(open(HERE+'/skirt.py').read())         # opens up the lowest part
exec(open(HERE+'/fill.py').read())          # covers the bare places in the middle
WO=wood.obj('treeWood','bark'); sag_uv(WO,wood)
print('fronds',len(INST),'boughs',len(TIPS),'wood tris',len(WO.data.polygons)*2)
exec(open(HERE+'/strands.py').read())       # long strings of lights and garlands that hang free
exec(open(HERE+'/trim.py').read())          # wires between the lights, and tinsel garlands
exec(open(HERE+'/cords.py').read())         # what the ornaments hang from
exec(open(HERE+'/glimpse.py').read())       # lets the cat be seen from the lowest limbs
# ---------------- occlusion per frond ----------------
D=lambda p:0
cell={}; 
for q in FC: cell.setdefault(tuple((q/.12).astype(int)),[]).append(1)
dens=np.zeros(len(FC))
Rf=np.array([rad(FC[i:i+1])[0]/max(.15,env(FC[i,2])) for i in range(len(FC))]); AOv=np.clip(.42+.62*np.clip(Rf,0,1.05)**1.9,0,1)
g2=lambda p:[round(float(p[0]),4),round(float(p[2]),4),round(float(-p[1]),4)]    # to three.js axes
rows=[]
C=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
on=lambda g:[g] if g else []                                       # what hangs on a walkable limb sags with it
for (v,p,R,s),ao,g in zip(INST,AOv,ITAG): M=C@R@C.T*s; rows.append([v,round(float(ao),3)]+[round(float(x),4) for x in M.ravel()]+g2(p)+on(g))
json.dump(dict(center=g2(TC),height=HT,fronds=rows,bulbs=[g2(b)+on(g) for b,g in zip(B,BTAG)],hue=HUE,orn=[dict(p=g2(o['p']),k=o['k'],col=o['col'],s=round(o['s'],4),a=round(o['a'],2),on=o['g']) for o in ORN],
    scale=SCALE,play=play_json(BOUGHS),star=g2(trunkP[-1]+V(0,0,.12)),tinsel=[dict(on=k,p=[g2(p) for p in t]) for k,t in TINSEL]),open(AS+'tree.json','w'),separators=(',',':'))
bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=WORK+'/tree.glb',export_format='GLB',export_yup=True,export_animations=False,export_materials='EXPORT',export_vertex_color='ACTIVE',export_all_vertex_colors=True)
# ---------------- scene for baking / reference renders ----------------
col=bpy.data.collections.new('TreeInst'); bpy.context.scene.collection.children.link(col)
LOD=int(os.environ.get('BAKELOD',1))
for v,p,R,s in INST:
    o=bpy.data.objects.new('f',FR[v][LOD].data); o.matrix_world=Matrix.LocRotScale(Vector(p),Matrix(R.tolist()),Vector((s,s,s))); col.objects.link(o)
for o in ORN:
    q=bpy.data.objects.new('o_'+o['col'],bpy.data.objects[o['k']+'__body'].data.copy()); q.matrix_world=Matrix.LocRotScale(Vector(o['p']-(V(0,0,o['s']) if o['k']=='wstar' else 0)),Matrix.Rotation(o['a'],3,'Z'),Vector([o['s']]*3)); q.data.materials.clear(); q.data.materials.append(mat('orn_'+o['col'])); col.objects.link(q)
bm_=bpy.data.objects['bulb__body'].data
for b in B: q=bpy.data.objects.new('b',bm_); q.location=b; col.objects.link(q)
for o in list(bpy.data.objects):
    if o.name.startswith('frond') or o.name.endswith('__body') or o.name in ('wires','cords'): bpy.data.objects.remove(o)
bpy.data.objects['topstar'].location=trunkP[-1]+V(0,0,.12)
bpy.data.texts.new('bulbs').write(json.dumps([list(map(float,b)) for b in B]))
bpy.ops.wm.save_as_mainfile(filepath=WORK+'/tree.blend',compress=True)
print({f:os.path.getsize(f)//1024 for f in (WORK+'/tree.glb',AS+'tree.json')})
