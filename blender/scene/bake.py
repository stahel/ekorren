"""Lighting + Cycles. MODE=preview | light | finish | env | export"""
import bpy,bmesh,os,sys,json,math,addon_utils,numpy as np,time
import mathutils as M
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); AS=os.path.join(HERE,'../../demo/assets/'); W=os.environ['WORK']; MODE=os.environ.get('MODE','preview')
addon_utils.enable('cycles',default_set=True); bpy.ops.wm.open_mainfile(filepath=W+'/room.blend'); sc=bpy.context.scene
ROOM=[o for o in sc.objects if o.type=='MESH']; HULL=next(o for o in ROOM if o.name=='strawhull'); HULL.hide_render=MODE in('preview','env')     # only there to catch light: see swedish.py
MT=json.load(open(HERE+'/materials.json')); L=json.loads(sc['lights'])
sc.render.engine='CYCLES'; p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
for d in p.devices: d.use=d.type=='METAL'
cy=sc.cycles; cy.device='GPU'; cy.sample_clamp_indirect=4; cy.max_bounces=7; cy.diffuse_bounces=5; cy.caustics_reflective=cy.caustics_refractive=False
if MODE not in('export','finish'):
    with bpy.data.libraries.load(W+'/tree.blend') as (a,b): b.objects=a.objects; b.texts=['bulbs']
    for o in b.objects:
        if o: sc.collection.objects.link(o)
    BULBS=json.loads(bpy.data.texts['bulbs'].as_string())
lin=lambda c:tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)
def img(n,cs):
    f=W+'/tex/'+n; i=bpy.data.images.load(f+('.jpg' if os.path.exists(f+'.jpg') else '.png'),check_existing=True); i.colorspace_settings.name=cs; return i
def setup(mt,d):
    mt.use_nodes=True; nt=mt.node_tree; b=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'); t=lin(d['tint']); b.inputs['Base Color'].default_value=(*t,1); b.inputs['Roughness'].default_value=d.get('rough',.8); b.inputs['Metallic'].default_value=d.get('metal',0); src=None
    if 'tex' in d:
        x=nt.nodes.new('ShaderNodeTexImage'); x.image=img(d['tex']+'_c' if any(os.path.exists(W+'/tex/'+d['tex']+e) for e in ('_c.jpg','_c.png')) else d['tex'],'sRGB'); uv=nt.nodes.new('ShaderNodeUVMap'); uv.uv_map='UVMap'; nt.links.new(uv.outputs[0],x.inputs[0]); mx=nt.nodes.new('ShaderNodeVectorMath'); mx.operation='MULTIPLY'; nt.links.new(x.outputs[0],mx.inputs[0]); mx.inputs[1].default_value=t; nt.links.new(mx.outputs[0],b.inputs['Base Color']); src=mx.outputs[0]
        if 'nrm' in d and MODE in('preview','env'):
            y=nt.nodes.new('ShaderNodeTexImage'); y.image=img(d['tex']+'_n','Non-Color'); nt.links.new(uv.outputs[0],y.inputs[0]); nm=nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map='UVMap'; nm.inputs[0].default_value=d['nrm']; nt.links.new(y.outputs[0],nm.inputs[1]); nt.links.new(nm.outputs[0],b.inputs['Normal'])
    if 'emit' in d:
        if src: nt.links.new(src,b.inputs['Emission Color'])
        else: b.inputs['Emission Color'].default_value=(*t,1)
        b.inputs['Emission Strength'].default_value=d['emit']
for o in ROOM: setup(o.data.materials[0],MT[o.name])
def pm(n,c,r=.5,m=0,e=0):
    x=bpy.data.materials.get(n)
    if x: setup(x,dict(tint=c,rough=r,metal=m,**({'emit':e} if e else {})))
    return x
if MODE not in('export','finish'):
    x=pm('needles',(.2,.35,.2),.55); nt=x.node_tree; b=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'); a=nt.nodes.new('ShaderNodeVertexColor'); a.layer_name='Color'; nt.links.new(a.outputs[0],b.inputs['Base Color'])
    pm('bark',(.40,.31,.26),.9); pm('bulbGlow',(1,.80,.52),.5,0,25); pm('starGold',(1,.85,.55),.3,1,.6)
    for n,c,r,m in (('red',(.70,.06,.07),.15,.6),('gold',(.95,.76,.42),.22,1),('blue',(.05,.17,.55),.15,.6),('green',(.10,.42,.30),.15,.6),('wood',(.70,.55,.38),.7,0),('champ',(.92,.83,.72),.3,1)): pm('orn_'+n,c,r,m)
    def pt(p,e,c,r=.03):
        l=bpy.data.lights.new('l','POINT'); l.energy=e; l.color=c; l.shadow_soft_size=r; o=bpy.data.objects.new('l',l); o.location=p; sc.collection.objects.link(o)
    def area(p,t,sx,sy,e,c):
        l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=e; l.color=c; o=bpy.data.objects.new('a',l); o.location=p; o.rotation_euler=(M.Vector(t)-M.Vector(p)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; sc.collection.objects.link(o)
    WARM=(1,.66,.36); FIRE=(1,.42,.13); MOON=(.42,.60,1)
    for q in L['lamps']: pt(q,26,WARM,.05)
    for q in L['chand']: pt((q[0],q[1],q[2]+.03),7,(1,.70,.42),.015)
    for q in L['candles']: pt((q[0],q[1],q[2]+.02),.5,(1,.58,.25),.01)
    for q in L['stars']: pt(q,5,(1,.66,.36),.10)
    for q in L['advent']: pt(q,.8,(1,.64,.32),.008)
    f=L['fire']; area((f[0],f[1]-.16,f[2]+.08),(f[0],f[1]-2,f[2]+.25),.55,.45,75,FIRE); pt((f[0],f[1],f[2]+.10),14,FIRE,.06)
    area((1.95,3.52,2.0),(1.95,0,1.2),1.8,2.8,45,MOON); area((-3.92,-.6,2.0),(0,-.6,1.2),1.7,2.8,45,MOON)
    rg=np.random.default_rng(1); ix=rg.choice(len(BULBS),70,replace=False)
    for i in ix: q=BULBS[i]; d=M.Vector((q[0]-1.9,q[1]-1.75,0)); d.normalize(); pt(M.Vector(q)+d*.05,1.5,(1,.68,.36),.02)
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; g=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); g.inputs[1].default_value=0
def cam(p,t,lens): c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o; c.lens=lens; o.location=p; o.rotation_euler=(M.Vector(t)-M.Vector(p)).to_track_quat('-Z','Y').to_euler(); return c
if MODE=='preview':
    cy.samples=int(os.environ.get('SPP',48)); cy.use_denoising=True; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [e.identifier for e in sc.view_settings.bl_rna.properties['look'].enum_items] else 'None'; sc.view_settings.exposure=.6; sc.render.resolution_x=1000 ; sc.render.resolution_y=640
    VW={'wide':((-.6,-3.3,1.75),(.1,1.6,1.55),20),'left':((2.6,-2.6,1.7),(-2.6,1.6,1.1),22),'right':((-3.0,2.0,1.8),(2.6,-1.8,1.0),20),'fire':((-.7,.6,1.25),(-1.0,3.3,1.05),28),'hearth':((.3,.2,1.5),(-1.0,3.4,1.35),24),'sofa':((-1.0,-1.9,1.5),(-3.5,.6,.8),26),'chair':((-1.0,-1.5,1.45),(-3.6,-2.5,.75),26),'nook':((-2.35,-2.1,1.0),(-3.35,-2.62,.72),36),'clock':((.6,-1.2,1.55),(3.95,-1.75,1.25),22),'plan':((3.4,3.0,3.6),(-1.5,-1.6,0),16),'side':((1.2,-.9,1.5),(3.9,-.15,1.15),26),'table':((-.75,-.05,1.05),(-1.55,.35,.45),42),'shelf':((-1.4,.6,1.6),(-3.0,3.5,1.6),26),'back':((-1.1,1.0,1.6),(-1.1,-3.6,1.1),24),'goat':((-.75,1.0,.55),(.36,2.16,.28),38),'mat':((-.3,-1.2,1.7),(1.6,1.5,.1),30),'advent':((.6,2.3,1.0),(1.36,3.55,.68),45),'end':((-2.5,-2.5,1.72),(1.6,1.9,1.1),24)}
    for v in os.environ.get('VIEWS','wide,left').split(','): cam(*VW[v]); sc.render.filepath=f'{W}/r/room_{v}.png'; t=time.time(); bpy.ops.render.render(write_still=True); print(v,round(time.time()-t,1),'s')
exec(open(HERE+'/bake_steps.py').read()) if MODE!='preview' else None
