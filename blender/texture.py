"""Stage 2: paint basecolor / normal / ORM in 3D space so nothing seams. Saves textured.blend."""
import bpy,sys,os,numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import shape as S
from shape import V
WORK=os.environ['WORK']; SZ=int(os.environ.get('TEX',2048)); OUT=WORK
bpy.ops.wm.open_mainfile(filepath=WORK+'/mesh.blend')
ob=bpy.data.objects['Squirrel']; me=ob.data; fld=S.Field(np.load(WORK+'/grid.npy'))
names=ob['parts'].split(',')
nv=len(me.vertices); P=np.array([tuple(v.co) for v in me.vertices]); N=np.empty((nv,3))
cn=np.empty(len(me.loops)*3,np.float32); me.corner_normals.foreach_get('vector',cn); cn=cn.reshape(-1,3)
part=np.empty(nv,int); me.attributes['part'].data.foreach_get('value',part)
lt=np.array([list(p.loop_indices) for p in me.polygons]); lv=np.array([l.vertex_index for l in me.loops])
uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers.active.data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
N[lv]=cn
# --- region weights + fur flow at vertices ---
tags=['body','head','ear','leg','paw','tail']; W=np.zeros((nv,6)); Fl=np.zeros((nv,3))
for pr in S.prims:
    d=S.dist(pr,P); w=np.exp(-np.clip(d,0,1)/.012); W[:,tags.index(pr['tag'])]+=w; Fl+=w[:,None]*pr['flow']
W/=W.sum(1)[:,None]+1e-9
D=np.linalg.norm(P[:,None]-S.TAILC[None],axis=2); ti=D.argmin(1); tt=np.gradient(S.TAILC,axis=0); tt/=np.linalg.norm(tt,axis=1)[:,None]
rad=P-S.TAILC[ti]; rad/=np.linalg.norm(rad,axis=1)[:,None]+1e-9
Fl=np.where((W[:,5]>.5)[:,None],tt[ti]+.45*rad,Fl)
hd=P-S.NOSE; hd/=np.linalg.norm(hd,axis=1)[:,None]+1e-9
Fl=Fl/(np.linalg.norm(Fl,axis=1)[:,None]+1e-9); hw=W[:,1:2]; Fl=Fl*(1-hw)+hd*hw
tailr=D.min(1)/np.maximum(S.TAILCR[ti],.15); tails=ti/40.
# --- fur for squirrel-fur.js: comb direction x strand length per vertex (glTF attribute _FUR, Y up) ---
def ramp(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
ax_=abs(P[:,0]); bdy,hed,ear_,leg_,paw_,tl_=W.T
nose_=np.linalg.norm((P-S.NOSE)*[1,.8,1],axis=1); eye_=np.linalg.norm(np.stack([ax_,P[:,1],P[:,2]],-1)-S.EYE,axis=1)
FL=bdy*.050+hed*(.007+.024*ramp(.05,.26,nose_))+ear_*(.011+.034*ramp(.845,.94,P[:,2]))+leg_*.026+paw_*.008+tl_*(.045+.075*ramp(0,.25,tails))
FL*=ramp(S.EYE_R+.005,S.EYE_R+.038,eye_)*ramp(.022,.05,nose_)*(1-paw_*ramp(.03,.0,P[:,2])); FL[part!=0]=0; FL[np.isin(part,[i for i,k in enumerate(names) if k.startswith('lid')])]=.012   # short fur on the eyelids
fd=Fl-N*(Fl*N).sum(1)[:,None]*.6; fd/=np.linalg.norm(fd,axis=1)[:,None]+1e-9
fv=fd*FL[:,None]; at=me.attributes.new('_FUR','FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',np.stack([fv[:,0],fv[:,2],-fv[:,1]],-1).astype(np.float32).ravel())
print('fur length',FL[part==0].min(),FL.max())
# --- rasterise to texels ---
T3=np.full((SZ*SZ,),-1,np.int32); BC=np.zeros((SZ*SZ,3),np.float32)
for f in range(len(lt)):
    a,b,c=uv[lt[f]]*SZ-.5
    x0,y0=np.floor(np.minimum(np.minimum(a,b),c)-1).astype(int); x1,y1=np.ceil(np.maximum(np.maximum(a,b),c)+1).astype(int)
    x0=max(x0,0);y0=max(y0,0);x1=min(x1,SZ-1);y1=min(y1,SZ-1)
    X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); det=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
    if abs(det)<1e-9: continue
    u=((X-a[0])*(c[1]-a[1])-(c[0]-a[0])*(Y-a[1]))/det; v=((b[0]-a[0])*(Y-a[1])-(X-a[0])*(b[1]-a[1]))/det; w=1-u-v
    inside=np.minimum(np.minimum(u,v),w); ln=np.sqrt(abs(det)); ok=inside>-1.2/max(ln,1)
    idx=(Y*SZ+X)[ok]; strict=inside[ok]>=-1e-4; take=strict|(T3[idx]<0)
    T3[idx[take]]=f; BC[idx[take]]=np.stack([w,u,v],-1)[ok][take]
tex=np.nonzero(T3>=0)[0]; vi=lv[lt[T3[tex]]]; bc=BC[tex]
I=lambda A:np.einsum('ij,ij...->i...',bc,A[vi].astype(np.float32))
p=I(P); n=I(N); n/=np.linalg.norm(n,axis=1)[:,None]; w=I(W); flow=I(Fl); tr=I(tailr); ts=I(tails); pt=part[vi[:,0]]
flow-=n*(flow*n).sum(1)[:,None]; flow/=np.linalg.norm(flow,axis=1)[:,None]+1e-6
# uv tangent frame per texel
fa=lt[T3[tex]]; e1=P[lv[fa[:,1]]]-P[lv[fa[:,0]]]; e2=P[lv[fa[:,2]]]-P[lv[fa[:,0]]]; d1=uv[fa[:,1]]-uv[fa[:,0]]; d2=uv[fa[:,2]]-uv[fa[:,0]]
det=(d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]); det=np.where(abs(det)<1e-12,1e-12,det)
Tn=(e1*d2[:,1:]-e2*d1[:,1:])/det[:,None]; Bt=(e2*d1[:,:1]-e1*d2[:,:1])/det[:,None]
Tn-=n*(Tn*n).sum(1)[:,None]; Tn/=np.linalg.norm(Tn,axis=1)[:,None]+1e-9; Bt-=n*(Bt*n).sum(1)[:,None]; Bt/=np.linalg.norm(Bt,axis=1)[:,None]+1e-9
Tn=Tn.astype(np.float32);Bt=Bt.astype(np.float32)
print('texels',len(tex)/SZ/SZ)
# --- 3D noise + strand noise (line integral along the fur flow) ---
R=np.random.default_rng(3).random((64,64,64)).astype(np.float32)
def vnoise(q):
    i=np.floor(q).astype(np.int32); f=q-i; f=f*f*(3-2*f); i&=63; j=(i+1)&63; x,y,z=f.T
    a=R[i[:,0],i[:,1],i[:,2]]*(1-x)+R[j[:,0],i[:,1],i[:,2]]*x; b=R[i[:,0],j[:,1],i[:,2]]*(1-x)+R[j[:,0],j[:,1],i[:,2]]*x
    c=R[i[:,0],i[:,1],j[:,2]]*(1-x)+R[j[:,0],i[:,1],j[:,2]]*x; d=R[i[:,0],j[:,1],j[:,2]]*(1-x)+R[j[:,0],j[:,1],j[:,2]]*x
    return (a*(1-y)+b*y)*(1-z)+(c*(1-y)+d*y)*z
def strands(q,fl,freq,L,k=9):
    s=0
    for t in np.linspace(-.5,.5,k): s=s+vnoise((q+fl*(t*L))*freq+17)
    return np.clip((s/k-.5)*2.6+.5,0,1)
def fur(q,fl): return .45*strands(q,fl,290,.030)+.33*strands(q,fl,150,.045)+.22*strands(q,fl,62,.080)
def par(fn,*A):
    ch=np.array_split(np.arange(len(tex)),32)
    with ThreadPoolExecutor(6) as ex: return np.concatenate(list(ex.map(lambda c:fn(*[a[c] for a in A]),ch)))
isf=pt==0; eps=.0022
p32=p.astype(np.float32); fl32=flow.astype(np.float32)
h0=par(fur,p32,fl32); hx=par(fur,p32+eps*Tn,fl32); hy=par(fur,p32+eps*Bt,fl32)
big=par(lambda q:.6*vnoise(q*14)+.4*vnoise(q*31),p32)
# AO from the sculpt
def aof(q,nn):
    o=0
    for d,wt in ((.012,.30),(.03,.30),(.06,.25),(.09,.15)): o=o+wt*np.clip(1-fld(q+nn*d)/d,0,1)
    return 1-o
ao=par(aof,p,n)
# --- colour ---
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def mix(c,col,m): return c+(np.array(col,np.float32)-c)*np.clip(m,0,1)[:,None]
body,head,ear,leg,paw,tail=w.T
j=(h0-.5)*.05+(big-.5)*.05                 # ragged, furry colour borders
RUS=(.66,.335,.150); DARK=(.40,.185,.085); GOLD=(.80,.53,.28); CREAM=(.955,.905,.815); SOCK=(.38,.175,.085); GREY=(.50,.40,.31)
c=np.tile(np.array(RUS,np.float32),(len(tex),1))
x,y,z=p.T; ax=np.abs(x)
c=mix(c,DARK,(1-tail)*ss(.35,1.0,n[:,2]+j*3)*ss(.13,.02,ax+j)*.75)
c=mix(c,GOLD,(1-tail)*ss(.35,-.35,n[:,2]+j*4)*.55)
c=mix(c,GREY,(body+.5*leg)*(1-tail)*ss(.35,.8,np.abs(n[:,0])+j*4)*ss(.10,.90,big)*.28)      # grizzled flanks, without hard patches
yk=[-.76,-.70,-.62,-.54,-.46,-.40,-.32,-.2,0,.19,.36]; zk=[.572,.566,.560,.545,.53,.50,.47,.33,.325,.24,.23]
zl=np.interp(y,yk,zk); narrow=np.interp(y,[-.76,-.6,-.45,-.32,-.1,.3],[.2,.2,.13,.092,.12,.12])
bm=ss(.018,-.018,z-zl+j)*ss(narrow+.02,narrow-.02,ax+j)*(1-tail)*(1-ear)
bm=np.where(y>-.30,bm*(1-np.clip(leg*1.5+paw*2,0,1)),bm*(1-paw))
c=mix(c,CREAM,bm)
inner=(leg+paw)*ss(.35,.8,-np.sign(x)*n[:,0]+j*3)*ss(.10,.17,z+j); c=mix(c,CREAM,inner*.9)
c=mix(c,SOCK,np.clip(paw*1.3,0,1)*.80+leg*ss(.13,.05,z+j)*.6)
# face
eye=np.stack([ax,y,z],-1)-S.EYE; er=np.linalg.norm(eye,axis=1)
c=mix(c,CREAM,isf*ss(S.EYE_R+.024,S.EYE_R+.012,er+j*.5+.007*np.sin(np.arctan2(eye[:,2],-eye[:,1])*2)))
c=mix(c,(.13,.055,.03),isf*ss(S.EYE_R+.0075,S.EYE_R+.0035,er))
c=mix(c,CREAM,head*ss(.055,.035,np.linalg.norm(np.stack([ax-.045,(y+.71)*.7,z-.566],-1),axis=1)+j*.4)*.9)
def seg(a,b):
    q=np.stack([ax,z],-1); a=np.array(a);b=np.array(b); t=np.clip(((q-a)@(b-a))/((b-a)@(b-a)),0,1); return np.linalg.norm(q-a-t[:,None]*(b-a),axis=1)
mouth=np.minimum.reduce([seg((0,.575),(0,.548)),seg((0,.548),(.022,.538)),seg((.022,.538),(.046,.541)),seg((.046,.541),(.064,.556))])
c=mix(c,(.20,.07,.05),isf*ss(.0050,.0026,mouth)*ss(-.60,-.63,y)*.95)
# ears
Rr=S.rz(-.45)@S.ry(.20)@S.rx(-.18); q=(np.stack([ax,y,z],-1)-S.EAR-V(0,0,.042))@Rr
cup=ear*ss(1,.72,np.sqrt((q[:,0]/.040)**2+(q[:,2]/.076)**2)+j*2)*ss(.2,.6,-(n*(np.stack([np.sign(x)*Rr[0,1],np.full_like(x,Rr[1,1]),np.full_like(x,Rr[2,1])],-1))).sum(1))
c=mix(c,(.93,.62,.50),cup*.95); c=mix(c,DARK,ear*ss(.875,.95,z+j)*.85)
# tail: russet, darker along the middle of the back, lighter towards the end; every hair turns golden at its tip in squirrel-fur.js
c=mix(c,DARK,tail*ss(.09,.0,ax+j*.6)*.45*ss(.95,.5,ts)); c=mix(c,GOLD,tail*ss(.45,1.,ts+j*.6)*.45)
c*=(1+isf*((h0-.5)*.16+(big-.5)*.10))[:,None]          # faint: the strands bring their own contrast
c*=np.where(isf[:,None],1-(1-ao[:,None])*np.array([.34,.46,.52]),1)
rough=.92-.10*h0; nz=np.where(isf,1.,0.)*(1-.55*paw)*(1-.8*ss(S.EYE_R+.008,S.EYE_R+.005,er))
# hard parts
pn=np.array([k.rstrip('0123456789') for k in names]); pk=pn[pt]
def setp(m,col,r):
    c[m]=np.array(col,np.float32); rough[m]=r; ao[m]=1
for s,nm in ((1,'eyeL'),(-1,'eyeR')):
    m=pk==nm; d=(p[m]-S.EYE*V(s,1,1))/S.EYE_R
    g=V(s*.62,-.77,.10); g/=np.linalg.norm(g); a=np.degrees(np.arccos(np.clip(d@g,-1,1)))
    col=np.tile(np.array((.055,.025,.018),np.float32),(m.sum(),1))
    low=ss(.25,-.75,d[:,2]); col=mix(col,(.42,.185,.06),ss(31,35,a)*ss(62,46,a)*(.35+.65*low))   # iris
    def spot(v,r,cc,k,col):
        v=np.array(v,float); v/=np.linalg.norm(v); return mix(col,cc,ss(r+2.5,r-2.5,np.degrees(np.arccos(np.clip(d@v,-1,1))))*k)
    col=spot(g+V(-.05,0,.48),12.5,(1,1,1),1,col); col=spot(g+V(.26,.05,-.36),6,(1,.93,.85),.65,col)
    c[m]=col; rough[m]=.12; ao[m]=1
for nm in ('lidL','lidR'): m=pk==nm; setp(m,(.62,.27,.09),.9); c[m]*=(1+(h0[m]-.5)*.4)[:,None]; sg=1 if nm=='lidL' else -1; pole=S.rz(sg*.55)@S.rx(np.radians(-58))@V(0,0,1); c[m]=mix(c[m],(.10,.045,.03),ss(.20,.12,((p[m]-S.EYE*V(sg,1,1))/S.EYE_R)@pole))
m=pk=='nose'; setp(m,(.30,.125,.115),.38); q=np.stack([ax,z],-1)[m]-V(.012,.587); c[m]=mix(c[m],(.07,.02,.02),ss(.0072,.0045,np.linalg.norm(q*[1,1.3],axis=1))*(y[m]<-.76))
for k,col,r in (('toothL',(.98,.95,.86),.35),('toothR',(.98,.95,.86),.35),('whiskL',(.20,.12,.09),.7),('whiskR',(.20,.12,.09),.7),('clawL',(.15,.09,.075),.45),('clawR',(.15,.09,.075),.45)): setp(pk==k,col,r)
c=np.clip(c,0,1)
# normals from strand height
st=.42*nz; gx=(hx-h0)*st; gy=(hy-h0)*st; nn=np.stack([-gx,-gy,np.full_like(gx,.22)],-1); nn/=np.linalg.norm(nn,axis=1)[:,None]
def image(name,vals,cs,fill):
    img=np.zeros((SZ*SZ,3),np.float32)+np.array(fill,np.float32); img[tex]=vals; have=np.zeros(SZ*SZ,bool); have[tex]=1
    img=img.reshape(SZ,SZ,3); have=have.reshape(SZ,SZ)
    for _ in range(8):                      # dilate for mip bleed
        for d,a in ((1,0),(-1,0),(1,1),(-1,1)):
            r=np.roll(have,d,a)&~have; img[r]=np.roll(img,d,a)[r]; have=have|r
    im=bpy.data.images.new(name,SZ,SZ); im.colorspace_settings.name=cs
    px=np.ones((SZ,SZ,4),np.float32); px[...,:3]=img; im.pixels.foreach_set(px.ravel()); im.filepath_raw=f'{OUT}/{name}.png'; im.file_format='PNG'; im.save(); im.pack(); return im
A=image('squirrel_basecolor',c,'sRGB',RUS); B=image('squirrel_normal',nn*.5+.5,'Non-Color',(.5,.5,1)); C=image('squirrel_orm',np.stack([np.clip(.35+.65*ao,0,1),rough,np.zeros_like(rough)],-1),'Non-Color',(1,.9,0))
mt=bpy.data.materials.new('SquirrelFur'); mt.use_nodes=True; nt=mt.node_tree; bs=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED')
def tx(im): t=nt.nodes.new('ShaderNodeTexImage'); t.image=im; return t
nt.links.new(tx(A).outputs[0],bs.inputs['Base Color']); sep=nt.nodes.new('ShaderNodeSeparateColor'); orm=tx(C); nt.links.new(orm.outputs[0],sep.inputs[0])
nt.links.new(sep.outputs[1],bs.inputs['Roughness']); nt.links.new(sep.outputs[2],bs.inputs['Metallic'])
nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tx(B).outputs[0],nm.inputs['Color']); nt.links.new(nm.outputs[0],bs.inputs['Normal'])
grp=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree'); grp.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
gn=nt.nodes.new('ShaderNodeGroup'); gn.node_tree=grp; nt.links.new(sep.outputs[0],gn.inputs[0])
me.materials.clear(); me.materials.append(mt); mt.use_backface_culling=False
bpy.ops.wm.save_as_mainfile(filepath=WORK+'/textured.blend')
