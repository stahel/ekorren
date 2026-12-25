// The floor: where a fallen squirrel can land, and how it (or the cat) gets round the presents and the furniture.
import * as THREE from 'three';
const STEP = .04, SPAN = 1.72, BODY = .075, BASKET = .42;                 // grid and its reach (metres), room the squirrel needs, radius of the basket round the trunk
export const ROOM = [[-2.05, .2, -3.5, -2.6], [-3.8, -2.75, -2, 1.1], [-1.9, -1.15, -1, .1], [-.15, .35, .35, .9], [-3.8, -2.85, 1.6, 3.4], [3.35, 3.8, -.25, 1.75], [3.5, 3.8, 2.3, 2.95], [-3.8, 3.8, 3, 3.5]];      // furniture: x from, to, z from, to

const MAT = {x: -1.25, z: -.55, w: 3.6, d: 2.4, h: .014, edge: 1 / 24};    // the rug, as in blender/scene/room.py: its middle, size and thickness, and how much of it slopes down to the floor
const ROUND = {x: 1.9, z: -1.75, r: 1.15, h: .010, edge: .03};             // the mat under the tree, as in blender/scene/swedish.py
/** Height of the floor, or of the rug or mat on it */
export function ground(x, z) { const q = ROUND.r - Math.hypot(x - ROUND.x, z - ROUND.z); if (q > 0) return .001 + (ROUND.h - .001) * Math.min(1, q / ROUND.edge); const a = Math.abs(x - MAT.x) / MAT.w, b = Math.abs(z - MAT.z) / MAT.d, e = .5 - Math.max(a, b); return e < 0 ? 0 : .001 + (MAT.h - .001) * Math.min(1, e / MAT.edge); }

/** boxes: the presents, [x, y, width, depth, turn, height] in Blender's axes. goal: where on the floor it jumps for the trunk */
export const createFloor = ({boxes, center, goal}) => createGrid({boxes, trunk: center, mid: center, span: SPAN, step: STEP, body: BODY}).to(goal);

/** rects: furniture, [x from, x to, z from, z to]. mid and span: the square of floor that is covered. body: room needed on either side */
export function createGrid({boxes, rects = [], trunk: center, mid, span, step: STEP, body: BODY}) {
  const N = Math.ceil(2 * span / STEP) + 1, x0 = mid[0] - span, z0 = mid[2] - span, X = i => x0 + i % N * STEP, Z = i => z0 + Math.floor(i / N) * STEP;
  const free = (x, z) => {
    if (x < -3.7 || x > 3.75 || z < -3.3 || Math.hypot(x - center[0], z - center[2]) < BASKET) return false;
    for (const [a, b, c, d] of rects) if (x > a - BODY && x < b + BODY && z > c - BODY && z < d + BODY) return false;
    for (const [bx, by, w, d, a] of boxes) { const dx = x - bx, dy = -z - by, c = Math.cos(a), s = Math.sin(a); if (Math.abs(dx * c + dy * s) < w / 2 + BODY && Math.abs(dy * c - dx * s) < d / 2 + BODY) return false; }
    return true;
  };
  const open = Uint8Array.from({length: N * N}, (_, i) => free(X(i), Z(i)));
  const nearest = (x, z, ok) => { let b = -1, m = 1e9; for (let i = 0; i < N * N; i++) if (ok(i)) { const d = (X(i) - x) ** 2 + (Z(i) - z) ** 2; if (d < m) { m = d; b = i; } } return b; };
  const cells = []; for (let i = 0; i < N * N; i++) if (open[i]) cells.push(new THREE.Vector3(X(i), 0, Z(i)));
  function to(goal) {
  // distance to the goal from every free spot
  const dist = new Float32Array(N * N).fill(1e9), next = new Int32Array(N * N).fill(-1), g = nearest(goal.x, goal.z, i => open[i]), queue = new Set([g]); dist[g] = 0;
  for (const i of queue) { queue.delete(i); const c = i % N, r = Math.floor(i / N);
    for (let dr = -1; dr < 2; dr++) for (let dc = -1; dc < 2; dc++) { const a = c + dc, b = r + dr, j = b * N + a; if (a < 0 || b < 0 || a >= N || b >= N || !open[j]) continue; const d = dist[i] + Math.hypot(dc, dr) * STEP; if (d < dist[j] - 1e-6) { dist[j] = d; next[j] = i; queue.add(j); } } }
  const straight = (a, b) => { const n = Math.ceil(a.distanceTo(b) / .02); for (let i = 1; i < n; i++) if (!free(a.x + (b.x - a.x) * i / n, a.z + (b.z - a.z) * i / n)) return false; return true; }, at = i => new THREE.Vector3(X(i), 0, Z(i));
  return {
    goal: at(g),
    /** Free spots within r metres of a point, from where the trunk can be reached */
    spots(p, r) { let o = []; for (let i = 0; i < N * N; i++) if (i % N % 2 && Math.floor(i / N) % 2 && dist[i] < 1e8 && (X(i) - p.x) ** 2 + (Z(i) - p.z) ** 2 < r * r) o.push(at(i)); if (!o.length) o = [at(nearest(p.x, p.z, i => dist[i] < 1e8))]; return o; },
    /** The way from a spot to the goal, as a smooth curve */
    route(p) {
      const P = [p.clone().setY(0)]; let i = nearest(p.x, p.z, i => dist[i] < 1e8), all = []; for (; i >= 0; i = next[i]) all.push(at(i));
      for (let k = 0; k < all.length;) { let j = all.length - 1; while (j > k && !straight(P.at(-1), all[j])) j--; P.push(all[j]); k = j + 1; }
      const Q = P.filter((a, i) => !i || a.distanceTo(P[i - 1]) > .02); if (Q.length < 2) Q.push(Q[0].clone().add(new THREE.Vector3(.01, 0, 0)));
      const R = [Q[0]]; for (let i = 1; i < Q.length; i++) { const n = Math.ceil(Q[i].distanceTo(Q[i - 1]) / .12); for (let k = 1; k <= n; k++) R.push(Q[i - 1].clone().lerp(Q[i], k / n)); }   // points along the way keep the curve from swinging out
      return new THREE.CatmullRomCurve3(R, false, 'centripetal');
    }};
  }
  /** Join routes into one curve and round off its corners */
  function smooth(points, passes = 60) {
    const P = points.map(p => p.clone()); for (let n = 0; n < passes; n++) for (let i = 1; i < P.length - 1; i++) { const x = (P[i - 1].x + 2 * P[i].x + P[i + 1].x) / 4, z = (P[i - 1].z + 2 * P[i].z + P[i + 1].z) / 4; if (free(x, z)) P[i].set(x, 0, z); }
    return new THREE.CatmullRomCurve3(P.filter((p, i) => !i || i === P.length - 1 || p.distanceTo(P[i - 1]) > .02), false, 'centripetal');
  }
  return {cells, to, smooth};
}
