// Keeps the paws of the cat, and of a squirrel on the floor, above the ground. The clips are made for a flat floor at height 0, and dip a little below it here and there. Every paw is
// lifted onto whatever is under it, the floor or the mat, and the leg bends to match.
import * as THREE from 'three';
import {reach} from './grip.js';
const {smoothstep} = THREE.MathUtils, V = () => new THREE.Vector3();
const HIGH = [.06, .16];                // a paw this far up (metres) starts to leave the ground out of account, and has done so

const CLEAR = .002;                     // metres to spare, since the skin gives a little between two joints

/** ground(x, z): height of what the animal stands on. settle: also puts the animal itself at that height */
export function createFeet({animal, ground, settle = false}) {
  const bone = n => animal.getObjectByName(n), legs = [], to = V(), p = V();
  for (const s of ['L', 'R']) for (const [names, sole] of [[['ArmUpper', 'ArmLower', 'Hand'], ['Hand']], [['Thigh', 'Shin', 'Foot'], ['Foot', 'Toes']]]) legs.push({b: names.map(x => bone(x + s)), own: names.map(() => new THREE.Quaternion()), sole: sole.map(x => ({b: bone(x + s), P: []}))});
  // the outermost points of every paw, claws included: one of them is always the lowest
  const D = Array.from({length: 60}, (_, i) => { const y = 1 - (i + .5) / 30, r = Math.sqrt(1 - y * y), a = i * 2.39996; return new THREE.Vector3(Math.cos(a) * r, y, Math.sin(a) * r); }), all = new Map(); for (const l of legs) for (const s of l.sole) all.set(s.b, []);
  animal.traverse(o => {
    if (!o.isSkinnedMesh) return; const {position: P, skinIndex: I, skinWeight: W} = o.geometry.attributes;
    for (let i = 0; i < P.count; i++) for (let k = 0; k < 4; k++) if (W.getComponent(i, k) > .5) { const j = I.getComponent(i, k); all.get(o.skeleton.bones[j])?.push(V().fromBufferAttribute(P, i).applyMatrix4(o.bindMatrix).applyMatrix4(o.skeleton.boneInverses[j])); }
  });
  for (const l of legs) for (const s of l.sole) { const L = all.get(s.b); if (L.length) s.P = [...new Set(D.map(d => { let m = -1e9, best; for (const v of L) { const x = v.dot(d); if (x > m) { m = x; best = v; } } return best; }))]; }
  let set = false;
  return {
    /** Before the clips move on: they don't write a bone again that stands still in them */
    undo() { if (set) for (const l of legs) l.b.forEach((o, i) => o.quaternion.copy(l.own[i])); set = false; },
    /** After the clips */
    update() {
      let y = 0; for (const l of legs) { l.b[2].getWorldPosition(p); y += (l.floor = ground(p.x, p.z)) / 4; } if (settle) { animal.position.y = y; animal.updateMatrixWorld(true); } else y = animal.position.y; set = true;
      for (const l of legs) {
        l.b.forEach((o, i) => l.own[i].copy(o.quaternion)); let low = 9; for (const s of l.sole) for (const v of s.P) { p.copy(v).applyMatrix4(s.b.matrixWorld); low = Math.min(low, p.y - ground(p.x, p.z)); }
        const lift = Math.max((l.floor - y) * (1 - smoothstep(low, ...HIGH)), CLEAR - low); if (Math.abs(lift) < 1e-5) continue;
        l.b[2].getWorldPosition(to); to.y += lift; reach(l.b, to);
      }
    }};
}
