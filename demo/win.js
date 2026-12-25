// The star at the top of the tree, and what happens to it at the end: it rocks and lights up from the spot the squirrel touches,
// gold dust drifts down from it, and then the greeting appears. The choreography is in finale.js.
import * as THREE from 'three';
import {TOUCH, WORDS, wave, facing} from './finale.js';
const N = 200, FALL = .16, WIDE = .42;             // specks of dust, how fast they sink (metres per second), how far they spread
const LONG = .150, SHORT = .098, WAIST = .046, THICK = .034; // the star: its long and short points, the notches between them, and half its thickness
export const STAR_UP = .135;                       // the middle of the star above the tip of the trunk
const smooth = (a, b, x) => THREE.MathUtils.smoothstep(x, a, b);

/** Eight points of folded gold: a ridge out to every point, a crease in every notch */
function folded() {
  const P = [], rim = i => { const a = i * Math.PI / 8, r = i % 2 ? WAIST : i % 4 ? SHORT : LONG; return [Math.sin(a) * r, Math.cos(a) * r, 0]; };
  for (const s of [1, -1]) for (let i = 0; i < 16; i++) { const a = rim(i), b = rim(i + 1); P.push(0, 0, s * THICK, ...(s > 0 ? b : a), ...(s > 0 ? a : b)); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.computeVertexNormals(); return g;
}
/** A gold wire wound round the tip of the trunk, that holds the star */
function holder() {
  const p = Array.from({length: 90}, (_, i) => { const u = i / 89, a = u * Math.PI * 10, r = .031 - .024 * u * u; return new THREE.Vector3(Math.cos(a) * r, -.052 + .070 * u, Math.sin(a) * r); });
  return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p), 260, .0024, 6);
}
function dot(size, stops) {
  const c = document.createElement('canvas'), x = (c.width = c.height = size, c.getContext('2d')), g = x.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  for (const [t, a] of stops) g.addColorStop(t, `rgba(255,255,255,${a})`); x.fillStyle = g; x.fillRect(0, 0, size, size); return new THREE.CanvasTexture(c);
}

export function createWin({scene, tip, U, ending, again, down, turn}) {
  const at = tip.clone(); at.y += STAR_UP; const age = {value: -1}, rand = (i, k) => { const x = Math.sin(i * 91.7 + k * 47.3) * 43758.5453; return x - Math.floor(x); };
  const gold = new THREE.MeshStandardMaterial({color: 0xffc058, metalness: 1, roughness: .27, envMapIntensity: 1.5});
  gold.onBeforeCompile = s => {
    s.uniforms.age = age; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vS;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvS=position;');
    // the light spreads from the lower point. The folds keep their shading, the edges and ridges shine most
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vS;uniform float age;').replace('#include <opaque_fragment>', `
{float nv=clamp(dot(normal,normalize(vViewPosition)),0.,1.);outgoingLight+=vec3(.085,.048,.014)*(1.-nv*.5);
if(age>=0.){float d=distance(vS,vec3(0.,${(-LONG).toFixed(3)},0.)),u=age-d*3.2,on=smoothstep(-.05,.25,u),front=exp(-7.*abs(u-.16)),ridge=abs(vS.z)/${THICK.toFixed(3)};
 vec3 tilt=normalize(cross(dFdx(vS),dFdy(vS)));float fold=.5+.5*dot(tilt,normalize(vec3(.55,.75,.35))*(gl_FrontFacing?1.:-1.));
 outgoingLight+=on*mix(vec3(.62,.23,.035),vec3(1.25,.74,.24),fold)*(.62+.95*exp(-1.1*max(u,0.))+.55*ridge*ridge)+vec3(1.,.72,.34)*front*2.6*step(-.4,u);}}
#include <opaque_fragment>`);
  };
  const star = new THREE.Group(), body = new THREE.Mesh(folded(), gold), wire = new THREE.Mesh(holder(), new THREE.MeshStandardMaterial({color: 0xe8ad48, metalness: 1, roughness: .32})); body.position.y = STAR_UP; body.castShadow = true; star.name = 'star'; star.add(body); star.position.copy(tip); wire.position.copy(tip); scene.add(star, wire);
  // the glow around it, always turned to the camera: a soft disc, and eight faint rays
  const halo = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: {on: {value: 0}, time: U.time, tilt: {value: 0}},
    vertexShader: 'varying vec2 q;void main(){q=position.xy;vec4 p=modelViewMatrix*vec4(0.,0.,0.,1.);p.xy+=position.xy*(.30+.055*min(6.,-p.z));gl_Position=projectionMatrix*p;}',
    fragmentShader: `varying vec2 q;uniform float on,time,tilt;void main(){float r=length(q);if(r>1.||on<=0.)discard;float a=atan(q.x,q.y)+tilt,e=1.-r;
float ray=pow(abs(cos(a*2.)),60.)*.8+pow(abs(sin(a*2.)),60.)*.4;ray*=.85+.15*sin(time*1.7+a*3.);
gl_FragColor=vec4((vec3(1.,.52,.16)*e*e*e*.34+vec3(1.,.72,.36)*ray*e*e*e*.38)*on,1.);}`})); halo.position.copy(at); halo.renderOrder = 1100; halo.visible = false; scene.add(halo);
  const geo = new THREE.BufferGeometry(), P = new THREE.BufferAttribute(new Float32Array(N * 3), 3), C = new THREE.BufferAttribute(new Float32Array(N * 3), 3); geo.setAttribute('position', P); geo.setAttribute('color', C);
  const dust = new THREE.Points(geo, new THREE.PointsMaterial({size: .013, map: dot(32, [[0, 1], [.2, .8], [.5, .16], [1, 0]]), vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending})); dust.frustumCulled = false; dust.renderOrder = 2000; dust.visible = false; scene.add(dust);
  const [replay, climb, other] = ending.querySelectorAll('button'), row = ending.querySelector('.row'); other.addEventListener('click', turn); replay.addEventListener('click', again); climb.addEventListener('click', down);
  for (const b of [replay, climb, other]) b.addEventListener('keydown', e => { if (e.code === 'Enter' || e.code === 'Space') e.stopPropagation(); });      // the button itself, not the game's key
  let shown = false, clock = 0, on = 0;
  const words = ending.querySelector('#greeting');
  const NAMES = {room: 'See the squirrel', squirrel: 'Look around the room'}, calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  /** The greeting fades and the buttons slide down to the edge, out of the view; or everything goes back for the next time */
  function clear(away) {
    if (ending.classList.contains('looking') === away) return; const a = [words, row].map(o => o.getBoundingClientRect()); ending.classList.toggle('looking', away); if (!away) { other.textContent = NAMES.room; return; }
    const shift = [words, row].map((o, i) => { const b = o.getBoundingClientRect(); return `translate(${a[i].x + a[i].width / 2 - b.x - b.width / 2}px,${a[i].y + a[i].height / 2 - b.y - b.height / 2}px)`; });
    words.animate([{transform: shift[0], opacity: 1}, {transform: shift[0], opacity: 0}], {duration: 600, easing: 'ease-out'}); if (!calm) row.animate([{transform: shift[1]}, {transform: 'none'}], {duration: 700, easing: 'cubic-bezier(.3,0,.2,1)'});
  }
  return {
    star,
    /** The view was taken over (first), or went to another place: see lookout.js */
    look(place, first) { if (first) clear(true); other.textContent = NAMES[place]; },
    /** t: the clock of finale.js; won: is it running forwards? */
    update(dt, t, won) {
      const say = won && t > WORDS; if (say !== shown) { shown = say; ending.classList.toggle('on', say); ending.inert = !say; words.textContent = say ? 'God Jul!' : ''; if (say) clear(false); }
      document.body.classList.toggle('finale', won);
      const a = t - TOUCH, w = wave(t); U.wave.value.set(w.at, won ? w.on : Math.min(w.on, t / 9)); on = a > 0 ? smooth(0, .5, a) : 0;
      age.value = a > 0 ? a : -1; const flash = on * (1 + 1.5 * Math.exp(-1.5 * Math.max(0, a)) + .06 * Math.sin(clock * 2.3)); U.starAt.value.set(at.x, at.y, at.z, flash);
      star.rotation.y = facing(t); star.rotation.z = a > 0 ? .105 * Math.sin(a * 11) * Math.exp(-1.9 * a) : 0; halo.visible = on > 0; halo.material.uniforms.on.value = flash; dust.visible = on > 0; if (!on) { clock = 0; return; }
      clock += dt;
      for (let i = 0; i < N; i++) {
        const life = 5 + 4 * rand(i, 1), s = clock - 3 * rand(i, 2), u = s > 0 ? s / life % 1 : 0, b = i * 2.4 + clock * (.15 + .3 * rand(i, 3)), r = .04 + WIDE * Math.sqrt(rand(i, 4)) * (1 - (1 - u) ** 3);
        P.setXYZ(i, at.x + Math.cos(b) * r, at.y + .10 * rand(i, 5) - u * life * FALL, at.z + Math.sin(b) * r);
        const l = s > 0 ? on * Math.sin(Math.PI * u) * (.35 + 1.5 * (.5 + .5 * Math.sin(clock * (1 + 2 * rand(i, 6)) + i)) ** 3) : 0; C.setXYZ(i, l, l * .62, l * .22);
      }
      P.needsUpdate = C.needsUpdate = true;
    }};
}
