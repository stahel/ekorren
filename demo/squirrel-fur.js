// Strand fur for squirrel.glb (three.js r170+, WebGL2).
//
//   import {addFur} from './squirrel-fur.js';
//   const fur = addFur(skinnedMesh, {layers: 40});   // after the glb has loaded
//   fur.setLayers(12);                               // fewer layers = cheaper; 0 switches the fur off
//   fur.lod(camera);                                 // or call this every frame to pick layers by distance
//   addFur(mesh, {spacing: .0024, coat: 'cat'})      // finer hair, coloured like a tabby's
//   addFur(mesh, {layers: 12, top: .55})             // only the lower part, as wool under the real hairs of hair.js
//
// The coat is drawn as thin layers above the skin in one instanced draw call. Each layer keeps only the pixels
// that fall inside a hair, so together they read as strands. The mesh's _FUR attribute (comb direction x strand
// length) is written by blender/texture.py. Needs a multisampled render target for smooth strand edges.
import * as THREE from 'three';

const SPACING = .0034;      // distance between hairs, in model units (the squirrel is about 1 unit tall)
const STRANDS = 64, LOCKS = 14, SIZE = 512;

// Tileable cell maps. strands: closeness to the hair's centre, length, tone. locks: offset to the lock's centre, closeness, length.
function cellMap(cells, locks, seed) {
  let s = seed; const rnd = () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296;
  const pt = Array.from({length: cells * cells}, () => [rnd(), rnd(), rnd(), rnd()]), d = new Uint8Array(SIZE * SIZE * 4), k = cells / SIZE;
  for (let y = 0; y < SIZE; y++) for (let x = 0; x < SIZE; x++) {
    const u = (x + .5) * k, v = (y + .5) * k, cx = Math.floor(u), cy = Math.floor(v); let best = 9, bx = 0, by = 0, bp;
    for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) {
      const p = pt[((cx + i + cells) % cells) + cells * ((cy + j + cells) % cells)], dx = cx + i + p[0] - u, dy = cy + j + p[1] - v, q = dx * dx + dy * dy;
      if (q < best) { best = q; bx = dx; by = dy; bp = p; }
    }
    const near = Math.max(0, 1 - Math.sqrt(best) / (locks ? 1 : .72)), o = (y * SIZE + x) * 4;
    d.set(locks ? [127.5 + bx * 100, 127.5 + by * 100, near * 255, bp[2] * 255] : [near * 255, bp[2] * 255, bp[3] * 255, 255], o);
  }
  const t = new THREE.DataTexture(d, SIZE, SIZE); t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true;
  return t;
}
let maps;

const VERT_PARS = `
attribute vec3 _fur; varying float vFurLen, vFurH; varying vec3 vFurT;
`;
// The skin sinks by SINK x length so that the coat's outer surface stays close to the sculpted shape.
const place = shell => `
vec3 furN = normalize(normal); vFurLen = length(_fur); vec3 furD = _fur / max(vFurLen, 1e-5);
vFurH = ${shell ? '(1. - float(gl_InstanceID) / furLayers) * furTop' : '0.'};
transformed += furN * vFurLen * (.50 * vFurH - .22) + furD * vFurLen * .92 * pow(vFurH, 1.35);
`;

const FRAG_PARS = `
varying float vFurLen, vFurH; varying vec3 vFurT;
uniform sampler2D furStrands, furLocks; uniform float furRepeat, furStep;
float furAO = 1., furTone = .5; vec2 furLean = vec2(0.);
`;

const STRAND = `
if (vFurLen < .0025) discard;
{
  vec4 lk = texture2D(furLocks, vMapUv * furRepeat * .55);
  #ifdef FUR_CAT
  float tail = 0., locks = mix(.12, .74, smoothstep(.015, .075, vFurLen));        // sleek on the face, tousled where it is long
  #else
  float tail = smoothstep(.055, .085, vFurLen), locks = mix(.62, .50, tail);      // only the tail has hair this long
  #endif
  furLean = (lk.rg - .5) * 2.55 * locks;
  // hairs in a lock draw together towards their tips
  vec2 fuv = vMapUv * furRepeat - furLean * (.42 * vFurH * vFurH / (.55 * ${LOCKS}.));
  vec4 st = texture2D(furStrands, fuv);
  float len = mix(.50, 1., st.g) * mix(1., mix(.66, 1.08, smoothstep(.15, .75, lk.b)) * mix(.85, 1.1, lk.a), locks);
  float grain = fract(52.9829189 * fract(dot(gl_FragCoord.xy + vFurH * 193.7, vec2(.06711056, .00583715)))) - .5;   // breaks up the steps between layers
  float t = (vFurH + grain * furStep) / len; if (t > 1.) discard; t = max(t, 0.);
  float edge = mix(.02, .64, pow(t, 1.6)), aa = max(fwidth(st.r), .05);
  diffuseColor.a = smoothstep(edge - aa, edge + aa, st.r); diffuseColor.a += grain * .24 * step(.04, diffuseColor.a) * step(diffuseColor.a, .96); if (diffuseColor.a < .04) discard;
  furTone = st.b;
  #ifdef FUR_CAT
  float deep = mix(.80, .20, smoothstep(.008, .040, vFurLen));                    // short hair lets the light through to the skin
  #else
  float deep = .26;
  #endif
  furAO = mix(deep, 1., pow(vFurH, .75)) * mix(1., mix(.80, 1.05, smoothstep(.1, .6, lk.b)), locks);
  vec3 c = diffuseColor.rgb;
  #ifdef FUR_CAT
  // ticked: every hair is pale at the root, coloured in the middle, and ends dark or bleached. Some are nearly white
  float kind = fract(st.b * 7.31 + st.g * 3.7), g0 = dot(c, vec3(.3, .55, .15));
  c *= mix(.70, 1.30, furTone);
  c = mix(mix(c, vec3(g0) * vec3(1.35, 1.12, .88), .50), c, smoothstep(.05, .50, t));
  c = mix(c, c * vec3(.62, .52, .46), smoothstep(.62, .95, t) * step(.62, kind) * .8);
  c = mix(c, c * .55 + vec3(.40, .31, .21), smoothstep(.45, .95, t) * step(kind, .20) * .62);
  c = mix(c, c * 1.18, smoothstep(.55, 1., t));
  #else
  float grey = dot(c, vec3(.3, .55, .15));
  c *= mix(.83, 1.17, furTone);                                                   // no two hairs alike
  c = mix(c, vec3(grey) * vec3(1.15, 1., .85), .18 * st.g);
  c = mix(c, c * vec3(1.45, 1.38, 1.25), smoothstep(.35, .7, t) * .6);            // sun-bleached band...
  c = mix(c, c * .38, smoothstep(.72, 1., t) * step(.80, st.b) * .45);             // ...and dark-tipped guard hairs
  c *= mix(vec3(1.), mix(mix(vec3(.55, .43, .36), vec3(.92, .80, .72), smoothstep(.05, .60, t)), vec3(1.32, 1.20, 1.02), smoothstep(.62, 1., t + .22 * (furTone - .5))), tail);   // tail: dark at the root, golden at the tip
  #endif
  diffuseColor.rgb = c * furAO;
}
`;
const SKIN = `
#ifdef FUR_CAT
furAO = mix(1., .24, smoothstep(.008, .040, vFurLen));
#else
furAO = mix(1., .30, smoothstep(.002, .016, vFurLen));
#endif
diffuseColor.rgb *= furAO;
`;

// Hair lighting (Kajiya-Kay): light wraps around the coat, highlights run across the strands, back light glows through the tips
const LIGHT = `
void RE_Direct_Fur(const in IncidentLight L, const in vec3 P, const in vec3 N, const in vec3 E, const in vec3 CN, const in PhysicalMaterial m, inout ReflectedLight r) {
  float hair = smoothstep(.002, .012, vFurLen);
  vec3 T = normalize(vFurT + N * (furTone - .5) * .5), H = normalize(L.direction + E);
  float nl = dot(N, L.direction), tl = dot(T, L.direction), wrap = clamp((nl + .30 * hair) / (1. + .30 * hair), 0., 1.);
  vec3 lit = L.color * wrap;
  r.directDiffuse += lit * mix(1., .45 + .65 * sqrt(max(0., 1. - tl * tl)), hair) * BRDF_Lambert(m.diffuseColor);
  float a = dot(normalize(T + N * .10), H), b = dot(normalize(T - N * .16), H);
  float s1 = pow(max(0., 1. - a * a), 70.), s2 = pow(max(0., 1. - b * b), 14.);
  r.directSpecular += lit * hair * furAO * (s1 * .030 + s2 * .16 * m.diffuseColor);
  r.directSpecular += L.color * clamp(nl, 0., 1.) * (1. - hair) * BRDF_GGX(L.direction, E, N, m);
  float through = pow(clamp(dot(E, -L.direction), 0., 1.), 3.) * pow(max(0., 1. - abs(dot(N, E))), 2.);
  r.directDiffuse += L.color * hair * vFurH * through * 1.1 * m.diffuseColor;
}
#undef RE_Direct
#define RE_Direct RE_Direct_Fur
`;

// The thin outer hairs catch light from all around: a soft rim along the edge of the coat
const RIM = `
{
  float edge = max(0., 1. - abs(dot(geometryNormal, geometryViewDir)));          // never below 0: pow would give an invalid pixel
  reflectedLight.indirectDiffuse += iblIrradiance * RECIPROCAL_PI * (material.diffuseColor * 1.3 + .10) * pow(edge, 2.2) * vFurH * vFurH * FUR_RIM;
}
`;

// strands are matte: a flat sheen from the ambient light replaces the costly blurred reflection
const MATTE = THREE.ShaderChunk.lights_fragment_maps.replace(/radiance \+= getIBLRadiance\([^;]*;/, 'radiance += iblIrradiance * RECIPROCAL_PI;');

function shade(mat, shell, uniforms, before, cat) {
  const key = mat.customProgramCacheKey.bind(mat);
  mat.onBeforeCompile = (s, r) => {
    before?.call(mat, s, r); Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>' + VERT_PARS + (shell ? 'uniform float furLayers, furTop;' : ''))
      .replace('#include <begin_vertex>', '#include <begin_vertex>' + place(shell))
      .replace('#include <project_vertex>', `#include <project_vertex>
        vec3 furT = furN * .50 + furD * 1.24 * pow(max(vFurH, .05), .35);
        #ifdef USE_SKINNING
        furT = mat3(skinMatrix) * furT;
        #endif
        vFurT = normalMatrix * furT;`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>' + (cat ? '\n#define FUR_CAT\n#define FUR_RIM 1.6\n' : '\n#define FUR_RIM 4.\n') + FRAG_PARS)
      .replace('#include <map_fragment>', '#include <map_fragment>' + (shell ? STRAND : SKIN))
      .replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>' + LIGHT)
      .replace('#include <lights_fragment_maps>', shell ? MATTE : '#include <lights_fragment_maps>')
      .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>' + (shell ? RIM : ''))
      .replace('#include <normal_fragment_maps>', shell ? 'normal = normalize(normal + normalize(vFurT) * .22 * (furTone - .3));' : '#include <normal_fragment_maps>');
  };
  mat.customProgramCacheKey = () => 'fur' + shell + !!cat + key(); mat.needsUpdate = true;
}

export function addFur(mesh, {layers = 40, spacing = SPACING, coat = '', top = 1} = {}) {
  const g = mesh.geometry, fur = g.attributes._fur;
  if (!fur) throw new Error('This mesh has no _FUR attribute');
  maps ??= [cellMap(STRANDS, false, 7), cellMap(LOCKS, true, 11)];

  // keep only the furry triangles, and measure texture scale so that hairs are the same width everywhere
  const ix = g.index.array, keep = [], P = g.attributes.position, T = g.attributes.uv, a = new THREE.Vector3(), b = a.clone(), c = a.clone(); let A3 = 0, A2 = 0;
  const len = i => Math.hypot(fur.getX(i), fur.getY(i), fur.getZ(i));
  for (let i = 0; i < ix.length; i += 3) {
    const [p, q, r] = [ix[i], ix[i + 1], ix[i + 2]]; if (Math.max(len(p), len(q), len(r)) < .0025) continue; keep.push(p, q, r);
    a.fromBufferAttribute(P, p); b.fromBufferAttribute(P, q).sub(a); c.fromBufferAttribute(P, r).sub(a); A3 += b.cross(c).length();
    A2 += Math.abs((T.getX(q) - T.getX(p)) * (T.getY(r) - T.getY(p)) - (T.getX(r) - T.getX(p)) * (T.getY(q) - T.getY(p)));
  }
  const uniforms = {furStrands: {value: maps[0]}, furLocks: {value: maps[1]}, furLayers: {value: layers}, furStep: {value: top / layers}, furTop: {value: top}, furRepeat: {value: Math.sqrt(A3 / A2) / (spacing * STRANDS)}};
  const sg = new THREE.InstancedBufferGeometry(); for (const n in g.attributes) sg.setAttribute(n, g.attributes[n]); sg.setIndex(keep); sg.instanceCount = layers;

  const skin = mesh.material, before = skin.onBeforeCompile, sm = skin.clone(); sm.customProgramCacheKey = skin.customProgramCacheKey;
  sm.normalMap = null; sm.side = THREE.FrontSide; sm.alphaToCoverage = true;
  shade(sm, true, uniforms, before, coat === 'cat'); shade(skin, false, uniforms, before, coat === 'cat');

  const shell = new THREE.SkinnedMesh(sg, sm); shell.name = 'SquirrelFur'; shell.frustumCulled = false; shell.receiveShadow = mesh.receiveShadow;
  shell.position.copy(mesh.position); shell.quaternion.copy(mesh.quaternion); shell.scale.copy(mesh.scale); shell.bind(mesh.skeleton, mesh.bindMatrix); mesh.parent.add(shell);

  const at = new THREE.Vector3(), eye = new THREE.Vector3(), sc = new THREE.Vector3();
  const api = {mesh: shell, layers, triangles: keep.length / 3,
    setTop(t) { top = t; uniforms.furTop.value = t; uniforms.furStep.value = t / api.layers; },
    setLayers(n) { n = Math.round(n); if (n === api.layers) return; api.layers = n; shell.visible = n > 0; sg.instanceCount = n; uniforms.furLayers.value = Math.max(n, 1); uniforms.furStep.value = top / Math.max(n, 1); },
    lod(camera, share = 1) { // share: use only this much of the layers; full detail up to about 5 body lengths away, a quarter of it at 20
      const d = shell.skeleton.bones[0].getWorldPosition(at).distanceTo(camera.getWorldPosition(eye)) / mesh.getWorldScale(sc).x;
      api.setLayers(Math.max(4, Math.round(layers * share * THREE.MathUtils.clamp(5 / d, .25, 1) / 4) * 4));
    }};
  return api;
}

export {LIGHT as FUR_LIGHT, RIM as FUR_RIM, MATTE as FUR_MATTE};
