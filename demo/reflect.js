// The squirrel's reflection in the ornaments. The room's reflection is a fixed picture (env.hdr); the squirrel is drawn on
// top of it, live. The few ornaments that show it best each get a small picture of the squirrel as seen from their centre.
// In the shader, the mirrored view ray is followed to that picture, so the ornament's curve bends it as it should.
import * as THREE from 'three';
const N = 6, COLS = 3, ROWS = 2, TILE = 256, LAYER = 1, R0 = .20;   // R0: radius of a sphere around the squirrel (metres)
const V = () => new THREE.Vector3(), ease = (rate, dt) => 1 - Math.exp(-rate * dt);

export function createReflections({renderer, scene, squirrel, lights, fur, orn, sag, center, mirrors = N}) {
  const rt = new THREE.WebGLRenderTarget(COLS * TILE, ROWS * TILE, {type: THREE.HalfFloatType, samples: 4, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter});
  const slots = Array.from({length: N}, () => ({o: -1, w: 0})), vecs = () => ({value: Array.from({length: N}, V)});
  const U = {reflMap: {value: rt.texture}, reflId: {value: new Array(N).fill(-1)}, reflW: {value: new Array(N).fill(0)}, reflO: vecs(), reflC: vecs(), reflX: vecs(), reflY: vecs()};
  // only the squirrel and the lights are on this layer
  squirrel.traverse(o => o.layers.enable(LAYER)); for (const l of lights) l.layers.enable(LAYER);
  const cams = slots.map((_, i) => { const c = new THREE.PerspectiveCamera(60, 1, .01, 4); c.layers.set(LAYER); c.viewport = new THREE.Vector4(i % COLS * TILE, Math.floor(i / COLS) * TILE, TILE, TILE); return c; });
  const rig = new THREE.ArrayCamera(cams); rig.layers.set(LAYER);
  const limbs = Object.keys(sag.L), shiny = orn.map((o, i) => i).filter(i => orn[i].k !== 'wstar');
  const where = (i, v) => { const o = orn[i]; v.set(...o.p); if (o.on) { const k = limbs[o.on - 1], l = sag.U.sagL.value[o.on - 1]; v.y += sag.at(k, v.x * l.x + v.z * l.y - l.z); } v.y -= o.s * (o.k === 'drop' ? 1.2 : 1); return v; };
  const C = V(), p = V(), d = V(), look = V(), clear = new THREE.Color(); let frame = 0, interval = 2, wool = 6;
  const best = [], scores = new Float64Array(mirrors), used = [];
  /** How well ornament i shows the squirrel: its size on screen times the squirrel's size in it */
  function score(i, cam) {
    where(i, p); d.subVectors(p, cam.position); const dc = d.length(); if (dc > 2.2 || d.dot(look) < dc * .5) return 0;
    const ds = p.distanceTo(C); if (ds > 1.1) return 0;
    const ax = C.x - p.x, az = C.z - p.z, t = THREE.MathUtils.clamp(((center[0] - p.x) * ax + (center[2] - p.z) * az) / (ax * ax + az * az + 1e-6), 0, 1);
    if (Math.hypot(p.x + ax * t - center[0], p.z + az * t - center[2]) < .07) return 0;                                                   // behind the trunk
    return orn[i].s / Math.max(dc, .1) * Math.min(1, .25 / ds);
  }
  return {
    U, rt, slots, where,
    configure(settings) {
      const {tile} = settings;
      interval = settings.interval;
      wool = settings.wool;
      if (rt.width === tile * COLS) return;
      rt.setSize(tile * COLS, tile * ROWS);
      cams.forEach((c, i) => c.viewport.set(i % COLS * tile, Math.floor(i / COLS) * tile, tile, tile));
      // A resized atlas has no image until the next reflection frame.
      for (const slot of slots) slot.fresh = true;
    },
    update(dt, cam) {
      squirrel.getWorldPosition(C); d.set(0, .10, -.02).applyQuaternion(squirrel.quaternion); C.add(d); cam.getWorldDirection(look);
      // Stable descending selection, including the original order for equal scores.
      best.length = 0;
      for (const i of shiny) {
        const value = score(i, cam);
        if (!(value > .012)) continue;
        let j = best.length;
        while (j && scores[j - 1] < value) {
          if (j < mirrors) { scores[j] = scores[j - 1]; best[j] = best[j - 1]; }
          j--;
        }
        if (j < mirrors) { best[j] = i; scores[j] = value; }
      }
      for (const s of slots) { const keep = best.includes(s.o); s.w += ((keep ? 1 : 0) - s.w) * ease(keep ? 6 : 12, dt); if (!keep && s.w < .02) { s.o = -1; s.w = 0; } }
      for (const i of best) if (!slots.some(s => s.o === i)) { const s = slots.find(s => s.o < 0); if (s) { s.o = i; s.w = 0; s.fresh = true; } }
      slots.forEach((s, k) => { U.reflW.value[k] = s.fresh ? 0 : s.w; });
      if (frame++ % interval !== 1 || !slots.some(s => s.o >= 0)) return;            // the shadow map takes the other frames
      used.length = 0;
      slots.forEach((s, k) => {
        U.reflId.value[k] = s.o; if (s.o < 0) return; s.fresh = false;
        const O = where(s.o, U.reflO.value[k]), c = cams[k], dist = O.distanceTo(C), tan = Math.min(1.7, R0 / Math.sqrt(Math.max(dist * dist - R0 * R0, 1e-4)));
        U.reflC.value[k].copy(C); c.position.copy(O); c.up.set(0, 1, 0); c.lookAt(C); c.fov = 2 * Math.atan(tan) * THREE.MathUtils.RAD2DEG; c.updateProjectionMatrix(); c.updateMatrixWorld();
        const m = c.matrixWorld.elements, h = 1 / (dist * tan); U.reflX.value[k].set(m[0], m[1], m[2]).multiplyScalar(h); U.reflY.value[k].set(m[4], m[5], m[6]).multiplyScalar(h); used.push(c);
      });
      rig.cameras = used;
      const layers = fur.layers, shadows = renderer.shadowMap.needsUpdate, old = renderer.getRenderTarget(), alpha = renderer.getClearAlpha(); renderer.getClearColor(clear);
      fur.setLayers(wool, true); renderer.shadowMap.needsUpdate = false; renderer.setClearColor(0, 0); renderer.setRenderTarget(rt); renderer.render(scene, rig);
      renderer.setRenderTarget(old); renderer.setClearColor(clear, alpha); renderer.shadowMap.needsUpdate = shadows; fur.setLayers(layers);
    }};
}

// ---- shaders: aOrn is the ornament's number ----
export const REFL_VERT = `attribute float aOrn;uniform float reflId[${N}];flat varying int vRefl;`;
export const REFL_SET = `vRefl=-1;for(int i=0;i<${N};i++)if(reflId[i]==aOrn)vRefl=i;`;
export const REFL_FRAG = `flat varying int vRefl;uniform sampler2D reflMap;uniform float reflW[${N}];uniform vec3 reflO[${N}],reflC[${N}],reflX[${N}],reflY[${N}];
vec4 squirrelIn(vec3 p,vec3 r,float rough){
  int k=max(vRefl,0);vec3 C=reflC[k],n=C-reflO[k];float f=dot(r,n);vec3 q=p+r*dot(C-p,n)/max(f,1e-4)-C;
  float halfTile=float(textureSize(reflMap,0).x)/${2 * COLS}.;
  vec2 u=vec2(dot(q,reflX[k]),dot(q,reflY[k])),a=dFdx(u)*halfTile,b=dFdy(u)*halfTile;
  if(vRefl<0||f<=1e-4||max(abs(u.x),abs(u.y))>.96)return vec4(0.);
  float lod=clamp(.5*log2(max(max(dot(a,a),dot(b,b)),1e-6)),0.,3.)+rough*rough*16.;
  vec4 c=textureLod(reflMap,(u*.5+.5+vec2(k%${COLS},k/${COLS}))/vec2(${COLS}.,${ROWS}.),lod);
  c.a=min(1.,c.a*1.3);return c*reflW[k];}
`;
/** Silvered glass: the squirrel covers most of the paint and takes on some of its colour. Matt paint shows a faint, blurred one */
export const REFL_LIGHT = `
{vec3 wr=inverseTransformDirection(reflect(-normalize(vViewPosition),normal),viewMatrix);float gloss=smoothstep(.5,.1,roughnessFactor);
vec4 sq=squirrelIn(vWP,wr,roughnessFactor);vec3 paint=diffuseColor.rgb/max(max(diffuseColor.r,diffuseColor.g),max(diffuseColor.b,.01));
float k=mix(.22,.86,gloss*step(.01,metalnessFactor));outgoingLight=outgoingLight*(1.-sq.a*k)+sq.rgb*mix(vec3(1.),paint,.35)*k*1.7;}
#include <opaque_fragment>`;
