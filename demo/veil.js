// What hangs between the camera and the squirrel makes way, so the camera can stay where it is. Twigs, needles and wood
// dissolve softly inside a cone from the camera to the squirrel; ornaments keep their size and turn into clear glass.
import * as THREE from 'three';
const {clamp, smoothstep, lerp} = THREE.MathUtils, CLEAR = .10, RATE = 5;       // how much of an ornament in the way stays visible, and how fast it fades (per second)

/** foldA: camera, foldB: squirrel, foldK: 0 = off, foldW: 1 = wider, while it falls */
export const VEIL = `
uniform vec3 foldA,foldB;uniform float foldK,foldW;
float veilTo(vec3 p,vec3 b,float end,float r0,float r1,float soft){vec3 d=b-foldA;float t=clamp(dot(p-foldA,d)/dot(d,d),0.,end),r=mix(r0,r1,t);return smoothstep(r,r+soft,length(foldA+d*t-p));}
float veil(vec3 p,float end,float r0,float r1,float soft){if(foldK<=0.)return 1.;float w=1.+.6*foldW;return mix(1.,veilTo(p,foldB,mix(end,.97,foldW),r0*w,r1*w,soft*w),foldK);}
/* spread over the samples of a pixel, with a little noise to hide the steps. Ends at one sample: any less leaves a sprinkle of dots */
float veiled(float k){float n=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))),solid=step(.72+(n-.5)*.4,k);
#ifdef GHOST
if(solid>.5||k<.20)discard;
#else
if(solid<.5)discard;if(k>.995)return 1.;
#endif
return clamp(k+(n-.5)*.24,.26,1.);}
`;
/** The four numbers for veil(): how far along the way it reaches, the radius at the camera and at the squirrel, and the soft edge. Wood stops short of the limb the squirrel stands on */
export const VEIL_WOOD = '.80,.050,.066,.045', VEIL_TWIG = '.88,.055,.115,.060';

/** Phones sort the needles of a spray in the way before they are drawn, since dissolving is slow there: 'whole' draws the ones that are out of the way, like any
 *  other needle, and 'edge' (and its ghost) only the ones the soft edge goes through. What has dissolved altogether is left out. aHub: the middle of a needle
 *  and how far it reaches. The numbers are where veiled() changes over */
export const HUB = `attribute vec4 aHub;uniform vec3 foldA,foldB;uniform float foldK,foldW;
bool hubIn(vec3 p,float R,float end,float r0,float r1,float soft){float w=1.+.6*foldW;vec3 d=foldB-foldA;float t=clamp(dot(p-foldA,d)/dot(d,d),0.,mix(end,.97,foldW)),r=mix(r0,r1,t)*w,l=length(foldA+d*t-p);
float lo=mix(1.,smoothstep(r,r+soft*w,l-R),foldK),hi=mix(1.,smoothstep(r,r+soft*w,l+R),foldK);
#ifdef WHOLE
return lo>.995;
#elif defined(GHOST)
return lo<=.93&&hi>=.19;
#else
return lo<=.995&&hi>=.51;
#endif
}
`;
/** The answer has to be the same at every corner of a triangle, so it only looks at the hub, also for how far the limb sags */
export const hubSet = veil => `{mat4 hm=modelMatrix*instanceMatrix;vec3 hp=(hm*vec4(aHub.xyz,1.)).xyz;hp.y+=sagAt((instanceMatrix*vec4(aHub.xyz,1.)).xyz);
if(!hubIn(hp,aHub.w*1.1*max(length(hm[0].xyz),max(length(hm[1].xyz),length(hm[2].xyz)))+.004,${veil}))gl_Position=vec4(2.,2.,2.,1.);}`;
/** Finds aHub for a spray: corners that share a triangle belong together, so a triangle is never split */
export function addHubs(g) {
  const P = g.attributes.position, I = g.index.array, up = Int32Array.from({length: P.count}, (_, i) => i), top = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  for (let i = 0; i < I.length; i += 3) { up[top(I[i + 1])] = top(I[i]); up[top(I[i + 2])] = top(I[i]); }
  const box = new Map(), v = new THREE.Vector3(), c = new THREE.Vector3(), out = new Float32Array(P.count * 4), far = new Map();
  for (let i = 0; i < P.count; i++) { const k = top(i); if (!box.has(k)) box.set(k, new THREE.Box3()); box.get(k).expandByPoint(v.fromBufferAttribute(P, i)); }
  for (let i = 0; i < P.count; i++) { const k = top(i); far.set(k, Math.max(far.get(k) ?? 0, v.fromBufferAttribute(P, i).distanceTo(box.get(k).getCenter(c)))); }
  for (let i = 0; i < P.count; i++) { const k = top(i); box.get(k).getCenter(c).toArray(out, i * 4); out[i * 4 + 3] = far.get(k); }
  g.setAttribute('aHub', new THREE.BufferAttribute(out, 4));
}

/** What has mostly dissolved is drawn apart, after everything solid and without leaving its distance behind. Otherwise the lens (focus.js) would take the room
 *  seen through a faded branch to be as near as the branch, and keep it sharp */
export function createGhosts(root, U) {
  const list = [], parts = []; root.traverse(o => { if (o.isMesh && o.material.alphaToCoverage) list.push(o); });
  for (const o of list) {
    const m = o.material.clone(); m.onBeforeCompile = o.material.onBeforeCompile; m.customProgramCacheKey = o.material.customProgramCacheKey; m.defines = {...m.defines, GHOST: ''}; m.depthWrite = false;
    const part = o.isInstancedMesh ? null : nearby(o.geometry), g = part ? new THREE.Mesh(part.geometry, m) : new THREE.InstancedMesh(o.geometry, m, 0); if (part) parts.push(part); g.receiveShadow = o.receiveShadow; g.frustumCulled = o.frustumCulled; g.renderOrder = 1400;
    if (o.isInstancedMesh) { g.instanceMatrix = o.instanceMatrix; Object.defineProperty(g, 'count', {get: () => o.count, set() {}}); }
    Object.defineProperty(g, 'visible', {get: () => o.visible && U.foldK.value > 0, set() {}}); o.parent.add(g);
  }
  return () => { if (U.foldK.value > 0) for (const p of parts) p.update(U.foldA.value, U.foldB.value, WIDEST * (1 + .6 * U.foldW.value) + MORE); };
}
/** The same geometry, but only the triangles around the way from a to b: they are sorted into cubes once, and the cubes close enough are picked out for every picture */
const CUBE = .15, WIDEST = .18, MORE = CUBE * .87 + .04;                         // WIDEST: the widest veil (1.6 times that while it falls), MORE: half a cube, plus a little for limbs that sag
function nearby(source) {
  const P = source.attributes.position, I = source.index?.array ?? Uint32Array.from({length: P.count}, (_, i) => i), cubes = new Map();
  for (let i = 0; i < I.length; i += 3) {
    const c = [0, 1, 2].map(k => Math.floor((P.getComponent(I[i], k) + P.getComponent(I[i + 1], k) + P.getComponent(I[i + 2], k)) / 3 / CUBE)), key = c.join(); let q = cubes.get(key);
    if (!q) cubes.set(key, q = {at: new THREE.Vector3(...c).addScalar(.5).multiplyScalar(CUBE), tri: []}); q.tri.push(I[i], I[i + 1], I[i + 2]);
  }
  const list = [...cubes.values()].map(q => ({at: q.at, tri: new I.constructor(q.tri)})), geometry = new THREE.BufferGeometry(), on = new Uint8Array(cubes.size), d = new THREE.Vector3(), v = new THREE.Vector3();
  for (const k in source.attributes) geometry.setAttribute(k, source.attributes[k]); let index; const room = n => { index = new THREE.BufferAttribute(new I.constructor(n), 1); index.setUsage(THREE.DynamicDrawUsage); geometry.setIndex(index); }; room(12288); geometry.setDrawRange(0, 0); geometry.boundingSphere = source.boundingSphere ?? (source.computeBoundingSphere(), source.boundingSphere);
  return {geometry, update(a, b, round) {
    d.subVectors(b, a); const l = d.lengthSq() + 1e-9; let n = 0, changed = false;
    list.forEach(({at, tri}, i) => { const t = clamp(v.subVectors(at, a).dot(d) / l, 0, 1), near = v.addScaledVector(d, -t).lengthSq() < round * round ? 1 : 0; if (near) n += tri.length; if (near !== on[i]) { on[i] = near; changed = true; } });
    if (!changed) return;                                                       // sending it to the graphics card costs more than drawing it
    if (n > index.count) room(Math.min(I.length, n * 2)); geometry.setDrawRange(0, n); n = 0; list.forEach(({tri}, i) => { if (on[i]) { index.array.set(tri, n); n += tri.length; } });
    index.clearUpdateRanges(); index.addUpdateRange(0, n); index.needsUpdate = true;
  }};
}

/** For phones, where dissolving is slow: only the pieces of a mesh around the way to the squirrel are drawn with its own material, which dissolves, and the rest with
 *  solid. Every piece is always in one of the two, so nothing goes missing and the shadow stays whole. lowest(): how far the limbs hang down at most (metres).
 *  Its triangles should be sorted by cubeOf, or the changes come in many small bits. Returns a function to call for every picture */
export const cubeOf = (x, y, z) => (Math.floor(x / CUBE) + 512) * 1048576 + (Math.floor(y / CUBE) + 512) * 1024 + Math.floor(z / CUBE) + 512;
export function splitNear(mesh, solid, U, lowest) {
  const [END, R0, R1, SOFT] = VEIL_WOOD.split(',').map(Number), KEEP = .10;       // KEEP: a piece goes back a little further out than where it came, so that they don't move to and fro
  const source = mesh.geometry, P = source.attributes.position, S = source.index, I = S.array, cubes = new Map(), v = new THREE.Vector3(), d = new THREE.Vector3();
  for (let i = 0; i < I.length; i += 3) {
    const m = [0, 1, 2].map(k => (P.getComponent(I[i], k) + P.getComponent(I[i + 1], k) + P.getComponent(I[i + 2], k)) / 3), key = cubeOf(...m); let q = cubes.get(key);
    if (!q) cubes.set(key, q = {at: new THREE.Vector3(...m.map(x => (Math.floor(x / CUBE) + .5) * CUBE)), far: 0, runs: [], tri: [], on: false});
    const last = q.runs.at(-1); if (last && last[0] + last[1] === i) last[1] += 3; else q.runs.push([i, 3]);
    for (let k = 0; k < 3; k++) { q.tri.push(I[i + k]); q.far = Math.max(q.far, v.fromBufferAttribute(P, I[i + k]).distanceTo(q.at)); }
  }
  const list = [...cubes.values()], geometry = new THREE.BufferGeometry(); for (const k in source.attributes) geometry.setAttribute(k, source.attributes[k]);
  geometry.boundingSphere = source.boundingSphere ?? (source.computeBoundingSphere(), source.boundingSphere); let index; const room = n => { index = new THREE.BufferAttribute(new I.constructor(n), 1); index.setUsage(THREE.DynamicDrawUsage); geometry.setIndex(index); }; room(49152); geometry.setDrawRange(0, 0);
  S.setUsage(THREE.DynamicDrawUsage);
  const near = new THREE.Mesh(geometry, mesh.material); near.castShadow = mesh.castShadow; near.receiveShadow = mesh.receiveShadow; near.customDepthMaterial = mesh.customDepthMaterial; near.renderOrder = mesh.renderOrder; mesh.material = solid; mesh.parent.add(near);
  return () => {
    if (U.foldK.value <= 0) return;                                             // nothing dissolves: they can stay as they are
    const w = U.foldW.value, end = lerp(END, .97, w), wide = (Math.max(R0, R1) + SOFT) * (1 + .6 * w) + lowest() + .01, a = U.foldA.value; d.subVectors(U.foldB.value, a); const l = d.lengthSq() + 1e-9; let n = 0, changed = false;
    for (const q of list) {
      const t = clamp(v.subVectors(q.at, a).dot(d) / l, 0, end), on = v.addScaledVector(d, -t).length() < wide + q.far + (q.on ? KEEP : 0);
      if (on !== q.on) {
        q.on = on; changed = true; let j = 0;                                   // what is drawn by the other mesh shrinks to nothing here
        for (const [start, count] of q.runs) { for (let k = 0; k < count; k++) I[start + k] = on ? q.tri[0] : q.tri[j + k]; j += count; S.addUpdateRange(start, count); }
      }
      if (on) n += q.tri.length;
    }
    if (!changed) return;
    S.needsUpdate = true; if (n > index.count) room(Math.min(I.length, n * 2)); geometry.setDrawRange(0, n); n = 0; for (const q of list) if (q.on) { index.array.set(q.tri, n); n += q.tri.length; }
    index.clearUpdateRanges(); index.addUpdateRange(0, n); index.needsUpdate = true;
  };
}

/** Ornaments: list = [{mesh, items: numbers of the ornaments in it}]. where(i, v) gives the middle of ornament i */
export function createGlass({orn, list, where, U, parent}) {
  const fade = new Float32Array(orn.length).fill(1), far = new Float32Array(orn.length), p = new THREE.Vector3(), d = new THREE.Vector3(), q = new THREE.Vector3(), M = new THREE.Matrix4();
  const give = (m, ghost) => {                                              // the solid ones leave out what fades, the glass ones draw it
    const before = m.onBeforeCompile, key = m.customProgramCacheKey;
    m.onBeforeCompile = (s, r) => {
      before.call(m, s, r);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float aFade;varying float vFade;').replace('#include <begin_vertex>', `#include <begin_vertex>\nvFade=aFade;${ghost ? '' : 'if(aFade<.995)transformed=vec3(0.);'}`);
      if (ghost) s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vFade;').replace('#include <opaque_fragment>', 'float rim=1.-abs(dot(normal,normalize(vViewPosition)));diffuseColor.a*=vFade+(1.-vFade)*.45*rim*rim*rim*smoothstep(1.,.6,vFade);\n#include <opaque_fragment>');
    };
    m.customProgramCacheKey = () => (ghost ? 'glass' : 'solid') + key.call(m); return m;
  };
  const sets = list.map(({mesh, items}) => {
    const attr = () => { const a = new THREE.InstancedBufferAttribute(new Float32Array(items.length).fill(1), 1); a.setUsage(THREE.DynamicDrawUsage); return a; };
    const g = mesh.geometry.clone(), m = mesh.material.clone(); m.onBeforeCompile = mesh.material.onBeforeCompile; m.customProgramCacheKey = mesh.material.customProgramCacheKey;
    m.transparent = true; m.depthWrite = false; m.side = THREE.FrontSide; mesh.geometry.setAttribute('aFade', attr()); g.setAttribute('aFade', attr()); g.setAttribute('aSag', attr()); if (g.attributes.aOrn) g.setAttribute('aOrn', attr());
    give(mesh.material, false); const glass = new THREE.InstancedMesh(g, give(m, true), items.length); glass.frustumCulled = false; glass.receiveShadow = mesh.receiveShadow; glass.renderOrder = 1500; glass.visible = false; parent.add(glass);
    return {mesh, glass, items};
  });
  /** 1 = out of the way, 0 = right in the way of b */
  function open(p, s, a, b, w) {
    d.subVectors(b, a); const u = q.subVectors(p, a).dot(d) / d.lengthSq(), t = clamp(u, 0, 1), gap = q.copy(a).addScaledVector(d, t).distanceTo(p) - s, r = lerp(.045, .125, t) * w;
    return Math.max(smoothstep(gap, r - .025, r + .05), smoothstep(u, .92, 1.08));
  }
  return {
    fade,
    update(dt) {
      const a = U.foldA.value, b = U.foldB.value, k = U.foldK.value, w = 1 + .5 * U.foldW.value; let moving = false;
      orn.forEach((o, i) => {
        where(i, p); far[i] = p.distanceToSquared(a); let v = k && far[i] < 9 ? lerp(1, open(p, o.s, a, b, w), k) : 1;
        const goal = lerp(CLEAR, 1, v), old = fade[i]; fade[i] += (goal - old) * (1 - Math.exp(-dt * RATE)); if (goal === 1 && fade[i] > .99) fade[i] = 1; if (fade[i] !== old) moving = true;
      });
      if (!moving && !sets.some(s => s.glass.visible)) return;
      for (const {mesh, glass, items} of sets) {
        const solid = mesh.geometry.attributes, g = glass.geometry.attributes, L = []; items.forEach((i, n) => { solid.aFade.array[n] = fade[i]; if (fade[i] < .995) L.push(n); }); solid.aFade.needsUpdate = true;
        L.sort((x, y) => far[items[y]] - far[items[x]]);                      // far ones first
        L.forEach((n, j) => { mesh.getMatrixAt(n, M); glass.setMatrixAt(j, M); g.aFade.array[j] = fade[items[n]]; g.aSag.array[j] = solid.aSag.array[n]; if (g.aOrn) g.aOrn.array[j] = solid.aOrn.array[n]; });
        glass.count = L.length; glass.visible = L.length > 0; if (L.length) { glass.instanceMatrix.needsUpdate = true; for (const n of ['aFade', 'aSag', 'aOrn']) if (g[n]) g[n].needsUpdate = true; }
      }
    }};
}
