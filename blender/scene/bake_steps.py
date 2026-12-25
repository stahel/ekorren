SHELL=['floor','wallpaint','whitewash','ceiling','trim','rug','treemat','soot','hearth']; NOL=['outside','shade','paperstar','flame','ember']
LEND={'straw':'strawhull','strawcore':'strawhull','strawribbon':'strawhull','matfringe':'treemat'}     # too thin for light of their own: they use the nearest light on another mesh
G={'shell':[o for o in ROOM if o.name in SHELL],'furn':[o for o in ROOM if o.name not in SHELL+NOL+list(LEND)]}
def lend(o,src):
    from mathutils.bvhtree import BVHTree
    from mathutils.geometry import barycentric_transform as bary
    a=src.data; a.calc_loop_triangles(); P=[v.co for v in a.vertices]; T=[t.vertices[:] for t in a.loop_triangles]; TL=[t.loops[:] for t in a.loop_triangles]; bvh=BVHTree.FromPolygons(P,T); up=M.Vector((.31,.17,.93)).normalized()
    def buried(p):                          # inside another part of the hull, where it is dark
        n=0
        while True:
            h=bvh.ray_cast(p,up)[0]
            if h is None: return n%2>0
            n+=1; p=h+up*1e-5
    if src is HULL:
        ok=[]
        for i,t in enumerate(T): q=[P[k] for k in t]; nn=(q[1]-q[0]).cross(q[2]-q[0]).normalized()*.0015; c=(q[0]+q[1]+q[2])/3; ok.append(not any(buried(w.lerp(c,.02)+nn) for w in (*q,c)))
        T=[t for t,k in zip(T,ok) if k]; TL=[t for t,k in zip(TL,ok) if k]; bvh=BVHTree.FromPolygons(P,T); print('hull in the open',sum(ok),'of',len(ok))
    e=[((P[t[0]]-P[t[1]]).length,(a.uv_layers['Light'].data[l[0]].uv-a.uv_layers['Light'].data[l[1]].uv).length) for t,l in zip(T,TL)]; dens=sum(c for _,c in e)/sum(c for c,_ in e)      # map per metre
    L=a.uv_layers['Light'].data; b=o.data; D=b.uv_layers['Light'].data
    def light(k,p): t=[P[i] for i in T[k]]; q=[M.Vector((*L[i].uv,0)) for i in TL[k]]; nn=(t[1]-t[0]).cross(t[2]-t[0]).normalized(); w=bary(p-nn*((p-t[0]).dot(nn)),*t,*q); return [min(max(w[i],min(c[i] for c in q)-.0006),max(c[i] for c in q)+.0006) for i in (0,1)]
    near=[light(bvh.find_nearest(v.co)[2],v.co) for v in b.vertices]; own=0
    for f in b.polygons:
        q=[near[i] for i in f.vertices]; size=max((b.vertices[i].co-b.vertices[f.vertices[0]].co).length for i in f.vertices)
        if max(math.dist(c,q[0]) for c in q)>size*dens*1.6+.0006: k=bvh.find_nearest(f.center)[2]; q=[light(k,b.vertices[i].co) for i in f.vertices]; own+=1      # it would straddle two pieces of the map: the whole face looks at one triangle
        for li,c in zip(f.loop_indices,q): D[li].uv=c
    print(o.name,'faces',len(b.polygons),'on their own',own)
def sel(obs):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active=obs[0]
if MODE=='export':       # lightmap UVs + GLB (shared by the bakes)
    for g,obs in G.items():
        gap={'shell':.0025,'furn':.0012}[g]     # the furniture is thousands of small pieces: wide gaps would fill the map
        for o in obs:
            if o.name in ('wallpaint','whitewash'): bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0004); bm.to_mesh(o.data); bm.free()      # neighbours share one patch of light, or a line shows between them
        for o in obs: o.data.uv_layers.active=o.data.uv_layers['Light']
        sel(obs); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(80),island_margin=gap,area_weight=0); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
        for o in obs:                       # spend texels where the detail is
            k={'ceiling':.45,'wallpaint':.65,'floor':.9,'trim':1.9,'whitewash':1.5,'stainwood':1.2,'curtain':1,'strawhull':2.5,'redpaint':2.2,'poinsettia':1.8,'leaf':1.4}.get(o.name,1); d=o.data.uv_layers['Light'].data; u=np.empty(len(d)*2,np.float32); d.foreach_get('uv',u); d.foreach_set('uv',u*k)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True,scale=True,margin=gap,shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
        A=0
        for o in obs:
            u=np.empty(len(o.data.loops)*2,np.float32); o.data.uv_layers['Light'].data.foreach_get('uv',u); assert u.min()>=-1e-3 and u.max()<=1.001,(o.name,u.min(),u.max())
        print(g,'uv ok',len(obs))
    for n,s in LEND.items(): lend(bpy.data.objects[n],bpy.data.objects[s])
    for o in ROOM: o.data.uv_layers.active=o.data.uv_layers['UVMap']; o.data.uv_layers['UVMap'].active_render=True
    bpy.ops.wm.save_as_mainfile(filepath=W+'/room.blend',compress=True)
    for m in bpy.data.materials: m.use_nodes=True; m.node_tree.nodes.clear(); nt=m.node_tree; b=nt.nodes.new('ShaderNodeBsdfPrincipled'); ou=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(b.outputs[0],ou.inputs[0])
    sel([o for o in ROOM if o is not HULL]); bpy.ops.export_scene.gltf(filepath=W+'/room.glb',export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_texcoords=True)
    os.system(f'cp "{HERE}/materials.json" "{AS}materials.json"'); json.dump(dict(L,scale={}),open(AS+'lights.json','w')); print('room.glb kB',os.path.getsize(W+'/room.glb')//1024)
def save(im,path,fmt): im.filepath_raw=path; im.file_format=fmt; im.save()
def finish(g,px,SZ,MESH):    # denoised light -> the picture the demo loads
    if g=='shell':
        import smooth; smooth.KEEP=smooth.cover([m for n,m in MESH.items() if n!='trim'],SZ); px=smooth.smooth(px,MESH['trim'])
    scale=float(np.percentile(px,99.85)); v=np.clip(px/scale,0,1); v=np.where(v<=.0031308,v*12.92,1.055*v**(1/2.4)-.055); o_=np.ones((SZ,SZ,4),np.float32); o_[...,:3]=v
    j=bpy.data.images.new('out',SZ,SZ); j.colorspace_settings.name='Non-Color'; j.pixels.foreach_set(o_.ravel()); j.filepath_raw=W+f'/light_{g}.png'; j.file_format='PNG'; j.save(); json.dump(scale,open(AS+f'light_{g}.json','w')); print(g,'scale',scale)
if MODE=='finish':        # the last step of light again, from the lightmaps in build/
    for g in G:
        d=bpy.data.images.load(f'{W}/lm_{g}.exr'); SZ=d.size[0]; px=np.empty(SZ*SZ*4,np.float32); d.pixels.foreach_get(px); finish(g,px.reshape(SZ,SZ,4)[...,:3],SZ,{o.name:o.data for o in G[g]})
if MODE=='light':
    g=os.environ['GROUP']; SZ=int(os.environ.get('SZ',2048)); obs=G[g]; im=bpy.data.images.new('LM',SZ,SZ,float_buffer=True); im.colorspace_settings.name='Non-Color'
    for o in obs:
        nt=o.data.materials[0].node_tree; n=nt.nodes.new('ShaderNodeTexImage'); n.image=im; nt.nodes.active=n; o.data.uv_layers.active=o.data.uv_layers['Light']
    # Join the group into one object: baking objects one by one is much slower, and each one's margin overwrites its neighbours' edges.
    for o in obs:
        for u in o.data.uv_layers: u.active_render=u.name=='UVMap'
    MESH={o.name:o.data.copy() for o in obs}; sel(obs); bpy.ops.object.join(); obs=[bpy.context.view_layer.objects.active]; obs[0].data.uv_layers.active=obs[0].data.uv_layers['Light']
    cy.samples=int(os.environ.get('SPP',64)); sel(obs); sc.render.bake.margin=10; t=time.time()
    print([x for x in dir(sc.render.bake) if 'noi' in x]); bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},margin=10,use_clear=True); print('bake',g,round(time.time()-t),'s')
    # denoise: view the raw map on an emissive plane through an orthographic camera and let OIDN clean it
    im.pack(); s2=bpy.data.scenes.new('dn'); bpy.context.window.scene=s2 if bpy.context.window else s2
    me=bpy.data.meshes.new('q'); me.from_pydata([(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)],[],[(0,1,2,3)]); me.uv_layers.new().data.foreach_set('uv',[0,0,1,0,1,1,0,1]); q=bpy.data.objects.new('q',me); s2.collection.objects.link(q)
    m=bpy.data.materials.new('q'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); a=nt.nodes.new('ShaderNodeTexImage'); a.image=im; a.interpolation='Closest'; e=nt.nodes.new('ShaderNodeEmission'); ou=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(a.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],ou.inputs[0]); me.materials.append(m)
    c=bpy.data.cameras.new('o'); c.type='ORTHO'; c.ortho_scale=1; co=bpy.data.objects.new('o',c); co.location=(0,0,1); s2.collection.objects.link(co); s2.camera=co
    s2.render.engine='CYCLES'; s2.cycles.device='GPU'; s2.cycles.samples=1; s2.cycles.use_adaptive_sampling=False; s2.cycles.filter_width=.01; s2.cycles.use_denoising=True; s2.cycles.denoiser='OPENIMAGEDENOISE'; s2.cycles.denoising_input_passes='RGB'
    s2.render.resolution_x=s2.render.resolution_y=SZ; s2.render.image_settings.file_format='OPEN_EXR'; s2.render.filepath=f'{W}/lm_{g}.exr'; bpy.ops.render.render(write_still=True,scene='dn')
    d=bpy.data.images.load(f'{W}/lm_{g}.exr'); px=np.empty(SZ*SZ*4,np.float32); d.pixels.foreach_get(px); px=px.reshape(SZ,SZ,4)[...,:3]
    raw=np.empty(SZ*SZ*4,np.float32); im.pixels.foreach_get(raw); raw=raw.reshape(SZ,SZ,4)[...,:3]; print('mean raw/denoised',raw.mean(),px.mean(),'p50/99/99.9',np.percentile(px,[50,99,99.9]))
    finish(g,px,SZ,MESH)
if MODE=='env':
    c=cam((-.1,.1,1.55),(-.1,2,1.55),30); c.type='PANO'
    try: c.panorama_type='EQUIRECTANGULAR'
    except Exception: c.cycles.panorama_type='EQUIRECTANGULAR'
    sc.render.resolution_x=1024; sc.render.resolution_y=512; cy.samples=int(os.environ.get('SPP',128)); cy.use_denoising=True; sc.render.image_settings.file_format='HDR'; sc.render.filepath=AS+'env.hdr'; t=time.time(); bpy.ops.render.render(write_still=True); print('env',time.time()-t)
