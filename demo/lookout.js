// Looking around once the greeting is there. There are two places to look from: the room, where the film ends and a drag turns the head on
// the spot, and the squirrel, where a drag circles it. The camera only travels when it goes from one to the other, and one step into
// the room at the first drag. It leaves the film
// (finale.js) alone until somebody drags, zooms or asks for the squirrel.
import * as THREE from 'three';
import {WORDS} from './finale.js';
const {clamp, lerp, smootherstep} = THREE.MathUtils;
const GLIDE = 1.6, LEAVE = 1.8;                    // seconds from one place to the other, and back to the game when the squirrel climbs down
const MIDDLE = [-1.0, 1.70, 1.1], STEP = 2.6;      // the film ends up against a corner. From there the camera takes one slow step to this spot, with a good view of every wall (metres; seconds)
const ZOOM = 3.2, PITCH = 1.3;                     // in the room: how far the lens zooms in, and how far up and down one can look (radians)
const ROUND = {r: .80, near: .42, far: 1.25, low: -.50, high: .75, top: 4.36};      // round the squirrel: distance, and how close, far, low and high it goes (metres, radians). top: the camera stays under the ceiling
const TURN = 4.5, SOFT = 11, STILL = 8;            // radians round the squirrel for a drag as long as the picture is high; how quickly the view catches up; pixels that still count as a click
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

/** axis: the tip of the trunk. changed(place, first): called when the view is taken over, and at every change of place */
export function createLookout({cam, canvas, player, squirrel, axis, changed}) {
  const st = player.st, eye = new THREE.Vector3(), at = new THREE.Vector3(), v = new THREE.Vector3(), q = new THREE.Quaternion(), M = new THREE.Matrix4(), E = new THREE.Euler(0, 0, 0, 'YXZ');
  const from = {p: new THREE.Vector3(), q: new THREE.Quaternion(), zoom: 1, near: 0}, film = new THREE.Vector3(), stand = new THREE.Vector3();
  const view = () => ({yaw: 0, pitch: 0, zoom: 1, az: 0, el: 0, r: ROUND.r}), want = view(), now = view();      // where the drags have led, and the view on its way there
  const api = {on: false, place: 'room', /** 0 in the room, 1 by the squirrel */ near: 0, go, update, get ready() { return st.won && st.fin > WORDS; }};
  let glide = 1, leave = 0, step = 1;
  const remember = () => { from.p.copy(cam.position); from.q.copy(cam.quaternion); from.zoom = cam.zoom; from.near = api.near; };
  const lens = z => { if (cam.zoom !== z) { cam.zoom = z; cam.updateProjectionMatrix(); } };

  function take() {
    if (api.on) return; api.on = true; api.place = 'room'; api.near = 0; glide = 1; leave = 0; stand.copy(film.copy(cam.position)); step = calm ? 1 : 0; E.setFromQuaternion(cam.quaternion);
    Object.assign(want, view(), {yaw: E.y, pitch: E.x}); Object.assign(now, want); changed('room', true);
  }
  function go(place) {
    if (!api.ready) return; take(); if (place === api.place) return;
    remember(); glide = calm ? 1 : 0; api.place = place;
    if (place === 'squirrel') { Object.assign(want, {az: Math.atan2(film.x - axis.x, film.z - axis.z), el: .06, r: ROUND.r * (cam.aspect < 1 ? 1.15 : 1)}); Object.assign(now, {az: want.az, el: want.el, r: want.r}); }      // on the side it looks towards
    changed(place, false);
  }
  /** Where the camera belongs at the place it is in, or on its way to: into eye and q */
  function pose() {
    if (api.place === 'room') { eye.copy(stand); q.setFromEuler(E.set(now.pitch, now.yaw, 0)); return; }
    at.copy(squirrel.position).lerp(axis, .5).setY(squirrel.position.y + .09); const c = Math.cos(now.el) * now.r;
    eye.set(at.x + Math.sin(now.az) * c, Math.min(at.y + Math.sin(now.el) * now.r, ROUND.top), at.z + Math.cos(now.az) * c); q.setFromRotationMatrix(M.lookAt(eye, at, cam.up));
  }
  /** Round the trunk rather than through it */
  function between(a, b, k) {
    const ax = a.x - axis.x, az = a.z - axis.z, bx = b.x - axis.x, bz = b.z - axis.z, w = Math.atan2(ax, az), t = w + wrap(Math.atan2(bx, bz) - w) * k, r = lerp(Math.hypot(ax, az), Math.hypot(bx, bz), k);
    cam.position.set(axis.x + Math.sin(t) * r, lerp(a.y, b.y, k), axis.z + Math.cos(t) * r);
  }
  /** Every frame, after the game has put its own camera in place */
  function update(dt) {
    if (api.on && !st.won) { api.on = false; leave = st.fin > 0 && !calm ? 1 : 0; fingers.clear(); if (!leave) { api.near = 0; lens(1); } }
    if (!api.on) {
      canvas.style.cursor = api.ready ? over ? 'pointer' : 'grab' : ''; if (!leave) return; if (!st.fin) leave = 0;
      leave = Math.max(0, leave - dt / LEAVE); const k = smootherstep(1 - leave, 0, 1); eye.copy(cam.position); q.copy(cam.quaternion);      // from is where it was last
      between(from.p, eye, k); cam.quaternion.slerpQuaternions(from.q, q, k); lens(lerp(from.zoom, 1, k)); api.near = leave ? lerp(from.near, 1 - player.wide, k) : 0; return;
    }
    const s = 1 - Math.exp(-dt * SOFT); for (const n in now) now[n] += (want[n] - now[n]) * s;
    step = Math.min(1, step + dt / STEP); stand.set(...MIDDLE).lerp(film, 1 - smootherstep(step, 0, 1));
    pose(); const near = api.place === 'squirrel' ? 1 : 0, zoom = near ? 1 : now.zoom;
    if (glide < 1) { glide = Math.min(1, glide + dt / GLIDE); const k = smootherstep(glide, 0, 1); between(from.p, eye, k); cam.quaternion.slerpQuaternions(from.q, q, k); lens(lerp(from.zoom, zoom, k)); api.near = lerp(from.near, near, k); }
    else { cam.position.copy(eye); cam.quaternion.copy(q); lens(zoom); api.near = near; }
    if (glide === 1) remember();
    canvas.style.cursor = fingers.size ? 'grabbing' : over ? 'pointer' : 'grab';
  }

  // ---- dragging, zooming, and a click on the squirrel ----
  const fingers = new Map(); let over = false, span = 0;
  const hit = e => { if (!api.ready || api.on && api.place === 'squirrel') return false; v.copy(squirrel.position).setY(squirrel.position.y + .06).project(cam); return v.z < 1 && Math.hypot((v.x + 1) / 2 * innerWidth - e.clientX, (1 - v.y) / 2 * innerHeight - e.clientY) < Math.max(30, innerHeight * .035 * cam.zoom); };
  const spread = () => { const [a, b] = fingers.values(); return Math.hypot(a.x - b.x, a.y - b.y); };
  function drag(dx, dy) {
    take();
    if (api.place === 'room') { const k = 2 * Math.tan(cam.fov * Math.PI / 360) / cam.zoom / innerHeight; want.yaw += dx * k; want.pitch = clamp(want.pitch + dy * k, -PITCH, PITCH); }      // the picture stays under the finger
    else { const k = TURN / innerHeight; want.az -= dx * k; want.el += dy * k; fence(); }
  }
  function zoom(k) { take(); if (api.place === 'room') want.zoom = clamp(want.zoom * k, 1, ZOOM); else { want.r = clamp(want.r / k, ROUND.near, ROUND.far); fence(); } }
  const fence = () => { const top = Math.asin(Math.min(1, (ROUND.top - squirrel.position.y - .09) / want.r)); want.el = clamp(want.el, ROUND.low, Math.min(ROUND.high, top)); };
  canvas.addEventListener('pointerdown', e => {
    if (!api.ready || fingers.size > 1 || e.button) return; canvas.setPointerCapture(e.pointerId); if (fingers.size) for (const p of fingers.values()) p.moved = true;
    fingers.set(e.pointerId, {x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, moved: fingers.size > 0}); if (fingers.size > 1) span = spread();
  });
  canvas.addEventListener('pointermove', e => {
    const p = fingers.get(e.pointerId); if (!p || !api.ready) { over = e.pointerType === 'mouse' && hit(e); return; }
    if (!p.moved && Math.hypot(e.clientX - p.x0, e.clientY - p.y0) < STILL) return;
    const dx = e.clientX - p.x, dy = e.clientY - p.y, n = fingers.size; p.moved = true; p.x = e.clientX; p.y = e.clientY; drag(dx / n, dy / n);
    if (n > 1) { const s = spread(); if (span > 0 && s > 0) zoom(s / span); span = s; }
  });
  for (const n of ['pointerup', 'pointercancel']) canvas.addEventListener(n, e => { const p = fingers.get(e.pointerId); if (!p) return; fingers.delete(e.pointerId); if (n === 'pointerup' && !p.moved && hit(e)) { over = false; go('squirrel'); } });
  canvas.addEventListener('wheel', e => { if (!api.ready) return; e.preventDefault(); zoom(Math.exp(-clamp(e.deltaY * (e.deltaMode ? 16 : 1), -120, 120) * (e.ctrlKey ? .01 : .0016))); }, {passive: false});
  return api;
}
