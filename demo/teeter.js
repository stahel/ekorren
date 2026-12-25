// Losing its balance: on a limb that bends too far, the squirrel rocks from side to side round the limb, never twice alike, and panics. The paws
// scrabble for a hold, now and then one slips off, the tail whips the other way, the ears go flat and the head darts about. Runs after grip.js.
import * as THREE from 'three';
import {reach} from './grip.js';
const {clamp} = THREE.MathUtils, V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion();
const LEAN = [.68, .95];                // how far it tips, in radians: when it starts to lose its balance, and just before it falls
const PAUSE = [.22, .38];               // seconds between one tip and the next, shortest and longest
const TIP = 12, CATCH = 15;             // how quickly it tips over, and how quickly it catches itself
const ROCK = [.18, .32];                // how far it rocks forwards and back, in radians: at first, and just before it falls
const FOLLOW = .55;                     // how much of the way round the limb the paws are dragged along when it tips
const SLIPS = [.16, .34], LOST = .26;   // seconds between one paw slipping off and the next; how long until that paw has its hold back
const DROP = .15;                       // how far a paw slips down the side (squirrel units)
const GLANCE = [.22, .50], LOOK = .55;  // seconds between darts of the head, and how far it turns, in radians
const TAIL = 2.2, SWISH = .05;          // how much further than the body the tail goes the other way, and how much a quick movement adds
const CROUCH = .045, EARS = .55;        // how far the body sinks (squirrel units), and how far back the ears go
const between = ([a, b]) => a + (b - a) * Math.random();

/** scale: metres in one squirrel unit */
export function createTeeter({squirrel: sq, scale}) {
  const bone = n => sq.getObjectByName(n), hips = bone('Hips'), neck = bone('Neck'), headB = bone('Head'), chest = bone('Chest'), ears = [bone('EarL'), bone('EarR')], tail = [1, 2, 3, 4, 5, 6].map(i => bone('Tail' + i));
  const legs = [['L', 1], ['R', -1]].flatMap(([s, out]) => [['ArmUpper', 'ArmLower', 'Hand'], ['Thigh', 'Shin', 'Foot']].map(l => ({b: l.map(n => bone(n + s)), out, t: 9, at: V(), q: Q()})));
  const moved = [hips, chest, neck, headB, ...ears, ...tail, ...legs.flatMap(l => l.b)], own = moved.map(Q), rest = V(), swing = tail.map(() => 0);
  const axis = V(), across = V(), up = V(), p = V(), q = Q(), qp = Q(), qt = Q();
  let w = 0, set = false, side = 1, fore = 1, left = 0, rockLeft = 0, slipLeft = 0, lookLeft = 0, look = 0, lookTo = 0, last = -1; const lean = {x: 0, v: 0, to: 0}, rock = {x: 0, v: 0, to: 0};
  const spring = (s, k, h) => { s.v += (k * k * (s.to - s.x) - 1.1 * k * s.v) * h; s.x += s.v * h; };
  /** Turn a bone and all that hangs on it, in world space */
  const roll = (o, a, x = axis) => { q.setFromAxisAngle(x, a); o.parent.getWorldQuaternion(qp); o.quaternion.premultiply(qt.copy(qp).invert().multiply(q).multiply(qp)); o.updateMatrixWorld(true); };
  return {
    get lean() { return lean.x * w; },
    /** Before grip.undo() */
    undo() { if (!set) return; moved.forEach((o, i) => o.quaternion.copy(own[i])); hips.position.copy(rest); set = false; },
    /** After grip.update(). st: the player's state */
    update(dt, st) {
      const on = st.slip > 0 && !st.move, slip = Math.min(1, st.slip), more = ([a, b]) => a + (b - a) * slip; w += ((on ? Math.min(1, slip * 25) : 0) - w) * (1 - Math.exp(-dt * (st.move ? 12 : on ? 16 : 7)));
      if (w < .004) { w = left = rockLeft = slipLeft = lookLeft = look = lookTo = 0; for (const s of [lean, rock]) s.x = s.v = s.to = 0; swing.fill(0); for (const l of legs) l.t = 9; return; }
      if (on) {
        if ((left -= dt) <= 0) { if (Math.random() < .95) side = -side; lean.to = side * more(LEAN) * (.7 + .3 * Math.random()); left = between(PAUSE); }      // mostly to the other side, now and then further the same way
        if ((rockLeft -= dt) <= 0) { fore = -fore; rock.to = fore * more(ROCK) * (.6 + .4 * Math.random()); rockLeft = between(PAUSE) * 1.2; }
        if ((slipLeft -= dt) <= 0) { let i; do i = Math.floor(Math.random() * 4); while (i === last); last = i; legs[i].t = 0; slipLeft = between(SLIPS) * (1.3 - .5 * slip); }
        if ((lookLeft -= dt) <= 0) { lookTo = (Math.random() * 2 - 1) * LOOK; lookLeft = between(GLANCE); }
        if (st.over && slip > .92) { lean.to = st.over * LEAN[1]; side = st.over; left = .3; }                 // no way back: over to the side it will fall
      }
      for (let t = Math.min(dt, .1); t > 1e-6; t -= 1 / 120) { const h = Math.min(t, 1 / 120); spring(lean, Math.abs(lean.to) > Math.abs(lean.x) && lean.to * lean.x >= 0 ? TIP : CATCH, h); spring(rock, 12, h); }
      look += (lookTo - look) * (1 - Math.exp(-dt * 18));
      const t0 = clamp(-TAIL * lean.x - SWISH * lean.v, -1.8, 1.8); swing.forEach((x, i) => { swing[i] += ((i ? swing[i - 1] : t0) - x) * (1 - Math.exp(-dt * (i ? 20 : 16))); });

      sq.updateMatrixWorld(true); set = true; moved.forEach((o, i) => own[i].copy(o.quaternion)); rest.copy(hips.position);
      axis.set(0, 0, 1).applyQuaternion(sq.quaternion); up.set(0, 1, 0).applyQuaternion(sq.quaternion); across.crossVectors(up, axis);
      const a = lean.x * w, c = rock.x * w;
      for (const l of legs) {                                               // where each paw should be: dragged round the limb, and off it for a moment when it slips
        l.t += dt; const u = l.t / LOST, off = u < 1 ? (u < .3 ? u / .3 : 1 - ((u - .3) / .7) ** 2) * w : 0, f = l.b[2];
        f.getWorldPosition(l.at).sub(sq.position).applyAxisAngle(axis, a * FOLLOW).add(sq.position).addScaledVector(up, -DROP * scale * off).addScaledVector(across, l.out * DROP * .55 * scale * off);
        f.getWorldQuaternion(l.q).premultiply(q.setFromAxisAngle(axis, a * FOLLOW - l.out * .7 * off));
      }
      hips.getWorldPosition(p).sub(sq.position).applyAxisAngle(axis, a).applyAxisAngle(across, c * .8).add(sq.position).addScaledVector(up, -CROUCH * scale * w); hips.position.copy(hips.parent.worldToLocal(p)); roll(hips, a); roll(hips, c, across);
      roll(chest, -.12 * a); roll(neck, -.10 * a); roll(headB, -.12 * a); roll(neck, look * .4 * w, up); roll(headB, look * .6 * w, up); for (const e of ears) roll(e, -EARS * w, across);
      tail.forEach((o, i) => { roll(o, (i ? swing[i] * .18 : swing[0]) * w); if (!i) roll(o, clamp(-1.6 * rock.x - .06 * rock.v, -.8, .8) * w, across); });
      for (const l of legs) { reach(l.b, l.at); const f = l.b[2]; f.parent.getWorldQuaternion(qp); f.quaternion.copy(qp.invert().multiply(l.q)); f.updateMatrixWorld(true); }
    }};
}
