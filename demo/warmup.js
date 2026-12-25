// Gets every shader ready before the first picture. three.js would make them one by one, each when it is first drawn, and wait for each of them.
// Asked for all at once, the graphics driver works on several at a time, which makes the first start much shorter. (After that the browser remembers them.)
import * as THREE from 'three';
const LONGEST = 40, SIDE = {[THREE.FrontSide]: THREE.BackSide, [THREE.BackSide]: THREE.FrontSide, [THREE.DoubleSide]: THREE.DoubleSide};      // seconds before it goes on without them; the side that three.js draws in the shadow map
const AS = ['alphaMap', 'alphaTest', 'map', 'displacementMap', 'displacementScale', 'displacementBias'];      // what a shadow takes over from the material

/** Asks for all shaders: those of the scene, its shadows and every pass of the composer. target: what the scene is drawn into. Returns ready(), which waits for them */
export function warmUp({renderer, scene, cam, composer, target}) {
  const draw = renderer.render, old = renderer.getRenderTarget();
  renderer.render = (s, c) => { renderer.compile(s, c); };                      // a whole picture, with everything asked for instead of drawn
  try { composer.render(0); } finally { renderer.render = draw; }
  const plain = new THREE.MeshDepthMaterial({depthPacking: THREE.RGBADepthPacking}), cast = []; scene.traverse(o => { if (o.isMesh && o.castShadow) cast.push(o); });
  renderer.setRenderTarget(target);
  for (const o of cast) {                                                       // the same settings as in WebGLShadowMap, so that it finds these shaders
    const own = o.material, m = o.customDepthMaterial ?? plain; m.side = own.shadowSide ?? SIDE[own.side]; for (const k of AS) m[k] = own[k]; m.needsUpdate = true;
    o.material = m; try { renderer.compile(o, cam, scene); } finally { o.material = own; }
  }
  renderer.setRenderTarget(old);
  /** progress: gets the share that is ready, 0 to 1 */
  return {async ready(progress) {
    const end = performance.now() + LONGEST * 1000, all = renderer.info.programs;
    for (let n; performance.now() < end && (n = all.filter(p => p.isReady()).length) < all.length;) { window.loadedAt = Date.now(); progress(n / all.length); await new Promise(r => setTimeout(r, 20)); }      // loadedAt: tells index.html that it has not stopped
  }};
}

const QUICK = 40;                                                               // milliseconds: parts that take less than this are made larger
/**
 * The first time a shader draws, the graphics driver has more work to do, and the page stands still meanwhile. So everything under root is drawn a little at a time,
 * one object for each shader and then all the rest, and the loading bar moves in between. When it goes fast (the browser remembers this work too), the parts grow.
 * draw: draws the scene and waits until that is done. progress: gets the share that has been drawn, 0 to 1
 */
export async function drawInParts({renderer, scene, root = scene, draw, progress}) {
  const drawn = o => o.isMesh || o.isPoints || o.isLine || o.isSprite, all = [], first = [], rest = [], seen = new Set();
  scene.traverse(o => { if (drawn(o) && o.layers.isEnabled(0)) all.push(o); });
  root.traverse(o => { if (!drawn(o)) return;
    const key = [o.material].flat().map(m => [renderer.properties.get(m).currentProgram?.id, m.side, m.blending, m.transparent, m.alphaToCoverage]).join() + o.castShadow; (seen.has(key) ? rest : first).push(o); seen.add(key); });
  for (const o of all) o.layers.disable(0);                                     // not .visible, which would hide the children as well
  try {
    for (let i = 0, n = 1; i < first.length;) {
      const part = first.slice(i, i + n), t = performance.now(); i += part.length; if (i === first.length) part.push(...rest);
      for (const o of part) o.layers.enable(0); draw(); for (const o of part) o.layers.disable(0);
      progress(i / first.length); if (performance.now() - t < QUICK) n *= 2; else { n = 1; await new Promise(r => setTimeout(r, 20)); }
    }
  } finally { for (const o of all) o.layers.enable(0); }
}
