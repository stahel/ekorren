"""Stage 1: sculpt -> low-poly mesh with extras, normals, UVs. Saves work.blend."""
import bpy,bmesh,sys,os,numpy as np,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import shape as S
from shape import V
from mathutils import Vector
WORK=os.environ['WORK']; TRIS=int(os.environ.get('TRIS',12500))
bpy.ops.wm.read_factory_settings(use_empty=True)
F=S.build_grid(); np.save(WORK+'/grid.npy',F); fld=S.Field(F)
try: import openvdb as vdb
except ImportError: import pyopenvdb as vdb
g=vdb.FloatGrid(.2); g.copyFromArray(F); pts,quads=g.convertToQuads(0.0)
pts=pts*S.VOX+S.LO
me=bpy.data.meshes.new('Squirrel'); me.from_pydata(pts.tolist(),[],quads.tolist()); me.validate()
ob=bpy.data.objects.new('Squirrel',me); bpy.context.collection.objects.link(ob)
bpy.context.view_layer.objects.active=ob; ob.select_set(True)
# drop floating crumbs, orient
bm=bmesh.new(); bm.from_mesh(me); seen=set(); comps=[]
for v in bm.verts:
    if v in seen: continue
    st=[v]; seen.add(v); c=[]
    while st:
        x=st.pop(); c.append(x)
        for e in x.link_edges:
            o=e.other_vert(x)
            if o not in seen: seen.add(o); st.append(o)
    comps.append(c)
comps.sort(key=len,reverse=True); print('components',[len(c) for c in comps][:6])
for c in comps[1:]: bmesh.ops.delete(bm,geom=c,context='VERTS')
bm.to_mesh(me); bm.free()
hi=len(me.polygons)*2
m=ob.modifiers.new('d','DECIMATE'); m.ratio=TRIS/hi
bpy.ops.object.modifier_apply(modifier='d')
co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
for _ in range(2): co-=fld.grad(co)*np.clip(fld(co),-.004,.004)[:,None]
me.vertices.foreach_set('co',co.ravel()); me.update()
fn=np.array([p.normal for p in me.polygons]); fc=np.array([p.center for p in me.polygons])
if (fn*fld.grad(fc)).sum(1).mean()<0: me.flip_normals()
bm=bmesh.new(); bm.from_mesh(me)
print('non-manifold edges',sum(not e.is_manifold for e in bm.edges),'| faces against sculpt normal',sum(f.normal.dot(Vector(fld.grad(np.array([f.calc_center_median()]))[0]))<-.2 for f in bm.faces)); bm.free()
print('body tris',sum(len(p.vertices)-2 for p in me.polygons),'from',hi)

parts=[('fur',me)]
def add(name,bm):
    m=bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(m); bm.free(); parts.append((name,m))
def sphere(name,c,r,seg=20,ring=12,fn=None,axis=None):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=ring,radius=1)
    for v in bm.verts:
        p=np.array(v.co)
        if axis is not None: p=axis@p
        if fn: p=fn(p)
        v.co=np.array(c)+p*np.array(r)
    add(name,bm)
def tube(name,pts,rad,seg=5):
    bm=bmesh.new(); rings=[]; pts=[np.array(p,float) for p in pts]
    for i,p in enumerate(pts):
        t=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]; t/=np.linalg.norm(t)
        a=np.cross(t,(0,0,1) if abs(t[2])<.9 else (0,1,0)); a/=np.linalg.norm(a); b=np.cross(t,a)
        if rad[i]<=0: rings.append([bm.verts.new(p)]); continue
        rings.append([bm.verts.new(p+rad[i]*(a*math.cos(u)+b*math.sin(u))) for u in np.arange(seg)*2*math.pi/seg])
    for r,q in zip(rings,rings[1:]):
        for i in range(seg):
            j=(i+1)%seg
            bm.faces.new([r[i],r[j],q[0]] if len(q)==1 else [r[i],r[j],q[j],q[i]])
    bm.faces.new(rings[0]); add(name,bm)

for s,n in ((1,'L'),(-1,'R')):
    M=np.array([s,1,1])
    sphere('eye'+n,S.EYE*M,[S.EYE_R]*3,24,14)
    # upper lid: hemisphere shell, modelled open (rolled up/back); rig rotates it shut
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=12,radius=S.EYE_R*1.045)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<-1e-4],context='VERTS')
    A=S.rz(s*.55)@S.rx(math.radians(-58)) # pole tilts back; rz turns the eye's facing outward
    for v in bm.verts: v.co=S.EYE*M+A@np.array(v.co)
    add('lid'+n,bm)
    for t,(z,l,dz) in enumerate(((.585,.20,.05),(.572,.21,-.005),(.558,.18,-.06))):
        b=V(s*.050,-.712,z); d=V(s*1,.30,0)
        tube(f'whisk{n}{t}',[b,b+d*l*.5+V(0,0,dz*.7),b+d*l+V(0,0,dz)],[.0030,.0022,0],3)
    for q,(P,off,k,L) in enumerate(((S.FL['wrist'],V(0,-.050,-.034),.040,.050),(S.HL['ball'],V(0,-.012,0),.042,.066))):
        for i,a in enumerate(((-.42,-.14,.14,.42),(-.40,-.13,.13,.40))[q]):
            LL=L-(.012,.014)[q]*abs(a)*2; e=P*M+off+V(math.sin(a)*(k+LL),-math.cos(a)*LL,-.004)
            d=V(math.sin(a),-math.cos(a),0)
            tube(f'claw{n}{q}{i}',[e+d*.004,e+d*.020+V(0,0,.001),e+d*.034+V(0,0,-.012)],[.0085,.0062,0],5)
def nosef(p):
    w=1+.30*p[2]; return np.array([p[0]*w,p[1],p[2]])
sphere('nose',S.NOSE,(.030,.022,.021),14,8,nosef)
for s in (1,-1):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts:
        x,y,z=v.co; w=.8 if z<0 else 1
        v.co=V(s*.0115,-.7265,.533)+V(x*.021*w,y*.016+(.003 if z<0 else 0),z*.036)
    bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.003,segments=1,affect='EDGES'); add('tooth'+'RL'[s>0],bm)

fp_of=lambda q: pid[q.vertices[0]]
# join, tracking part id
names=[p[0] for p in parts]; allv=[];allf=[];pid=[];fp=[];o=0
for i,(n,m) in enumerate(parts):
    allv+= [tuple(v.co) for v in m.vertices]; allf+=[[x+o for x in p.vertices] for p in m.polygons]
    pid+=[i]*len(m.vertices); fp+=[i]*len(m.polygons); o+=len(m.vertices)
nm=bpy.data.meshes.new('Squirrel'); nm.from_pydata(allv,[],allf); print('invalid fixed:',nm.validate(verbose=False)); nm.update(); ob.data=nm; ob['parts']=','.join(names)
nm.attributes.new('part','INT','POINT').data.foreach_set('value',pid)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.uv.smart_project(angle_limit=math.radians(45),island_margin=.0025,area_weight=.3)
bpy.ops.object.mode_set(mode='OBJECT')
eyes=[i for i,n in enumerate(names) if n.startswith('eye')]   # give the eyes extra texel density
uvd=nm.uv_layers.active.data
for q in nm.polygons:
    if fp_of(q) in eyes:
        for l in q.loop_indices: uvd[l].uv=uvd[l].uv*2.2
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(rotate=False,scale=True,margin=.0025,shape_method='CONCAVE')
bpy.ops.object.mode_set(mode='OBJECT'); nm=ob.data
# fur normals from the sculpt; smooth elsewhere
nm.shade_smooth()
vn=np.array([tuple(v.normal) for v in nm.vertices]); P=np.array(allv); fur=np.array(pid)==0
vn[fur]=fld.grad(P[fur],.007); nm.normals_split_custom_set_from_vertices(vn.tolist())
bad=[p.index for p in nm.polygons if p.area<1e-10]; print('degenerate',len(bad))
print('TOTAL tris',len(nm.polygons),'verts',len(nm.vertices))
bpy.ops.wm.save_as_mainfile(filepath=WORK+'/mesh.blend')
