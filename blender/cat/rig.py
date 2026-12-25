"""Cat, stage 2: armature, skin weights, clips, cat.blend and cat.glb."""
import bpy,bmesh,os,sys,math,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import form as C
from form import V,rz,ry
from mathutils import Vector,Quaternion
WORK=os.environ['WORK']; OUT=os.environ.get('OUT',WORK); bpy.ops.wm.open_mainfile(filepath=WORK+'/cat.blend')
sc=bpy.context.scene; sc.render.fps=30; ob=bpy.data.objects['Cat']; me=ob.data; face=bpy.data.objects['CatFace']; h1=C.h1
ad=bpy.data.armatures.new('CatRig'); arm=bpy.data.objects.new('CatRig',ad); sc.collection.objects.link(arm); bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT')
def bone(n,a,b,par=None,deform=True):
    e=ad.edit_bones.new(n); e.head=Vector(a); e.tail=Vector(b); e.use_deform=deform; e.parent=ad.edit_bones.get(par) if par else None
bone('Root',(0,0,0),(0,.2,0),None,False); bone('Hips',(0,.42,.62),(0,.18,.63),'Root'); bone('Spine',(0,.18,.63),(0,-.10,.63),'Hips'); bone('Chest',(0,-.10,.63),(0,-.44,.67),'Spine')
bone('Neck',(0,-.44,.67),(0,-.66,.84),'Chest'); bone('Head',(0,-.66,.84),h1((0,-.95,1.0)),'Neck')
mouth_bones=('Jaw','Throat','Fangs','Tongue')
for n in mouth_bones:
    bone(n,h1(C.HINGE),h1(C.HINGE+V(0,-.08,0)),'Jaw' if n=='Tongue' else 'Head',False)
tj=[1,7,14,21,28,34,40]
for i in range(6): bone(f'Tail{i+1}',C.TAILC[tj[i]],C.TAILC[tj[i+1]],'Hips' if i==0 else f'Tail{i}')
AX={}
for s,n in ((1,'L'),(-1,'R')):
    M=np.array([s,1,1]); R=C.EAR_R(s); ey=h1(C.EYE*M); bone('Ear'+n,h1(C.EAR*M+R@V(0,0,-.03)),h1(C.EAR*M+R@V(0,0,.13)),'Head'); bone('Lid'+n,ey,ey+V(0,-.07,0),'Head'); AX[n]=C.SLIT(s)@V(1,0,0)
    f={k:v*M for k,v in C.FL.items()}; h={k:v*M for k,v in C.HL.items()}
    bone('ArmUpper'+n,f['shoulder'],f['elbow'],'Chest'); bone('ArmLower'+n,f['elbow'],f['wrist'],'ArmUpper'+n); bone('Hand'+n,f['wrist'],f['toe'],'ArmLower'+n)
    bone('Thigh'+n,h['hip'],h['knee'],'Hips'); bone('Shin'+n,h['knee'],h['ankle'],'Thigh'+n); bone('Foot'+n,h['ankle'],h['ball'],'Shin'+n); bone('Toes'+n,h['ball'],h['toe'],'Foot'+n)
    bone('ikF'+n,f['wrist'],f['toe'],'Root',False); bone('ikH'+n,h['ankle'],h['ball'],'Root',False)
bpy.ops.object.mode_set(mode='OBJECT')
# ---- weights: heat map on the coat, rigid face ----
for n in 'LR': ad.bones['Lid'+n].use_deform=False
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active=arm; bpy.ops.object.parent_set(type='ARMATURE_AUTO')
for n in 'LR': ad.bones['Lid'+n].use_deform=True
for n in mouth_bones: ad.bones[n].use_deform=True
defb=[b.name for b in ad.bones if b.use_deform]; B=defb.index; W=np.zeros((len(me.vertices),len(defb))); gi={g.index:B(g.name) for g in ob.vertex_groups}
for v in me.vertices:
    for g in v.groups: W[v.index,gi[g.group]]=g.weight
print('unweighted',int((W.sum(1)<.01).sum())); co=np.array([tuple(v.co) for v in me.vertices])
bad=np.nonzero(W.sum(1)<.01)[0]; good=np.nonzero(W.sum(1)>=.01)[0]
for i in bad: W[i]=W[good[((co[good]-co[i])**2).sum(1).argmin()]]
fz=np.clip((-.76-co[:,1])/.08,0,1)*(co[:,2]>.70); ears=[B('EarL'),B('EarR')]; e=W[:,ears].copy(); W*=(1-fz)[:,None]; W[:,B('Head')]+=fz*(1-e.sum(1)); W[:,ears]+=fz[:,None]*e
ed=np.array([tuple(e.vertices) for e in me.edges])
for _ in range(4):
    A=np.zeros_like(W); c=np.zeros(len(W)); np.add.at(A,ed[:,0],W[ed[:,1]]); np.add.at(A,ed[:,1],W[ed[:,0]]); np.add.at(c,ed.ravel(),1); W=.5*W+.5*A/c[:,None]
# The strip just under the upper lip folds back into the muzzle as the jaw drops.
p=(co+.09*C.PIV)/1.09
d=C.lip_depth(p)
def ramp(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)
mask=ramp(-.902,-.969,p[:,1])*ramp(.075,.041,abs(p[:,0]))*ramp(.76,.815,p[:,2])
jaw=ramp(-.001,.008,d)
throat=ramp(-.001,.0035,d)*ramp(.009,.004,d)
W[:,B('Jaw')]=mask*jaw*(1-throat)
W[:,B('Throat')]=mask*throat
W[:,B('Head')]-=W[:,B('Jaw')]+W[:,B('Throat')]
o=np.argsort(-W,axis=1)[:,4:]; np.put_along_axis(W,o,0,1); W[W<.01]=0; W/=W.sum(1)[:,None]
ob.vertex_groups.clear()
for j,n in enumerate(defb):
    g=ob.vertex_groups.new(name=n)
    for i in np.nonzero(W[:,j])[0]: g.add([int(i)],float(W[i,j]),'REPLACE')
grp={}
for g in face.vertex_groups:
    n=g.name[5:]; grp[g.index]='Fangs' if n.startswith('fang') else 'Tongue' if n=='tongue' else 'Lid'+n[3] if n.startswith('lid') else 'Ear'+n[4] if n.startswith('tuft') else 'Hand'+n[4] if n.startswith('claw') else 'Head'
own=[grp[v.groups[0].group] for v in face.data.vertices]; face.vertex_groups.clear()
for b in set(own): face.vertex_groups.new(name=b).add([i for i,x in enumerate(own) if x==b],1,'REPLACE')
face.parent=arm; face.modifiers.new('Armature','ARMATURE').object=arm
# ---- IK and posing ----
pb=arm.pose.bones
for n in 'LR':
    for low,t,end in (('ArmLower','ikF','Hand'),('Shin','ikH','Foot')):
        c=pb[low+n].constraints.new('IK'); c.target=arm; c.subtarget=t+n; c.chain_count=2; c.iterations=200; c=pb[end+n].constraints.new('COPY_ROTATION'); c.target=arm; c.subtarget=t+n
for b in pb: b.rotation_mode='QUATERNION'
REST={b.name:b.bone.matrix_local.to_3x3() for b in pb}; D=math.radians
def euler(x=0,y=0,z=0): return Quaternion((0,0,1),D(z))@Quaternion((0,1,0),D(y))@Quaternion((1,0,0),D(x))
def pose(f,P):
    """P: bone -> r=(x,y,z) degrees about the model's axes (or q), l=(x,y,z) offset in model space. +x tips the nose down"""
    for b in pb:
        if (b.name in mouth_bones) != ('Jaw' in P): continue
        d=P.get(b.name,{}); R=REST[b.name]; q=d.get('q') or euler(*d.get('r',(0,0,0))); b.rotation_quaternion=(R.transposed()@q.to_matrix()@R).to_quaternion(); b.location=R.transposed()@Vector(d.get('l',(0,0,0)))
        b.keyframe_insert('rotation_quaternion',frame=f); b.keyframe_insert('location',frame=f)
def lids(P,c):                                            # 0: open as far as the scowl allows, 1: shut
    for n in 'LR': P['Lid'+n]=dict(q=Quaternion(Vector(AX[n]),D(112*max(0,c))))
sin=lambda t:math.sin(2*math.pi*t); cos=lambda t:math.cos(2*math.pi*t); bump=lambda t,c,w:max(0,1-abs(((t-c+.5)%1)-.5)/w)
sm=lambda a,b,t:(lambda u:u*u*(3-2*u))(min(1,max(0,(t-a)/(b-a)))); hold=lambda t,a,b,w=.05:sm(a-w,a+w,t)-sm(b-w,b+w,t)
def tail(P,first,rest,up=0,side=0,t=0,lag=.10):
    for i in range(6): P[f'Tail{i+1}']=dict(r=((first if i==0 else rest)+up*sin(t-lag*i),0,side*(.4+.25*i)*sin(t-lag*i)))
def ears(P,back): P['EarL']=dict(r=(-back,back*.5,0)); P['EarR']=dict(r=(-back,-back*.5,0))
def foot(ph,duty,stride,lift):
    ph%=1
    if ph<duty: return -stride/2+stride*ph/duty,0,0
    u=(ph-duty)/(1-duty); e=u*u*(3-2*u); return stride/2-stride*e,lift*math.sin(math.pi*u)**.8,40*math.sin(2*math.pi*u)*(1 if u<.5 else .4)
def gait(P,t,ph,duty,stride,lift,y=(0,0)):
    for k,v in ph.items():
        i=k[2]=='H'; a,z,p=foot(t+v,duty,stride,lift); P[k]=dict(l=(-(1 if k[3]=='L' else -1)*.03,a+y[i],z+.12*max(0,math.sin(D(p)))),r=(p,0,0))
        if i: P['Toes'+k[3]]=dict(r=(-.5*p,0,0))
WALK=dict(ikHL=0,ikFL=.75,ikHR=.5,ikFR=.25)
def idle(t):
    P={}; b=sin(t*2); P['Hips']=dict(l=(0,0,.004*b)); P['Chest']=dict(r=(-.7*b,0,0)); P['Neck']=dict(r=(6,0,0)); P['Head']=dict(r=(4+b,0,0)); tail(P,8,-6,3,9,t*2); lids(P,max(bump(t,.3,.03),bump(t,.75,.03))); ears(P,8); return P
def walk(t):
    P={}; gait(P,t,WALK,.62,.46,.075); P['Hips']=dict(l=(0,0,.010*sin(2*t)-.015),r=(0,3*sin(t),4*sin(t+.1))); P['Spine']=dict(r=(0,-2*sin(t),-4*sin(t+.1))); P['Chest']=dict(r=(1.5*sin(2*t+.2),-2*sin(t),-3*sin(t)))
    P['Neck']=dict(r=(8,0,1.5*sin(t))); P['Head']=dict(r=(-2+1.5*sin(2*t+.3),0,1.5*sin(t))); tail(P,-31,2.5,2,7,t,.1); lids(P,0); ears(P,6); return P
def stalk(t):                                             # belly to the floor, eyes on the prey
    P={}; gait(P,t,WALK,.70,.36,.055); P['Hips']=dict(l=(0,.0,-.115+.006*sin(2*t)),r=(3,2*sin(t),4*sin(t+.1))); P['Spine']=dict(r=(2,0,-4*sin(t+.1))); P['Chest']=dict(r=(3,-2*sin(t),-3*sin(t)))
    P['Neck']=dict(r=(26,0,0)); P['Head']=dict(r=(-22,0,0)); tail(P,14,-5,0,0); P['Tail5']=dict(r=(-5,0,14*sin(2*t))); P['Tail6']=dict(r=(-5,0,24*sin(2*t-.1))); lids(P,-.25); ears(P,20); return P
def run(t):
    P={}; gait(P,t,dict(ikHL=0,ikHR=.92,ikFL=.52,ikFR=.43),.34,.80,.15,(.06,-.06)); g=cos(t-.02)
    P['Hips']=dict(l=(0,-.015*g,.05*sin(t-.1)-.05),r=(-6*sin(t+.1)+5*g,0,0)); P['Spine']=dict(r=(12*g,0,0)); P['Chest']=dict(r=(8*g-2*sin(t+.1),0,0)); P['Neck']=dict(r=(8-9*g+3*sin(t+.1),0,0)); P['Head']=dict(r=(-4-8*g+2*sin(t+.1),0,0)); tail(P,-14,-1.5,7,3,t,.12); lids(P,-.3); ears(P,34); return P
def sit(t):                                               # bolt upright, glaring; the tip of the tail says the rest
    P={}; b=sin(t*2); P['Hips']=dict(l=(0,-.10,-.335+.003*b),r=(-22,0,0)); P['Spine']=dict(r=(-9-.4*b,0,0)); P['Chest']=dict(r=(6,0,0)); P['Neck']=dict(r=(10,0,0)); P['Head']=dict(r=(15+b,0,0))
    for n,s in (('L',1),('R',-1)): P['ikF'+n]=dict(l=(-s*.035,.14,0)); P['ikH'+n]=dict(l=(s*.055,-.13,-.02)) 
    tail(P,14,2); fl=hold(t,.10,.34)+hold(t,.60,.78)
    for i in range(6): P[f'Tail{i+1}']=dict(r=((14,10,6,-4,-4,-6-20*fl*max(0,sin(t*8)))[i],0,(6,14,20,22,22+16*fl*sin(t*8),24+26*fl*sin(t*8-.15))[i]))
    lids(P,max(0,bump(t,.42,.03),bump(t,.90,.03))); ears(P,10+10*fl); return P
def reared(t,look=0,lean=0):                              # on the hind legs, with the front paws up among the branches
    P={}; b=sin(t*2); P['Hips']=dict(l=(0,.02-.05*lean,.055+.008*b),r=(-52,0,0)); P['Spine']=dict(r=(-14+2*lean,0,0)); P['Chest']=dict(r=(-6+4*lean+b,0,look*.15)); P['Neck']=dict(r=(38-8*lean,0,look*.3)); P['Head']=dict(r=(30-6*lean,look*.2,look*.6))
    for n,s in (('L',1),('R',-1)): P['ikF'+n]=dict(l=(-s*.02,.09-.05*lean,1.24+.05*lean),r=(-38,0,0)); P['ikH'+n]=dict(l=(s*.035,-.10,0))
    tail(P,38,-3,3,10,t); return P
def peek(t):
    P=reared(t,30*hold(t,.10,.38)-32*hold(t,.52,.82),.5+.5*sin(t-.1)); lids(P,max(-.15,bump(t,.44,.025),bump(t,.90,.025))); ears(P,-4); return P
def swipe(t):                                             # right, left, then a look at what that achieved
    P=reared(t,0,.6)
    for n,s,c in (('R',-1,.20),('L',1,.52)):
        up=sm(c-.17,c-.05,t)-sm(c-.02,c+.05,t); out=sm(c-.05,c+.03,t)-sm(c+.08,c+.20,t); l=P['ikF'+n]['l']; P['ikF'+n]=dict(l=(l[0]+s*.10*up-s*.12*out,l[1]+.10*up-.20*out,l[2]+.20*up+.06*out),r=(-38-50*up+45*out,0,0))
        P['Chest']['r']=tuple(a+b for a,b in zip(P['Chest']['r'],(3*out,0,s*(10*up-14*out)))); P['Head']['r']=tuple(a+b for a,b in zip(P['Head']['r'],(0,0,-s*(6*up-8*out))))
    lids(P,-.3+.75*hold(t,.80,.95)); ears(P,30); return P
def mixp(A,B,u):
    O={}
    for k in set(A)|set(B):
        a,b=A.get(k,{}),B.get(k,{}); q=lambda d:d.get('q') or euler(*d.get('r',(0,0,0))); O[k]=dict(q=q(a).slerp(q(b),u),l=tuple(Vector(a.get('l',(0,0,0))).lerp(Vector(b.get('l',(0,0,0))),u)))
    return O
def rearup(t):
    P=mixp(idle(0),peek(0),sm(.12,1,t)); d=bump(t,.18,.18); h=P['Hips']; h['l']=(0,h['l'][1]+.04*d,h['l'][2]-.09*d); return P
def reardown(t): P=mixp(peek(0),idle(0),sm(0,.72,t)); d=bump(t,.72,.24); h=P['Hips']; h['l']=(0,h['l'][1],h['l'][2]-.06*d); return P
def clip(name,n,fn,loop=True):
    arm.animation_data_create(); a=bpy.data.actions.new(name); a.use_fake_user=True; arm.animation_data.action=a
    for f in range(n+1): pose(f,fn((f/n)%1 if loop else f/n))
    tr=arm.animation_data.nla_tracks.new(); tr.name=name; st=tr.strips.new(name,0,a); st.name=name; tr.mute=True; arm.animation_data.action=None
# One independently sampled second, from closed through a grin to fully open.
def mouth(t):
    angle=34*t
    show=sm(0,.23,t)
    return dict(Jaw=dict(r=(angle,0,0),l=(0,0,.005*(1-show))), Throat=dict(r=(angle*.5,0,0),l=(0,.060*show,0)),
                Fangs=dict(l=(0,-.020*show,.005*show*(1-t))),
                Tongue=dict(l=(0,-.035*sm(.25,.58,t),.030*sm(.20,.60,t))))
clip('Mouth',30,mouth,False)
for a in (('Idle',90,idle),('Walk',30,walk),('Stalk',40,stalk),('Run',14,run),('Sit',150,sit),('RearUp',20,rearup,False),('Peek',120,peek),('Swipe',50,swipe),('RearDown',18,reardown,False)): clip(*a)
bpy.ops.object.select_all(action='DESELECT')
for o in (ob,face,arm): o.select_set(True)
for t in arm.animation_data.nla_tracks: t.mute=False
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT+'/cat.blend',compress=True)
bpy.ops.export_scene.gltf(filepath=OUT+'/cat.glb',export_format='GLB',use_selection=True,export_animation_mode='NLA_TRACKS',export_def_bones=True,export_force_sampling=True,export_optimize_animation_size=True,export_image_format='JPEG',export_image_quality=88,export_yup=True,export_tangents=False,export_attributes=True,export_vertex_color='MATERIAL',export_apply=False)
print('GLB kB',os.path.getsize(OUT+'/cat.glb')//1024)
