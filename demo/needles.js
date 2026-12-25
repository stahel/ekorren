// The needles: every spray (frond) picks its own level of detail by its distance to the camera, and sprays out of view are
// left out. They are drawn from near to far, so hidden needles cost little.
import * as THREE from 'three';
import {addHubs} from './veil.js';
const IN = [.45, .90, 1.7], OUT = [.55, 1.1, 2.1], BINS = 64, REACH = 4.5;        // switching distances from inside and outside the tree

// The coarsest sprays have no twigs and few, broad needles. Close by they look like loose shards, so on phones, where sprays get simpler much closer
// to the camera, a level in between takes over: LIGHTER is made from the third level when the game starts. It keeps the twigs and two needles out of three.
const LEVELS = 5, LIGHTER = 3, WIDER = 1.4;                                        // WIDER: how much broader the needles that are left get, to cover as much

/** g: a spray whose needles are single triangles, in order along each twig */
function lighter(g) {
  const {position: P, uv} = g.attributes, I = g.index.array, keep = [], out = g.clone(), Q = out.attributes.position, a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(); let n = 0;
  for (let i = 0; i < I.length; i += 3) {
    const t = [I[i], I[i + 1], I[i + 2]];
    if (t.every(v => uv.getY(v) > 1.5)) {                                          // a side of a twig, which has three: the lowest can go
      a.fromBufferAttribute(P, t[0]); b.fromBufferAttribute(P, t[1]).sub(a); c.fromBufferAttribute(P, t[2]).sub(a);
      if (b.cross(c).normalize().y > -.5) keep.push(...t);
    } else if (n++ % 3 < 2) {
      const [l, r] = t.filter(v => uv.getX(v) !== 0); a.fromBufferAttribute(P, l); b.fromBufferAttribute(P, r); c.addVectors(a, b).multiplyScalar(.5);
      for (const [v, p] of [[l, a], [r, b]]) { p.sub(c).multiplyScalar(WIDER).add(c); Q.setXYZ(v, p.x, p.y, p.z); }
      keep.push(...t);
    }
  }
  // only the corners that are left, in the order in which they are used
  const at = new Map(); for (const v of keep) if (!at.has(v)) at.set(v, at.size);
  for (const k in out.attributes) { const s = out.attributes[k], d = new THREE.BufferAttribute(new s.array.constructor(at.size * s.itemSize), s.itemSize, s.normalized); for (const [v, w] of at) for (let j = 0; j < s.itemSize; j++) d.array[w * s.itemSize + j] = s.array[v * s.itemSize + j]; out.setAttribute(k, d); }
  out.setIndex(keep.map(v => at.get(v))); return out;
}

/** near, far: materials for the two finest and the coarser levels. nearSoft, farSoft: the same for the few sprays that may be in the way of the squirrel, which dissolve (see veil.js).
 *  nearWhole, farWhole: on phones, for the needles of those sprays that are out of the way */
export function createNeedles({fronds, sagS = [], geometry, near, far, nearSoft, farSoft, nearWhole, farWhole, U, parent, center}) {
  const N = fronds.length, m = new Float32Array(N * 16), pos = new Float32Array(N * 3), ao = new Float32Array(N), on = new Float32Array(N), kind = new Uint8Array(N), count = Array(1 + Math.max(...fronds.map(f => f[0]))).fill(0);          // count: sprays of each shape
  fronds.forEach((f, i) => {
    new THREE.Matrix4().set(f[2], f[3], f[4], f[11], f[5], f[6], f[7], f[12], f[8], f[9], f[10], f[13], 0, 0, 0, 1).toArray(m, i * 16);
    for (let k = 0; k < 3; k++) pos[i * 3 + k] = f[11 + k] + f[2 + k * 3] * .15;                                       // the middle of the spray
    ao[i] = f[1]; on[i] = f[14] ?? 0; kind[i] = f[0]; count[f[0]]++;
  });
  const shape = (v, l) => l === LIGHTER ? lighter(geometry(v, 2)) : geometry(v, Math.min(l, 3)).clone();
  const mesh = Array.from({length: LEVELS * 2}, (_, h) => [h % LEVELS, h >= LEVELS]).map(([l, soft]) => count.map((n, v) => {
    const g = shape(v, l), attr = () => { const a = new THREE.InstancedBufferAttribute(new Float32Array(n), 1); a.setUsage(THREE.DynamicDrawUsage); return a; };
    g.setAttribute('aAO', attr()); g.setAttribute('aSag', attr()); if (soft && nearWhole) addHubs(g);
    const im = new THREE.InstancedMesh(g, soft ? l < 2 ? nearSoft : farSoft : l < 2 ? near : far, n); im.instanceMatrix.setUsage(THREE.DynamicDrawUsage); im.frustumCulled = false; im.receiveShadow = true; im.count = 0; im.renderOrder = 1 + l; parent.add(im); return im;
  }));
  if (nearWhole) mesh.slice(LEVELS).forEach((L, l) => L.forEach(im => {              // the same sprays once more, sharing everything but the material
    const w = new THREE.InstancedMesh(im.geometry, l < 2 ? nearWhole : farWhole, 0); w.instanceMatrix = im.instanceMatrix; w.frustumCulled = false; w.receiveShadow = true; w.renderOrder = 1 + l;
    Object.defineProperty(w, 'count', {get: () => im.count, set() {}}); Object.defineProperty(w, 'visible', {get: () => im.visible, set() {}}); parent.add(w);
  }));
  // Bound each spray about the same centre used for LOD. Include every detail level.
  const extent = count.map((_, v) => {
    const p = new THREE.Vector3(), middle = new THREE.Vector3(.15, 0, 0);
    let r2 = 0;
    for (const L of mesh.slice(0, LEVELS)) {
      const positions = L[v].geometry.attributes.position;
      for (let j = 0; j < positions.count; j++) r2 = Math.max(r2, p.fromBufferAttribute(positions, j).distanceToSquared(middle));
    }
    return Math.sqrt(r2);
  });
  const radius = Float32Array.from(fronds, f => {
    const scale = Math.max(...[2,3,4].map(k => Math.hypot(f[k], f[k+3], f[k+6])));
    return extent[f[0]] * scale + .002; // include rounding of the orthogonal axes in tree.json
  });
  const next = new Int32Array(N), head = new Int32Array(BINS), level = new Uint8Array(N), fr = new THREE.Frustum(), pv = new THREE.Matrix4(), last = new THREE.Matrix4(), ball = new THREE.Sphere(), A = new THREE.Vector3(), B = new THREE.Vector3();
  let lastDetail, lastTwigs, lastPlay, lastReach, lastMoving;
  /** Distance from a point to the line between the camera and b */
  const off = (x, y, z, b) => { const dx = b.x - A.x, dy = b.y - A.y, dz = b.z - A.z, t = Math.min(1, Math.max(0, ((x - A.x) * dx + (y - A.y) * dy + (z - A.z) * dz) / (dx * dx + dy * dy + dz * dz + 1e-9))); return Math.hypot(A.x + dx * t - x, A.y + dy * t - y, A.z + dz * t - z); };
  return {
    mesh,
    /** detail: below 1, sprays get simpler closer by. twigs: the same for the last step, where they lose their twigs. In between, the lighter sprays are used. */
    update(cam, detail = 1, twigs = detail) {
      cam.updateMatrixWorld(); pv.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse);
      const play = U.foldK.value > 0, reach = .33 + .11 * U.foldW.value;
      const veilRadius = .176 * (1 + .6 * U.foldW.value); // VEIL_TWIG, widest radius plus soft edge
      let moving = 0;
      for (let j = 0; j < sagS.length; j++) if (sagS[j].x) moving |= 1 << j;
      if (moving === lastMoving && detail === lastDetail && twigs === lastTwigs && play === lastPlay && (!play || (reach === lastReach && B.equals(U.foldB.value))) && pv.equals(last)) return;
      lastMoving = moving; lastDetail = detail; lastTwigs = twigs; lastPlay = play; lastReach = reach;
      last.copy(pv); A.copy(cam.position); B.copy(U.foldB.value); fr.setFromProjectionMatrix(pv);
      const c = cam.position, vx = c.x - center.x, vz = c.z - center.z, vl = Math.hypot(vx, vz), D = vl < 1.6 ? IN : OUT; head.fill(-1);
      for (let i = 0; i < N; i++) {
        const x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2];
        if (vl > 1.7 && ((x - center.x) * vx + (z - center.z) * vz) / vl < -.34 * Math.max(.35, 1.5 * (1 - y / 4.2)) - .1) continue;      // far side of a dense tree: never visible
        const bent = on[i] && (moving & (1 << (on[i] - 1)));
        ball.center.set(x, y, z); ball.radius = bent ? .42 : radius[i]; if (!fr.intersectsSphere(ball)) continue;
        const r = Math.hypot(x - c.x, y - c.y, z - c.z), b = Math.min(BINS - 1, r / REACH * BINS | 0), d = r / detail;
        // Only sprays intersecting the veil need its second draw. Keep the original
        // allowance for a bending branch, whose tips can move outside the sphere.
        const margin = reach + (on[i] ? .1 : 0);
        const soft = play && off(x, y, z, B) < (bent ? margin : Math.min(margin, radius[i] + veilRadius));
        const l = d < D[0] ? 0 : d < D[1] ? 1 : d < D[2] ? 2 : r < D[2] * twigs ? LIGHTER : LEVELS - 1;
        level[i] = l + (soft ? LEVELS : 0);
        next[i] = head[b]; head[b] = i;
      }
      for (const L of mesh) for (const im of L) im.count = 0;
      for (let b = 0; b < BINS; b++) for (let i = head[b]; i >= 0; i = next[i]) {
        const im = mesh[level[i]][kind[i]], k = im.count++, a = im.instanceMatrix.array; for (let j = 0; j < 16; j++) a[k * 16 + j] = m[i * 16 + j];
        im.geometry.attributes.aAO.array[k] = ao[i]; im.geometry.attributes.aSag.array[k] = on[i];
      }
      for (const L of mesh) for (const im of L) im.visible = im.count > 0;
      for (const L of mesh) for (const im of L) for (const a of [im.instanceMatrix, im.geometry.attributes.aAO, im.geometry.attributes.aSag]) { a.clearUpdateRanges(); a.addUpdateRange(0, im.count * a.itemSize); a.needsUpdate = im.count > 0; }
    }};
}

// ---- shading of the near needles. uv: x across the needle (-1 to 1), 1 - y along it from the twig (0 to 1); below 0 = twig ----
export const NEEDLE_FRAG = `varying vec2 vNd;varying float vTone;
`;
/** Colour: groove along the top, two pale stripes underneath, dark where it leaves the twig */
export const NEEDLE_COLOR = `
diffuseColor.rgb*=vTone;
float nT=1.-vNd.y,isN=step(0.,nT),nU=abs(vNd.x),fine=isN*clamp(1.3-fwidth(vNd.x)*1.5,0.,1.),under=gl_FrontFacing?0.:1.;
diffuseColor.rgb*=mix(1.,mix(.50,1.08,smoothstep(0.,.55,nT)),isN);
diffuseColor.rgb*=1.-fine*(1.-under)*.38*(1.-smoothstep(.05,.24,nU));
diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*1.05+vec3(.012,.026,.022),under*isN);
diffuseColor.rgb+=vec3(.060,.092,.080)*under*fine*smoothstep(.16,.30,nU)*(1.-smoothstep(.58,.74,nU))*smoothstep(.05,.2,nT);
`;
export const NEEDLE_ROUGH = 'roughnessFactor=mix(.85,mix(.40,.62,under),isN);';
// Keep the full specular highlight from the ceiling spotlight. The point and
// directional fills only light the diffuse colour and the backs of near needles.
export function needleLights(near) {
  const back = near ? '+ max(-nl,0.) * vec3(1.25,1.15,.35) * .75' : '';
  return THREE.ShaderChunk.lights_fragment_begin.replace(
    /(get(?:Point|Directional)LightInfo\([^;]+;[\s\S]*?)RE_Direct\( directLight,[^;]+;/g,
    `$1{
      float nl = dot(geometryNormal,directLight.direction);
      reflectedLight.directDiffuse += directLight.color * BRDF_Lambert(material.diffuseColor) * (max(nl,0.) ${back});
    }`);
}

/** Light from behind shines through, yellower than the needle itself */
export const NEEDLE_THROUGH = `
void RE_Direct_Needle(const in IncidentLight directLight,const in vec3 geometryPosition,const in vec3 geometryNormal,const in vec3 geometryViewDir,const in vec3 geometryClearcoatNormal,const in PhysicalMaterial material,inout ReflectedLight reflectedLight){
RE_Direct_Physical(directLight,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight);
reflectedLight.directDiffuse+=max(0.,-dot(geometryNormal,directLight.direction))*directLight.color*BRDF_Lambert(material.diffuseColor)*vec3(1.25,1.15,.35)*.75;}
#undef RE_Direct
#define RE_Direct RE_Direct_Needle
`;
/** Fairy lights: lit from the side of the bulb, and shining through from behind. Expects gl, b, glowT, wn and vWP */
export const NEEDLE_GLOW = `float gk=min(1.,length(gl.xyz)*1.15);vec3 gL=normalize(gl.xyz+1e-4),gV=normalize(cameraPosition-vWP);float gn=dot(wn,gL);
glowC=mix(vec3(1.),vec3(.28+1.45*max(gn,0.))+vec3(1.1,1.0,.30)*max(-gn,0.)*.85,gk);
reflectedLight.indirectSpecular+=glowT*b*gk*isN*pow(max(dot(wn,normalize(gL+gV)),0.),26.)*.55;`;
