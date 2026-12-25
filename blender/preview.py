"""Render turnaround sheet. env: BLEND, OUTP, optional VIEWS, CLIP/FRAMES"""
import bpy,os,math,mathutils as M
W=os.environ['WORK']; bpy.ops.wm.open_mainfile(filepath=W+'/'+os.environ.get('BLEND','textured.blend'))
sc=bpy.context.scene; sc.render.resolution_x=sc.render.resolution_y=int(os.environ.get('RES',560)); sc.eevee.taa_render_samples=24
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; bg=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value=(.62,.72,.85,1); bg.inputs[1].default_value=.6
sc.view_settings.view_transform='Standard'
def sun(r,e,c):
    l=bpy.data.lights.new('s','SUN'); l.energy=e; l.color=c; l.angle=.1; o=bpy.data.objects.new('s',l); o.rotation_euler=r; sc.collection.objects.link(o)
sun((.7,.25,-.5),2.6,(1,.95,.86)); sun((1.1,0,2.6),1.6,(.8,.88,1))
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam; cd.lens=70
V={'tailz':((.3,-1.0,1.75),(0,.70,1.12)),'hero':((1.9,-3.3,1.5),(0,.1,.62)),'side':((4.2,.15,.8),(0,.15,.62)),'front':((0,-4.2,.8),(0,0,.62)),'back':((-2.2,3.6,1.6),(0,.15,.62)),
   'face':((.75,-2.0,.85),(0,-.55,.66)),'face0':((0,-2.2,.70),(0,-.55,.66)),'feet':((1.6,-1.6,.5),(0,-.05,.18)),'top':((.01,-1.2,4.4),(0,.1,.4))}
ob=bpy.data.objects.get('SquirrelRig'); fr=[None]
if os.environ.get('CLIP'):
    ob.animation_data.use_nla=False; a=bpy.data.actions[os.environ['CLIP']]; ob.animation_data.action=a
    if a.slots: ob.animation_data.action_slot=a.slots[0]
    fr=[int(x) for x in os.environ['FRAMES'].split(',')]
for f in fr:
    if f is not None: sc.frame_set(f)
    for v in os.environ.get('VIEWS','hero,side,front,back,face,face0').split(','):
        p,t=V[v]; cam.location=p; cam.rotation_euler=(M.Vector(t)-M.Vector(p)).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=f"{W}/r/{os.environ.get('OUTP','p')}_{f if f is not None else ''}{v}.png"; bpy.ops.render.render(write_still=True)
import numpy as np, glob
fs=[f"{W}/r/{os.environ.get('OUTP','p')}_{f if f is not None else ''}{v}.png" for v in os.environ.get('VIEWS','hero,side,front,back,face,face0').split(',') for f in fr]
A=[]
for f in fs:
    i=bpy.data.images.load(f); a=np.empty(i.size[0]*i.size[1]*4,np.float32); i.pixels.foreach_get(a); A.append(a.reshape(i.size[1],i.size[0],4)[::-1])
c=int(os.environ.get('COLS',3)); 
while len(A)%c: A.append(np.ones_like(A[0]))
s=np.vstack([np.hstack(A[k:k+c]) for k in range(0,len(A),c)])[::-1]
i=bpy.data.images.new('s',s.shape[1],s.shape[0]); i.pixels.foreach_set(s.ravel().copy()); i.filepath_raw=f"{W}/r/{os.environ.get('OUTP','p')}_sheet.png"; i.file_format='PNG'; i.save()
