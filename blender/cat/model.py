"""Cat, stage 1: sculpt -> mesh with eyes, lids, nose, whiskers and claws, UVs, painted coat. Saves build/cat.blend."""
import bpy,bmesh,os,sys,math,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import form as C
from form import S,V,rx,ry,rz
from mathutils import Vector
WORK=os.environ['WORK']; TRIS=int(os.environ.get('TRIS',18000)); SZ=int(os.environ.get('TEX',2048))
bpy.ops.wm.read_factory_settings(use_empty=True)
fld=S.Field(C.grid())
try: import openvdb as vdb
except ImportError: import pyopenvdb as vdb
g=vdb.FloatGrid(.2); g.copyFromArray(fld.F); pts,quads=g.convertToQuads(0.0)
me=bpy.data.meshes.new('Cat'); me.from_pydata((pts*S.VOX+S.LO).tolist(),[],quads.tolist()); me.validate()
ob=bpy.data.objects.new('Cat',me); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active=ob; ob.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
parts=sorted(bpy.data.objects,key=lambda o:-len(o.data.vertices)); print('components',[len(o.data.vertices) for o in parts][:6])
ob=parts[0]
for o in parts[1:]: bpy.data.objects.remove(o)
bpy.context.view_layer.objects.active=ob; me=ob.data
m=ob.modifiers.new('d','DECIMATE'); m.ratio=TRIS/(len(me.polygons)*2); bpy.ops.object.modifier_apply(modifier='d')
co=np.array([tuple(v.co) for v in me.vertices])
for _ in range(2): co-=fld.grad(co)*np.clip(fld(co),-.004,.004)[:,None]
me.vertices.foreach_set('co',co.ravel()); me.update()
fn=np.array([p.normal for p in me.polygons]); fc=np.array([p.center for p in me.polygons])
if (fn*fld.grad(fc)).sum(1).mean()<0: me.flip_normals()

# ---- hard parts: each gets one flat colour per vertex, no texture ----
hard=[]                                                   # name, mesh, colour function (local unit position -> rgb), roughness slot
def add(name,bm,col):
    m=bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(m); bm.free(); hard.append((name,m,col))
def tube(name,pts,rad,col,seg=4):
    bm=bmesh.new(); rings=[]; pts=[np.array(p,float) for p in pts]
    for i,p in enumerate(pts):
        t=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]; t/=np.linalg.norm(t); a=np.cross(t,(0,0,1) if abs(t[2])<.9 else (0,1,0)); a/=np.linalg.norm(a); b=np.cross(t,a)
        rings.append([bm.verts.new(p)] if rad[i]<=0 else [bm.verts.new(p+rad[i]*(a*math.cos(u)+b*math.sin(u))) for u in np.arange(seg)*2*math.pi/seg])
    for r,q in zip(rings,rings[1:]):
        for i in range(seg):
            j=(i+1)%seg; bm.faces.new([r[i],r[j],q[0]] if len(q)==1 else [r[i],r[j],q[j],q[i]])
    add(name,bm,col)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
mixc=lambda a,b,t:np.asarray(a)*(1-t)+np.asarray(b)*t
RIM=(.075,.040,.032)
# Blender preview of the amber iris and vertical pupil painted by demo/catlight.js.
def eye_color(q):
    x,_,z=q
    iris=mixc((1.,.83,.28),(.64,.34,.06),ss(.18,.76,math.hypot(x,z)))
    return mixc((.025,.016,.010),iris,ss(.60,1.32,math.hypot(x/.18,z/.60)))

for s,n in ((1,'L'),(-1,'R')):
    M=np.array([s,1,1]); look=C.LOOK(s)
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=32,v_segments=24,radius=1)
    # Put the poles at the sides so the vertex rings follow the pupil edges.
    for v in bm.verts:
        p=ry(math.pi/2)@np.array(v.co)
        p[1]*=1+.03*ss(.80,1,-p[1])
        v.co=C.EYE*M+look@p*C.EYE_R*.985
    add('eye'+n,bm,lambda p,center=C.EYE*M,look=look:eye_color(look.T@(p-center)/C.EYE_R))
    # the lid that shuts when it blinks waits under the brow
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=24,v_segments=14,radius=C.EYE_R*1.05); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<-1e-4],context='VERTS')
    A=C.SLIT(s)@rx(math.radians(-62)); pole=A@V(0,0,1)
    for v in bm.verts: v.co=C.EYE*M+A@np.array(v.co)
    add('lid'+n,bm,lambda p,s=s,pole=pole:mixc(RIM,(.86,.64,.44),ss(.06,.20,((p-C.EYE*np.array([s,1,1]))/C.EYE_R)@pole)))
    # whiskers: fine, curved, in rows, and a few above the eyes
    rg=np.random.default_rng(5)
    for t in range(9):
        row=t%4; x=.030+.011*(t//4)+.004*(row%2); z=.893-.0095*row; l=(.17+.15*rg.random())*(1 if t<7 else .7); b=V(s*x,-1.005+.35*max(0,x-.034),z); d=V(s,.10+.30*rg.random(),.16-.15*row+.10*(rg.random()-.5)); d/=np.linalg.norm(d)
        tube(f'whisk{n}{t}',[b+d*l*u+V(0,.22*l*u*u,-.42*l*u*u) for u in (0,.2,.45,.72,1)],[.0014,.0012,.0010,.0007,0],lambda p:(.93,.90,.85),3)
    for t in range(3):
        b=V(s*(.052+.014*t),-.952+.010*t,1.022+.006*t); d=V(s*(.25+.25*t),-.25,1); d/=np.linalg.norm(d); l=.13-.02*t; tube(f'brow{n}{t}',[b+d*l*u+V(s*.02,.35*l,-.10*l)*u*u for u in (0,.35,.7,1)],[.0011,.0009,.0006,0],lambda p:(.93,.90,.85),3)
    # tufts in the ears: long pale hairs from the inner edge, across the opening
    R=C.EAR_R(s); rg=np.random.default_rng(8)
    for t in range(22):
        z=-.004+.078*(t/21)**1.2; b=C.EAR*M+R@V(-s*np.interp(z,[0,.036,.072],[.062,.052,.038]),-.017,z); d=R@V(s*(.65+.5*rg.random()),-.50+.35*rg.random(),.25+.80*rg.random()); d/=np.linalg.norm(d); l=(.085-.45*max(z,0))*(.75+.4*rg.random())
        tube(f'tuft{n}{t}',[b+d*l*u+R@V(0,.10*l,.28*l)*u*u for u in (0,.35,.7,1)],[.0021,.0018,.0012,0],lambda p:(.93,.83,.71),3)
    for i,a in enumerate((-.45,-.15,.15,.45)):
        b=C.FL['wrist']*M+V(math.sin(a)*.118,-.132,-.096); tube(f'claw{n}{i}',[b,b+V(0,-.016,-.002),b+V(0,-.027,-.014)],[.006,.0045,0],lambda p:(.80,.72,.64),5)

# Two curved canines and a tongue, carried by the mouth rig.
for s,n in ((1,'L'),(-1,'R')):
    tube('fang'+n, [V(s*(.033-drop*.075),-.981+sweep,.868-drop)
         for drop,sweep in ((0,0),(.009,0),(.019,.001),(.028,.004),(.033,.007))],
         [.010,.009,.006,.003,0],lambda p:(.975,.916,.792),10)
bm=bmesh.new()
bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=12,radius=1)
for v in bm.verts: v.co=V(0,-.945,.838)+np.array(v.co)*V(.029,.040,.009)
add('tongue',bm,lambda p:(.81,.34,.42))

# ---- coat: UVs, regions, comb direction ----
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris()
bpy.ops.uv.smart_project(angle_limit=math.radians(55),island_margin=.003); bpy.ops.object.mode_set(mode='OBJECT'); me.shade_smooth()
# Add enough rings for the lips to part without refining the whole coat.
bm=bmesh.new()
bm.from_mesh(me)
edges=[e for e in bm.edges if all(abs(v.co.x)<.085 and v.co.y<-.94 and abs(C.lip_depth(np.array(v.co)))<.024 for v in e.verts)]
bmesh.ops.subdivide_edges(bm,edges=edges,cuts=4,use_grid_fill=True)
bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
bm.to_mesh(me)
bm.free()
me.update()
P=np.array([tuple(v.co) for v in me.vertices]); N=fld.grad(P,.009); me.normals_split_custom_set_from_vertices(N.tolist())
tags=['body','head','ear','leg','paw','tail','nose']; W=np.zeros((len(P),7)); Fl=np.zeros((len(P),3))
for pr in S.prims:
    w=np.exp(-np.clip(S.dist(pr,P),0,1)/.016); W[:,tags.index(pr['tag'])]+=w; Fl+=w[:,None]*pr['flow']
W/=W.sum(1)[:,None]+1e-9
D=np.linalg.norm(P[:,None]-C.TAILC[None],axis=2); ti=D.argmin(1); tt=np.gradient(C.TAILC,axis=0); tt/=np.linalg.norm(tt,axis=1)[:,None]
Fl=np.where((W[:,5]>.5)[:,None],tt[ti],Fl); hd=P-C.NOSE; hd/=np.linalg.norm(hd,axis=1)[:,None]+1e-9; Fl/=np.linalg.norm(Fl,axis=1)[:,None]+1e-9; Fl=Fl*(1-W[:,1:2])+hd*W[:,1:2]
bdy,hed,ear,leg,paw,tl,nz=W.T; ax=abs(P[:,0]); Q=np.stack([ax,P[:,1],P[:,2]],-1); nose=np.linalg.norm(P-C.NOSE,axis=1)
def lids(q):                                            # 1 on the edge of the opening between the lids, more outside it
    e=(q-C.OPEN(1))@C.SLIT(1); top=e[:,2]>0; return np.hypot(e[:,0]/C.SLIT_W,e[:,2]/np.where(top,C.LID_Y+.003,C.SLIT_H))+np.clip(e[:,1]-.03,0,1)*40
def cupped(q,n):
    e=(q-C.EAR)@C.EAR_R(1); return ss(1.05,.75,np.hypot(e[:,0]/np.interp(e[:,2],[-.03,.045,.135],[.074,.053,.016]),np.maximum(-.02-e[:,2],0)/.03))*ss(-.1,.5,-(np.stack([np.sign(q[:,0])*n[:,0],n[:,1],n[:,2]],-1)@C.EAR_R(1))[:,1])
ec=(Q-C.EAR)@C.EAR_R(1)
tuft=ear*ss(.030,-.012,ec[:,0])*ss(.105,.050,ec[:,2])*ss(-.05,.25,-(np.stack([N[:,0]*np.sign(P[:,0]+1e-9),N[:,1],N[:,2]],-1)@C.EAR_R(1))[:,1])       # long pale hairs across the inner edge of the ear
Fl=Fl*(1-tuft)[:,None]+np.stack([np.sign(P[:,0])*.75,np.full(len(P),-.25),np.full(len(P),.75)],-1)*tuft[:,None]
cup=ear*cupped(Q,np.stack([N[:,0]*np.sign(P[:,0]+1e-9),N[:,1],N[:,2]],-1)); lid=lids(Q)
ruff=ss(-.36,-.56,P[:,1])*ss(.42,.60,P[:,2])*(1-hed)                                             # long on the chest and neck
FL=bdy*(.066+.045*ruff+.020*ss(.45,.36,P[:,2]))+hed*(.0100+.060*ss(.09,.30,nose)**1.5)+ear*.012+leg*(.036+.034*ss(.12,.40,P[:,2]))+paw*.013+tl*(.060+.035*ss(0,.4,ti/40.))
mouth=np.minimum.reduce([(lambda a,b:(lambda t:np.hypot(ax-a[0]-t*(b[0]-a[0]),P[:,2]-a[1]-t*(b[1]-a[1])))(np.clip(((ax-a[0])*(b[0]-a[0])+(P[:,2]-a[1])*(b[1]-a[1]))/((b[0]-a[0])**2+(b[1]-a[1])**2),0,1)))(a,b) for a,b in zip(C.MOUTH,C.MOUTH[1:])])
FL*=ss(1.04,1.55,lid)*ss(.024,.040,nose)*(1-paw*ss(.03,.0,P[:,2]))*(1-.8*cup*(1-tuft))+tuft*.020
FL*=np.where(P[:,1]<-.94,ss(.001,.009,mouth),1)
# Keep fur out of the strip that unfolds into the mouth.
FL*=1-ss(-.91,-.94,P[:,1])*ss(.084,.069,ax)*ss(.019,.011,abs(C.lip_depth(P)-.004))
fd=Fl-N*(Fl*N).sum(1)[:,None]*.7; fd/=np.linalg.norm(fd,axis=1)[:,None]+1e-9; fv=fd*FL[:,None]
me.attributes.new('_FUR','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.stack([fv[:,0],fv[:,2],-fv[:,1]],-1).astype(np.float32).ravel())

# ---- paint: a marmalade tabby, worked out in 3D for every texel so that nothing seams ----
lt=np.array([list(p.loop_indices) for p in me.polygons]); lv=np.array([l.vertex_index for l in me.loops]); uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers.active.data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
T=np.full(SZ*SZ,-1,np.int32); BC=np.zeros((SZ*SZ,3),np.float32)
for f in range(len(lt)):
    a,b,c=uv[lt[f]]*SZ-.5; lo=np.maximum(np.floor(np.minimum(np.minimum(a,b),c)-1),0).astype(int); hi=np.minimum(np.ceil(np.maximum(np.maximum(a,b),c)+1),SZ-1).astype(int)
    X,Y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1)); det=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
    if abs(det)<1e-9: continue
    u=((X-a[0])*(c[1]-a[1])-(c[0]-a[0])*(Y-a[1]))/det; v=((b[0]-a[0])*(Y-a[1])-(X-a[0])*(b[1]-a[1]))/det; w=1-u-v; ins=np.minimum(np.minimum(u,v),w)
    ok=ins>-1.2/max(math.sqrt(abs(det)),1); ix=(Y*SZ+X)[ok]; take=(ins[ok]>=-1e-4)|(T[ix]<0); T[ix[take]]=f; BC[ix[take]]=np.stack([w,u,v],-1)[ok][take]
tex=np.nonzero(T>=0)[0]; vi=lv[lt[T[tex]]]; bc=BC[tex]; I=lambda A:np.einsum('ij,ij...->i...',bc,A[vi].astype(np.float32))
p=I(P); n=I(N); body,head,ear,leg,paw,tail,nz=I(W).T; cup=I(cup); tuft=I(tuft); ts=I(ti/40.); x,y,z=p.T; ax=abs(x)
Rn=np.random.default_rng(3).random((64,64,64)).astype(np.float32)
def noise(q):
    i=np.floor(q).astype(int); f=q-i; f=f*f*(3-2*f); o=0
    for a in (0,1):
        for b in (0,1):
            for c in (0,1): o=o+Rn[(i[:,0]+a)&63,(i[:,1]+b)&63,(i[:,2]+c)&63]*np.where(a,f[:,0],1-f[:,0])*np.where(b,f[:,1],1-f[:,1])*np.where(c,f[:,2],1-f[:,2])
    return o
big=noise(p*5+9); mid=noise(p*14); fine=noise(p*60); j=(fine-.5)*.03+(mid-.5)*.03
ORANGE,DARK,GOLD,CREAM,WHITE=(.830,.555,.310),(.535,.245,.085),(.890,.680,.460),(.930,.830,.700),(.975,.940,.880)
def mix(c,col,m): return c+(np.array(col,np.float32)-c)*np.clip(m,0,1)[:,None]
c=np.tile(np.array(ORANGE,np.float32),(len(tex),1)); up=n[:,2]
c=mix(c,(.690,.405,.190),(1-head)*ss(.2,.95,up+j*3)*.55); c=mix(c,GOLD,(1-tail)*ss(.15,-.5,up+j*4)*.8)                   # deeper along the back, paler underneath
# mackerel stripes: narrow, wavering, broken up, and never quite solid
gap=ss(.30,.62,noise(p*np.array([9,9,5])+31)); wob=(big-.5)*1.1+(mid-.5)*.35
wave=lambda s,w:ss(1-w-.24,1-w+.20,.5+.5*np.sin(s*2*np.pi)+(fine-.5)*.35)
c=mix(c,DARK,body*wave(y*9.5+wob+abs(z-.66)*1.4,.36)*ss(.34,.54,z+j)*ss(-.80,-.60,y)*(.45+.55*gap)*.95)
c=mix(c,DARK,body*ss(.060,.015,ax+j)*ss(.68,.78,z)*ss(-.60,-.35,y)*.65)
c=mix(c,DARK,leg*wave(z*11+wob+y*1.3,.32)*(.45+.55*gap)*.72*(1-.7*ss(.5,-.5,np.sign(x)*n[:,0])))
c=mix(c,DARK,tail*wave(ts*9+.2+wob*.3,.42)*.75); c=mix(c,DARK,tail*ss(.88,.97,ts)*.8)
c=mix(c,WHITE,np.clip(body+leg*.5,0,1)*ss(-.50,-.64,y+j)*ss(.92,.84,z+j)*ss(.17,.09,ax+j*1.5)*.95)                        # bib
c=mix(c,CREAM,body*ss(-.45,-.9,up+j*3)*.8); c=mix(c,WHITE,paw*ss(.125,.075,z+j*1.5)*.95)                                 # belly, socks
# face
def seg(a,b,q):
    a=np.array(a);b=np.array(b); t=np.clip(((q-a)@(b-a))/((b-a)@(b-a)),0,1); return np.linalg.norm(q-a-t[:,None]*(b-a),axis=1)
fq=np.stack([ax,z],-1); line=lambda *L:np.minimum.reduce([seg(a,b,fq) for a,b in zip(L,L[1:])]); jj=(fine-.5)*.012+(mid-.5)*.010
front=head*ss(-.70,-.80,y); crown=head*ss(.985,1.02,z)
for L,w in ((((.013,1.010),(.017,1.050),(.012,1.12)),.0055),(((.030,1.012),(.040,1.045),(.036,1.12)),.0065),(((.062,1.018),(.070,1.055),(.066,1.12)),.0065)): c=mix(c,DARK,crown*ss(w+.007,w-.002,line(*L)+jj)*1.0)     # the M and the lines over the head
c=mix(c,DARK,front*ss(.010,.002,line((.036,1.012),(.068,1.030),(.108,1.038))+jj)*.60)                                     # frowning brow
side=np.stack([y,z],-1)
for L in (((-.875,.960),(-.80,.965),(-.70,.93)),((-.900,.915),(-.82,.905),(-.72,.86))): c=mix(c,DARK,head*ss(.095,.125,ax)*ss(.013,.003,np.minimum(seg(L[0],L[1],side),seg(L[1],L[2],side))+jj)*.95)
pale=np.maximum(ss(1.30,.90,np.hypot(np.maximum(ax-.022,0)/.056,(z-.868)/.046)+jj*8),ss(.055,.028,line((0,.835),(.035,.815))+jj)); c=mix(c,WHITE,front*pale*ss(-.90,-.95,y)*.92)
c=mix(c,WHITE,head*ss(.862,.835,z+j*.6)*ss(.135,.080,ax+j)*.95)      # throat
ld=lids(np.stack([ax,y,z],-1)); c=mix(c,CREAM,front*ss(2.1,1.35,ld)*.80); c=mix(c,(.14,.075,.055),head*ss(1.15,1.05,ld)*np.maximum(ss(.88,1.0,ld),ss(1.17,1.06,np.linalg.norm(np.stack([ax,y,z],-1)-C.EYE,axis=1)/C.EYE_R)))      # dark rims: the edge of the lids, and right at the eyeball
c=mix(c,(.14,.075,.055),front*ss(.0055,.0015,line((.034,.945),(.026,.928))+jj*.3)*ss(-.93,-.95,y)*.30)                    # inner corner of the eye
c=mix(c,(.20,.085,.070),front*ss(-.92,-.95,y)*ss(.0038,.0012,line(*C.MOUTH))*.92)
depth=C.lip_depth(p)
c=mix(c,(.20,.035,.060),front*ss(-.92,-.95,y)*ss(.074,.060,ax)*ss(-.003,0,depth)*ss(.011,.008,depth))
for px,pz in ((.028,.889),(.040,.886),(.052,.880),(.030,.879),(.043,.876),(.054,.870),(.034,.869)): c=mix(c,(.42,.24,.15),front*ss(.0028,.0008,np.hypot(ax-px,z-pz))*.45)
lea=ss(1.12,.92,np.hypot(ax/(.014+.012*ss(.899,.922,z)),(z-C.NOSE[2]-.001)/.0165))*ss(-.991,-1.006,y); c=mix(c,(.880,.560,.500),lea); c=mix(c,(.52,.25,.20),lea*ss(.55,.95,np.hypot(ax/.024,(z-.914)/.017))*.35); c=mix(c,(.10,.04,.035),ss(.0070,.0035,np.hypot(ax-.0125,(z-.909)*1.2))*(y<-.99))
c=mix(c,(.930,.700,.610),cup*1.2); c=mix(c,CREAM,tuft*.5); c=mix(c,DARK,ear*(1-cup)*ss(1.10,1.20,z+j)*.45)
def aof(q,nn):
    o=0
    for d,wt in ((.02,.3),(.05,.3),(.09,.25),(.13,.15)): o=o+wt*np.clip(1-fld(q+nn*d)/d,0,1)
    return 1-o
c*=(1+(fine-.5)*.16+(big-.5)*.14+(mid-.5)*.10)[:,None]; c*=1-((1-aof(p,n))*(1-.6*cup))[:,None]*np.array([.36,.46,.52]); c=np.clip(c,0,1)
img=np.zeros((SZ*SZ,3),np.float32)+np.array(ORANGE,np.float32); img[tex]=c; have=np.zeros(SZ*SZ,bool); have[tex]=1; img=img.reshape(SZ,SZ,3); have=have.reshape(SZ,SZ)
for _ in range(8):
    for d,a in ((1,0),(-1,0),(1,1),(-1,1)): r=np.roll(have,d,a)&~have; img[r]=np.roll(img,d,a)[r]; have=have|r
im=bpy.data.images.new('cat_basecolor',SZ,SZ); px=np.ones((SZ,SZ,4),np.float32); px[...,:3]=img; im.pixels.foreach_set(px.ravel()); im.filepath_raw=WORK+'/cat_basecolor.png'; im.file_format='PNG'; im.save(); im.pack()
def material(name,rough):
    mt=bpy.data.materials.new(name); mt.use_nodes=True; bs=next(x for x in mt.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); bs.inputs['Roughness'].default_value=rough; return mt,mt.node_tree,bs
mt,nt,bs=material('CatFur',.88); t=nt.nodes.new('ShaderNodeTexImage'); t.image=im; nt.links.new(t.outputs[0],bs.inputs['Base Color']); me.materials.append(mt)
# ---- the hard parts as a second mesh with vertex colours; the group name says which bone carries a part ----
mats=[]
for nme,r in (('CatEyes',.08),('CatTrim',.62)):
    mt,nt,bs=material(nme,r); a=nt.nodes.new('ShaderNodeVertexColor'); a.layer_name='Color'; nt.links.new(a.outputs[0],bs.inputs['Base Color']); mats.append(mt)
lin=lambda c:np.where(np.asarray(c)<=.04045,np.asarray(c)/12.92,((np.asarray(c)+.055)/1.055)**2.4)
av=[];af=[];ac=[];am=[];grp=[];o=0
for nme,m,col in hard:
    av+=[tuple(v.co) for v in m.vertices]; af+=[[i+o for i in q.vertices] for q in m.polygons]; ac+=[(*lin(col(np.array(v.co))),1) for v in m.vertices]; am+=[0 if nme.startswith('eye') else 1]*len(m.polygons); grp.append((nme,o,o+len(m.vertices))); o+=len(m.vertices)
hm=bpy.data.meshes.new('CatFace'); hm.from_pydata(av,[],af); hm.update(); hm.shade_smooth(); hm.color_attributes.new('Color','FLOAT_COLOR','POINT').data.foreach_set('color',np.array(ac,np.float32).ravel())
for m in mats: hm.materials.append(m)
uvl=hm.uv_layers.new(name='UVMap'); eyeuv=np.zeros((len(av),2),np.float32)       # on the eyes: where each point is, seen from ahead
for nme,a,b in grp:
    if nme.startswith('eye'): sg=1 if nme=='eyeL' else -1; q=((np.array(av[a:b])-C.EYE*V(sg,1,1))/C.EYE_R)@C.LOOK(sg); eyeuv[a:b]=np.stack([q[:,0]*.5+.5,np.where(q[:,1]<0,.5-q[:,2]*.5,2)],-1)
uvl.data.foreach_set('uv',eyeuv[[l.vertex_index for l in hm.loops]].ravel())
hm.polygons.foreach_set('material_index',am); ho=bpy.data.objects.new('CatFace',hm); bpy.context.collection.objects.link(ho)
for nme,a,b in grp: ho.vertex_groups.new(name='part_'+nme).add(list(range(a,b)),1,'REPLACE')
for m,far in ((me,1),(hm,0)):                             # enlarge the head, keep the normals
    q=np.array([tuple(v.co) for v in m.vertices]); isH=np.array([far or not any(a<=i<b and k.startswith('claw') for k,a,b in grp) for i in range(len(q))],bool); q[isH]=C.H(q[isH]); cn=np.empty(len(m.loops)*3,np.float32); m.corner_normals.foreach_get('vector',cn)
    m.vertices.foreach_set('co',q.ravel()); m.update(); m.normals_split_custom_set(cn.reshape(-1,3).tolist())
print('TRIS coat',len(me.polygons),'face',sum(len(q.vertices)-2 for q in hm.polygons),'texels',len(tex)/SZ/SZ,'fur',FL.max())
bpy.ops.wm.save_as_mainfile(filepath=WORK+'/cat.blend')
