"""Stage 3: armature, skin weights, 8 clips, GLB export."""
import bpy,sys,os,math,numpy as np
from mathutils import Vector,Quaternion,Matrix
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import shape as S
from shape import V
WORK=os.environ['WORK']; OUT=os.environ.get('OUT',WORK)
bpy.ops.wm.open_mainfile(filepath=WORK+'/textured.blend')
sc=bpy.context.scene; sc.render.fps=30; ob=bpy.data.objects['Squirrel']; me=ob.data
part=np.empty(len(me.vertices),int); me.attributes['part'].data.foreach_get('value',part); names=ob['parts'].split(',')
# --- cartoon head: enlarge around the neck, fading in smoothly ---
PIV=V(0,-.40,.555)
def H(p,amt=.15):
    p=np.atleast_2d(np.asarray(p,float)); d=V(0,-.70,.71); t=np.clip(((p-V(0,-.36,.50))@d)/.13,0,1); t=t*t*(3-2*t)
    return p+(p-PIV)*(amt*t)[:,None]
h1=lambda p:H(p)[0]
co=np.array([tuple(v.co) for v in me.vertices]); cn=np.empty(len(me.loops)*3,np.float32); me.corner_normals.foreach_get('vector',cn)
headish=(part>0)&np.array(['claw' not in names[i] for i in part])
isH=headish|(co[:,1]<.2); co[isH]=H(co[isH]); me.vertices.foreach_set('co',co.ravel()); me.update(); me.normals_split_custom_set(cn.reshape(-1,3).tolist())
# --- bones ---
ad=bpy.data.armatures.new('SquirrelRig'); arm=bpy.data.objects.new('SquirrelRig',ad); sc.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT')
def bone(n,a,b,par=None,deform=True):
    e=ad.edit_bones.new(n); e.head=Vector(a); e.tail=Vector(b); e.use_deform=deform; e.parent=ad.edit_bones.get(par) if par else None; return e
bone('Root',(0,0,0),(0,.15,0),None,False)
bone('Hips',(0,.18,.375),(0,.05,.405),'Root'); bone('Spine',(0,.05,.405),(0,-.10,.405),'Hips'); bone('Chest',(0,-.10,.405),(0,-.27,.43),'Spine')
bone('Neck',(0,-.27,.43),(0,-.42,.565),'Chest'); bone('Head',(0,-.42,.565),h1((0,-.64,.66)),'Neck')
tj=[1,7,13,19,25,31,40]
for i in range(6): bone(f'Tail{i+1}',S.TAILC[tj[i]],S.TAILC[tj[i+1]],'Hips' if i==0 else f'Tail{i}')
LIDAX={}
for s,n in ((1,'L'),(-1,'R')):
    M=np.array([s,1,1]); ear=S.EAR*M
    bone('Ear'+n,h1(ear+V(0,0,-.03)),h1(ear+V(s*.03,.04,.17)),'Head')
    ey=h1(S.EYE*M); bone('Lid'+n,ey,ey+V(0,-.06,0),'Head'); LIDAX[n]=S.rz(s*.55)@V(1,0,0)
    f={k:v*M for k,v in S.FL.items()}; h={k:v*M for k,v in S.HL.items()}
    bone('ArmUpper'+n,f['shoulder'],f['elbow'],'Chest'); bone('ArmLower'+n,f['elbow'],f['wrist'],'ArmUpper'+n); bone('Hand'+n,f['wrist'],f['toe'],'ArmLower'+n)
    bone('Thigh'+n,h['hip'],h['knee'],'Hips'); bone('Shin'+n,h['knee'],h['ankle'],'Thigh'+n); bone('Foot'+n,h['ankle'],h['ball'],'Shin'+n); bone('Toes'+n,h['ball'],h['toe'],'Foot'+n)
    bone('ikF'+n,f['wrist'],f['toe'],'Root',False); bone('ikH'+n,h['ankle'],h['ball'],'Root',False)
bpy.ops.object.mode_set(mode='OBJECT')
# --- weights: heat map on the closed body, rigid for hard parts ---
import bmesh
tm=me.copy(); bm=bmesh.new(); bm.from_mesh(tm); bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[v for v in bm.verts if part[v.index]!=0],context='VERTS'); bm.to_mesh(tm); bm.free()
nf=int((part==0).sum()); assert len(tm.vertices)==nf and (part[:nf]==0).all()
to=bpy.data.objects.new('tmp',tm); sc.collection.objects.link(to)
for n in 'LR': ad.bones['Lid'+n].use_deform=False
bpy.ops.object.select_all(action='DESELECT'); to.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active=arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
for n in 'LR': ad.bones['Lid'+n].use_deform=True
defb=[b.name for b in ad.bones if b.use_deform]; W=np.zeros((len(part),len(defb)))
gi={g.index:defb.index(g.name) for g in to.vertex_groups}
for v in tm.vertices:
    for g in v.groups: W[v.index,gi[g.group]]=g.weight
print('unweighted body verts',int((W[:nf].sum(1)<.01).sum()))
# keep the face rigid; keep the tail off the back
B=lambda n:defb.index(n)
fz=np.clip((-.50-co[:nf,1])/.05,0,1)*(co[:nf,2]>.45); ears=[B('EarL'),B('EarR')]; e=W[:nf][:,ears].copy(); W[:nf]*=(1-fz)[:,None]; W[:nf,B('Head')]+=fz*(1-e.sum(1)); W[:nf][:,ears]; W[:nf,ears[0]]+=fz*e[:,0]; W[:nf,ears[1]]+=fz*e[:,1]
# laplacian smoothing
ed=np.array([tuple(e.vertices) for e in me.edges]); ed=ed[(ed<nf).all(1)]
for _ in range(3):
    A=np.zeros_like(W[:nf]); c=np.zeros(nf); np.add.at(A,ed[:,0],W[ed[:,1]]); np.add.at(A,ed[:,1],W[ed[:,0]]); np.add.at(c,ed[:,0],1); np.add.at(c,ed[:,1],1)
    W[:nf]=.5*W[:nf]+.5*A/c[:,None]
for i,n in enumerate(names):
    if i==0: continue
    if n.startswith('lid'): b='Lid'+n[-1]
    elif n.startswith('claw'): b=('Hand' if n[5]=='0' else 'Toes')+n[4]
    else: b='Head'
    W[part==i]=0; W[part==i,B(b)]=1
o=np.argsort(-W,axis=1)[:,4:]; np.put_along_axis(W,o,0,1); W[W<.01]=0; W/=W.sum(1)[:,None]
for j,n in enumerate(defb):
    g=ob.vertex_groups.new(name=n)
    for i in np.nonzero(W[:,j])[0]: g.add([int(i)],float(W[i,j]),'REPLACE')
bpy.data.objects.remove(to); ob.parent=arm; md=ob.modifiers.new('Armature','ARMATURE'); md.object=arm
me.attributes.remove(me.attributes['part']); del ob['parts']
print('final validate changed mesh:',me.validate(verbose=True))
# --- IK ---
pb=arm.pose.bones
for n in 'LR':
    for low,t,end in (('ArmLower','ikF','Hand'),('Shin','ikH','Foot')):
        c=pb[low+n].constraints.new('IK'); c.target=arm; c.subtarget=t+n; c.chain_count=2; c.iterations=200
        c=pb[end+n].constraints.new('COPY_ROTATION'); c.target=arm; c.subtarget=t+n
for b in pb: b.rotation_mode='QUATERNION'
REST={b.name:b.bone.matrix_local.to_3x3() for b in pb}
D=math.radians
def euler(x=0,y=0,z=0): return Quaternion((0,0,1),D(z))@Quaternion((0,1,0),D(y))@Quaternion((1,0,0),D(x))
def pose(f,P):
    """P: bone -> dict(r=(x,y,z) deg about model axes | q=Quaternion, l=(x,y,z) model-space offset)"""
    for b in pb:
        d=P.get(b.name,{}); R=REST[b.name]; q=d.get('q') or euler(*d.get('r',(0,0,0)))
        b.rotation_quaternion=(R.transposed()@q.to_matrix()@R).to_quaternion(); b.location=R.transposed()@Vector(d.get('l',(0,0,0)))
        b.keyframe_insert('rotation_quaternion',frame=f); b.keyframe_insert('location',frame=f)
def lids(P,c,base=-26):   # base: open pose, tucked up under the brow
    for n in 'LR': P['Lid'+n]=dict(q=Quaternion(Vector(LIDAX[n]),D(base+(122-base)*c)))
sin=lambda t:math.sin(2*math.pi*t); cos=lambda t:math.cos(2*math.pi*t)
bump=lambda t,c,w:max(0,1-abs(((t-c+.5)%1)-.5)/w)
sm=lambda a,b,t:(lambda u:u*u*(3-2*u))(min(1,max(0,(t-a)/(b-a))))
lerp=lambda a,b,u:a+(b-a)*u
def tail(P,base,wave=0,side=0,t=0,lag=.10,curl=0):
    for i in range(6): P[f'Tail{i+1}']=dict(r=((base if i<2 else curl)+wave*sin(t-lag*i),0,side*sin(t-lag*i)))
def foot(ph,duty,stride,lift,flex=35):
    ph%=1
    if ph<duty: return (-stride/2+stride*ph/duty,0,0)
    u=(ph-duty)/(1-duty); e=u*u*(3-2*u)
    return (stride/2-stride*e, lift*math.sin(math.pi*u)**.8, flex*math.sin(2*math.pi*min(1,u*1.0))*(1 if u<.5 else .5))
def clip(name,n,fn,loop=True):
    arm.animation_data_create(); a=bpy.data.actions.new(name); a.use_fake_user=True; arm.animation_data.action=a
    for f in range(n+1): pose(f,fn((f/n)%1 if loop else f/n))
    tr=arm.animation_data.nla_tracks.new(); tr.name=name; st=tr.strips.new(name,0,a); st.name=name; tr.mute=True; arm.animation_data.action=None

def idle(t):
    P={}; br=sin(t*2); look=18*(sm(.18,.26,t)-sm(.48,.55,t))-14*(sm(.60,.67,t)-sm(.88,.95,t))
    P['Hips']=dict(l=(0,0,.005*br-.004)); P['Spine']=dict(r=(-.8*br,0,0)); P['Chest']=dict(r=(-1.0*br,0,look*.12))
    P['Neck']=dict(r=(1.0*br,0,look*.35)); P['Head']=dict(r=(.8*br+2*bump(t,.35,.05),look*.25,look*.65))
    tail(P,1.5,2.2,5,t,.12)
    tw=bump(t,.40,.02)+bump(t,.45,.02); P['EarL']=dict(r=(14*tw,0,10*tw)); tw=bump(t,.76,.025); P['EarR']=dict(r=(14*tw,0,-10*tw))
    lids(P,max(bump(t,.22,.03),bump(t,.62,.03),bump(t,.69,.025))); return P
def gait(P,t,ph,duty,sF,sH,lF,lH,wide=(0,0),dy=(0,0)):
    for k,(b,s) in {'ikFL':('F',1),'ikFR':('F',-1),'ikHL':('H',1),'ikHR':('H',-1)}.items():
        i=b=='H'; y,z,p=foot(t+ph[k],duty,(sF,sH)[i],(lF,lH)[i]); z+=(.10,.20)[i]*max(0,math.sin(D(p)))   # keep toes clear of the surface at push-off
        P[k]=dict(l=(s*wide[i],y+dy[i],z),r=(p,0,0))
        if i: P['Toes'+k[-1]]=dict(r=(-.45*p,0,0))
def walk(t):
    P={}; gait(P,t,dict(ikHL=0,ikFL=.75,ikHR=.5,ikFR=.25),.62,.20,.20,.055,.05)
    P['Hips']=dict(l=(0,0,.008*sin(2*t)-.012),r=(0,3*sin(t),4*sin(t+.1))); P['Spine']=dict(r=(0,-2*sin(t),-4*sin(t+.1))); P['Chest']=dict(r=(1.5*sin(2*t+.2),-2*sin(t),-3*sin(t)))
    P['Neck']=dict(r=(-1.5*sin(2*t+.2),0,1.5*sin(t))); P['Head']=dict(r=(2*sin(2*t+.35),0,1.5*sin(t))); tail(P,1,2,5,t,.1); lids(P,0); return P
def run(t):
    # bounding gallop: hind pair pushes, body stretches, front pair catches, body gathers
    P={}; gait(P,t,dict(ikHL=0,ikHR=.93,ikFL=.52,ikFR=.44),.34,.38,.38,.10,.09,(.0,.02),(.035,-.04))
    g=cos(t-.02)                                   # +1 gathered, -1 stretched
    P['Hips']=dict(l=(0,-.01*g,.030*sin(t-.10)-.012),r=(-6*sin(t+.10)+3*g,0,0)); P['Spine']=dict(r=(9*g,0,0)); P['Chest']=dict(r=(7*g-2*sin(t+.10),0,0))
    P['Neck']=dict(r=(-8*g+3*sin(t+.1),0,0)); P['Head']=dict(r=(-7*g+3*sin(t+.1),0,0)); P['EarL']=P['EarR']=dict(r=(-22+7*sin(t+.2),0,0))
    tail(P,-9,6,0,t+.05,.11,-7); lids(P,0,-20); return P
def climb(t):
    P={}; gait(P,t,dict(ikHL=0,ikFR=.05,ikHR=.5,ikFL=.55),.56,.24,.24,.05,.045,(.105,.085),(-.06,-.02))
    P['Hips']=dict(l=(.012*sin(t),0,-.075+.006*sin(2*t)),r=(0,3*sin(t),7*sin(t+.05))); P['Spine']=dict(r=(0,0,-7*sin(t+.05))); P['Chest']=dict(r=(-2,0,-6*sin(t+.05)))
    P['Neck']=dict(r=(1,0,3*sin(t))); P['Head']=dict(r=(4+2*sin(2*t),0,4*sin(t))); tail(P,-14,3,6,t,.1,-4); lids(P,0); return P
def crouch(P,u):
    P['Hips']=dict(l=(0,.05*u,-.09*u),r=(-3*u,0,0)); P['Spine']=dict(r=(6*u,0,0)); P['Chest']=dict(r=(5*u,0,0)); P['Neck']=dict(r=(-4*u,0,0)); P['Head']=dict(r=(-6*u,0,0)); tail(P,8*u,curl=3*u); lids(P,.12*u); return P
def air(u,t=0):  # stretched flying pose
    P={}; w=sin(t)
    P['Hips']=dict(l=(0,-.02*u,.05*u),r=((-8+1.5*w)*u,0,0)); P['Spine']=dict(r=(-5*u,0,0)); P['Chest']=dict(r=(-3*u,0,0)); P['Neck']=dict(r=(3*u,0,0)); P['Head']=dict(r=(5*u,0,0))
    for n,s in (('L',1),('R',-1)):
        P['ikF'+n]=dict(l=(s*.045*u,(-.20+.012*w*s)*u,(.27+.012*w)*u),r=(-28*u,0,0)); P['ikH'+n]=dict(l=(s*.035*u,(.35+.012*w*s)*u,(.20-.01*w)*u),r=(125*u,0,0)); P['Toes'+n]=dict(r=(12*u,0,0)); P['Ear'+n]=dict(r=(-24*u,0,0))
    tail(P,-24*u,4*u,2*u,t,.12,-7*u); lids(P,0); return P
def mixp(A,B,u):
    O={}
    for k in set(A)|set(B):
        a,b=A.get(k,{}),B.get(k,{}); qa=a.get('q') or euler(*a.get('r',(0,0,0))); qb=b.get('q') or euler(*b.get('r',(0,0,0)))
        O[k]=dict(q=qa.slerp(qb,u),l=tuple(Vector(a.get('l',(0,0,0))).lerp(Vector(b.get('l',(0,0,0))),u)))
    for n in 'LR':      # a pitched hind foot needs height: never push toes through the surface
        k='ikH'+n
        if k in O:
            pitch=O[k]['q'].to_euler('XYZ').x; x,y,z=O[k]['l']; O[k]['l']=(x,y,max(z,.215*math.sin(max(0,min(pitch,math.pi/2)))))
    return O
def jumpstart(t): return crouch({},sm(0,.5,t)) if t<.55 else mixp(crouch({},1),air(1,0),sm(.55,1,t))
def fall(t): return air(1,t)
def land(t):
    if t<.28: return mixp(air(1,0),crouch({},1.05),sm(0,.28,t))
    u=(t-.28)/.72; return crouch({},1.05*(1-sm(0,.8,u))-.10*math.sin(math.pi*min(1,max(0,(u-.6)/.4))))
def sit(t):
    P={}; br=sin(t*2); nib=sin(t*12)*(sm(.08,.12,t)-sm(.50,.54,t)); lk=16*(sm(.58,.64,t)-sm(.86,.92,t))
    P['Hips']=dict(l=(0,.035,-.115+.004*br),r=(-36,0,0)); P['Spine']=dict(r=(-16-br*.6,0,0)); P['Chest']=dict(r=(-6,0,0)); P['Neck']=dict(r=(18,0,lk*.3)); P['Head']=dict(r=(34+1.6*nib,lk*.2,lk*.7))
    for n,s in (('L',1),('R',-1)):
        P['ikF'+n]=dict(l=(-s*.080,.035,.475+.006*nib*s+.004*br),r=(-15,0,s*-25)); P['ikH'+n]=dict(l=(s*.015,-.05,0))
    tail(P,24,1.5,3,t,.12,0); P['Tail1']=dict(r=(34,0,0)); lids(P,max(bump(t,.30,.03),bump(t,.60,.03))); return P
clip('Idle',120,idle); clip('Walk',24,walk); clip('Run',14,run); clip('Climb',12,climb)
clip('JumpStart',10,jumpstart,False); clip('JumpAir',24,fall); clip('Land',14,land,False); clip('Sit',120,sit)
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); arm.select_set(True)
for t in arm.animation_data.nla_tracks: t.mute=False
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT+'/squirrel.blend',compress=True)
bpy.ops.export_scene.gltf(filepath=OUT+'/squirrel.glb',export_format='GLB',use_selection=True,export_animation_mode='NLA_TRACKS',export_def_bones=True,
    export_force_sampling=True,export_optimize_animation_size=True,export_image_format='JPEG',export_image_quality=88,export_yup=True,export_tangents=False,export_attributes=True,export_apply=False)
print('GLB kB',os.path.getsize(OUT+'/squirrel.glb')//1024)
