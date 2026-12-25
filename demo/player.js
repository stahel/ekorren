// Keyboard-controlled squirrel. It moves along edges: the walkable limbs, and "lanes" that run up the trunk between them.
// Space leaps to a chosen spot on another limb. Shapes come from tree.json (play), written by blender/scene/walk.py.
import * as THREE from 'three';
import {createFloor, createGrid, ground as heightAt, ROOM} from './floor.js';
import {REWIND, END, climbing} from './finale.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), UP = V(0, 1, 0), {clamp, lerp} = THREE.MathUtils;
const ease = (rate, dt) => 1 - Math.exp(-rate * dt);
const KEYS = {ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down', ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right', ShiftLeft: 'run', ShiftRight: 'run', Space: 'leap', Enter: 'again'};
const SLIP = .135, HOLD = 1.8, G = 4.6;             // a limb pushed down further than this (metres) is too steep to stand on; seconds before the grip is lost; fall, slower than in life
const UNSEEN = .9, BACKWARDS = 3;                  // how much less it wants to suggest a limb that is out of view, and the one it came from (1 is like turning 57° away)
const LEAN = .62, AROUND = .75, ROOMY = .034, BEND = 18, HOP = .8;      // crawling sideways on the trunk: how far the nose turns that way (radians), speed as a share of climbing, how near a branch the middle of the squirrel may get (metres), and how sharply it curves round one (radians per metre climbed); furthest to the side it hops off to the limb above from
const OUT = .42;                                   // how far out a leap past a closed trunk has to start and land (metres)
// With the cat after it, the squirrel panics and runs a lap through the room before it makes for the trunk: points on the floor, [x, z]
const LAPS = [[[.05, -1.95], [-.45, -.35], [1.3, .25], [3.45, -.6], [3.3, -2.4]], [[3.3, -2.4], [3.45, -.6], [1.3, .25], [-.45, -.35], [.05, -1.95]], [[.1, -2.2], [-.85, -1.9], [-.75, -.4], [.1, -1.55]], [[.1, -1.55], [-.75, -.4], [-.85, -1.9], [.1, -2.2]]];
const GAIT = {Walk: {clip: .40, v: .92}, Run: {clip: 2.40, v: 2.9}, Climb: {clip: 1.07, v: 1.75}, Dash: {clip: 1.07, v: 3.0}};   // ground speed of the clip, and in the game, in squirrel units per second

export const GIVING = 'The branch is giving way! Turn back';
export const OTHERS = 6;                           // the most landing spots that are lit besides the chosen one
const FAINT = .8, SWELL = 1.5, BEAT = 1.1;         // how bright those are next to the chosen one; how much brighter all of them get after a tap that hit nothing, and for how long (seconds)

export function createPlayer({tree, gifts, sag, scale, scene, spot, others, play, finale}) {
  const {limbs, lanes, boughs, blocks, rmin, rmax, cam: [BACK, SIDE]} = tree.play, TC = V(...tree.center), v3 = a => V(...a);
  // ---- edges: at(s) gives position, normal and tangent; s runs outwards on a limb and upwards in a lane ----
  const L = {}, all = [];
  for (const k in limbs) {
    const {p, r, L: len} = limbs[k], P = sag.L[k].P, R = p.map(v3),        // P moves as the limb bends, R is the limb at rest
      out = P[13].clone().sub(P[0]).setY(0).normalize(), q = V().crossVectors(UP, out);
    const mid = (u, o) => { const x = clamp(u, 0, 1) * 13, i = Math.min(12, Math.floor(x)); return o.lerpVectors(P[i], P[i + 1], x - i); };
    const e = {k, limb: true, rest(s) { const x = clamp(s / len, 0, 1) * 13, i = Math.min(12, Math.floor(x)), o = V().lerpVectors(R[i], R[i + 1], x - i); o.y += lerp(r[i], r[i + 1], x - i) - .002; return o; },
      len, min: rmin, max: rmax * len, root: R[0].y + .06, out, q, P, r, up: null, down: null,
      at(s, o) { const u = s / len, x = clamp(u, 0, 1) * 13, i = Math.min(12, Math.floor(x)); mid(u, o.p); o.p.y += lerp(r[i], r[i + 1], x - i) - .002; mid(u + .06, o.t); o.t.sub(mid(u - .06, tmp)).normalize(); o.n.copy(UP).addScaledVector(o.t, -o.t.y).normalize(); return o; },
      cam(s, dir, o) { return o.copy(out).multiplyScalar(-dir * BACK).addScaledVector(q, SIDE).addScaledVector(UP, limbs[k].up); }};
    L[k] = e; all.push(e);
  }
  const tmp = V(), tmp2 = V();
  const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
  // the middle of the trunk at height y: every limb starts there, 6 cm below its own height, and the star sits on top
  const core = [...all.map(e => e.P[0].clone().setY(limbs[e.k].p[0][1] + .06)), v3(tree.star)].sort((a, b) => a.y - b.y);
  const middle = (y, o) => { let i = 0; while (i < core.length - 2 && core[i + 1].y < y) i++; return o.lerpVectors(core[i], core[i + 1], clamp((y - core[i].y) / (core[i + 1].y - core[i].y), 0, 1)).setY(y); };
  /** What sticks out of the trunk, as [height, angle, half its width]: boughs, limbs and ornaments, near enough to be in the way of a squirrel */
  let knots = null; const angleAt = (p, m) => Math.atan2(p.x - m.x, p.z - m.z);
  function findKnots() {
    knots = []; const m = V(), p = V(), add = (p, w) => { middle(p.y, m); const r = Math.hypot(p.x - m.x, p.z - m.z); if (r > .045 && r < .16 + w) knots.push([p.y, angleAt(p, m), w]); };
    for (const P of [...boughs.map(b => b.map(v3)), ...all.map(e => limbs[e.k].p.map(v3))]) for (let j = 0; j < Math.min(3, P.length - 1); j++) for (let i = 0; i < 12; i++) add(p.lerpVectors(P[j], P[j + 1], i / 12), 0);
    for (const o of tree.orn) add(p.set(o.p[0], o.p[1] - o.s, o.p[2]), o.s);
  }
  /** How far round the trunk the squirrel can crawl from each point of a lane, to either side: [least, most] angle. None where the lane begins at a limb, or ends at the star; a hop to the limb above can start a little to the side */
  function elbowRoom(P, S, hops) {
    if (!knots) findKnots(); const m = V(), lim = P.map((p, i) => {
      middle(p.y, m); const r = Math.hypot(p.x - m.x, p.z - m.z), a0 = angleAt(p, m); const last = i === P.length - 1; if (i < 8 || last && !hops || r > .10) return [0, 0];
      const near = knots.filter(k => Math.abs(k[0] - p.y) < .12), gap = a => Math.min(9, ...near.map(k => Math.hypot(wrap(k[1] - a0 - a) * (r + .03), (k[0] - p.y) * .55) - k[2])), least = Math.min(ROOMY, gap(0) - .002), free = a => gap(a) > least;      // the lane itself squeezes past some
      return [-1, 1].map(d => { let a = 0; while (a < (last ? HOP : 3.1) && free(d * (a + .05))) a += .05; return d * a; });
    });
    return lim.map((_, i) => [0, 1].map(d => (d ? 1 : -1) * Math.min(...lim.map((l, j) => Math.abs(l[d]) + BEND * Math.abs(S[i] - S[j])))));
  }
  const trunkLane = l => {
    const P = l.p.map(v3), N = l.up.map(v3), C = l.cam.map(v3), S = [0]; for (let i = 1; i < P.length; i++) S.push(S[i - 1] + P[i].distanceTo(P[i - 1]));
    const len = S.at(-1), find = s => { let i = 0; while (i < S.length - 2 && S[i + 1] < s) i++; return [i, clamp((s - S[i]) / (S[i + 1] - S[i]), 0, 1)]; };
    let limits = null; const m = V();
    const e = {limb: false, a: L[l.a], b: L[l.b], len, side: 0,                // b is missing where the lane ends at the treetop; side: how far round the trunk it has crawled from the lane, as an angle
      /** The least and most `side` may be at s */
      sides(s) { limits ??= elbowRoom(P, S, !!e.b); const [i, f] = find(s); return [0, 1].map(d => lerp(limits[i][d], limits[i + 1][d], f)); },
      /** From the middle of the trunk to the squirrel */
      radius(s) { e.at(s, g); middle(g.p.y, m); return Math.hypot(g.p.x - m.x, g.p.z - m.z); },
      at(s, o) { const [i, f] = find(s); o.p.lerpVectors(P[i], P[i + 1], f); o.n.lerpVectors(N[i], N[i + 1], f).normalize();
        const j = f < .5 ? Math.max(0, i - 1) : i, k = Math.min(P.length - 1, j + 2); o.t.subVectors(P[k], P[j]).addScaledVector(o.n, -tmp.subVectors(P[k], P[j]).dot(o.n)).normalize();
        if (e.side) { middle(o.p.y, m); o.p.sub(m).applyAxisAngle(UP, e.side).add(m); o.n.applyAxisAngle(UP, e.side); o.t.applyAxisAngle(UP, e.side); } return o; },
      cam(s, dir, o) { const [i, f] = find(s); return o.lerpVectors(C[i], C[i + 1], f).applyAxisAngle(UP, e.side); }};
    return e;
  };
  for (const l of lanes) { const e = trunkLane(l); e.a.up ??= e; if (e.b) e.b.down ??= e; }
  const fromFloor = trunkLane({...tree.play.ground, b: 'A'}), foot = fromFloor.at(0, {p: V(), n: V(), t: V()}), floor = createFloor({boxes: gifts, center: tree.center, goal: foot.p.clone().sub(TC).setY(0).setLength(.52).add(TC)});
  const grid = createGrid({boxes: gifts, rects: ROOM, trunk: tree.center, mid: [0, 0, 0], span: 3.76, step: .08, body: .13}), fields = new Map();      // wide enough for the cat to follow
  const field = ([x, z]) => { const k = x + ',' + z; if (!fields.has(k)) fields.set(k, grid.to(V(x, 0, z))); return fields.get(k); }, home = [floor.goal.x, floor.goal.z]; for (const p of [...LAPS.flat(), home]) field(p);
  /** A lap from p to the trunk, starting out well away from the cat if that is there already */
  function lap(p, cat) {
    const all = LAPS.map(L => { let at = p; const P = [p.clone().setY(0)]; for (const w of [...L, home]) { const f = field(w); P.push(...f.route(at).points.slice(1)); at = P.at(-1); } P.push(floor.goal.clone()); return P; });
    const near = P => { let m = 9, l = 0; for (let i = 1; i < P.length && l < 2.5; i++) { l += P[i].distanceTo(P[i - 1]); m = Math.min(m, Math.hypot(P[i].x - cat.x, P[i].z - cat.z)); } return m; };
    return grid.smooth(cat ? all.sort((a, b) => near(b) - near(a))[0] : all[Math.floor(Math.random() * all.length)]);
  }
  // F is reached by two lanes and A has two leading up; the first one listed wins, so every limb has one way up and one way down
  const wood = boughs.map(b => { const P = b.map(v3), box = new THREE.Box3().setFromPoints(P).expandByScalar(.07); return {P, box}; });
  const segD = (p, a, b) => { tmp.subVectors(b, a); const t = clamp(tmp2.subVectors(p, a).dot(tmp) / tmp.lengthSq(), 0, 1); return tmp.multiplyScalar(t).add(a).distanceTo(p); };

  // ---- state ----
  const st = {edge: L.B, s: .55, dir: 1, yaw: 0, v: 0, still: 0, move: null, target: null, picked: null, targets: [], tick: 0, slip: 0, over: 0, falls: 0, won: false, fin: 0, on: null, came: null, tour: null, steer: 0, wait: false, w: 0, crawl: 0, sideways: 0};      // over: the side it is about to fall to (for teeter.js); fin: the clock of the ending, see finale.js; on, came: this limb and the one before it; tour: the order in which ← → goes through the targets; steer: moved by a finger (touch.js); wait: which should not climb the trunk by itself; w: how fast it crawls round the trunk (radians per second); crawl: to the left (-1) or right (1) by a finger; sideways: the way round the trunk that is to the right on the screen
  let inView = new Set(); const q2 = new THREE.Quaternion(), trunk = V();
  const f = {p: V(), n: V(), t: V()}, g = {p: V(), n: V(), t: V()}, pos = V(), quat = new THREE.Quaternion(), want = new THREE.Quaternion(), head = V(), mid = V(), camPos = V(), look = V(), off = V(), eye = V();
  const held = new Set(), M = new THREE.Matrix4(), X = V(), Z = V();
  const frame = (n, d, o) => { X.crossVectors(n, d).normalize(); Z.crossVectors(X, n); return o.setFromRotationMatrix(M.makeBasis(X, n, Z)); };
  // which way the nose points: the edge's tangent, swung around the normal while turning
  const heading = (e, s, yaw, o) => { e.at(s, f); return o.copy(f.t).applyAxisAngle(f.n, yaw); };

  // ---- leaps ----
  const arcH = (a, b) => .08 + .13 * Math.hypot(b.x - a.x, b.z - a.z) + Math.max(0, b.y - a.y) * .35;
  const arc = (a, b, u, h, o) => { o.lerpVectors(a, b, u); o.y += 4 * h * u * (1 - u); return o; };
  const c = V();
  function clear(a, b, from, to) {
    const h = arcH(a, b);
    for (let i = 1; i < 12; i++) {
      arc(a, b, i / 12, h, c); c.y += .07;
      if (Math.hypot(c.x - TC.x, c.z - TC.z) < .15) return false;
      for (const w of wood) if (w.box.containsPoint(c)) for (let j = 0; j < w.P.length - 1; j++) if (segD(c, w.P[j], w.P[j + 1]) < .052) return false;
      for (const e of all) if (e !== from && e !== to) for (let j = 0; j < 13; j += 2) if (segD(c, e.P[j], e.P[Math.min(13, j + 2)]) < .075) return false;
      for (const o of tree.orn) if ((c.x - o.p[0]) ** 2 + (c.y - o.p[1] + o.s) ** 2 + (c.z - o.p[2]) ** 2 < (o.s + .04) ** 2) return false;
    }
    return true;
  }
  /** Best clear landing spot on every limb within reach of s on limb e */
  const past = (e, to) => blocks.some(y => (e.root - y) * (to.root - y) < 0);      // is the trunk closed between these limbs?
  function reach(e, s) {
    const from = e.at(s, {p: V(), n: V(), t: V()}).p, res = [];
    for (const to of all) if (to !== e) {
      const out = past(e, to) ? OUT : 0; if (s < out) continue;                // the tangle is in the way close to the trunk
      const opts = [];
      for (let r = Math.max(.30, out); r <= to.len * .82; r += .05) { to.at(r, g); const d = Math.hypot(g.p.x - from.x, g.p.z - from.z), dy = g.p.y - from.y; if (d > .16 && d < .98 && dy < .42 && dy > -1.0) opts.push({to, r, p: g.p.clone(), d, dy, cost: d + Math.abs(dy) * .5 + Math.abs(r - .62) * .25}); }
      opts.sort((a, b) => a.cost - b.cost); const o = opts.find(o => clear(from, o.p, e, to)); if (o) res.push(o);
    }
    return res;
  }
  const angle = o => { const x = o.p.x - f.p.x, z = o.p.z - f.p.z; return Math.atan2(head.z * x - head.x * z, head.x * x + head.z * z); };   // left of the nose is positive
  function aim() {
    if (st.tick++ % 4 === 0) { st.targets = reach(st.edge, st.s); }
    heading(st.edge, st.s, st.dir > 0 ? 0 : Math.PI, head); for (const o of st.targets) o.a = angle(o);
    whereSeen(st.targets); st.targets.sort((a, b) => a.view - b.view);              // left to right on the screen
    if (st.v) st.tour = null;
    let t = st.picked && st.targets.find(o => o.to === st.picked); if (!t) { st.picked = st.tour = null; const up = o => !st.edge.up && o.dy > 0 && past(st.edge, o.to);
      const score = o => Math.abs(o.a) + o.d * .5 - (o.to === st.target?.to ? st.still > 1 ? .5 : .25 : 0) + (up(o) ? -1.2 : o.seen ? 0 : UNSEEN) + (o.to === st.came ? BACKWARDS : 0);          // where the trunk is closed, the way up comes first
      for (const o of st.targets) if (!t || score(o) < score(t)) t = o; }
    st.target = t ?? null;
  }
  /** Where the targets are in the picture: view = angle to the right of its middle, seen = inside it and not behind the trunk */
  function whereSeen(list) {
    const cam = api.cam; for (const o of list) { o.view = -o.a; o.seen = true; } if (!cam) return; const turned = q2.copy(cam.quaternion).invert(), k = 1 / Math.tan(cam.fov * Math.PI / 360), now = new Set();
    for (const o of list) {
      c.subVectors(o.p, cam.position).applyQuaternion(turned); o.view = Math.atan2(c.x, -c.z); const edge = inView.has(o.to) ? 1 : .86;             // a little slack, so that it doesn't change its mind at the edge
      o.seen = c.z < -.05 && Math.abs(c.x * k / cam.aspect) < -c.z * edge && Math.abs(c.y * k) < -c.z * edge;
      if (o.seen) { trunk.set(TC.x, 0, TC.z); X.copy(cam.position).setY(0); Z.copy(o.p).setY(0); if (segD(trunk, X, Z) < .05) o.seen = false; }
      if (o.seen) now.add(o.to);
    }
    inView = now;
  }
  /** The next one to that side: first those in the picture, then the others, and the one it came from last. The other arrow goes back */
  function pick(side) {
    if (st.targets.length < 2 || !st.target) return; let T = st.tour;
    if (!T || T.i === 0) {
      const away = o => { const a = (o.view - st.target.view) * side; return a < 0 ? a + 9 : a; }, tier = o => o.to === st.came ? 2 : o.seen ? 0 : 1;
      T = st.tour = {side, i: 0, order: [st.target, ...st.targets.filter(o => o !== st.target).sort((a, b) => tier(a) - tier(b) || away(a) - away(b))].map(o => o.to)};
    }
    for (let n = 0; n < T.order.length; n++) {
      T.i = (T.i + (side === T.side ? 1 : -1) + T.order.length) % T.order.length; const o = st.targets.find(o => o.to === T.order[T.i]); if (o) { st.target = o; st.picked = o.to; return; }
    }
  }

  // ---- scripted moves: crouch, flight, landing ----
  function fly(to, r, {crouch, air, land, h, dir}) {
    const e = to, from = st.edge, s0 = st.s, a = pos.clone(), qa = quat.clone(), b = e.at(r, {p: V(), n: V(), t: V()}), d = tmp.subVectors(b.p, a).setY(0).normalize().clone();
    const along = d.dot(b.t); dir ??= along >= 0 ? 1 : -1;
    const qj = crouch ? frame(UP, d, new THREE.Quaternion()) : null, qb = frame(b.n, land && Math.abs(along) < .97 ? d : b.t.clone().multiplyScalar(dir), new THREE.Quaternion());
    st.target = null; st.targets = []; st.picked = null; st.v = 0;
    st.move = {t: 0, get air() { return this.t >= crouch && this.t < crouch + air; }, step(dt) {
      this.t += dt; const t = this.t; e.at(r, b);                 // both limbs may be swaying
      if (t < crouch) { play('JumpStart', .08, .33 / crouch); from.at(s0, g); pos.copy(a.copy(g.p)); quat.copy(qa).slerp(qj, THREE.MathUtils.smoothstep(t / crouch, 0, 1)); return; }
      const u = (t - crouch) / air;
      if (u < 1) { play('JumpAir', .08, 1); arc(a, b.p, u, h, pos); quat.copy(qj ?? qa).slerp(qb, qj ? u : THREE.MathUtils.smoothstep(u, 0, 1)); return; }
      if (st.edge !== e || st.s !== r) { st.edge = e; st.s = r; st.dir = dir; st.yaw = land ? Math.atan2(tmp.crossVectors(b.t, d).dot(b.n), b.t.dot(d)) : dir > 0 ? 0 : Math.PI; }
      pos.copy(b.p); heading(e, r, st.yaw, head); quat.slerp(frame(f.n, head, want), ease(12, dt)); if (t - crouch - air < land && !held.has('up')) play('Land', .06, 1.4); else st.move = null;
    }};
  }
  // ---- falls: slide off, cling to the underside for a moment, drop, and catch a limb below or land on the floor ----
  const {smoothstep} = THREE.MathUtils;
  /** On limb e at s, turned by phi around the wood: 0 = on top, π = hanging underneath */
  function around(e, s, phi, dir, p, q) {
    e.at(s, g); const r = lerp(e.r[0], e.r[13], s / e.len), n = tmp.copy(g.n).applyAxisAngle(g.t, phi).clone();
    p.copy(g.p).addScaledVector(g.n, -r).addScaledVector(n, r); return frame(n, g.t.clone().multiplyScalar(dir), q);
  }
  /** Distance to the nearest wood or ornament along a fall from a to b */
  function room(a, b, skip) {
    let m = .12; for (let i = 2; i < 12; i++) {
      const u = i / 12; c.set(lerp(a.x, b.x, u), lerp(a.y, b.y, u * u) + .05, lerp(a.z, b.z, u)); if (Math.hypot(c.x - TC.x, c.z - TC.z) < .16) return -1;
      for (const w of wood) if (w.box.distanceToPoint(c) < m) for (let j = 0; j < w.P.length - 1; j++) m = Math.min(m, segD(c, w.P[j], w.P[j + 1]));
      for (const e of all) if (e !== st.edge && e !== skip) for (let j = 0; j < 13; j++) m = Math.min(m, segD(c, e.P[j], e.P[j + 1]) - .02);
      for (const o of tree.orn) m = Math.min(m, Math.hypot(c.x - o.p[0], c.y - o.p[1] + o.s, c.z - o.p[2]) - o.s);
    }
    return m;
  }
  /** The limb below that the squirrel can get hold of when it drops from a, or null */
  function below(a) {
    let best = null; const o = {p: V(), n: V(), t: V()};
    for (const e of all) if (e !== st.edge) for (let s = .30; s <= e.len * .76; s += .04) {
      e.at(s, o); const dy = a.y - o.p.y, d = Math.hypot(o.p.x - a.x, o.p.z - a.z); if (dy < .08 || d > .30 + .9 * Math.sqrt(2 * dy / G)) continue;
      const w = room(a, o.p, e); if (w < 0) continue; const cost = d + dy * .4 - Math.min(w, .06) * 4; if (!best || cost < best.cost) best = {cost, e, s};
    }
    return best;
  }
  /** Where it lands if it falls now, and which way it rolls off the limb */
  function landing() {
    const from = st.edge, s0 = st.s; from.at(s0, g); const under = g.p.clone().addScaledVector(UP, -.05), grab = below(under), spots = grab ? null : floor.spots(under, .34);
    let spot = null; if (spots) { let m = -9; for (const p of spots) { const w = Math.min(room(under, p), .09) - .12 * Math.hypot(p.x - under.x, p.z - under.z); if (w > m) { m = w; spot = p; } } }
    const to = grab ? grab.e.at(grab.s, g).p.clone() : spot.clone(), side = Math.sign(tmp.subVectors(to, under).dot(from.q)) || 1;      // roll off towards where it will fall
    // which way round the limb: turning its normal about the tangent by +phi leans it towards tangent × up
    return {grab, spot, to, sgn: Math.sign(tmp.crossVectors(from.at(s0, g).t, UP).dot(from.q)) * side};
  }
  function fall() {
    const from = st.edge, s0 = st.s, d0 = st.dir, yaw0 = quat.clone(), a = V(), b = V(), at = V(), q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion(), away = V(), ahead = V(0, 0, 1), vel = V(), {grab, spot, to, sgn} = landing();
    if (!grab) to.y = heightAt(to.x, to.z);                                      // on the mat or beside it
    const roll = .34, cling = .42, hunted = !grab && api.glance.hunt, path = grab ? null : hunted ? lap(spot, api.glance.at) : floor.route(spot), run = path?.getLength(), clip = (n, f, ts) => play(n, f, ts); let T = 0, phase = 0, t = 0, dir = 1, turn = 0, swing = 0;
    st.target = null; st.targets = []; st.picked = null; st.v = 0; st.slip = st.over = 0; st.falls++; st.on = null;
    const next = () => { phase++; t = 0; };
    st.move = {fall: true, get air() { return phase === 2 || phase > 3 || phase === 3 && !grab; }, get quick() { return phase >= 2 && phase <= 5; }, get grab() { return !!grab; }, get phase() { return phase; }, /** metres run along the path */ get ran() { return phase === 4 ? vel.x || 0 : 0; }, spot, path, hunted, wide: false, away,                                       // wide: the cat is after it, so look back at the two of them
      cam(o) { if (phase < 2 || grab && phase > 2) return (phase < 2 ? from : grab.e).cam(0, phase < 2 ? d0 : dir, o); if (st.edge === fromFloor) return fromFloor.cam(st.s, 1, o);
        if (this.wide) { ahead.subVectors(phase < 4 ? to : pos, api.glance.p).setY(0).normalize(); o.copy(ahead).multiplyScalar(.80).addScaledVector(Z.crossVectors(UP, ahead), .26).setY(.36); const x = pos.x + o.x, z = pos.z + o.z; if (ROOM.some(([a, b, c, d]) => x > a - .1 && x < b + .1 && z > c - .1 && z < d + .1)) o.y = .95; return o; }      // the squirrel in front, the cat behind it
        X.set(pos.x - TC.x, 0, pos.z - TC.z).normalize(); o.copy(X).multiplyScalar(.50).addScaledVector(Z.crossVectors(UP, X), .26); o.y = phase < 3 ? .22 : .30; return o; },
      step(dt) {
        t += dt;
        if (phase === 0) {                                                  // slides round to the underside
          const u = Math.min(1, t / roll); clip('Climb', .1, 3); q1.copy(around(from, s0, sgn * Math.PI * .94 * u * u, d0, at, q0)); pos.lerp(at, ease(40, dt)); quat.copy(yaw0).slerp(q1, smoothstep(u, 0, .3)); if (u >= 1) next(); return;
        }
        if (phase === 1) {                                                  // clings on, kicking
          around(from, s0, sgn * Math.PI * (.94 + .05 * Math.sin(t * 17)), d0, pos, quat); clip('Climb', .1, 2.6); if (t < cling) return;
          a.copy(pos); q0.copy(quat); if (grab) { grab.e.at(grab.s, g); dir = tmp.subVectors(g.p, a).dot(g.t) >= 0 ? 1 : -1; swing = Math.sign(tmp.crossVectors(g.t, UP).dot(X.subVectors(a, g.p))) || 1; }
          T = Math.sqrt(2 * Math.max(.05, a.y - to.y) / G); next(); return;
        }
        if (phase === 2) {                                                  // drops, and turns the right way up
          const u = Math.min(1, t / T); clip('JumpAir', .1, 1.3);
          if (grab) around(grab.e, grab.s, swing * 2.3, dir, b, q1); else { b.copy(to); path.getTangentAt(0, tmp2); frame(UP, tmp2.setY(0).normalize(), q1); }
          pos.set(lerp(a.x, b.x, u), lerp(a.y, b.y, u * u), lerp(a.z, b.z, u)); quat.copy(q0).slerp(q1, smoothstep(u, .08, .80)); if (u < 1) return;
          if (grab) { st.edge = grab.e; st.s = grab.s; st.dir = dir; st.yaw = dir > 0 ? 0 : Math.PI; } next(); return;
        }
        if (grab) {                                                         // hangs on by the paws, then climbs up onto the limb
          const u = smoothstep(t, .22, .75); clip('Climb', .08, u ? 2.4 : .5); around(grab.e, grab.s, swing * (2.3 + .25 * Math.sin(Math.min(t, .22) / .22 * Math.PI)) * (1 - u), dir, pos, quat); if (t > .78) st.move = null; return;
        }
        if (phase === 3) { clip('Land', .06, 1.3); pos.copy(to); quat.slerp(q1, ease(16, dt)); if (t > .34) next(); return; }
        if (phase === 4) {                                                  // off to the trunk
          turn += ((hunted ? 1.6 : 1.12) - turn) * ease(7, dt); vel.x = Math.min(run, (vel.x || 0) + turn * dt); const u = vel.x / run; path.getPointAt(u, pos); pos.y = heightAt(pos.x, pos.z); path.getTangentAt(u, tmp2); frame(UP, tmp2.setY(0).normalize(), want); quat.slerp(want, ease(14, dt));
          clip('Run', .1, Math.max(.8, turn / (GAIT.Run.clip * scale))); if (u >= 1) { a.copy(pos); next(); } return;
        }
        if (phase === 5) {                                                  // over the edge of the basket onto the bark
          const u = clamp((t - .10) / .36, 0, 1); fromFloor.at(0, g); if (!u) { clip('JumpStart', .06, 3); tmp2.subVectors(g.p, a).setY(0).normalize(); quat.slerp(frame(UP, tmp2, want), ease(20, dt)); q0.copy(quat); return; }
          clip('JumpAir', .06, 1); arc(a, g.p, u, .20, pos); frame(g.n, g.t, q1); quat.copy(q0).slerp(q1, smoothstep(u, .25, 1)); if (u >= 1) { st.edge = fromFloor; st.s = 0; st.dir = 1; st.yaw = 0; next(); } return;
        }
        st.s = Math.min(fromFloor.len, st.s + GAIT.Dash.v * scale * dt); clip('Climb', .08, GAIT.Dash.v / GAIT.Climb.clip); heading(fromFloor, st.s, 0, head); pos.copy(f.p); quat.slerp(frame(f.n, head, want), ease(16, dt));
        if (st.s >= fromFloor.len) leave(fromFloor);
      }};
  }
  const leapTo = o => fly(o.to, o.r, {crouch: .20, air: .30 + .32 * Math.hypot(o.d, o.dy), land: .26, h: arcH(pos, o.p)});
  function enter(lane, atTop) {                                             // step or hop from a limb onto a lane
    lane.side = st.w = 0;
    if (!atTop) { st.edge = lane; st.s = 0; st.dir = 1; st.yaw -= Math.PI; }
    else fly(lane, lane.len, {crouch: 0, air: .30, land: 0, h: .03, dir: -1});
  }
  function leave(lane) {                                                    // reached either end of a lane
    st.w = 0;
    if (st.s >= lane.len) fly(lane.b, .25, {crouch: 0, air: .30, land: 0, h: .03, dir: 1});
    else { st.edge = lane.a; st.s = rmin; st.dir = 1; st.yaw += Math.PI; }
  }
  const atTrunk = () => st.edge.limb && st.dir < 0 && st.s < rmin + .05;

  // ---- input ----
  function press(k) {
    if (k === 'again') { if (st.won) api.start(); return; }
    if (st.move) return;
    if (k === 'leap') { if (st.edge.limb && st.target) leapTo(st.target); return; }
    if (k === 'left' || k === 'right') { if (st.edge.limb) pick(k === 'left' ? -1 : 1); return; }
    if (!st.edge.limb) { if (k === 'up') st.dir = 1; if (k === 'down') st.dir = -1; return; }
    if (k === 'down') { if (atTrunk() && st.edge.down) enter(st.edge.down, true); else st.dir = -st.dir; st.picked = null; }
  }
  const api = {
    /** The glitter along a leap, drawn on its own after the lens (GlitterPass in focus.js), which would blur it away. U: the depth of the scene, the way back from there to places before the camera, and the middle of the squirrel, seen from the camera */
    glitter: Object.assign(new THREE.Scene(), {U: {dep: {value: null}, inv: {value: new THREE.Matrix4()}, body: {value: V()}}}),
    st, L, lanes, grid, lap, reach, held, camPos, look, hiddenFrom: (a, b) => hidden(a, b),
    glance: {p: V(), w: 0, hunt: false, at: null},                                                  // something to look at while the squirrel sits still: the cat
    key(code, down) { const k = KEYS[code]; if (!k) return false; if (!down) held.delete(k); else if (!held.has(k)) { held.add(k); press(k); } return true; },
    release() { held.clear(); },
    /** touch: go this way along the edge (1 or -1), 'down' the trunk from a limb, or 0 to stop. crawl: round the trunk, to the left (-1) or right (1) on the screen. wait: stop at the trunk instead of climbing it */
    steer(way, run = false, wait = false, crawl = 0) {
      const was = st.steer || st.crawl; st.crawl = crawl;
      if (!way) { if (was) { held.delete('up'); if (run && crawl) held.add('run'); else held.delete('run'); } st.steer = 0; st.wait = false; return; }
      st.steer = way; st.wait = wait; held.add('up'); if (run) held.add('run'); else held.delete('run'); if (st.move) return;
      if (way === 'down') { if (st.edge.limb && st.edge.down && st.s < api.near) { st.picked = null; enter(st.edge.down, true); } }
      else if (st.dir !== way) { st.dir = way; st.picked = null; }
    },
    place(k, s, dir = 1) { st.edge = L[k]; st.s = s; st.dir = dir; st.yaw = dir > 0 ? 0 : Math.PI; st.move = null; st.v = 0; st.slip = st.over = 0; st.still = 0; st.picked = st.came = null; st.on = st.edge; sag.reset(k, s); heading(st.edge, s, st.yaw, head); pos.copy(f.p); frame(f.n, head, quat); follow(9); },
    limb(k) { return !!L[k]; },
    start() { st.won = false; st.fin = 0; finale.reset(); api.place('B', .50); },
    /** On the highest limb, by the trunk: one climb from the star. For trying out the ending */
    nearTop() { const k = Object.keys(L).find(k => L[k].up && !L[k].up.b); api.place(k, rmin + .02, -1); },
    /** Leave the star and climb down */
    descend() { if (!st.won) return; st.won = false; st.s = st.edge.len - .13; st.dir = -1; },
    wide: 0,                                                        // how far the camera has backed away at the end, 0 to 1
    cam: null,                                                      // the camera, to tell which limbs are in the picture
    near: rmin + .05, back: 1,                                      // back: how much further away the camera stays, for narrow screens
    /** Does the chosen leap lead past a closed stretch of trunk? */
    higher() { const e = st.edge, t = st.target; return !!(!st.move && e.limb && !e.up && t && t.p.y > pos.y && past(e, t.to)); },
    offer: false,                                                   // touch: light up every limb within reach, not only the chosen one
    lit: 0,                                                         // how many of them are lit, besides the chosen one
    /** touch: all the lit spots swell for a moment, to show where one can go */
    pulse() { beat = 1; },
    choose(o) { st.target = o; st.picked = o.to; st.tour = null; },
    /** touch: only warnings. How to steer is told by touch.js */
    hint(touch) {
      if (touch && !st.move) return st.fin > 0 ? '' : st.slip > .15 ? GIVING : atTrunk() && !st.edge.up ? 'Branches block the trunk: walk out and leap from there' : '';
      if (st.move || st.fin > 0) return ''; const e = st.edge; if (st.slip > .15) return 'The branch is giving way!   ↓ turn back';
      if (!e.limb) return '↑ climb up   ↓ climb down   ← → crawl sideways   Shift faster';
      const h = atTrunk() ? [e.up ? '↑ climb up' : 'Branches block the trunk: leap from further out', e.down ? '↓ climb down' : '↓ turn around'] : ['↑ walk', 'Shift run', '↓ turn around'];
      if (st.target) h.push(api.higher() ? 'Space leap higher' : 'Space leap'); if (st.targets.length > 1) h.push('← → choose where'); return h.filter(Boolean).join('   ');
    },
    update(dt, out) {
      if (st.edge.limb && !st.move?.air) sag.step(dt, st.edge.k, st.s); else sag.step(dt);
      if (st.move) st.move.step(dt);
      if (!st.move) ground(dt);
      st.fin = st.won ? st.fin + dt : Math.max(0, Math.min(st.fin, END) - REWIND * dt);
      if (st.edge.limb && st.edge !== st.on && !st.move?.fall) { st.came = st.on; st.on = st.edge; }
      marker(dt); follow(dt); out.position.copy(pos); out.quaternion.copy(quat);
    }};
  /** Crawls round the trunk while ← or → is held, as far as the branches leave room, and curves round them on the way up or down. Returns which way it goes, -1 to 1 */
  function crawl(e, v, dt) {
    const want = st.fin > 0 ? 0 : st.crawl || (held.has('right') ? 1 : 0) - (held.has('left') ? 1 : 0), r = e.radius(st.s) + .03;
    if (!want) st.sideways = 0; else if (!st.sideways) { const m = api.cam?.matrixWorld.elements; X.crossVectors(UP, e.at(st.s, g).n); st.sideways = m && X.x * m[0] + X.z * m[2] < 0 ? -1 : 1; }      // stays the same until the key is let go, however the camera swings
    st.w += (want * st.sideways * v * AROUND / r - st.w) * ease(want ? 9 : 14, dt); if (Math.abs(st.w) < .01) st.w = 0;
    const [least, most] = e.sides(st.s), was = e.side; e.side = clamp(was + st.w * dt, least, most); const moved = dt ? (e.side - was) / dt : 0;
    if (Math.abs(moved) < Math.abs(st.w) * .5) st.w = moved;                                    // a branch is in the way
    return clamp(moved * r / (v * AROUND), -1, 1);
  }
  function ground(dt) {
    let e = st.edge; const go = held.has('up') || held.has('down'), run = held.has('run'), gait = e.limb ? (run ? 'Run' : 'Walk') : run ? 'Dash' : 'Climb', pace = GAIT[gait];
    // turn on the spot, the short way round
    const round = e.limb ? 0 : crawl(e, pace.v * scale, dt);
    const goal = (st.dir > 0 ? 0 : Math.PI) - st.dir * LEAN * round; let d = goal - st.yaw; d = Math.atan2(Math.sin(d), Math.cos(d)); if (Math.abs(Math.abs(d) - Math.PI) < .02) d = Math.PI; const turn = clamp(d, -8.5 * dt, 8.5 * dt); st.yaw += turn;
    const facing = Math.max(0, Math.cos(d - turn)), blocked = e.limb && (st.dir > 0 ? st.s >= e.max : st.s <= e.min && (!e.up || st.wait));
    st.v += ((go && !blocked ? pace.v * scale * facing : 0) - st.v) * ease(go ? 9 : 14, dt); if (blocked) st.v = 0; if (st.v < .004) st.v = 0;
    st.s += st.dir * st.v * dt;
    if (e.limb) { if (st.s < e.min) { if (e.up && go && !st.wait) enter(e.up, false); else st.s = e.min; } else st.s = Math.min(st.s, e.max); }
    else if (!e.b && st.s >= e.len) { st.s = e.len; if (st.dir > 0) st.v = 0; st.won = true; }
    else if (st.s >= e.len || st.s <= 0) { leave(e); if (st.move) return; }
    if (st.won && (st.edge.b || st.edge.limb || st.s < st.edge.len - .12)) st.won = false;      // on the way down again
    e = st.edge; heading(e, st.s, st.yaw, head); if (st.fin > 0 && !e.limb && !e.b) finale.place(st.fin, f.p, f.n, head); pos.lerp(f.p, 1); quat.slerp(frame(f.n, head, want), ease(16, dt));
    // a limb that bends too far is hard to hold on to: it teeters (teeter.js), then falls
    const soft = Math.min(1, e.len);                                          // short limbs bend less in all
    st.slip = e.limb ? Math.max(0, st.slip + dt * (-sag.L[e.k].y > SLIP * soft ? (-sag.L[e.k].y / soft - SLIP) / .034 / HOLD : -1.6)) : 0;
    if (st.slip >= 1) { fall(); return; } if (st.slip < .82) st.over = 0; else st.over ||= landing().sgn * st.dir;
    st.still = st.slip || st.v || st.w || Math.abs(d) > .1 || go ? 0 : st.still + dt;
    const step = Math.max(st.v, e.limb ? 0 : Math.abs(round) * pace.v * scale * AROUND) / (pace.clip * scale);
    if (st.slip > .06 && st.v < .05) play('Walk', .12, 1.2 + 1.4 * st.slip); else if (st.v > .01 || Math.abs(round) > .05 || Math.abs(d) > .15) play(gait === 'Dash' ? 'Climb' : gait, .15, Math.max(step, Math.abs(d) > .15 ? 1.6 : .3));
    else if (e.limb) play(st.still > 5 ? 'Sit' : 'Idle', .22, 1); else play('Climb', .2, climbing(st.fin) ? st.won ? .95 : -2 : 0);                    // clinging to the bark
    if (e.limb) aim(); else { st.target = null; st.targets = []; }
  }

  // ---- camera: beside and behind, glancing towards the chosen landing spot ----
  let peer = 0; const ray = V();
  /** Is the trunk, a limb or a bough between the camera and the squirrel? */
  function hidden(a, b) {
    for (let i = 1; i < 9; i++) {
      ray.lerpVectors(a, b, i / 10);
      if (Math.hypot(ray.x - TC.x, ray.z - TC.z) < .085) return true;
      for (const e of all) if (e !== st.edge) for (let j = 0; j < 13; j += 2) if (segD(ray, e.P[j], e.P[Math.min(13, j + 2)]) < .034) return true;
      for (const w of wood) if (w.box.containsPoint(ray)) for (let j = 0; j < w.P.length - 1; j++) if (segD(ray, w.P[j], w.P[j + 1]) < .016) return true;
    }
    return false;
  }
  api.hidden = () => hidden(camPos, eye);
  // The camera keeps its place beside the squirrel and swings round it slowly. It does not dodge branches: what is in the way fades (see veil.js)
  const swing = {az: 0, el: 0, r: .6}, SWING = 1.25; let camDir = 1, walked = 0;      // where it is, as angles round the squirrel; fastest swing (radians per second)
  function follow(dt) {
    if (st.fin > 0 && dt <= 1) { finale.begin(camPos, look); api.wide = finale.camera(st.fin, api.cam?.aspect ?? 1.6, camPos, look); return; } if (api.wide || dt > 1) api.wide = 0; finale.reset();
    const up = tmp.copy(UP).applyQuaternion(quat); mid.copy(pos).addScaledVector(up, .078); const snap = dt > 1, move = st.move, quick = move?.quick;
    walked = st.dir === camDir || move ? 0 : walked + (st.v > 0 ? dt : 0); if (snap || walked > .7 || move && !move.fall) { camDir = st.dir; walked = 0; }        // turning on the spot, or a step or two back, leaves the camera alone
    if (move?.cam) move.cam(off); else st.edge.cam(st.s, camDir, off); const aiming = st.target && st.v === 0 && st.still < 5;
    const seen = api.glance; tmp2.subVectors(seen.p, camPos).normalize(); const front = seen.w ? smoothstep(X.subVectors(mid, camPos).normalize().dot(tmp2), -.25, .15) * (1 - smoothstep(seen.p.distanceTo(pos), .80, .92)) : 0;
    peer += ((seen.w && !move && st.v === 0 && st.still > 2 ? seen.w * front : 0) - peer) * (snap ? 1 : ease(1.6, dt));                              // sitting still, it glances at the cat, unless that is behind the camera or too far down to show both
    const az = Math.atan2(off.x, off.z), flat = Math.hypot(off.x, off.z), el = Math.atan2(off.y, flat), len = off.length() * (move?.wide ? 1 : api.back);
    if (snap) { swing.az = az; swing.el = el; swing.r = len; camPos.copy(mid).addScaledVector(off, len / off.length()); }
    else {
      const k = ease(quick ? 4.5 : 1.9, dt), most = (quick ? 3.2 : SWING) * dt, turn = (d, m) => clamp(d * k, -m, m);
      swing.az += turn(wrap(az - swing.az), most); swing.el += turn(el - swing.el, most * .7); swing.r += (len - swing.r) * k;
      c.set(Math.sin(swing.az) * Math.cos(swing.el), Math.sin(swing.el), Math.cos(swing.az) * Math.cos(swing.el)).multiplyScalar(swing.r).add(mid); camPos.lerp(c, ease(quick ? 9 : 7, dt));
    }
    if (aiming) { tmp2.subVectors(st.target.p, pos); mid.addScaledVector(tmp2, Math.min(.34, (api.back > 1 ? .12 : .085) / tmp2.length())); } const back = peer > .01 ? .24 * peer : move?.wide && move.phase > 1 ? .34 : 0; if (back) { tmp2.subVectors(seen.p, pos); mid.addScaledVector(tmp2, back * Math.min(1, 1.3 / tmp2.length())); }
    look.lerp(mid, snap ? 1 : ease(quick ? 15 : 6.5, dt));
    eye.copy(pos).addScaledVector(up.copy(UP).applyQuaternion(quat), .078); X.subVectors(camPos, eye); const l = X.length(); if (l < .40) camPos.addScaledVector(X, (.40 - l) / l);
    X.set(camPos.x - TC.x, 0, camPos.z - TC.z); const r = X.length(); if (r < .20) camPos.addScaledVector(X, (.20 - r) / r);          // stay out of the trunk
  }

  // ---- landing marker: warm light that falls on the limb and its needles (drawn by the materials, see SPOT in main.js), gold dust that glints in it, and a trail of glitter along the leap ----
  const TRAIL = 190, DUST = TRAIL + 17, FEW = 10, ALL = DUST + OTHERS * FEW, soft = document.createElement('canvas'), sx = (soft.width = soft.height = 32, soft.getContext('2d')), sg = sx.createRadialGradient(16, 16, 0, 16, 16, 16);
  for (const [at, a] of [[0, 1], [.22, .75], [.5, .18], [1, 0]]) sg.addColorStop(at, `rgba(255,255,255,${a})`); sx.fillStyle = sg; sx.fillRect(0, 0, 32, 32);
  const dg = new THREE.BufferGeometry(), dp = new THREE.BufferAttribute(new Float32Array(ALL * 3), 3), dc = new THREE.BufferAttribute(new Float32Array(ALL * 3), 3); dg.setAttribute('position', dp); dg.setAttribute('color', dc);
  const rand = (i, k) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); };
  dg.setAttribute('aSize', new THREE.BufferAttribute(Float32Array.from({length: ALL}, (_, i) => i < TRAIL ? .55 + .80 * rand(i, 7) ** 3 : 1), 1));      // mostly fine, a few larger
  const dust = new THREE.Points(dg, new THREE.PointsMaterial({size: .0082, map: new THREE.CanvasTexture(soft), vertexColors: true, transparent: true, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending})); dust.frustumCulled = false; api.glitter.add(dust);
  dust.material.onBeforeCompile = m => { m.vertexShader = 'attribute float aSize;\n' + m.vertexShader.replace('gl_PointSize = size;', 'gl_PointSize = size * aSize;');
    Object.assign(m.uniforms, api.glitter.U); m.fragmentShader = 'uniform highp sampler2D dep;uniform mat4 inv;uniform vec3 body;\n' + m.fragmentShader.replace('#include <opaque_fragment>', `#include <opaque_fragment>
float z=texelFetch(dep,ivec2(gl_FragCoord.xy),0).x;if(gl_FragCoord.z>z){vec4 q=inv*vec4(vec3(gl_FragCoord.xy/vec2(textureSize(dep,0)),z)*2.-1.,1.);gl_FragColor.a*=.75*smoothstep(.17,.21,distance(q.xyz/q.w,body));}`); };      // what needles hide shows through less brightly, but not through the squirrel
  const face = V(), tail = V(), sight = V(), gap = V();
  /** 0 where a point would be drawn on top of the squirrel, 1 clear of it */
  const beside = (p, at, r) => { sight.subVectors(p, camPos).normalize(); gap.subVectors(at, camPos); return THREE.MathUtils.smoothstep(gap.addScaledVector(sight, -gap.dot(sight)).length(), r * .75, r * 1.15); };
  let shown = 0, calm = 0, clock = 0, beat = 0; const goal = V(0, -9, 0), start = V(), lamps = Array.from({length: OTHERS}, () => ({to: null, p: V(), w: 0}));
  /** The other limbs within reach, for touch: the same light, fainter, and without the trail. Only while the squirrel stands still */
  function offers(dt, swell) {
    const open = api.offer && !st.move && st.edge.limb && !st.v ? st.targets.filter(o => o !== st.target) : []; api.lit = 0;
    for (const o of open) if (!lamps.some(l => l.to === o.to)) { const l = lamps.find(l => !l.to); if (l) { l.to = o.to; l.p.copy(o.p); l.w = goal.distanceTo(o.p) < .06 ? 1 : 0; } }      // the one that was chosen until now dims from full strength
    lamps.forEach((l, k) => {
      const o = l.to && open.find(o => o.to === l.to); if (o) l.p.distanceTo(o.p) > .5 ? l.p.copy(o.p) : l.p.lerp(o.p, ease(10, dt)); else if (l.to && l.to === st.target?.to) l.w = 0;
      l.w += ((o ? FAINT : 0) - l.w) * ease(o ? 4 : 6, dt); if (!o && l.w < .02) { l.to = null; l.w = 0; }
      if (l.w) others[api.lit++].set(l.p.x, l.p.y + .035, l.p.z, l.w * swell * (1 + .07 * Math.sin(clock * 1.7 + k)));
      for (let j = 0; j < FEW; j++) { const i = DUST + k * FEW + j; float(i, l.p, l.w * swell * 1.3); }
    });
  }
  /** One grain of the gold dust that rises from a landing spot */
  function float(i, at, much) {
    const life = 7 + 5 * rand(i, 1), u = (clock / life + rand(i, 2)) % 1, w = i * 2.4 + clock * (.10 + .18 * rand(i, 3)), flash = (.5 + .5 * Math.sin(clock * (.8 + 1.3 * rand(i, 4)) + i * 1.9)) ** 3;
    const glint = much ? Math.sin(Math.PI * u) * (.12 + .45 * flash) * much * 1.9 : 0, r = .012 + .034 * Math.sqrt(rand(i, 5)) * (.7 + .5 * u);
    dp.setXYZ(i, at.x + Math.cos(w) * r, at.y + .004 + .075 * u * (.5 + rand(i, 6)), at.z + Math.sin(w) * r); dc.setXYZ(i, glint, glint * .56, glint * .17);
  }
  function marker(dt) {
    clock += dt; const t = st.target; shown += ((t ? 1 : 0) - shown) * ease(t ? 5 : 3.5, dt); calm += ((st.v ? .75 : 1) - calm) * ease(4, dt);            // fainter while walking
    beat = Math.max(0, beat - dt / BEAT); const swell = 1 + SWELL * Math.sin(Math.PI * beat) ** 2; offers(dt, swell);
    dust.visible = shown > .02 || api.lit > 0; if (!dust.visible) { goal.set(0, -9, 0); spot.set(0, -9, 0, 0); return; }
    if (t) goal.distanceTo(t.p) > .5 ? goal.copy(t.p) : goal.lerp(t.p, ease(10, dt));
    spot.set(goal.x, goal.y + .035, goal.z, shown * shown * calm * swell * (1 + .07 * Math.sin(clock * 1.7) + .04 * Math.sin(clock * 4.1)));
    if (t) start.copy(pos).setY(pos.y + .06); const h = arcH(start, goal);                                    // stays put, fading, once the squirrel has leapt
    gap.set(0, 0, 1).applyQuaternion(quat); face.copy(pos).addScaledVector(gap, .055); face.y += .085; api.glitter.at = tail; tail.copy(pos).addScaledVector(gap, -.075); tail.y += .13;
    for (let i = TRAIL; i < DUST; i++) float(i, goal, shown * calm * swell);
    for (let i = 0; i < TRAIL; i++) {                                           // drifts along the path of the leap, gathering towards the landing spot
      const w = i * 2.4 + clock * (.10 + .18 * rand(i, 3)), flash = (.5 + .5 * Math.sin(clock * (.8 + 1.3 * rand(i, 4)) + i * 1.9)) ** 3;
      const v = (clock * .045 + rand(i, 2)) % 1, r = (.002 + .013 * rand(i, 5) ** 2.5) * (1.15 - .5 * v); arc(start, goal, v, h, c); c.x += Math.cos(w) * r; c.y += Math.sin(w * 1.3) * r; c.z += Math.sin(w) * r;
      let glint = THREE.MathUtils.smoothstep(c.distanceTo(start), .085, .17) * (1 - THREE.MathUtils.smoothstep(v, .93, 1)) * (.28 + .72 * flash) * beside(c, face, .10) * beside(c, tail, .095);
      dp.setXYZ(i, c.x, c.y, c.z); glint *= shown * calm * 1.9; dc.setXYZ(i, glint, glint * .56, glint * .17);
    }
    dp.needsUpdate = dc.needsUpdate = true;
  }
  return api;
}
