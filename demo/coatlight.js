// The light of the tree on the squirrel. The needles and the bark read the fairy lights from a grid (glow.js), where all lamps near a spot count as one,
// from one side. That is too hard for something soft and round, so here each of the nearest lamps shines on the fur by itself and reaches a little way
// around the body. Ornaments give back some light in their own colour. Worked out per vertex: there are plenty of those in the fur.
import * as THREE from 'three';
const SLOTS = 10, REACH = .34, NEAR = .46;                                       // lamps at a time, how far each of them shines, and how far away they are looked for (metres)
const ROOM = .60, KEY = .44, LAMPS = .0190, BACK = .30;                          // how strong everything is on the squirrel: the light of the room, the ceiling light, the lamps, and what the ornaments give back

export const COAT_VERT = `
uniform vec4 coatAt[${SLOTS}];uniform vec3 coatCol[${SLOTS}];uniform int coatN;varying vec3 vCoat;
`;
/** Expects vWP and transformedNormal. hair.js leaves it out for hairs that are not drawn */
export const COAT_SET = `
vCoat=vec3(0.);{vec3 n=normalize(inverseTransformDirection(transformedNormal,viewMatrix));
for(int i=0;i<coatN;i++){vec3 d=coatAt[i].xyz-vWP;float q=dot(d,d),e=max(0.,1.-q*${(1 / REACH ** 2).toFixed(3)});vCoat+=coatCol[i]*(e*e/(q+.0040)*max(0.,(dot(n,d)*inversesqrt(q+1e-6)+.45)/1.45));}}
`;
export const COAT_FRAG = `uniform vec3 coatMix;varying vec3 vCoat;
`;
/** In place of the light from the grid */
export const COAT_LIGHT = `reflectedLight.indirectDiffuse*=coatMix.x;reflectedLight.indirectSpecular*=coatMix.x;reflectedLight.directDiffuse*=coatMix.y;reflectedLight.directSpecular*=coatMix.y;
{vec3 l=vCoat*coatMix.z*waveAt(vWP.y);reflectedLight.indirectDiffuse+=(diffuseColor.rgb+.012)*l/(1.+.30*max(l.r,max(l.g,l.b)));}`;      // right beside a lamp it does not burn out

/** bulbs: [x, y, z], hues: [r, g, b] of the coloured ones, null for warm white, orn: ornaments, where(i, v): the middle of ornament i, tint(o): its colour as [r, g, b] */
export function createCoatLight({bulbs, hues, orn, where, tint}) {
  const at = Array.from({length: SLOTS}, () => new THREE.Vector4()), col = Array.from({length: SLOTS}, () => new THREE.Vector3()), v = new THREE.Vector3(), warm = new THREE.Vector3(1, .63, .30);
  const list = bulbs.map((b, i) => ({p: new THREE.Vector3(b[0], b[1], b[2]), c: hues[i] ? new THREE.Vector3(...hues[i]) : warm, d: 0}));
  orn.forEach((o, i) => {                                                        // an ornament shines with what the lamps around it give it
    where(i, v); let w = 0; for (const b of bulbs) { const q = (b[0] - v.x) ** 2 + (b[1] - v.y) ** 2 + (b[2] - v.z) ** 2; w += Math.max(0, 1 - q / .05) ** 2 * .0022 / (q + .002); }
    if (w > .02) list.push({p: v.clone(), c: new THREE.Vector3(...tint(o)).multiplyScalar(BACK * Math.min(1, w) * Math.min(1, o.s / .03)), d: 0});
  });
  const count = {value: 0};
  return {U: {coatAt: {value: at}, coatCol: {value: col}, coatN: count, coatMix: {value: new THREE.Vector3(ROOM, KEY, LAMPS)}},
    /** p: the middle of the squirrel */
    update(p) {
      const near = list.filter(l => (l.d = l.p.distanceToSquared(p)) < NEAR * NEAR).sort((a, b) => a.d - b.d), end = Math.min(NEAR * NEAR, near[SLOTS]?.d ?? 9);
      count.value = Math.min(SLOTS, near.length);
      for (let i = 0; i < SLOTS; i++) { const l = near[i]; col[i].set(0, 0, 0); if (l) { at[i].set(l.p.x, l.p.y, l.p.z, 0); col[i].copy(l.c).multiplyScalar(1 - THREE.MathUtils.smoothstep(l.d, end * .6, end)); } }      // the last ones fade before another takes their place
    }};
}
