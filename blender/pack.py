"""Packs the models for the web: rounds their numbers finer than the eye can see, and compresses them (EXT_meshopt_compression).
Run in Blender, which comes with numpy and the meshoptimizer library:  FILES="in.glb=out.glb" (one per line) blender -b --python blender/pack.py
The loader gives back plain floats, so nothing else needs to know. A page needs loader.setMeshoptDecoder(MeshoptDecoder)."""
import bpy, os, sys, json, struct, ctypes as C, glob, subprocess, numpy as np
lib = next(iter(glob.glob(os.path.join(bpy.utils.resource_path('LOCAL'), '..', 'lib', '*meshoptimizer*'))), None) or sys.exit('meshoptimizer library not found in Blender')
M = C.CDLL(lib); S, P = C.c_size_t, C.c_void_p
def fn(name, res, *args): f = getattr(M, 'meshopt_' + name); f.restype = res; f.argtypes = args; return f
vbound = fn('encodeVertexBufferBound', S, S, S); venc = fn('encodeVertexBuffer', S, P, S, P, S, S); ibound = fn('encodeIndexBufferBound', S, S, S); ienc = fn('encodeIndexBuffer', S, P, S, P, S)
expf = fn('encodeFilterExp', None, P, S, S, C.c_int, P, C.c_int); cache = fn('optimizeVertexCache', None, P, P, S, S); fetch = fn('optimizeVertexFetchRemap', S, P, P, S, S)
fn('encodeVertexVersion', None, C.c_int)(0); fn('encodeIndexVersion', None, C.c_int)(1)      # the formats that three.js r170 can read
TYPE = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8, 5122: np.int16, 5120: np.int8}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
# bits kept of each number, counted from the largest one in the model part
BITS = {'POSITION': 15, 'NORMAL': 10, 'TEXCOORD_0': 14, 'TEXCOORD_1': 14, 'WEIGHTS_0': 11, '_FUR': 12, 'COLOR_0': 10, 'anim': 16}
LONGEST = 1024      # pixels: larger pictures are made this size. Nothing larger shows in the game, and it takes four times the graphics memory
ptr = lambda a: a.ctypes.data_as(P)

def smaller(d):
    """What to tell cwebp about the size of a picture (PNG or JPEG, as bytes)"""
    if d[:4] == b'\x89PNG': w, h = struct.unpack('>II', d[16:24])
    else:
        i = 2
        while not 0xC0 <= d[i + 1] <= 0xC3: i += 2 + struct.unpack('>H', d[i + 2:i + 4])[0]
        h, w = struct.unpack('>HH', d[i + 5:i + 9])
    return [] if max(w, h) <= LONGEST else ['-resize', str(LONGEST), '0'] if w >= h else ['-resize', '0', str(LONGEST)]

def pack(src, dst, quality):
    b = open(src, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); raw = b[28 + n:]; ac, bv = j['accessors'], j['bufferViews']
    def read(i):
        a = ac[i]; v = bv[a['bufferView']]; assert 'byteStride' not in v and 'sparse' not in a, 'interleaved or sparse data'
        return np.frombuffer(raw, TYPE[a['componentType']], a['count'] * NC[a['type']], v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], -1).copy()
    data = {i: read(i) for i in range(len(ac))}; original = dict(data); kind, index, used_by, done = {}, set(), set(), {}
    for m in j['meshes']:
        for p in m['primitives']:
            at = p['attributes']; key = (p['indices'], *sorted(at.items())); assert not p.get('targets'), 'shape keys'
            if key in done: p['indices'], at = done[key]; p['attributes'] = dict(at); continue
            def own(i):      # its own copy, if another part uses the same numbers: each part gets an order of its own
                if i in used_by: ac.append(dict(ac[i])); data[len(ac) - 1] = original[i]; i = len(ac) - 1
                used_by.add(i); return i
            p['indices'] = own(p['indices']); at = p['attributes'] = {k: own(i) for k, i in at.items()}; done[key] = (p['indices'], at); kind.update({i: k for k, i in at.items()}); index.add(p['indices'])
            ix = data[p['indices']].astype(np.uint32).ravel(); nv = ac[at['POSITION']]['count']; o = np.empty_like(ix); cache(ptr(o), ptr(ix), len(ix), nv)      # neighbours next to each other: packs better, and draws faster
            r = np.empty(nv, np.uint32); used = fetch(ptr(r), ptr(o), len(o), nv); keep = r != 0xffffffff; data[p['indices']] = r[o].reshape(-1, 1)
            for i in at.values(): a = np.empty((used, data[i].shape[1]), data[i].dtype); a[r[keep]] = data[i][keep]; data[i] = a; ac[i]['count'] = int(used)
    out, views, plain = bytearray(), [], 0
    def put(d): out.extend(b'\0' * (-len(out) % 4)); o = len(out); out.extend(d); return o
    for i, a in enumerate(ac):
        d = data[i]; f = d.dtype == np.float32; a.pop('byteOffset', None); a['bufferView'] = len(views); filt = 'NONE'
        if i in index:
            size = 2 if len(d) and d.max() < 65535 else 4; a['componentType'] = 5123 if size == 2 else 5125; ix = d.astype(np.uint32).ravel(); buf = np.empty(ibound(len(ix), int(ix.max()) + 1), np.uint8); k = ienc(ptr(buf), len(buf), ptr(ix), len(ix)); mode, stride, count = 'TRIANGLES', size, len(ix)
        else:
            bits = BITS.get(kind.get(i, 'anim'), 16)
            if f:
                e = np.empty(d.shape, np.uint32); expf(ptr(e), len(d), d.shape[1] * 4, bits, ptr(d), 2); d = e; filt = 'EXPONENTIAL'
                if 'min' in a: q = (e.view(np.int32) << 8 >> 8) * np.exp2((e.view(np.int32) >> 24).astype(np.float64)); a['min'], a['max'] = q.min(0).tolist(), q.max(0).tolist()
            elif d.dtype == np.uint16 and kind.get(i) == 'COLOR_0': top = (1 << bits) - 1; d = np.round(np.round(d / 65535 * top) / top * 65535).astype(np.uint16)
            stride = d.shape[1] * d.itemsize
            if stride % 4: d = np.pad(d, ((0, 0), (0, (-stride % 4) // d.itemsize))); stride = d.shape[1] * d.itemsize
            d = np.ascontiguousarray(d); buf = np.empty(vbound(len(d), stride), np.uint8); k = venc(ptr(buf), len(buf), ptr(d), len(d), stride); mode, count = 'ATTRIBUTES', len(d)
        assert k > 0; plain += -plain % 4; ext = dict(buffer=0, byteOffset=put(buf[:k].tobytes()), byteLength=int(k), byteStride=stride, count=count, mode=mode); filt != 'NONE' and ext.update(filter=filt)
        view = dict(buffer=1, byteOffset=plain, byteLength=stride * count, extensions={'EXT_meshopt_compression': ext}); plain += stride * count
        if i in kind: view['byteStride'] = stride; view['target'] = 34962
        views.append(view)
    ext = {'EXT_meshopt_compression'}
    for im in j.get('images', []):
        v = bv[im['bufferView']]; d = raw[v.get('byteOffset', 0):][:v['byteLength']]; w = subprocess.run(['cwebp', '-quiet', '-m', '6', '-sharp_yuv', '-q', str(quality), *smaller(d), '-o', '-', '--', '-'], input=d, capture_output=True, check=True).stdout
        im['bufferView'] = len(views); im['mimeType'] = 'image/webp'; views.append(dict(buffer=0, byteOffset=put(w), byteLength=len(w)))
    for t in j.get('textures', []): t['extensions'] = {'EXT_texture_webp': {'source': t.pop('source')}}; ext.add('EXT_texture_webp')
    j['bufferViews'] = views; put(b''); j['buffers'] = [dict(byteLength=len(out)), dict(byteLength=plain, extensions={'EXT_meshopt_compression': {'fallback': True}})]
    for k in ('extensionsUsed', 'extensionsRequired'): j[k] = sorted(set(j.get(k, [])) | ext)
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); open(dst, 'wb').write(struct.pack('<4sIIII', b'glTF', 2, 28 + len(t) + len(out), len(t), 0x4E4F534A) + t + struct.pack('<II', len(out), 0x004E4942) + out)
    print(f'{os.path.basename(dst)}: {len(b) / 1e6:.2f} -> {os.path.getsize(dst) / 1e6:.2f} MB')

for f in os.environ['FILES'].splitlines(): pack(*f.split('='), int(os.environ.get('QUALITY', 86)))
