// The light of the fairy lights on everything near them. Worked out once, before the start, into a 3D grid around the tree:
// how strong the light is at every spot (alpha) and which way it comes from (rgb), so that needles, bark and fur are lit from the right side.
import * as THREE from 'three';
import {SAG_HEAD} from './sag.js';
import {VEIL, VEIL_TWIG} from './veil.js';
const REACH = .30, CORE = .0016, TOP = 2.2;               // how far a bulb's light reaches (metres), how sharp its centre is, and the strongest light the grid can hold

/** The colours of the lamps: 0 is warm white, the others are red, green, blue and amber. tree.json (hue) says which lamp has which */
export const HUES = [[1, .57, .22], [1.25, .06, .03], [.07, .85, .13], [.10, .30, 1.45], [1.2, .27, .01]];
/** hueOf(i): the colour of lamp number i, warm white excepted */
export const HUE = `vec3 hueOf(float i){return ${HUES.slice(1).map((c, i) => `i<${i + 1}.5?vec3(${c.map(v => v.toFixed(2)).join()}):`).join('')}vec3(1.);}
`;

/** bulbs: [x, y, z, ...], hue: their colours, the box min, size, cell: metres between the points of the grid. Returns two grids: the light, and the share of it that is coloured (alpha) with that colour (rgb) */
export function createGlow(bulbs, hue, min, size, cell) {
  const N = ['x', 'y', 'z'].map(k => Math.round(size[k] / cell)), [X, Y, Z] = N, c = ['x', 'y', 'z'].map((k, i) => size[k] / N[i]), f = new Float32Array(X * Y * Z * 4), out = new Uint8Array(f.length), h = new Float32Array(f.length), tint = new Uint8Array(f.length);
  bulbs.forEach((b, n) => {
    const own = hue[n] ? HUES[hue[n]] : null, g = [b[0] - min.x, b[1] - min.y, b[2] - min.z], lo = g.map((v, i) => Math.max(0, Math.ceil((v - REACH) / c[i] - .5))), hi = g.map((v, i) => Math.min(N[i] - 1, Math.floor((v + REACH) / c[i] - .5)));
    for (let z = lo[2]; z <= hi[2]; z++) for (let y = lo[1]; y <= hi[1]; y++) for (let x = lo[0]; x <= hi[0]; x++) {
      const dx = g[0] - (x + .5) * c[0], dy = g[1] - (y + .5) * c[1], dz = g[2] - (z + .5) * c[2], q = dx * dx + dy * dy + dz * dz, e = 1 - q / (REACH * REACH); if (e <= 0) continue;
      const w = e * e * .0029 / (q + CORE), l = w / Math.sqrt(q + 1e-4), i = (x + X * (y + Y * z)) * 4; f[i] += dx * l; f[i + 1] += dy * l; f[i + 2] += dz * l; f[i + 3] += w;
      if (own) { for (let k = 0; k < 3; k++) h[i + k] += w * own[k]; h[i + 3] += w; }
    }
  });
  for (let i = 0; i < f.length; i += 4) { const w = f[i + 3]; for (let k = 0; k < 3; k++) out[i + k] = 127.5 + 127.5 * (w ? f[i + k] / w : 0); out[i + 3] = Math.min(255, Math.sqrt(w / TOP) * 255); if (w) for (let k = 0; k < 4; k++) tint[i + k] = Math.min(255, h[i + k] / w * (k < 3 ? 170 : 255)); }
  return [out, tint].map(a => { const t = new THREE.Data3DTexture(a, ...N); t.format = THREE.RGBAFormat; t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t; });
}

/** The wave of light at the end (finale.js). wave: x = the height it has come down to, y = how strong; behind it the lights stay a little brighter */
export const WAVE = `uniform vec2 wave;
float waveAt(float y){if(wave.y<=0.)return 1.;float d=y-wave.x;return 1.+wave.y*(.40*smoothstep(-.1,.6,d)+4.2*smoothstep(-.32,.04,d)*(1.-smoothstep(.04,.80,d)));}
`;
/** glowAt: xyz = direction to the light (short where it comes from all around), w = strength. Expects vmin and vsize */
export const GLOW = WAVE + `uniform highp sampler3D glowVol,tintVol;uniform vec4 starAt;
/* only the star at the top, as in glowAt */
vec4 starOn(vec3 p){if(starAt.w<=0.)return vec4(0.);vec3 s=starAt.xyz-p;float q=dot(s,s),e=max(0.,1.-q/.49);return vec4(s/sqrt(q+1e-4),e*e*starAt.w*.011/(q+.012));}
vec4 glowAt(vec3 p){vec3 q=(p-vmin)/vsize;if(any(lessThan(q,vec3(0)))||any(greaterThan(q,vec3(1))))return vec4(0.);vec4 v=texture(glowVol,q);float b=v.w*v.w*${TOP.toFixed(2)};b=b/(1.+.7*b)*waveAt(p.y);vec3 d=v.xyz*2.-1.;
if(starAt.w>0.){vec4 s=starOn(p);d=(d*b+s.xyz*s.w)/(b+s.w+1e-4);b+=s.w;}      // the star shines on what is near it
return vec4(d,b);}
vec3 glowTint(float b){return mix(vec3(.86,.74,.34),vec3(1.,.57,.22),min(b*2.2,1.));}
/* with the colour of the lamps near p */
vec3 glowHue(vec3 p,float b){vec4 c=texture(tintVol,(p-vmin)/vsize);return glowTint(b)*(1.-c.a)+c.rgb*1.2;}
`;
/** Bark, wire and fur: brightest on the side that faces the bulb. Expects gl and wn */
export const GLOW_SIDE = 'glowC=vec3(mix(1.,.22+1.55*max(dot(wn,normalize(gl.xyz+1e-4)),0.),min(1.,length(gl.xyz)*1.15)));';

/** A soft halo around every bulb, always turned to the camera. bulbs: the middle of each glass, [x, y, z, limb]. It makes the lights show from across the room, also on phones that skip the bloom */
export function createHalos(bulbs, hue, U, sagU) {
  const plane = new THREE.PlaneGeometry(2, 2), g = new THREE.InstancedBufferGeometry(); g.setIndex(plane.index); g.setAttribute('position', plane.attributes.position); g.instanceCount = bulbs.length;
  g.setAttribute('aAt', new THREE.InstancedBufferAttribute(new Float32Array(bulbs.flatMap(b => b.slice(0, 3))), 3)); g.setAttribute('aSag', new THREE.InstancedBufferAttribute(new Float32Array(bulbs.map(b => b[3] ?? 0)), 1)); g.setAttribute('aHue', new THREE.InstancedBufferAttribute(new Float32Array(hue), 1));
  const m = new THREE.ShaderMaterial({transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: {...sagU, foldA: U.foldA, foldB: U.foldB, foldK: U.foldK, foldW: U.foldW, wave: U.wave, power: {value: 1}},
    vertexShader: `attribute vec3 aAt;attribute float aHue;varying vec3 vWide,vMid;varying vec2 vQ;varying vec3 vAt;varying float vNear;
${WAVE}${SAG_HEAD}${HUE}void main(){vWide=aHue<.5?vec3(1.,.50,.17):hueOf(aHue);vMid=aHue<.5?vec3(1.,.74,.42):mix(hueOf(aHue),vec3(1.),.22);vQ=position.xy;vAt=aAt;vAt.y+=sagAt(aAt);vec4 p=viewMatrix*vec4(vAt,1.);float d=-p.z;float w=waveAt(vAt.y);vNear=smoothstep(.12,.40,d)*w;p.xyz-=normalize(p.xyz)*.014;p.xy+=position.xy*(.030+.016*min(d,4.))*(1.+.16*(w-1.));gl_Position=projectionMatrix*p;}`,
    fragmentShader: `varying vec3 vWide,vMid;varying vec2 vQ;varying vec3 vAt;varying float vNear;uniform float power;
${VEIL}
void main(){float r=length(vQ);if(r>1.)discard;float a=1.-r;gl_FragColor=vec4((vWide*a*a*a*.42+vMid*pow(a,9.)*.9)*vNear*power*veil(vAt,${VEIL_TWIG}),1.);}`});
  const o = new THREE.Mesh(g, m); o.name = 'halos'; o.frustumCulled = false; o.renderOrder = 1100; return o;
}
