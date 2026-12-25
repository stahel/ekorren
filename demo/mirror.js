// The tree's reflection in the ornaments. One picture of the tree, all the way round, is taken from a spot where an ornament
// could hang, before play starts. Where there is no tree it is see-through, and the picture of the room (env.hdr) shows.
// Every ornament turns the picture so that the tree is on the right side of it, and half of them mirror it, so that neighbours differ.
import * as THREE from 'three';

/** size: of each of the six sides, in pixels */
export function createTreeMirror({renderer, scene, tree, group, key, U, looks, size}) {
  const make = n => new THREE.WebGLCubeRenderTarget(n, {type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter});
  const rt = make(size), none = make(1), box = new THREE.CubeCamera(.02, 12, rt), [cx, , cz] = tree.center, toKey = Math.atan2(key.x - cx, key.z - cz), p = new THREE.Vector3(), q = new THREE.Vector3();
  // the most open spot at the height of a typical ornament, on the lit side
  const near = tree.orn.filter(o => o.p[1] > 1.2 && o.p[1] < 2.2), r = near.reduce((s, o) => s + Math.hypot(o.p[0] - cx, o.p[2] - cz), 0) / near.length; let best = -1, turn = 0;
  for (let i = 0; i < 40; i++) for (const y of [1.45, 1.6, 1.75]) {
    const a = toKey + (i / 39 - .5) * 1.8; p.set(cx + Math.sin(a) * r, y, cz + Math.cos(a) * r); let d = 9;
    for (const o of tree.orn) d = Math.min(d, p.distanceTo(q.set(...o.p)) - o.s); for (const f of tree.fronds) d = Math.min(d, p.distanceTo(q.set(f[11] + f[2] * .1, f[12] + f[5] * .1, f[13] + f[8] * .1)) + .03);
    if (d > best) { best = d; turn = a; box.position.copy(p); }
  }
  const V = {treeMap: {value: none.texture}, treeAt: {value: new THREE.Vector3(cx, cz, turn)}};
  return {
    U: V, rt, at: box.position,
    /** Takes the picture. looks: what has to be told about each camera, such as the needles, which leave out what is out of view */
    take() {
      const hidden = [], old = renderer.getRenderTarget(), alpha = renderer.getClearAlpha(), clear = renderer.getClearColor(new THREE.Color()), fold = U.foldK.value, back = scene.background;
      for (const o of scene.children) if (o !== group && !o.isLight && o.visible) { hidden.push(o); o.visible = false; }
      V.treeMap.value = none.texture; U.foldK.value = 0; scene.background = null; renderer.setClearColor(0, 0); renderer.shadowMap.needsUpdate = true;
      if (box.coordinateSystem !== renderer.coordinateSystem) { box.coordinateSystem = renderer.coordinateSystem; box.updateCoordinateSystem(); } box.updateMatrixWorld(true);
      rt.texture.generateMipmaps = false;
      box.children.forEach((c, i) => { q.copy(c.position); const m = c.matrixWorld.clone(), view = new THREE.PerspectiveCamera(); view.projectionMatrix.copy(c.projectionMatrix); view.projectionMatrixInverse.copy(c.projectionMatrixInverse); m.decompose(view.position, view.quaternion, view.scale); view.updateMatrixWorld(true);
        for (const f of looks) f(view); if (i === 5) rt.texture.generateMipmaps = true; renderer.setRenderTarget(rt, i); renderer.clear(); renderer.render(scene, view); });
      renderer.setRenderTarget(old); renderer.setClearColor(clear, alpha); scene.background = back; U.foldK.value = fold; for (const o of hidden) o.visible = true; V.treeMap.value = rt.texture;
    }};
}

// ---- shaders. aOrn is the ornament's number ----
export const TREE_VERT = 'uniform vec3 treeAt;flat varying vec4 vTurn;';
export const TREE_SET = `{vec2 o=(modelMatrix*instanceMatrix[3]).xz-treeAt.xy;float a=treeAt.z-atan(o.x,o.y);vTurn=vec4(cos(a),sin(a),treeAt.z,mod(aOrn,2.)<.5?1.:-1.);}`;
export const TREE_FRAG = `flat varying vec4 vTurn;uniform samplerCube treeMap;
vec4 treeIn(vec3 r,float rough){vec3 d=vec3(r.x*vTurn.x+r.z*vTurn.y,r.y,r.z*vTurn.x-r.x*vTurn.y);
  vec2 n=vec2(cos(vTurn.z),-sin(vTurn.z));if(vTurn.w<0.)d.xz-=2.*dot(d.xz,n)*n;      // mirrored left to right, seen from the tree
  return texture(treeMap,d,rough*7.);}
`;
/** In front of the room's reflection. Goes before REFL_LIGHT, which puts the squirrel in front of both */
export const TREE_LIGHT = `
if(metalnessFactor>.01){vec3 tr=inverseTransformDirection(reflect(-normalize(vViewPosition),normal),viewMatrix);vec4 t=treeIn(tr,roughnessFactor);t.rgb=min(mix(vec3(dot(t.rgb,vec3(.3,.55,.15)))*vec3(1.08,1.,.86),t.rgb,.6),vec3(12.));      // greenery a little greyer, or gold turns green

float tf=pow(1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.),5.),ta=min(t.a,1.);vec3 tp=diffuseColor.rgb/max(max(diffuseColor.r,diffuseColor.g),max(diffuseColor.b,.01));
outgoingLight=outgoingLight*(1.-.84*ta)+t.rgb*mix(tp,vec3(1.),.06+.5*tf)*1.5;}
`;
