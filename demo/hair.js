// Real hairs for the squirrel and the cat: thin, tapered, slightly bent strips that grow from the skin when the game starts. They follow the mesh's
// _FUR attribute (comb direction x hair length) and take their colour from the skin where they grow. A few layers of the older fur
// (squirrel-fur.js) stay underneath as wool, so the skin never shows through.
import * as THREE from 'three';
import {addFur, FUR_LIGHT, FUR_RIM, FUR_MATTE} from './squirrel-fur.js';

const COUNT = 150000, WOOL = 12, WOOL_TOP = .55;            // hairs, layers of wool, and how far up the wool reaches
const LEAST = 8;                                             // default minimum, out of 40 layers
const FINE = 1.2;                                             // a hair is never drawn much thinner than a pixel, so where they are finer than this many pixels, fewer of them cover as much
const AT = [0, .34, .70];                                    // where along the hair it can bend

function grow(mesh, count, cat) {
  let s = 20241224; const rnd = () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296;
  const g = mesh.geometry, A = g.attributes, ix = g.index.array, T = ix.length / 3, sum = new Float64Array(T);
  const P = [0, 1, 2].map(() => new THREE.Vector3()), N = P.map(p => p.clone()), F = P.map(p => p.clone()), a = new THREE.Vector3(), b = a.clone(), p = a.clone(), n = a.clone(), f = a.clone(), side = a.clone();
  const load = i => { for (let k = 0; k < 3; k++) { const v = ix[i * 3 + k]; P[k].fromBufferAttribute(A.position, v); N[k].fromBufferAttribute(A.normal, v); F[k].fromBufferAttribute(A._fur, v); } };
  let all = 0; for (let i = 0; i < T; i++) { load(i); const L = (F[0].length() + F[1].length() + F[2].length()) / 3, area = a.subVectors(P[1], P[0]).cross(b.subVectors(P[2], P[0])).length(); all += L < .0025 ? 0 : area * Math.min(2.4, Math.max(1, .040 / L)); sum[i] = all; }      // short fur is finer, so it needs more hairs
  // the ears end in tufts: from halfway up, the hairs get longer
  const ears = mesh.skeleton.bones.map(b => /^ear/i.test(b.name)), low = new THREE.Vector2(9, -9), ear = v => ears[A.skinIndex.getX(v)] && A.skinWeight.getX(v) > .5;
  for (let v = 0; v < A.position.count; v++) if (ear(v)) { const y = A.position.getY(v); low.set(Math.min(low.x, y), Math.max(low.y, y)); }
  const crown = mesh.skeleton.bones.map(b => /head|^ear|jaw/i.test(b.name)), end = mesh.skeleton.bones.reduce((m, b, i) => /tail/i.test(b.name) ? i : m, -1),
    root = new Float32Array(count * 3), nor = new Float32Array(count * 3), fur = new Float32Array(count * 3), uv = new Float32Array(count * 2), si = new Uint8Array(count * 4), sw = new Float32Array(count * 4), r4 = new Uint8Array(count * 4), V = [0, 0, 0];
  for (let h = 0; h < count; h++) {
    const x = rnd() * all; let lo = 0, hi = T - 1; while (lo < hi) { const m = lo + hi >> 1; if (sum[m] < x) lo = m + 1; else hi = m; }
    load(lo); const q = Math.sqrt(rnd()), t = rnd(), w = [1 - q, q * (1 - t), q * t]; p.set(0, 0, 0); n.set(0, 0, 0); f.set(0, 0, 0); let u = 0, v = 0, big = 0;
    for (let k = 0; k < 3; k++) { V[k] = ix[lo * 3 + k]; p.addScaledVector(P[k], w[k]); n.addScaledVector(N[k], w[k]); f.addScaledVector(F[k], w[k]); u += A.uv.getX(V[k]) * w[k]; v += A.uv.getY(V[k]) * w[k]; if (w[k] > w[big]) big = k; }
    n.normalize(); const tuft = !cat && ear(V[big]) ? THREE.MathUtils.smoothstep((p.y - low.x) / (low.y - low.x), .50, .95) : 0, l0 = f.length(), L = l0 * (1 + 1.1 * tuft) * (cat ? crown[A.skinIndex.getX(V[big])] ? 1.08 : A.skinIndex.getX(V[big]) === end ? 1.15 : 1.15 + .38 * THREE.MathUtils.smoothstep(l0, .018, .055) : 1),      // the cat: extra fluff where the coat is long, but no spikes on the head and the tip of the tail
      tail = cat ? 0 : THREE.MathUtils.smoothstep(L, .055, .085), guard = rnd() < (cat ? .05 : .24);
    // every hair goes its own way a little; guard hairs are longer and stray more
    side.crossVectors(n, f).normalize(); f.normalize().addScaledVector(side, (rnd() + rnd() - 1) * (guard ? .55 : .38) * (cat ? .8 : 1) * (1 - .45 * tail)).normalize().multiplyScalar(L * (guard ? .95 + (cat ? .15 : .45 - .20 * tail) * rnd() : .50 + .45 * rnd() + .12 * tail));
    p.toArray(root, h * 3); n.toArray(nor, h * 3); f.toArray(fur, h * 3); uv[h * 2] = u; uv[h * 2 + 1] = v;
    for (let k = 0; k < 4; k++) { si[h * 4 + k] = A.skinIndex.getComponent(V[big], k); sw[h * 4 + k] = A.skinWeight.getComponent(V[big], k); }
    r4.set([rnd() * 255, guard ? 255 : 0, rnd() * 255, rnd() * 255], h * 4);
  }
  const G = new THREE.InstancedBufferGeometry(), strip = [], I = [], I4 = (n, a, k, norm) => G.setAttribute(n, new THREE.InstancedBufferAttribute(a, k, norm));
  for (const t of AT) strip.push(-1, t, 0, 1, t, 0); strip.push(0, 1, 0); for (let i = 0; i < AT.length - 1; i++) { const o = i * 2; I.push(o, o + 1, o + 3, o, o + 3, o + 2); } const o = AT.length * 2; I.push(o - 2, o - 1, o);
  G.setIndex(I); G.setAttribute('position', new THREE.Float32BufferAttribute(strip, 3)); I4('hRoot', root, 3); I4('normal', nor, 3); I4('_fur', fur, 3); I4('uv', uv, 2); I4('skinIndex', si, 4); I4('skinWeight', sw, 4); I4('hRnd', r4, 4, true); G.instanceCount = count; return G;
}

/** Position along the hair. The same bow as the older fur, so the shape of the animal stays; hairs start a little below the skin, where the wool begins */
const PLACE = `
float hT=position.y;vFurLen=length(_fur);vec3 furN=normalize(normal),furD=_fur/max(vFurLen,1e-5);vFurH=hT;vH=hRnd;
#ifdef FUR_CAT
float lift=.40+.26*hRnd.z,
#else
float lift=.34+.34*hRnd.z,
#endif
bow=1.15+.5*hRnd.w;vec3 hB=cross(furN,furD)*(hRnd.w-.5)*.30*vFurLen;
transformed=hRoot+furN*vFurLen*(lift*hT-.20)+furD*vFurLen*.92*pow(hT,bow)+hB*hT*hT;
vec3 hTan=furN*lift+furD*.92*bow*pow(max(hT,.05),bow-1.)+hB*2.*hT/vFurLen;
`;
const COLOUR = `
furTone=vH.x;
#ifndef FUR_CAT
{vec3 c=textureLod(map,vMapUv,1.5).rgb;float t=clamp(vFurH,0.,1.),/* pixels on the edge can fall just outside the strip */guard=vH.y,tail=smoothstep(.050,.085,vFurLen),grey=dot(c,vec3(.3,.55,.15));
c*=mix(.84,1.44,furTone);c=mix(c,vec3(grey)*vec3(1.2,1.,.8),.16*vH.z);
c*=mix(1.,mix(1.15,.56,step(.50,vH.w)*(1.-smoothstep(.22,.42,grey))),guard*smoothstep(.25,.8,t));                               // guard hairs: many end dark, some end pale
c=mix(c,c*vec3(1.42,1.32,1.18),smoothstep(.45,1.,t)*(1.-guard)*.75);
c*=mix(vec3(1.),mix(vec3(.62,.50,.42),vec3(1.22,1.12,.96),smoothstep(.10,1.,t)),tail);
furAO=mix(.30,1.,pow(t,.7));diffuseColor.rgb*=c*furAO;}
#else
// a soft tabby: pale at the root and the tip, with the stripes deepened, since long hairs blur them. Short hair lets the light through to the skin
{vec3 c=textureLod(map,vMapUv,1.).rgb;float t=clamp(vFurH,0.,1.),g0=dot(c,vec3(.3,.55,.15));
c*=mix(1.08,1.30,furTone)*clamp(pow(g0/.22,.55),.55,1.06);c=mix(mix(c,vec3(g0)*vec3(1.35,1.12,.88),.35),c,smoothstep(.05,.45,t));
c=mix(c,c*1.20,smoothstep(.40,1.,t)*mix(.6,1.,vH.w));                     // soft, pale tips
furAO=mix(mix(.75,.42,smoothstep(.008,.060,vFurLen)),1.,pow(t,.6));diffuseColor.rgb*=c*furAO;}
#endif
`;

// The cat is lit by the room's lamps (catlight.js), and that for every pixel of every hair. The same light as FUR_LIGHT, but with whatever the
// lamps have in common worked out once, and plain multiplications for the highlights. Of the lights aimed at the tree only the strongest
// shows on the cat; its shadow is read once per pixel, a little to the side for every hair, which blurs the edge
const LAMP = `
struct Coat{vec3 T,A,B,N,E;float hair,edge;};
vec3 lampOn(const in Coat f,const in vec3 L,const in vec3 color,const in vec3 diffuse){
 float nl=dot(f.N,L),tl=dot(f.T,L),h2=max(2.+2.*dot(L,f.E),1e-3),a=dot(f.A,L+f.E),b=dot(f.B,L+f.E),wrap=clamp((nl+.30*f.hair)/(1.+.30*f.hair),0.,1.);
 float s=max(0.,1.-a*a/h2),t=max(0.,1.-b*b/h2),k=max(0.,-dot(f.E,L));s*=s;s*=s;s*=s;s*=s;s*=s;s*=s;t*=t;t*=t*t*t*t*t*t;
 return color*(wrap*(mix(1.,.45+.65*sqrt(max(0.,1.-tl*tl)),f.hair)*RECIPROCAL_PI*diffuse+f.hair*furAO*(s*.030+t*.16*diffuse))+f.hair*vFurH*k*k*k*f.edge*1.1*diffuse);}
`;
const lampsOnly = f => f.replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>' + LAMP)
  .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace(/#if \( NUM_(DIR|POINT|SPOT)_LIGHTS > 0 \) && defined\( RE_Direct \)/g, '#if 0') + `
Coat coat;coat.N=geometryNormal;coat.E=geometryViewDir;coat.hair=smoothstep(.002,.012,vFurLen);coat.T=normalize(vFurT+coat.N*(furTone-.5)*.5);coat.A=normalize(coat.T+coat.N*.10);coat.B=normalize(coat.T-coat.N*.16);coat.edge=max(0.,1.-abs(dot(coat.N,coat.E)));coat.edge*=coat.edge;
#if NUM_SPOT_LIGHTS > 0
{IncidentLight q;getSpotLightInfo(spotLights[0],geometryPosition,q);
#if defined( USE_SHADOWMAP ) && NUM_SPOT_LIGHT_SHADOWS > 0
if(receiveShadow){vec4 c=vSpotLightCoord[0];c.xyz/=c.w;c.z+=spotLightShadows[0].shadowBias;if(c.z<=1.)q.color*=texture2DCompare(spotShadowMap[0],c.xy+(vec2(furTone,fract(furTone*7.31))-.5)*4./spotLightShadows[0].shadowMapSize,c.z);}
#endif
reflectedLight.directDiffuse+=lampOn(coat,q.direction,q.color,material.diffuseColor);}
#endif`)
  .replace(/for\(int k=0;k<(\d+);k\+\+\)\{IncidentLight q;.*?reflectedLight\);\}/, 'for(int k=0;k<$1;k++)reflectedLight.directDiffuse+=lampOn(coat,normalize((viewMatrix*vec4(catP[k],1.)).xyz-geometryPosition),catC[k]*vLamp[k],material.diffuseColor);');

// The squirrel's lights: the ceiling light with its shadow, and two faint ones. The same sums as FUR_LIGHT, but what the three have in common is
// worked out once, and highlights that are too weak to see are left out before they cost anything
const TOGETHER = `
struct Coat{vec3 T,A,B,N,E;float hair,edge;};
void coatOn(const in Coat f,const in IncidentLight q,const in PhysicalMaterial m,inout ReflectedLight r){
 vec3 L=q.direction,H=normalize(L+f.E);float nl=dot(f.N,L),tl=dot(f.T,L),wrap=clamp((nl+.30*f.hair)/(1.+.30*f.hair),0.,1.);
 float k=max(0.,-dot(f.E,L));r.directDiffuse+=q.color*(wrap*mix(1.,.45+.65*sqrt(max(0.,1.-tl*tl)),f.hair)*RECIPROCAL_PI+f.hair*vFurH*k*k*k*f.edge*1.1)*m.diffuseColor;
 float a=dot(f.A,H),b=dot(f.B,H),s=max(0.,1.-a*a),t=max(0.,1.-b*b);r.directSpecular+=q.color*wrap*f.hair*furAO*(exp2(70.*log2(s+1e-4))*.030+exp2(14.*log2(t+1e-4))*.16*m.diffuseColor);
 if(f.hair<1.)r.directSpecular+=q.color*clamp(nl,0.,1.)*(1.-f.hair)*BRDF_GGX(L,f.E,f.N,m);}
`;
const together = f => f.replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>' + TOGETHER)
  .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace(/#if \( NUM_(DIR|POINT|SPOT)_LIGHTS > 0 \) && defined\( RE_Direct \)/g, '#if 0') + `
{Coat coat;IncidentLight q;coat.N=geometryNormal;coat.E=geometryViewDir;coat.hair=smoothstep(.002,.012,vFurLen);coat.T=normalize(vFurT+coat.N*(furTone-.5)*.5);coat.A=normalize(coat.T+coat.N*.10);coat.B=normalize(coat.T-coat.N*.16);coat.edge=max(0.,1.-abs(dot(coat.N,coat.E)));coat.edge*=coat.edge;
#if NUM_SPOT_LIGHTS > 0
getSpotLightInfo(spotLights[0],geometryPosition,q);
#if defined( USE_SHADOWMAP ) && NUM_SPOT_LIGHT_SHADOWS > 0
if(q.visible&&receiveShadow&&dot(q.color,vec3(1.))>0.){
#if defined(STRAND) && defined(KEY_SHADOW)
  // One hardware-filtered tap per strand. Fixed random offsets across neighbouring
  // hairs soften edges without introducing noise that changes every frame.
  vec3 sc=vSpotLightCoord[0].xyz/vSpotLightCoord[0].w;
  sc.z+=spotLightShadows[0].shadowBias;
  if(sc.z<=1.&&all(greaterThanEqual(sc.xy,vec2(0.)))&&all(lessThanEqual(sc.xy,vec2(1.))))
    q.color*=texture(keyShadow,vec3(sc.xy+(vH.zw-.5)*3./spotLightShadows[0].shadowMapSize,sc.z));
#else
  q.color*=getShadow(spotShadowMap[0],spotLightShadows[0].shadowMapSize,spotLightShadows[0].shadowIntensity,spotLightShadows[0].shadowBias,spotLightShadows[0].shadowRadius,vSpotLightCoord[0]);
#endif
}
#endif
coatOn(coat,q,material,reflectedLight);
#endif
#if NUM_POINT_LIGHTS > 0
getPointLightInfo(pointLights[0],geometryPosition,q);coatOn(coat,q,material,reflectedLight);
#endif
#if NUM_DIR_LIGHTS > 0
getDirectionalLightInfo(directionalLights[0],q);coatOn(coat,q,material,reflectedLight);
#endif
}`);

/** Returns the same handles as addFur: layers, setLayers and lod. 40 layers stand for all the hairs. thin: width of the hairs; coat: 'cat' for a tabby */
export function addHair(mesh, {count = COUNT, thin = 1, coat = '', spacing} = {}) {
  const cat = coat === 'cat';
  const skin = mesh.material, before = skin.onBeforeCompile, key = skin.customProgramCacheKey.bind(skin), m = skin.clone(), U = {hWide: {value: thin}, hTall: {value: 800}};
  m.normalMap = null; m.side = THREE.DoubleSide;
  m.onBeforeCompile = (s, r) => {
    before.call(m, s, r); Object.assign(s.uniforms, U);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + (cat ? '#define FUR_CAT\n' : '') + 'attribute vec3 hRoot,_fur;attribute vec4 hRnd;uniform float hWide,hTall;varying float vFurLen,vFurH;varying vec3 vFurT;varying vec4 vH;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>' + PLACE)
      // hairs on the far side of the body are never seen: leave them out, and on the cat also some of those that lie close together where the body curves away. Then don't work out the cat's lamps for them (catlight.js)
      .replace('#include <skinning_vertex>', '#include <skinning_vertex>\nbool hHide=dot(normalize(normalMatrix*objectNormal),normalize((modelViewMatrix*vec4(transformed,1.)).xyz))>' + (cat ? '.40-.85*fract(hRnd.x*7.3+hRnd.z*3.1);' : '.45;'))
      .replace(/for\(int i=0;i<\d+;i\+\+\)\{vec3 v=catOcc/, 'if(!hHide)$&')
      .replace('vCoat=vec3(0.);{', 'vCoat=vec3(0.);if(!hHide){')                   // the lamps on the squirrel (coatlight.js)
      .replace('#include <project_vertex>', `#include <project_vertex>
#ifdef USE_SKINNING
hTan=mat3(skinMatrix)*hTan;
#endif
vFurT=normalMatrix*hTan;
{float w=mix(.00075,.00125,hRnd.z)*mix(1.,.85,hRnd.y)*(.78+.30*smoothstep(.02,.09,vFurLen))*length(modelMatrix[0].xyz)*hWide,px=-mvPosition.z/(projectionMatrix[1][1]*hTall);
mvPosition.xyz+=normalize(cross(vFurT,mvPosition.xyz))*position.x*max(w,px*.55)*(1.-.45*hT*hT);gl_Position=projectionMatrix*mvPosition;
if(hHide)gl_Position=vec4(0.,0.,2.,1.);}`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n#define STRAND\n#define FUR_RIM ' + (cat ? '1.4\n#define FUR_CAT' : '3.') + '\nvarying float vFurLen,vFurH;varying vec3 vFurT;varying vec4 vH;float furAO=1.,furTone=.5;')
      .replace('#include <map_fragment>', COLOUR)
      .replace('#include <normal_fragment_maps>', 'normal=normalize(normal*faceDirection+normalize(vFurT)*.30*(furTone-.35)+cross(normalize(vFurT),normal)*.5*(vH.z-.5));')
      .replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>' + FUR_LIGHT)
      .replace('#include <lights_fragment_maps>', FUR_MATTE).replace('#include <lights_fragment_end>', '#include <lights_fragment_end>' + FUR_RIM);
    s.fragmentShader = (cat ? lampsOnly : together)(s.fragmentShader);
  };
  m.customProgramCacheKey = () => 'hair' + coat + key();
  const hairs = new THREE.SkinnedMesh(grow(mesh, count, cat), m); hairs.name = 'SquirrelHair'; hairs.frustumCulled = false; hairs.receiveShadow = mesh.receiveShadow;
  hairs.position.copy(mesh.position); hairs.quaternion.copy(mesh.quaternion); hairs.scale.copy(mesh.scale); hairs.bind(mesh.skeleton, mesh.bindMatrix); mesh.parent.add(hairs);
  const size = new THREE.Vector2(); hairs.onBeforeRender = r => { const t = r.getRenderTarget(); U.hTall.value = t ? t.height : r.getDrawingBufferSize(size).y; };
  const wool = addFur(mesh, {layers: WOOL, top: cat ? .8 : WOOL_TOP, coat, spacing}), at = new THREE.Vector3(), eye = new THREE.Vector3(), sc = new THREE.Vector3();
  { const w = wool.mesh.material, b = w.onBeforeCompile, k = w.customProgramCacheKey; w.onBeforeCompile = (s, r) => { b.call(w, s, r); s.fragmentShader = (cat ? lampsOnly : together)(s.fragmentShader); }; w.customProgramCacheKey = () => (cat ? 'lamps' : 'together') + k.call(w); }
  const api = {mesh: hairs, wool, layers: 40, count, minimum: LEAST,
    /** few: only the older fur, without hairs. For pictures too small to show the difference, as in the ornaments */
    setLayers(n, few = false) {
      if (!few) n = Math.max(n, api.minimum); api.layers = n; hairs.visible = !few; wool.setTop(few ? 1 : cat ? .8 : WOOL_TOP); if (few) return wool.setLayers(n);
      const share = Math.min(1, n / 40); hairs.geometry.instanceCount = Math.round(count * share); U.hWide.value = thin * Math.min(2.6, 1 / Math.sqrt(share)); wool.setLayers(Math.max(4, Math.round(WOOL * share))); },
    /** No more hairs than the distance, share and the size of the picture call for */
    lod(camera, share = 1, height = U.hTall.value) {
      const d = mesh.skeleton.bones[0].getWorldPosition(at).distanceTo(camera.getWorldPosition(eye)) / mesh.getWorldScale(sc).x, pixels = .0009 * thin * camera.projectionMatrix.elements[5] * height / (2 * d);      // how wide a typical hair is in the picture
      api.setLayers(40 * Math.min(share * THREE.MathUtils.clamp(2.2 / d, .2, 1), pixels / FINE)); }};
  return api;
}
