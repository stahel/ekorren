// The squirrel's clips are made for flat ground. On a branch, every paw goes down the side of the bark instead: it follows the branch's curve
// and thickness, tilts to lie flat against it, and the elbow or knee bends to match.
import * as THREE from 'three';
const {clamp, lerp, smoothstep} = THREE.MathUtils;
const MOST = 1.05;                      // furthest round the branch a paw goes, in radians from the top
const SINK = .85;                       // how much of the paws' way down the body follows, so that the legs stay bent
const FREE = [.13, .46];                // a paw lifted higher than this (squirrel units) starts to let go of the branch, and has let go

const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion();
const S = V(), E = V(), W = V(), d = V(), pole = V(), a = V(), b = V(), q = Q(), qp = Q(), qt = Q(), own = Q();
const turn = o => { o.parent.getWorldQuaternion(qp); o.quaternion.premultiply(qt.copy(qp).invert().multiply(q).multiply(qp)); o.updateMatrixWorld(true); };     // by q, given in world space
/** Bend a leg (upper, lower, paw) so that the paw's joint ends up at `to`. The paw keeps its direction, apart from the turn `roll` */
export function reach([upper, lower, foot], to, roll) {
  upper.getWorldPosition(S); lower.getWorldPosition(E); foot.getWorldPosition(W); foot.getWorldQuaternion(own); const l1 = E.distanceTo(S), l2 = W.distanceTo(E);
  d.subVectors(to, S); const l = clamp(d.length(), Math.abs(l1 - l2) * 1.02, (l1 + l2) * .998); d.normalize(); a.subVectors(E, S); pole.copy(a).addScaledVector(d, -a.dot(d)).normalize();
  const c = clamp((l1 * l1 + l * l - l2 * l2) / (2 * l1 * l), -1, 1); b.copy(d).multiplyScalar(l1 * c).addScaledVector(pole, l1 * Math.sqrt(1 - c * c));
  q.setFromUnitVectors(a.normalize(), b.normalize()); turn(upper); lower.getWorldPosition(E); foot.getWorldPosition(W); q.setFromUnitVectors(a.subVectors(W, E).normalize(), b.copy(S).addScaledVector(d, l).sub(E).normalize()); turn(lower);
  foot.parent.getWorldQuaternion(qp).invert(); if (roll) qp.multiply(roll); foot.quaternion.copy(qp.multiply(own)); foot.updateMatrixWorld(true);
}

/** scale: metres in one squirrel unit */
export function createGrip({squirrel: sq, scale}) {
  const legs = [];
  for (const n of ['L', 'R']) for (const [names, rest] of [[['ArmUpper', 'ArmLower', 'Hand'], .062], [['Thigh', 'Shin', 'Foot'], .085]]) legs.push({b: names.map(x => sq.getObjectByName(x + n)), own: names.map(Q), rest, to: V(), roll: Q(), w: 0, free: 0});
  const hips = sq.getObjectByName('Hips'), high = V(); let sink = 0;
  const t = V(), side = V(), up = V(), here = {p: V(), n: V(), t: V()}, there = {p: V(), n: V(), t: V()};
  let hold = 0, on = null, at = 0, set = false;
  return {
    get hold() { return hold; },
    /** Before the clips move on: they don't write a bone again that stands still in them */
    undo() { if (set) for (const l of legs) l.b.forEach((o, i) => o.quaternion.copy(l.own[i])); if (set) hips.position.copy(high); set = false; },
    /** After the clips. st: the player's state */
    update(dt, st) {
      const e = st.edge, stands = e.limb && !st.move?.fall && !st.move?.air; if (stands) { on = e; at = st.s; } hold += ((stands ? 1 : 0) - hold) * (1 - Math.exp(-dt * (stands ? 14 : 22))); if (hold < .004 || !on) return;
      sq.updateMatrixWorld(true); set = true; for (const l of legs) l.b.forEach((o, i) => l.own[i].copy(o.quaternion)); high.copy(hips.position); const down = [0, 0];
      on.at(at, here); up.set(0, 1, 0).applyQuaternion(sq.quaternion); t.copy(here.t).addScaledVector(up, -here.t.dot(up)).normalize(); side.crossVectors(up, t);
      legs.forEach((l, n) => {
        l.b[2].getWorldPosition(W).sub(sq.position); const along = W.dot(t), x = W.dot(side), y = W.dot(up), free = smoothstep(y / scale - l.rest, FREE[0], FREE[1]);
        l.free += clamp(free - l.free, -dt * 5, dt * 5); const w = l.w = hold * (1 - l.free); if (w < .002) return;
        const s = clamp(at + along, 0, on.len), u = s / on.len * 13, i = Math.min(12, Math.floor(u)), r = lerp(on.r[i], on.r[i + 1], u - i);
        let x0 = 0, y0 = 0; if (stands) { on.at(s, there); there.p.sub(sq.position); x0 = there.p.dot(side); y0 = there.p.dot(up); }                    // the branch is seldom quite straight
        const angle = w * MOST * Math.tanh((x - x0) / (r * MOST)), h = r + y;
        l.to.copy(sq.position).addScaledVector(t, along).addScaledVector(side, lerp(x, x0 + Math.sin(angle) * h, w)).addScaledVector(up, lerp(y, y0 - r + Math.cos(angle) * h, w));
        l.roll.setFromAxisAngle(t, -angle); down[n % 2] += y / 2 - (l.to.dot(up) - sq.position.dot(up)) / 2;
      });
      // the body sinks as far as the front or the hind paws do, whichever is less: sitting up, with the front paws in the air, it stays
      sink += (SINK * Math.max(0, Math.min(down[0], down[1])) - sink) * (1 - Math.exp(-dt * 12)); hips.parent.getWorldQuaternion(qp).invert(); hips.position.addScaledVector(a.copy(up).applyQuaternion(qp), -sink / scale); hips.updateMatrixWorld(true);
      for (const l of legs) if (l.w >= .002) reach(l.b, l.to, l.roll);
    }};
}
