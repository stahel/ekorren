// Light for the cat. The room's lighting is baked into its walls and furniture, so something that walks through it has to be lit
// by the same lamps on its own: the four strongest for where it stands, each softly shadowed by the cat's own body.
import * as THREE from 'three';
const LAMPS = .66, STAGE = .15, SOFT = .66;       // how brightly the cat is lit: by the room's lamps, by the lights aimed at the tree and the squirrel, and by the soft light all around
const N = 4, V = (x, y, z) => new THREE.Vector3(x, y, z);

export function createRoomLight(lights, U) {
  const yup = p => V(p[0], p[2], -p[1]), c = lights.chand.reduce((a, p) => a.add(yup(p)), V(0, 0, 0)).divideScalar(lights.chand.length);
  const lamps = [...lights.lamps.map(p => ({p: yup(p).setY(p[2] + .05), c: [1, .74, .45], i: 4.6})), {p: c, c: [1, .82, .58], i: 19}, {p: V(1.0, 2.0, -3.4), c: [.50, .68, 1], i: 7},
    {p: yup(lights.fire).add(V(0, .12, .12)), c: [1, .43, .15], i: 8, fire: true}];
  const P = {value: Array.from({length: N}, () => V(0, 5, 0))}, C = {value: Array.from({length: N}, () => V(0, 0, 0))};
  return {
    update(at) {
      const L = lamps.map(l => { const d2 = (l.p.x - at.x) ** 2 + (l.p.y - .3) ** 2 + (l.p.z - at.z) ** 2; return [l.i / Math.max(d2, .5), l]; }).sort((a, b) => b[0] - a[0]);
      for (let k = 0; k < N; k++) { const [w, l] = L[k], fade = w - L[N][0] * .9; P.value[k].copy(l.p); C.value[k].set(...l.c).multiplyScalar(LAMPS * fade * (l.fire ? U.fire.value * 1.2 : 1)); }      // fade: a lamp that drops out of the four does so unnoticed
    },
    /** Add the lamps to a material. Call it after patch() in main.js and before addFur() */
    on(m) {
      const before = m.onBeforeCompile, key = m.customProgramCacheKey;
      m.onBeforeCompile = s => {
        before.call(m, s); Object.assign(s.uniforms, {catP: P, catC: C, catOcc: U.catOcc});
        s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
uniform vec3 catP[${N}];uniform vec4 catOcc[${U.catOcc.value.length}];varying vec4 vLamp;varying float vSky;`)
          // how much of each lamp gets past the body, and how much of the room's soft light: worked out per vertex
          .replace('#include <project_vertex>', `#include <project_vertex>
{vec3 p=(modelMatrix*vec4(transformed,1.)).xyz,n=inverseTransformDirection(normalize(transformedNormal),viewMatrix);p+=n*.012;vLamp=vec4(1.);mat${N}x3 D;for(int k=0;k<${N};k++)D[k]=normalize(catP[k]-p);vSky=mix(.34,1.,smoothstep(-.9,.7,n.y))*mix(.55,1.,smoothstep(.0,.22,p.y));
for(int i=0;i<${U.catOcc.value.length};i++){vec3 v=catOcc[i].xyz-p;float l=length(v),r=catOcc[i].w*.92,a=r/max(l,r),w=smoothstep(r*.85,r*1.25,l);v/=l;
float e=sqrt(max(0.,1.-a*a));vec4 c=v*D;vLamp*=1.-.80*w*smoothstep(vec4(e-.30),vec4(e+.16),c)*smoothstep(-.1,.3,c);
vSky*=1.-.42*w*a*a*max(0.,dot(n,v));}}`);
        s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
uniform vec3 catP[${N}],catC[${N}];varying vec4 vLamp;varying float vSky;`)
          .replace('#include <lights_fragment_begin>', `#include <lights_fragment_begin>
reflectedLight.directDiffuse*=${STAGE.toFixed(2)};reflectedLight.directSpecular*=${STAGE.toFixed(2)};
for(int k=0;k<${N};k++){IncidentLight q;q.color=catC[k]*vLamp[k];q.direction=normalize((viewMatrix*vec4(catP[k]-vWP,0.)).xyz);q.visible=true;RE_Direct(q,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight);}`)
          .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
reflectedLight.indirectDiffuse*=vSky*${SOFT.toFixed(2)};reflectedLight.indirectSpecular*=vSky;`);
      };
      m.customProgramCacheKey = () => 'cat' + key.call(m); m.needsUpdate = true;
    }};
}

/** Eyes: amber iris with fine fibres, a slit pupil, and the shadow of the upper lid. uv holds each point as seen from ahead */
export function eyes(m) {
  const before = m.onBeforeCompile, key = m.customProgramCacheKey; m.vertexColors = false; m.color.set(0xffffff); m.roughness = .05;
  m.onBeforeCompile = s => {
    before.call(m, s);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vEye;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvEye=uv*2.-1.;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec2 vEye;
float eh(float x){return fract(sin(x*127.1)*43758.5453);}float en(float x){float i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(eh(i),eh(i+1.),f);}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
{vec2 p=vEye;float r=length(p),a=atan(p.y,p.x)*57.3,aa=fwidth(r)*1.2;
float slit=abs(p.x)/(.18*sqrt(max(0.,1.-p.y*p.y/.50))+1e-3),fib=.55*en(a*.55+3.*r)+.45*en(a*1.7);
vec3 c=mix(vec3(.50,.47,.10),vec3(.70,.37,.055),smoothstep(.22,.70,r));c*=.62+.75*fib;c=mix(c,c*vec3(.45,.35,.25),smoothstep(.74,.92,r));
c=mix(c,vec3(.018,.012,.010),smoothstep(.92-aa,.97+aa,r));c=mix(vec3(.004),c,smoothstep(.92-fwidth(slit),1.10+fwidth(slit),slit));
c*=2.1*mix(.45,1.,smoothstep(.28,.02,p.y));diffuseColor.rgb=c;}`)
      // a small glint just under the lid of each eye, wherever the lamps happen to be
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
{float g=dot(reflect(-normalize(vViewPosition),normal),normalize(vec3(-.42,.16,.89)));totalEmissiveRadiance+=vec3(1.,.90,.74)*.8*smoothstep(.955,.985,g);}`);
  };
  m.customProgramCacheKey = () => 'eye' + key.call(m);
}
