// Tinsel garlands: thousands of thin, twisted foil strips around a thread, laid along the paths in tree.json (tinsel).
// The paths lie on the branches; a piece on a walkable limb carries that limb's number and sags with it.
// Short pieces are instanced, in three levels of detail that are dealt out by distance to the camera.
import {uploadInstances} from './quality.js';
import * as THREE from 'three';
const PIECE = .075, R = .040, LEVELS = [{n: 290, w: .0012, rows: 3, to: .85}, {n: 120, w: .0021, rows: 2, to: 2}, {n: 66, w: .0030, rows: 1, to: 99}];

/** One piece, along x: strips radiate from the thread, swept forward, each with its own twist, curl and glitter seed */
function piece({n, w, rows}, seed) {
  let s = seed; const rnd = () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296, P = [], Nn = [], T = [], I = [];
  const d = new THREE.Vector3(), side = new THREE.Vector3(), nor = new THREE.Vector3(), p = new THREE.Vector3(), X = new THREE.Vector3(1, 0, 0);
  for (let i = 0; i < n; i++) {
    const a = rnd() * Math.PI * 2, x = ((i + rnd()) / n - .5) * PIECE, len = R * (.62 + .5 * rnd()), sweep = .25 + .7 * rnd(), roll = rnd() * Math.PI, twist = (rnd() - .5) * 3.2, seedv = rnd(), o = P.length / 3;
    d.set(sweep, Math.cos(a), Math.sin(a)).normalize();
    for (let k = 0; k <= rows; k++) {
      const t = k / rows; p.set(x, 0, 0).addScaledVector(d, len * t); p.y -= .22 * len * t * t; p.x += .15 * len * t * t;
      side.crossVectors(d, X).normalize().applyAxisAngle(d, roll + twist * t); nor.crossVectors(side, d).normalize();
      for (const e of [-1, 1]) { P.push(p.x + side.x * w * .5 * e, p.y + side.y * w * .5 * e, p.z + side.z * w * .5 * e); Nn.push(nor.x, nor.y, nor.z); T.push(seedv, t); }
      if (k) { const q = o + k * 2; I.push(q - 2, q - 1, q + 1, q - 2, q + 1, q); }
    }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(Nn, 3)); g.setAttribute('aTin', new THREE.Float32BufferAttribute(T, 2)); g.setIndex(I); return g;
}

export function createTinsel(paths, material, parent) {
  const at = [], m4 = [], on = [], X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
  paths.forEach(({p: path, on: limb}, j) => {
    const c = new THREE.CatmullRomCurve3(path.map(p => new THREE.Vector3(...p))), n = Math.round(c.getLength() / (PIECE * .88)); c.arcLengthDivisions = path.length * 3;
    for (let i = 0; i < n; i++) {
      const u = (i + .5) / n, p = c.getPointAt(u); X.copy(c.getTangentAt(u)); Y.copy(UP).addScaledVector(X, -X.y).normalize(); Z.crossVectors(X, Y);
      const end = Math.min(1, .45 + Math.min(i, n - 1 - i) * .2), s = (.88 + .24 * ((i * 7 + j * 3) % 10) / 10) * end;                  // the ends thin out
      at.push(p); on.push(limb); m4.push(new THREE.Matrix4().makeBasis(X.clone(), Y.clone().multiplyScalar(s), Z.clone().multiplyScalar(s)).setPosition(p));
    }
  });
  const lod = LEVELS.map((l, i) => { const g = piece(l, 11 + i); g.setAttribute('aSag', new THREE.InstancedBufferAttribute(new Float32Array(at.length), 1)); const im = new THREE.InstancedMesh(g, material, at.length); im.frustumCulled = false; im.count = 0; im.renderOrder = 900; parent.add(im); return im; });
  let lastDetail, lastWide;
  const v = new THREE.Vector3(), look = new THREE.Vector3(), old = new THREE.Vector3(9, 9, 9), was = new THREE.Vector3();
  return {
    lod, count: at.length,
    update(cam, detail = 1) {
      cam.getWorldDirection(look); if (detail === lastDetail && lastWide === cam.projectionMatrix.elements[0] && old.distanceToSquared(cam.position) < 1e-6 && was.distanceToSquared(look) < 1e-6) return; lastDetail = detail; lastWide = cam.projectionMatrix.elements[0]; old.copy(cam.position); was.copy(look);
      const wide = Math.atan(Math.hypot(1 / cam.projectionMatrix.elements[0], 1 / cam.projectionMatrix.elements[5])), n = [0, 0, 0];      // wide: from the middle of the picture to a corner
      at.forEach((p, i) => { v.subVectors(p, cam.position); const d = v.length(); const round = on[i] ? .36 : .09; if (d > round && Math.acos(v.dot(look) / d) > wide + Math.asin(round / d)) return; const l = LEVELS.findIndex(l => d < l.to * detail || l.to > 9); lod[l].geometry.attributes.aSag.setX(n[l], on[i]); lod[l].setMatrixAt(n[l]++, m4[i]); });
      lod.forEach((im, l) => { im.count = n[l]; uploadInstances(im.instanceMatrix, n[l]); uploadInstances(im.geometry.attributes.aSag, n[l]); });
    }};
}

// ---- glitter: every strip mirrors one imaginary light; it flashes when the angle is right, more where fairy lights are near ----
export const TIN_VERT = 'attribute vec2 aTin;varying vec3 vTin;';
export const TIN_SET = 'vTin=vec3(aTin,fract(sin(dot(instanceMatrix[3].xyz,vec3(127.1,311.7,74.7)))*43758.5));';
export const TIN_FRAG = `varying vec3 vTin;uniform float time;
vec3 glitter(vec3 p,vec3 n,float b){float h=fract(vTin.x*17.31+vTin.z*7.7),k=fract(h*57.31);vec3 l=normalize(vec3(h,k,fract(h*131.7))*2.-1.+vec3(0.,.35,0.)),v=normalize(cameraPosition-p);
n=normalize(n+.10*vec3(sin(time*(.7+h)+k*40.),sin(time*(.9+k)+h*50.),0.));float s=abs(dot(n,normalize(l+v)));
return vec3(1.,.86,.68)*(pow(s,90.)*(1.1+b*34.)+pow(s,12.)*(.03+b*.4));}
`;
export const TIN_LIGHT = 'reflectedLight.directSpecular+=glitter(vWP,wn,b);';
