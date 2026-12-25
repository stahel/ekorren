"""Set EXPRESSIONS=1 after expressions.py for the game rig's jaw poses.
Contact sheet of the cat in build/r/. env: BLEND, OUTP, VIEWS, CLIP + FRAMES (needs the rigged file), RES"""
import bpy,os,mathutils as M,numpy as np
W=os.environ['WORK']; G=os.environ.get
expressions=G('EXPRESSIONS')=='1'
os.makedirs(W+'/r',exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=G('BLEND',W+('/expressions.blend' if expressions else '/cat.blend'))); sc=bpy.context.scene
sc.render.resolution_x=sc.render.resolution_y=int(G('RES','480')); sc.eevee.taa_render_samples=16; sc.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; bg=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value=(.7,.75,.85,1); bg.inputs[1].default_value=.55
for r,e in (((.7,.25,-.5),2.4),((1.1,0,2.6),1.2)): l=bpy.data.lights.new('s','SUN'); l.energy=e; l.angle=.1; o=bpy.data.objects.new('s',l); o.rotation_euler=r; sc.collection.objects.link(o)
if expressions:
    sc.render.engine='CYCLES'
    sc.cycles.samples=24
    sc.cycles.use_denoising=True
    l=bpy.data.lights.new('Softbox','AREA')
    l.energy=7
    l.shape='DISK'
    l.size=.38
    o=bpy.data.objects.new('Softbox',l)
    sc.collection.objects.link(o)
    o.location=(-.65,-2.5,1.23)
    o.rotation_euler=(M.Vector((0,-.96,.97))-o.location).to_track_quat('-Z','Y').to_euler()
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam; cd.lens=70
V={'hero':((2.9,-4.6,1.9),(0,.1,.6)),'side':((6,.15,.9),(0,.15,.65)),'front':((0,-5,1.0),(0,0,.65)),'back':((-3,4.6,2),(0,.2,.6)),'face':((.8,-2.2,1.05),(0,-.88,.95)),'face0':((0,-2.3,.98),(0,-.88,.95)),'cheek':((1.5,-1.5,1.05),(0,-.88,.95)),'tall':((5.6,-3.6,1.3),(0,.1,.95))}
rig=bpy.data.objects.get('CatRig'); jobs=[(None,None)]
if G('CLIP'): jobs=[(c.split(':')[0],int(f)) for c in G('CLIP').split(' ') for f in c.split(':')[1].split(',')]; rig.animation_data.use_nla=False
if expressions:
    jobs=[(None,m.frame) for m in sorted(sc.timeline_markers,key=lambda m:m.frame)]
A=[]
for c,f in jobs:
    if c: a=bpy.data.actions[c]; rig.animation_data.action=a; rig.animation_data.action_slot=a.slots[0]; sc.frame_set(f)
    elif f is not None: sc.frame_set(f)
    for v in G('VIEWS','face0,face' if expressions else 'hero,side,front,back,face,face0').split(','):
        p,t=V[v]; cam.location=p; cam.rotation_euler=(M.Vector(t)-M.Vector(p)).to_track_quat('-Z','Y').to_euler(); sc.render.filepath=W+'/r/_'+G('OUTP','expressions' if expressions else 'cat')+'.png'; bpy.ops.render.render(write_still=True)
        i=bpy.data.images.load(W+'/r/_'+G('OUTP','expressions' if expressions else 'cat')+'.png',check_existing=False); a=np.empty(i.size[0]*i.size[1]*4,np.float32); i.pixels.foreach_get(a); A.append(a.reshape(i.size[1],i.size[0],4)[::-1])
if expressions:
    sc.frame_set(15)
    bpy.ops.wm.save_as_mainfile(filepath=W+'/jaw-preview.blend')
    views=len(A)//len(jobs)
    A=[a for i in range(views) for a in A[i::views]]
k=int(G('COLS','4' if expressions else '3'))
while len(A)%k: A.append(np.ones_like(A[0]))
s=np.vstack([np.hstack(A[i:i+k]) for i in range(0,len(A),k)])[::-1]; i=bpy.data.images.new('s',s.shape[1],s.shape[0]); i.pixels.foreach_set(s.ravel().copy()); i.filepath_raw=W+'/r/'+G('OUTP','expressions' if expressions else 'cat')+'.png'; i.file_format='PNG'; i.save(); os.remove(W+'/r/_'+G('OUTP','expressions' if expressions else 'cat')+'.png')
