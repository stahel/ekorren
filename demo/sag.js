// Limbs that bend under the squirrel. Each walkable limb is a damped spring: `y` is how far it is pushed down (negative)
// at distance `s` from the trunk. The shaders bend the wood, needles, bulbs and ornaments that tree.json tags with a limb.
import * as THREE from 'three';
const {clamp} = THREE.MathUtils, N = 16;
const STIFF = 11.5, DAMP = .17, KICK = .75, MAX = 1.55;   // spring rate (rad/s), damping ratio, how hard a landing hits, deepest swing relative to resting sag

/** Bend at distance a from the trunk: the thin end takes most of it, and past the squirrel the limb stays straight */
const shape = (a, s) => { const r = Math.max(a, 0) / s; return r < 1 ? r * r * r : 3 * r - 2; };

export function createSag({play, center}) {
  const {limbs, rmax, sag: [DEPTH, START]} = play, keys = Object.keys(limbs), L = {};
  const U = {sagL: {value: []}, sagS: {value: []}};
  keys.forEach((k, i) => {
    const P = limbs[k].p.map(a => new THREE.Vector3(...a)), out = P[13].clone().sub(P[0]).setY(0).normalize(), c = center[0] * out.x + center[2] * out.z;
    U.sagL.value[i] = new THREE.Vector3(out.x, out.z, c); U.sagS.value[i] = new THREE.Vector2(0, 1);
    L[k] = {k, depth: DEPTH * Math.min(1, limbs[k].L), len: limbs[k].L, P, rest: P.map(p => p.y), y: 0, v: 0, s: 1, u: U.sagS.value[i]};
  });
  while (U.sagL.value.length < N) { U.sagL.value.push(new THREE.Vector3()); U.sagS.value.push(new THREE.Vector2(0, 1)); }
  /** Resting sag with the squirrel at s */
  const depth = (l, s) => { const u = s / l.len; return l.depth * (.05 * u + .95 * clamp((u - START) / (rmax - START), 0, 1) ** 2); };
  const bend = l => { l.u.set(l.y, l.s); for (let i = 0; i < 14; i++) l.P[i].y = l.rest[i] + l.y * shape(i / 13 * l.len, l.s); };
  let on = null, h = 0;
  return {
    L, U, depth: (k, s) => depth(L[k], s),
    /** Height change and slope of limb k at distance a from the trunk */
    at(k, a) { const l = L[k]; return l.y * shape(a, l.s); },
    slope(k, a) { const l = L[k], r = Math.min(1, a / l.s); return 3 * l.y / l.s * r * r; },
    /** Call every frame. k, s: the limb the squirrel stands on and how far out, or nothing while it is in the air or on the trunk */
    step(dt, k, s) {
      const l = k ? L[k] : null;
      if (l) {
        s = Math.max(s, .2);
        if (on !== l) { l.y *= shape(s, l.s); l.s = s; l.v -= depth(l, s) * STIFF * KICK; }       // landed: same bend at the new spot, plus the impact
        else { l.y *= shape(s, l.s); l.s = s; }
      }
      on = l; h = Math.min(h + dt, .1);
      for (; h > 0; h -= 1 / 240) for (const k in L) {
        const q = L[k], goal = q === l ? -depth(q, q.s) : 0, w = q === l ? STIFF : STIFF * 1.35;    // springs back faster without the weight
        q.v += (w * w * (goal - q.y) - 2 * DAMP * w * q.v) / 240; q.y = Math.max(q.y + q.v / 240, -MAX * Math.max(depth(q, q.s), .01));
      }
      for (const k in L) { const q = L[k]; if (q !== l && Math.abs(q.y) < 2e-4 && Math.abs(q.v) < 2e-3) q.y = q.v = 0; bend(q); }
    },
    /** How far the lowest-hanging part of any limb is from where it hangs at rest */
    lowest() { let y = 0; for (const k in L) { const l = L[k]; y = Math.max(y, Math.abs(l.y) * Math.max(1, shape(l.len * 1.15, l.s))); } return y; },
    /** A light push from below at the tip of limb k */
    nudge(k, v) { L[k].v += v; },
    /** Straighten everything; with k and s, start with the squirrel already resting there */
    reset(k, s) { on = null; h = 0; for (const j in L) { const l = L[j]; l.y = l.v = 0; l.s = 1; if (j === k) { on = l; l.s = Math.max(s, .2); l.y = -depth(l, l.s); } bend(l); } },
  };
}

// ---- shaders. aSag is the number of the walkable limb this part hangs on, from 1; 0 = none. It sags as much as the limb beside it.
// A fraction is a share: 2.25 moves a quarter as much as limb 3 (wires that lead to a branch that stays put) ----
export const SAG_HEAD = `attribute float aSag;uniform vec3 sagL[${N}];uniform vec2 sagS[${N}];float sagY=0.;
float sagAt(vec3 p){int i=int(ceil(aSag-.001))-1;if(i<0)return 0.;vec2 q=sagS[i];if(q.x==0.)return 0.;
float r=max(dot(p.xz,sagL[i].xy)-sagL[i].z,0.)/q.y;return q.x*(r<1.?r*r*r:3.*r-2.)*(aSag-float(i));}
`;
/** hang: move as one piece and stay upright (ornaments, bulbs) instead of bending along */
export const sagSet = `
#ifdef USE_INSTANCING
sagY=sagAt(instanceMatrix[3].xyz);
#endif
`;
export const sagMove = hang => `
#ifdef USE_INSTANCING
${hang ? '' : 'sagY=sagAt((instanceMatrix*vec4(transformed,1.)).xyz);'}
transformed+=sagY*vec3(instanceMatrix[0].y,instanceMatrix[1].y,instanceMatrix[2].y)/vec3(dot(instanceMatrix[0].xyz,instanceMatrix[0].xyz),dot(instanceMatrix[1].xyz,instanceMatrix[1].xyz),dot(instanceMatrix[2].xyz,instanceMatrix[2].xyz));
#else
transformed.y+=sagAt(transformed);
#endif
`;
/** Make a plain material (caps, bulbs, shadows) follow the limbs */
export function sagging(m, U, hang = false) {
  m.onBeforeCompile = s => { Object.assign(s.uniforms, U); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + SAG_HEAD).replace('#include <begin_vertex>', '#include <begin_vertex>' + sagSet + sagMove(hang)); };
  m.customProgramCacheKey = () => 'sag' + hang; return m;
}
export const sagDepth = (U, hang) => sagging(new THREE.MeshDepthMaterial({depthPacking: THREE.RGBADepthPacking}), U, hang);
