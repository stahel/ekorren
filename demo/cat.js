// The cat: orange, grumpy and never successful. Now and then it turns up when the squirrel has fallen on the floor and chases it
// to the trunk, or comes to look into the lower branches and claws at them. It only ever watches the squirrel: nothing here
// changes how the squirrel moves, and the cat keeps its distance (GAP).
import * as THREE from 'three';
import {addHair} from './hair.js';
import {createRoomLight, eyes} from './catlight.js';
import {createFeet} from './feet.js';
import {ground} from './floor.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), UP = V(0, 1, 0), {clamp, smoothstep} = THREE.MathUtils, ease = (rate, dt) => 1 - Math.exp(-rate * dt);
const SCALE = .40, GAP = .46, NOSE = .44;          // size (the shoulders are .8 high in the model); how close it may get to the squirrel, and how far its nose is ahead of its middle (metres)
const CHASE = .6, WAIT = [22, 50], LOW = 1.75;     // how often a fall brings the cat out; seconds between visits; below this height a squirrel is worth a visit
const GAIT = {Walk: {clip: .742, v: .52}, Stalk: {clip: .386, v: .27}, Run: {clip: 5.04, v: 1.95}};      // ground speed of the clip (model units per second), and in the room (metres per second)
const HOMES = [[-2.5, 2.7], [2.6, 2.9], [-2.4, -2.1], [3.3, 2.4]];                                     // where it goes when it has had enough
const BODIES = [['Spine', .24], ['Chest', .22], ['Hips', .22], ['Head', .20], ['HandL', .075], ['HandR', .075], ['ToesL', .08], ['ToesR', .08]];
const PLAN = .24, KEEP = 1.0;                      // chasing: metres the squirrel runs between two steps of the plan, and how far behind it the cat's middle stays
const REACH = 2.1;                                 // no hair is ever further than this from the middle of the cat, whatever it does (model units; the clips reach 1.6, without the hairs)
export const CAT_OCC = BODIES.length;

export function createCat({gltf, scene, patch, tree, gifts, lights, sag, player, squirrel, U, quality}) {
  const cat = gltf.scene, TC = V(...tree.center), bone = n => cat.getObjectByName(n), light = createRoomLight(lights, U); cat.scale.setScalar(SCALE); cat.visible = false; scene.add(cat);
  let coat; cat.traverse(o => { if (!o.isMesh) return; o.castShadow = o.receiveShadow = true; o.frustumCulled = false; if (o.material.name === 'CatFur') { coat = o; o.material.color.setRGB(1, 1.06, 1.06); } patch(o.material, 'live', {glow: 1.1, deep: .45}); if (o.material.name === 'CatEyes') eyes(o.material); light.on(o.material); });
  const fur = addHair(coat, {count: 140000, thin: .98, spacing: .0024, coat: 'cat'}), bodies = BODIES.map(([n, r]) => [bone(n), r * SCALE]);
  for (const m of [fur.mesh, fur.wool.mesh]) { m.boundingSphere = new THREE.Sphere(V(0, 1.05, -.25), REACH); m.frustumCulled = true; }      // out of view, the coat costs nothing. The skin is always drawn, for its shadow
  const feet = createFeet({animal: cat, ground, settle: true}), mixer = new THREE.AnimationMixer(cat), act = {};
  // Blender samples the whole skeleton in each clip. Give the mouth exclusive
  // control of its four bones, even during a crossfade between body actions.
  for (const c of gltf.animations) {
    const tracks = c.tracks.filter(t => /^(Jaw|Throat|Tongue|Fangs)\./.test(t.name) === (c.name === 'Mouth'));
    if (c.name === 'Mouth') {
      // Blend the tongue towards its rest pose independently of the jaw.
      const tongue = tracks.filter(t => t.name.startsWith('Tongue.'));
      act.Tongue = mixer.clipAction(new THREE.AnimationClip('Tongue', c.duration, tongue));
      act.Mouth = mixer.clipAction(new THREE.AnimationClip('Mouth', c.duration, tracks.filter(t => !tongue.includes(t))));
    } else act[c.name] = mixer.clipAction(new THREE.AnimationClip(c.name, c.duration, tracks));
  }
  act.Mouth.play().paused = true;
  act.Tongue.play().paused = true;
  for (const n of ['RearUp', 'RearDown']) { act[n].setLoop(THREE.LoopOnce); act[n].clampWhenFinished = true; }
  // blends from whatever it is doing now, also when it changes its mind halfway
  let cur, over = 0; const share = new Map(), play = (n, fade = .25, speed = 1) => { const a = act[n]; if (cur !== a) { if (!share.get(a) || a.loop === THREE.LoopOnce) a.reset().play(); if (!share.has(a)) share.set(a, cur ? 0 : 1); cur = a; over = fade; } a.timeScale = speed; };
  const blend = () => { if (!cur) return; const w = share.get(cur), to = Math.min(1, w + dt / over), k = w < 1 ? (1 - to) / (1 - w) : 0; for (const [a, x] of share) { const y = a === cur ? to : x * k; if (y > 0) { share.set(a, y); a.setEffectiveWeight(y); } else { share.delete(a); a.stop(); } } };
  // Scrub the mouth clip by openness. Hold each running expression for several
  // strides, and let a silent meow rise quickly and trail off over a swipe.
  let runTime = 0, opening = 0, meow = 0;
  function mouth() {
    if (cur === act.Run) {
      runTime -= dt;
      if (runTime <= 0) {
        const r = Math.random();
        opening = r < .4 ? 0 : r < .8 ? .5 : 1;
        runTime = .65 + Math.random() * .85;
      }
    } else {
      runTime = 0;
      opening = cur === act.Swipe ? meow : 0;
    }
    const a = act.Mouth;
    a.time += (opening * a.getClip().duration - a.time) * ease(16, dt);
    if (!opening && a.time < .001) a.time = 0;
    act.Tongue.time = a.time;
    act.Tongue.setEffectiveWeight(1 - .56 * (share.get(act.Run) || 0));
  }
  const {grid} = player;
  const twigs = tree.play.boughs.flat().filter(p => p[1] < .80);                                     // wood it would bump its head on

  // ---- state ----
  const pos = cat.position, prey = squirrel.position, frustum = new THREE.Frustum(), pv = new THREE.Matrix4(), ball = new THREE.Sphere(V(), .55), head = V(), tmp = V(), dir = V(), q = new THREE.Quaternion(), qp = q.clone(), turnTo = q.clone();
  let script = null, job = '', wait = 10, dt = 0, next = true, view, up = false, seenFall = null, stare = 0, heat = 0;
  const inView = p => { ball.center.copy(p).setY(.35); return frustum.intersectsSphere(ball); }, flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
  const fall = () => { const m = player.st.move; return m?.fall && !m.grab ? m : null; };
  /** Distance from p to the squirrel on the floor, and to the first stretch of its run */
  let way = []; const berth = p => way.reduce((d, w) => Math.min(d, flat(p, w)), fall()?.phase > 2 ? flat(p, prey) : 9);
  const facing = (d, rate) => { turnTo.setFromAxisAngle(UP, Math.atan2(d.x, d.z)); cat.quaternion.slerp(turnTo, ease(rate, dt)); };

  // ---- places ----
  /** Where to stand on its hind legs for a good look at p: close, but out of reach, and where the camera can see it */
  function post(p) {
    let best = null, m = 1e9; const cx = p.x - view.x, cz = p.z - view.z, cl = Math.hypot(cx, cz) || 1;
    for (const c of grid.cells) {
      const r = flat(c, TC), d = flat(c, p); if (r < .60 || r > 1.5 || d < GAP || d > 1.1) continue;
      if (twigs.some(t => (t[0] - c.x) ** 2 + (t[2] - c.z) ** 2 < .15 ** 2)) continue;
      const ax = c.x - p.x, az = c.z - p.z, along = (ax * cx + az * cz) / cl / d, side = Math.abs(ax * cz - az * cx) / cl;
      let cost = Math.abs(d - .56) * 1.6 - along * .55 + Math.abs(side - .30) * .9;       // beyond the squirrel, a little to one side
      if (cost < m) cost += player.hiddenFrom(view, tmp.set(c.x, .68, c.z)) ? .35 : 0;
      if (cost < m) { m = cost; best = c; }
    }
    return best?.clone();
  }
  /** Somewhere out of sight to come from */
  function wings(to, near, far) {
    let L = grid.cells.filter(c => { const d = flat(c, to); return d > near && d < far && !inView(c); }); if (!L.length) L = grid.cells.filter(c => !inView(c) && flat(c, to) > near); if (!L.length) L = HOMES.map(h => V(h[0], 0, h[1]));
    return L[Math.floor(Math.random() * L.length)].clone();
  }
  const home = () => HOMES.map(h => V(h[0], 0, h[1])).sort((a, b) => inView(a) * 9 + flat(a, pos) - inView(b) * 9 - flat(b, pos))[0];

  // ---- what it can do. Each step is a generator that runs a little every frame ----
  function* go(to, gait, how) { if (flat(pos, to) > .08) yield* follow(grid.to(to).route(pos), gait, how); }
  function* follow(path, gait, {stop = () => false, rate, bold} = {}) {
    const len = path.getLength(), {clip, v} = GAIT[gait]; let s = 0, now = 0;
    while (s < len && !stop()) {
      const u = Math.min(1, s / len); path.getTangentAt(u, dir).setY(0).normalize(); tmp.set(0, 0, 1).applyQuaternion(cat.quaternion);
      let goal = (rate ?? v) * clamp(.25 + .75 * tmp.dot(dir), .2, 1) * clamp((len - s) / (gait === 'Run' ? .35 : .12), .35, 1);
      if (!bold && fall()?.phase < 5) { path.getPointAt(Math.min(1, u + .05 / len), tmp); const d = berth(tmp); if (d < berth(pos)) goal *= smoothstep(d, GAP + NOSE, GAP + NOSE + .2); }         // never catches up
      now += (goal - now) * ease(8, dt); s += now * dt; path.getPointAt(Math.min(1, s / len), pos).setY(0); facing(dir, gait === 'Run' ? 11 : 6);
      if (now < .05) play('Idle', .2); else play(gait, .25, clamp(now / (clip * SCALE), .5, 3)); yield;
    }
  }
  function* act1(n, time, speed = 1, {watch = true, stop = () => false} = {}) { play(n, .3, speed); for (let t = 0; t < time && !stop(); t += dt) { if (watch) { dir.subVectors(prey, pos).setY(0); if (dir.length() > .1) facing(dir, up ? 1.6 : 5); } yield; } }
  function* stand() { play('Idle', .2); yield* act1('Idle', .45); up = true; yield* act1('RearUp', .66); }
  function* drop(speed = 1) { if (!up) return; up = false; yield* act1('RearDown', .58 / speed, speed, {watch: false}); }
  /** Claws at the branches. The paws stay well short of the squirrel; the nearest limb gets a little push from below */
  function* claw(times) {
    const vocal = Math.random() < .6 ? Math.floor(Math.random() * times) : -1;
    for (let i = 0; i < times; i++) {
      if (flat(pos, prey) < GAP * .8 && prey.y < .9) { yield* act1('Peek', 1); continue; }                // too close: just looks
      play('Swipe', .2, 1.15); act.Swipe.time = 0; const T = 50 / 30 / 1.15; let hit = 0;
      for (let t = 0; t < T; t += dt) {
        const phase = t / T;
        meow = i === vocal ? smoothstep(phase, .08, .24) * (1 - smoothstep(phase, .36, .72)) : 0;
        if (hit < 2 && t / T > [.23, .55][hit]) { hit++; pat(bone(hit === 1 ? 'HandR' : 'HandL').getWorldPosition(tmp)); }
        yield;
      }
    }
  }
  function pat(p) {
    let k = null, m = .5; for (const j in player.L) { const P = player.L[j].P; for (let i = 5; i < 14; i++) { const d = P[i].distanceTo(p); if (d < m) { m = d; k = j; } } }
    if (k && !player.st.slip && sag.L[k].y > -.05) sag.nudge(k, .16);                                    // never while the squirrel has trouble holding on
  }
  /** The squirrel's lap is known from the start, so the whole chase can be planned: where the cat should be when the squirrel has run
   *  0, 1, 2... times PLAN metres. A shortest path through floor and time together: behind the squirrel, close, never closer than
   *  KEEP, and out of the way in good time where the lap doubles back */
  function plan(path, from) {
    const len = path.getLength(), n = Math.max(2, Math.ceil(len / PLAN)), W = Array.from({length: n + 1}, (_, k) => path.getPointAt(k / n)), T = W.map((_, k) => path.getTangentAt(k / n));
    const id = (i, j) => i * 512 + j, ij = c => [Math.round(c.x / .08), Math.round(c.z / .08)], at = new Map(), C = []; for (const c of grid.cells) { const [i, j] = ij(c); if (i % 2 === 0 && j % 2 === 0) { at.set(id(i, j), C.length); C.push(c); } }
    const near = C.map(c => { const [i, j] = ij(c), o = []; for (let a = -2; a < 3; a++) for (let b = -2; b < 3; b++) { const m = a * a + b * b, k = m < 5 && at.get(id(i + 2 * a, j + 2 * b)); if (m < 5 && k !== undefined) o.push(k, m * .10); } return o; });
    const cost = (c, k) => { const x = c.x - W[k].x, z = c.z - W[k].z, d = Math.hypot(x, z) || .01; return 60 * Math.max(0, KEEP - d) + 900 * Math.max(0, KEEP - .12 - d) + Math.abs(d - KEEP - .08) + .35 * (1 + (x * T[k].x + z * T[k].z) / d); };
    let best = new Float32Array(C.length).fill(1e9), first = 0; C.forEach((c, i) => { if (flat(c, from) < flat(C[first], from)) first = i; }); best[first] = 0; const via = [];
    for (let k = 1; k <= n; k++) { const b = new Float32Array(C.length).fill(1e9), v = new Int32Array(C.length); for (let i = 0; i < C.length; i++) if (best[i] < 1e8) for (let q = 0; q < near[i].length; q += 2) { const j = near[i][q], w = best[i] + near[i][q + 1]; if (w < b[j]) { b[j] = w; v[j] = i; } } for (let i = 0; i < C.length; i++) if (b[i] < 1e8) b[i] += cost(C[i], k); best = b; via[k] = v; }
    let i = best.indexOf(Math.min(...best)); const P = []; for (let k = n; k > 0; k--) { P[k] = C[i].clone(); i = via[k][i]; } P[0] = from.clone();
    for (let pass = 0; pass < 6; pass++) for (let k = 1; k < n; k++) { tmp.copy(P[k - 1]).addScaledVector(P[k], 2).add(P[k + 1]).multiplyScalar(.25); if (flat(tmp, W[k]) > Math.min(KEEP, flat(P[k], W[k])) && C.some(c => flat(c, tmp) < .115)) P[k].copy(tmp); }      // rounds off the corners of the grid
    return k => { k = clamp(k * n / len, 0, n); const a = Math.min(n - 1, Math.floor(k)); return tmp.copy(P[a]).lerp(P[a + 1], k - a); };
  }
  function* pursue(move) {
    const where = plan(move.path, pos), old = V(); let speed = 0;
    while (fall()?.phase === 4) {
      old.copy(pos); dir.subVectors(where(move.ran), pos).setY(0); const d = dir.length(), most = 2.6 * dt; pos.addScaledVector(dir, d > most ? most / d : 1); speed += (flat(old, pos) / dt - speed) * ease(10, dt);
      if (speed > .35) { facing(dir.subVectors(pos, old), 10); play('Run', .2, clamp(speed / (GAIT.Run.clip * SCALE), .4, 1.6)); } else { facing(dir.subVectors(prey, pos).setY(0), 5); play('Idle', .2); }
      yield;
    }
  }
  function* leave(gait = 'Walk') { yield* drop(); const h = home(); yield* go(h, gait, {stop: () => gait !== 'Run' && !inView(pos)}); while (inView(pos)) yield* act1('Sit', 1); cat.visible = false; }

  const curious = () => prey.y < LOW;
  function* visit() {
    let p = post(prey); if (!p) return; if (!cat.visible) { pos.copy(wings(p, 1.0, 2.6)); cat.quaternion.setFromAxisAngle(UP, Math.atan2(p.x - pos.x, p.z - pos.z)); cat.visible = true; }
    for (let tries = 0; tries < 3; tries++) {
      yield* go(p, 'Walk', {stop: () => flat(pos, p) < .7}); yield* go(p, 'Stalk');
      yield* stand(); yield* act1('Peek', 4.0); yield* claw(2); yield* act1('Peek', 2.4);
      if (!curious()) break; const n = post(prey); if (!n) break;
      if (flat(n, pos) > .5) { yield* drop(); p = n; } else { yield* claw(1); yield* act1('Peek', 2); break; }                  // the squirrel has moved: try from there
    }
    yield* drop(); yield* act1('Sit', 5); yield* leave();
  }
  function* chase(move) {
    const near = move.spot, foot = V(...tree.play.ground.p[0]).setY(0), room = berth, clear = GAP + NOSE + .05; way = Array.from({length: 25}, (_, k) => move.path.getPointAt(Math.min(1, k / 16 / move.path.getLength())));
    if (!cat.visible) {                                                      // comes from behind, out of sight
      const ahead = way[10].clone().sub(near).normalize(), behind = c => ((c.x - near.x) * ahead.x + (c.z - near.z) * ahead.z) / flat(c, near);
      const L = grid.cells.filter(c => { const d = flat(c, near); return d > 1 && d < 1.9 && room(c) > clear && !inView(c); }).sort((a, b) => behind(a) - behind(b)); if (!L.length) return;
      pos.copy(L[Math.floor(Math.random() * Math.min(L.length, 8))]); cat.quaternion.setFromAxisAngle(UP, Math.atan2(near.x - pos.x, near.z - pos.z)); cat.visible = true;
    } else {
      yield* drop(2.4);
      if (room(pos) < clear) {                                               // a squirrel out of the blue, and the cat is in its way: jumps aside
        const c = grid.cells.filter(c => room(c) > clear + .05).sort((a, b) => flat(a, pos) - flat(b, pos))[0]; if (c) yield* go(c, 'Run', {bold: true, stop: () => !(fall()?.phase < 4)});
      }
    }
    move.wide = true;
    if (room(pos) > clear + .1) yield* go(near, 'Run', {stop: () => !(fall()?.phase < 4)});
    while (fall()?.phase < 4) yield* act1('Idle', .03);
    if (fall()) yield* pursue(move);
    const p = post(foot); if (p) yield* go(p, 'Run', {rate: 1.2});                                         // too late
    yield* stand(); yield* claw(1); yield* act1('Peek', 6, 1, {stop: () => !player.st.move}); yield* act1('Peek', .6);
    const n = curious() && post(prey); if (n && flat(n, pos) > .3) { yield* drop(); yield* go(n, 'Walk'); yield* stand(); }       // and now where the squirrel is
    yield* claw(2); yield* act1('Peek', 2.6); yield* drop(); yield* act1('Sit', 5); yield* leave();
  }
  const start = (name, g) => { job = name; script = g; };

  // ---- the head follows the squirrel, within reason ----
  const H = bone('Head'), N = bone('Neck'), ahead = {}; for (const b of [H, N]) ahead[b.name] = V(0, 0, 1).transformDirection(coat.skeleton.boneInverses[coat.skeleton.bones.indexOf(b)]);
  const gaze = V(0, 0, 1), aimed = V(), rot = new THREE.Quaternion(), none = new THREE.Quaternion();
  function look() {
    H.getWorldPosition(head); aimed.subVectors(prey, head); aimed.y += .06; aimed.normalize().applyQuaternion(q.copy(cat.quaternion).invert()); const on = aimed.z > -.25 && aimed.y < .93;
    stare += ((on ? 1 : 0) - stare) * ease(3, dt); if (on) gaze.lerp(aimed, ease(5, dt)).normalize();
    for (const [b, share, most] of [[N, .4, .45], [H, 1, .75]]) {
      b.getWorldQuaternion(q); tmp.copy(ahead[b.name]).applyQuaternion(q); aimed.copy(gaze).applyQuaternion(cat.quaternion); const a = tmp.angleTo(aimed); if (a < 1e-3) continue;
      rot.setFromUnitVectors(tmp, aimed); rot.copy(none.identity().slerp(rot, stare * share * Math.min(1, most / a))); b.parent.getWorldQuaternion(qp); b.quaternion.copy(qp.invert().multiply(rot).multiply(q)); b.updateMatrixWorld(true);
    }
  }
  return {
    group: cat, act, feet, fur, grid, light() { bodies.forEach(([b, r], i) => { b.getWorldPosition(tmp); U.catOcc.value[i].set(tmp.x, tmp.y, tmp.z, r); }); light.update(pos); }, get job() { return cat.visible ? job : ''; }, get up() { return up; }, post,
    /** Come and have a look now */
    call() { if (!cat.visible) wait = 0; heat = 1; },
    update(step, cam) {
      dt = step; view = cam.position; cam.updateMatrixWorld(); frustum.setFromProjectionMatrix(pv.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
      const f = fall(); if (f && f !== seenFall && f.phase >= 1) { seenFall = f; if (f.hunted) start('chase', chase(f)); next = Math.random() < CHASE; }              // the first fall always brings it out
      if (!script) { wait -= dt; if (wait <= 0 && (heat || curious()) && !f) { heat = 0; start('visit', visit()); } }
      if (script?.next().done) { script = null; up = false; if (cat.visible) start('leave', leave()); else wait = WAIT[0] + Math.random() * (WAIT[1] - WAIT[0]); }
      const shown = cat.visible, g = player.glance; g.w = shown && up ? 1 : 0; g.hunt = shown || next; g.at = shown ? pos : null;
      if (shown) { feet.undo(); blend(); mouth(); mixer.update(dt); cat.updateMatrixWorld(true); feet.update(); look(); fur.setLayers(Math.round(10 * quality.fur * clamp(.75 / cam.position.distanceTo(pos), .3, 1)) * 4); light.update(pos); g.p.copy(head); }
      bodies.forEach(([b, r], i) => { if (shown) b.getWorldPosition(tmp); else tmp.set(0, -9, 0); U.catOcc.value[i].set(tmp.x, tmp.y, tmp.z, r); });
    }};
}
