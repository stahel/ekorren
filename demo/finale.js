// The ending, as a film of about ten seconds. The squirrel scrambles round the trunk to the star and touches it; the star rocks and lights
// up (win.js), a wave of light runs down the tree, and the camera backs away until the whole room is in the picture.
// Everything follows from one clock, t, in seconds since the squirrel reached the top. When it climbs down again, the clock runs backwards.
import * as THREE from 'three';
const {clamp, lerp} = THREE.MathUtils, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), UP = V(0, 1, 0);
const ease = (t, a, b) => { const u = clamp((t - a) / (b - a), 0, 1); return u * u * (3 - 2 * u); }, soft = (t, a, b) => { const u = clamp((t - a) / (b - a), 0, 1); return u * u * u * (u * (6 * u - 15) + 10); };
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), still = matchMedia('(prefers-reduced-motion: reduce)').matches;
export const TOUCH = 2.1, WORDS = 8.3, END = 9.6, REWIND = 5;              // when the paw meets the star, when the greeting appears, when all is done (seconds); how much faster it goes back
const ROUND = .56, RISE = .150;                                           // how far the squirrel goes round the trunk (radians) and up (metres): it ends side-on to the room, so that it can look there over its shoulder without twisting its neck
const NEAR = {az: 4.54, r: .80, y: 4.02, look: 3.97}, FAR = {az: 5.48, r: 6.1, y: 1.72, look: 2.02};      // the camera at the touch and at the end: angle round the trunk, distance, height, and the height it looks at
const GAZE = {az: 5.46, down: .16}, MOST = [.5, 1.35];                      // where the squirrel looks afterwards: into the room, and a little down. The camera comes round to meet its eyes. How much of the turn the neck takes, and the most that the head turns on it (radians)
const MEET = 6.5;                                                         // when the camera has come round
const SIDE = 1.30;                                                        // on a wide screen the tree stands this far to the right, to leave room for the greeting

export const wave = t => ({at: 4.45 - 5.4 * ease(t, 4.2, 10), on: ease(t, 3.6, 4.2)});
/** Which way the star faces: once touched, it turns on its wire along with the camera */
export const facing = t => lerp(NEAR.az + .40, FAR.az, soft(t, TOUCH + .3, MEET));
export const climbing = t => t > .05 && t < 1.55;

/** axis: the middle of the trunk at the top; star: where the paw goes */
export function createFinale({axis, star}) {
  const q = new THREE.Quaternion(), qa = new THREE.Quaternion(), a = V(), b = V(), c = V(), from = {az: 0, r: 1, y: 4, look: V()}, bones = new Map();
  const goal = new THREE.Quaternion(), M = new THREE.Matrix4(); let ready = false, rest = null;        // rest: how the head bone lies when the model stands straight
  /** Turn the head, and with it the neck, to look along to with the ears up, leaning a little back as they do when it clings to a trunk */
  function gaze(neck, head, to, back, w) {
    b.crossVectors(c.copy(UP).addScaledVector(back, .35), to).normalize(); c.crossVectors(to, b); goal.setFromRotationMatrix(M.makeBasis(b, c, to)).multiply(rest);
    for (const [o, k] of [[neck, MOST[0]], [head, 1]]) { head.getWorldQuaternion(qa); R.copy(goal).multiply(qa.invert()); const l = 2 * Math.acos(Math.min(1, Math.abs(R.w))); if (l > .01) turn(o, R.slerp(I, 1 - w * k * Math.min(1, MOST[1] / l))); }
  }
  /** Turn a bone by a rotation given in the room's directions */
  const turn = (o, r) => { o.parent.getWorldQuaternion(qa); o.quaternion.premultiply(q.copy(qa).invert().multiply(r).multiply(qa)); o.updateMatrixWorld(true); };
  const R = new THREE.Quaternion(), I = new THREE.Quaternion();
  return {
    /** Round the trunk and up: p = place, n and d = directions of the squirrel's back and nose */
    place(t, p, n, d) { const k = ease(t, .05, 1.55), w = ROUND * k; p.sub(axis).applyAxisAngle(UP, w).add(axis); p.y += RISE * k; n.applyAxisAngle(UP, w); d.applyAxisAngle(UP, w); },
    /** After the clip: the paw reaches out, and the head follows the star, then looks back into the room */
    pose(t, sq, skeleton) {
      const names = ['Neck', 'Head', 'ArmUpperR', 'ArmLowerR', 'HandR'], [neck, head, upper, lower, hand] = names.map(n => sq.getObjectByName(n));
      for (const o of [neck, head, upper, lower]) { const s = bones.get(o) ?? bones.set(o, {own: o.quaternion.clone(), set: null}).get(o); if (!s.set || !o.quaternion.equals(s.set)) s.own.copy(o.quaternion); else o.quaternion.copy(s.own); }      // a clip that stands still doesn't write the bones again
      if (t > 0) {
        sq.updateMatrixWorld(true);
        const paw = ease(t, 1.25, TOUCH) - ease(t, 2.35, 3.3), back = ease(t, 2.8, 4.1) * ease(V(0, 0, 1).applyQuaternion(sq.quaternion).y, .55, .995);      // no longer once it turns round to climb down
        if (paw > .001) for (let i = 0; i < 6; i++) for (const o of [lower, upper]) { o.getWorldPosition(a); hand.getWorldPosition(b).sub(a).normalize(); c.copy(star).sub(a).normalize(); turn(o, R.setFromUnitVectors(b, c).slerp(I, 1 - paw * (i ? .5 : .8))); }
        rest ??= new THREE.Quaternion().setFromRotationMatrix(M.copy(skeleton.boneInverses[skeleton.bones.indexOf(head)]).invert());
        if (back > .001) gaze(neck, head, a.set(Math.sin(GAZE.az), -GAZE.down, Math.cos(GAZE.az)).normalize(), V(0, 1, 0).applyQuaternion(sq.quaternion).setY(0).normalize(), back);
      }
      for (const o of [neck, head, upper, lower]) { const s = bones.get(o); (s.set ??= new THREE.Quaternion()).copy(o.quaternion); }
    },
    /** Remember where the camera starts */
    begin(cam, look) { if (ready) return; ready = true; a.copy(cam).sub(axis); from.az = Math.atan2(a.x, a.z); from.r = Math.hypot(a.x, a.z); from.y = cam.y; from.look.copy(look); },
    reset() { ready = false; },
    camera(t, aspect, cam, look) {
      const k = soft(t, 0, TOUCH - .1), p = still ? +(t > 4) : soft(t, TOUCH + .55, END), out = p ** 1.9, drift = still ? 0 : .045 * Math.max(0, t - END) / (1 + .12 * Math.max(0, t - END));
      const az = from.az + wrap(NEAR.az - from.az) * k + (FAR.az - NEAR.az) * (still ? p : soft(t, TOUCH + .4, MEET)) + drift, r = lerp(lerp(from.r, NEAR.r * (aspect < 1 ? 1.15 : 1), k), FAR.r, out), y = lerp(lerp(from.y, NEAR.y, k), FAR.y, out);
      cam.set(axis.x + Math.sin(az) * r, y, axis.z + Math.cos(az) * r);
      const side = aspect > 1.1 ? SIDE * Math.min(1, aspect / 1.6) * soft(t, 5.2, END) : 0; a.set(axis.x + Math.cos(az) * -side, lerp(NEAR.look, FAR.look, out), axis.z + Math.sin(az) * side); look.lerpVectors(from.look, a, k); return p;
    }};
}
