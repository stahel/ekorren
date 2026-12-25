"""Smooths the baked light on the mouldings. Their faces are so narrow in the lightmap that the denoiser takes the noise for detail.
Each lightmap island is blurred on its own, so no light leaks in from its neighbours; shadow edges stay."""
import numpy as np
def islands(me,SZ):                      # texels of every lightmap island, as (rows, cols)
    L=np.empty(len(me.loops)*2,np.float32); me.uv_layers['Light'].data.foreach_get('uv',L); L=L.reshape(-1,2)
    vi=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',vi); st=np.empty(len(me.polygons),int); me.polygons.foreach_get('loop_start',st); ct=np.empty(len(st),int); me.polygons.foreach_get('loop_total',ct)
    root=list(range(len(st)))
    def find(a):
        while root[a]!=a: root[a]=root[root[a]]; a=root[a]
        return a
    seen={}
    for p,(s,c) in enumerate(zip(st,ct)):
        for l in range(s,s+c):
            k=(vi[l],*np.round(L[l]*SZ*8).astype(int)); q=seen.setdefault(k,p); root[find(p)]=find(q)
    G={}
    for p in range(len(st)): G.setdefault(find(p),[]).append(p)
    for ps in G.values():
        box=np.concatenate([L[st[p]:st[p]+ct[p]] for p in ps])*SZ; a=np.floor(box.min(0)).astype(int); b=np.ceil(box.max(0)).astype(int)+1; m=np.zeros((b[1]-a[1],b[0]-a[0]),bool)
        x,y=np.meshgrid(np.arange(a[0],b[0])+.5,np.arange(a[1],b[1])+.5)
        for p in ps:
            q=L[st[p]:st[p]+ct[p]]*SZ; n=np.roll(q,-1,0)-q; d=[e[0]*(y-o[1])-e[1]*(x-o[0]) for o,e in zip(q,n)]; m|=np.all([t>=-1e-4 for t in d],0)|np.all([t<=1e-4 for t in d],0)
        yield m,a
def blur(v,w,r,axis):                   # box blur by running sums, three times in a row it is nearly a gaussian
    n=v.shape[axis]; r=min(r,n-1)
    if r<1: return v,w
    i=np.arange(n); hi=np.minimum(i+r+1,n); lo=np.maximum(i-r,0)
    def run(z): c=np.concatenate([np.zeros_like(np.take(z,[0],axis)),np.cumsum(z,axis)],axis); return np.take(c,hi,axis)-np.take(c,lo,axis)
    return run(v),run(w)
def smooth(px,me,r=9,edge=.38):
    """px: linear light, rows from the bottom. r: radius in texels. edge: brighter or darker by more than this share counts as a shadow edge"""
    SZ=px.shape[0]; out=px.copy(); own=np.zeros((SZ,SZ),bool); count=0
    for m,(x0,y0) in islands(me,SZ):
        h,w=m.shape; x0,y0=max(x0,0),max(y0,0); m=m[:SZ-y0,:SZ-x0]; h,w=m.shape
        if not m.any(): continue
        v=px[y0:y0+h,x0:x0+w].astype(np.float64); lum=v.mean(-1); g=lum.copy(); count+=1
        for step in range(3):                       # the guide gets smoother each time, so noise averages out while real edges hold
            acc=np.zeros_like(v); ws=np.zeros((h,w)); ref=np.maximum(g,1e-4)
            for lv in np.quantile(ref[m],[.02,.15,.35,.5,.65,.85,.98]):          # one blur per brightness level, then blend the levels nearest to each texel
                k=m*np.exp(-(np.log(np.maximum(lum if step==0 else g,1e-4)/lv)/edge)**2); a,b=v*k[...,None],k
                for ax in (0,1):
                    for _ in range(2):  a,b=blur(a,b,(r if step else 5) if (h if ax==0 else w)>12 else 2,ax)
                t=np.exp(-(np.log(ref/lv)/edge)**2)+1e-9; acc+=(a/np.maximum(b,1e-9)[...,None])*(t*(b>1e-6))[...,None]; ws+=t*(b>1e-6)
            res=np.where((ws>0)[...,None],acc/np.maximum(ws,1e-12)[...,None],v); g=res.mean(-1)
        a,b=res*m[...,None],m.astype(float)                                       # a touch more over everything takes the steps out of slanting shadow edges
        for ax in (0,1,0,1): a,b=blur(a,b,2 if (h if ax==0 else w)>12 else 1,ax)
        res=a/np.maximum(b,1e-9)[...,None]
        out[y0:y0+h,x0:x0+w][m]=res[m]; own[y0:y0+h,x0:x0+w]|=m
    # carry the light a few texels past the edges, where filtering and JPEG pick it up
    fill=own.copy(); free=own.copy()
    for _ in range(4):
        s=np.zeros_like(out); c=np.zeros((SZ,SZ))
        for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)): f=np.roll(fill,(dy,dx),(0,1)); s+=np.roll(out,(dy,dx),(0,1))*f[...,None]; c+=f
        n=(c>0)&~fill&~KEEP if KEEP is not None else (c>0)&~fill; out[n]=s[n]/c[n][:,None]; fill|=n
    print('smoothed islands',count); return out
KEEP=None                                # texels that belong to other objects
def cover(objs,SZ):
    k=np.zeros((SZ,SZ),bool)
    for me in objs:
        for m,(x0,y0) in islands(me,SZ): x0,y0=max(x0,0),max(y0,0); m=m[:SZ-y0,:SZ-x0]; k[y0:y0+m.shape[0],x0:x0+m.shape[1]]|=m
    return k
