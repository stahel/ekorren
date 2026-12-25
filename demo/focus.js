// A lens focused on the squirrel. What is well behind it, or close in front of the camera, goes out of focus, and every bright point there,
// such as a bulb or a glint in an ornament, spreads into a glowing disc.
//   1. half:    the picture at a smaller size, with how far out of focus each spot is in the alpha channel (negative: in front of the squirrel)
//   2. soft:    every spot gathers the colours around it, but leaves out the brightest peaks...
//   3. discs:   ...which are drawn on top as discs, one for every bright spot
//   4. the soft picture replaces the sharp one wherever that is out of focus
import * as THREE from 'three';
import {Pass, FullScreenQuad} from 'three/addons/postprocessing/Pass.js';

const WIDE = .021, NEAR = .10;                            // radius of the largest disc, as a share of the picture's height, and how much of that things in front get
const SHARP = [.30, .60], FAR = .60, CLOSE = .25;         // metres that stay sharp in front of the squirrel, and behind the furthest part of it (far enough for nearly every branch it can leap to); how fast it gets softer beyond that, behind and in front
const PEAK = .45, GLOW = 2.2;                             // brighter than this makes a disc; how strongly real lights shine in theirs (1: as much light as the point itself, which is what duller spots get)
const BACK = .9;                                          // with the squirrel further away than this (metres), less and less gets soft, as in a real lens
const LONG = [900, 520];                                  // longest side of the smaller picture, on computers and on phones

const VERT = 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}';
const HEAD = `uniform sampler2D tex,dep,soft;uniform vec2 px,grid,nf;uniform float at,wide,deep,lens,reach;
float dist(vec2 q){float z=texture2D(dep,q).x*2.-1.;return 2.*nf.x*nf.y/(nf.y+nf.x-z*(nf.y-nf.x));}
// 1 where needles at this distance, well behind the squirrel, are too thin for the pixels: lens = size in pixels of something one metre wide, one metre away
float thin(float z){return smoothstep(.10,.35,z-at-deep)*(1.-smoothstep(1.3,2.6,lens*.0015/z));}
float cocAt(float z){float d=z-at;
  if(d<0.)return -${NEAR.toFixed(2)}*smoothstep(0.,1.,(-d-${SHARP[0].toFixed(2)})/${CLOSE.toFixed(2)});
  d=max(0.,d-deep-${SHARP[1].toFixed(2)});return d*d/(d*d+${(FAR * FAR).toFixed(3)});}
float coc(vec2 q){return cocAt(dist(q));}
float soften(float c){return smoothstep(.35,1.3,abs(c)*wide);}
float top(vec3 c){return max(c.r,max(c.g,c.b));}
// the share of a spot's light that its disc takes over
float taken(vec3 c,float r){return max(0.,1.-${PEAK.toFixed(2)}/max(top(c),1e-3))*smoothstep(1.2,2.6,r);}
`;
const spot = new THREE.Vector3();
const pass = (uniforms, main) => new FullScreenQuad(new THREE.ShaderMaterial({uniforms, depthTest: false, depthWrite: false, vertexShader: VERT, fragmentShader: HEAD + 'varying vec2 u;\n' + main}));

/** Draws the scene into a picture of its own, with four samples per pixel and its depth. The passes after it only cover the whole picture, so theirs can do with one sample */
export class ScenePass extends Pass {
  constructor(scene, cam) { super(); this.scene = scene; this.cam = cam; this.needsSwap = false; this.target = new THREE.WebGLRenderTarget(1, 1, {type: THREE.HalfFloatType, samples: 4, depthTexture: new THREE.DepthTexture(1, 1)}); }
  setSize(w, h) { this.target.setSize(w, h); }
  render(renderer) { renderer.setRenderTarget(this.target); renderer.clear(); renderer.render(this.scene, this.cam); }
  dispose() { this.target.dispose(); }
}

export class FocusPass extends Pass {
  /** from: the ScenePass. light: for phones */
  constructor(from, light = false) {
    super(); /** 0 = everything sharp, 1 = the usual lens */ this.blur = 1; this.from = from.target; this.cam = from.cam; this.long = LONG[light ? 1 : 0];
    this.U = {tex: {value: null}, dep: {value: null}, soft: {value: null}, px: {value: new THREE.Vector2()}, grid: {value: new THREE.Vector2(1, 1)}, nf: {value: new THREE.Vector2()}, at: {value: 1}, wide: {value: 0}, deep: {value: 0}, lens: {value: 1}, reach: {value: 1}, shift: {value: new THREE.Matrix4()}, open: {value: new THREE.Vector2()}};      // px: size of a pixel, grid: size of the smaller picture, wide: the largest radius in its pixels
    // Points placed from a picture that was drawn just before make a phone's graphics card wait until that picture is finished, however few points there are.
    // On phones they are therefore placed from the picture of the frame before (a third small picture), and moved along with the camera
    this.light = light; this.stood = new THREE.Matrix4(); this.fresh = true; this.half = (light ? [0, 1, 2] : [0, 1]).map(() => new THREE.WebGLRenderTarget(1, 1, {type: THREE.HalfFloatType, depthBuffer: false})); for (const i of light ? [0, 2] : [0]) this.half[i].texture.minFilter = this.half[i].texture.magFilter = THREE.NearestFilter;
    // a spot often holds both a needle and what is behind it. A sharp needle is left out, so that it leaves no halo in the background. A soft one counts
    // by its share of the spot, or it would take on the colour of whatever is behind it
    // Right beside something sharp, a pixel of the background holds some of the sharp thing's colour too. Such spots are marked (2 is added to alpha) and get
    // their colour from the clean background around them, or every needle and hair would have a haze of its own colour
    // Far away it is the other way round: needles thinner than a pixel exist only as such mixtures, so there everything counts, or a spray would fall apart into flecks
    this.small = pass(this.U, `void main(){vec2 h=.25/grid;vec4 s=vec4(0.);float a=0.,all=0.,c[4],z[4];vec2 o[4];o[0]=u+h;o[1]=u-h;o[2]=u+vec2(h.x,-h.y);o[3]=u+vec2(-h.x,h.y);float far=-1.;
      for(int i=0;i<4;i++){z[i]=dist(o[i]);c[i]=cocAt(z[i]);far=max(far,c[i]);}
      for(int i=0;i<4;i++){float f=soften(c[i]),w=max(max(1.-smoothstep(.02,.06,far-c[i]),smoothstep(.4,1.4,abs(c[i])*wide)),thin(z[i]))+1e-4,clean=1.;vec2 e=px*1.3;
        if(f>.3){float n=min(min(dist(o[i]+vec2(e.x,0.)),dist(o[i]-vec2(e.x,0.))),min(dist(o[i]+vec2(0.,e.y)),dist(o[i]-vec2(0.,e.y))));if(soften(cocAt(n))<f-.5)clean=mix(.002,1.,thin(n));}
        all=max(all,clean*step(.5,w));s+=vec4(min(texture2D(tex,o[i]).rgb,vec3(24.)),1.)*w*clean;a+=c[i]*w*clean;}
      gl_FragColor=vec4(s.rgb,a)/s.a;if(all<.5)gl_FragColor.a+=2.;}`);
    this.gather = pass(this.U, `vec3 base(vec4 c){return c.rgb*(1.-taken(c.rgb,abs(c.a)*wide));}
      void main(){vec4 c=texture2D(soft,u);float n=1.;if(c.a>1.5){c.a-=2.;n=.004;}float r=abs(c.a)*wide;vec3 s=base(c)*n;
        if(r>.4)for(int i=0;i<${light ? 16 : 30};i++){float k=float(i)+.5,q=sqrt(k/${light ? 16 : 30}.);vec4 t=texture2D(soft,u+vec2(cos(k*2.39996),sin(k*2.39996))*q*r/grid);if(t.a>1.5)continue;
          float w=smoothstep(-.17,.02,sign(c.a)*t.a-abs(c.a)*q),k2=c.a/max(abs(t.a),.02);w*=mix(1.,clamp(k2*k2,.3,6.),smoothstep(.7,2.,abs(t.a)*wide))*mix(1.,smoothstep(.3,1.3,abs(t.a)*wide),smoothstep(1.,3.,r));s+=base(t)*w;n+=w;}
        // nothing sharp bleeds into the background. A less soft needle keeps its light together on a smaller disc, so it counts for more there, or a very soft wall behind would wash it out
        gl_FragColor=vec4(s/n,c.a);}`);
    const none = new THREE.BufferGeometry();      // no attributes: three.js would draw no more points than they have
    this.discs = new THREE.Points(none, new THREE.ShaderMaterial({uniforms: this.U, depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
      vertexShader: HEAD + `uniform mat4 shift;uniform vec2 open;varying vec4 glow;void main(){ivec2 g=ivec2(grid);ivec2 p=ivec2(gl_VertexID%g.x,gl_VertexID/g.x);vec4 c=texelFetch(soft,p,0);float mixed=step(1.5,c.a);c.a-=2.*mixed;float r=abs(c.a)*wide,k=taken(c.rgb,r)*mix(1.,smoothstep(1.2,2.4,top(c.rgb)),mixed);
        gl_Position=vec4(2.,2.,2.,1.);gl_PointSize=1.;glow=vec4(0.);if(k<=0.)return;
        gl_Position=vec4((vec2(p)+.5)/grid*2.-1.,0.,1.);gl_PointSize=2.*r+1.5;
        ${light ? `{float z=c.a>0.?min(at+deep+${SHARP[1].toFixed(2)}+${FAR.toFixed(2)}*sqrt(c.a/max(1.-c.a,.001)),12.):max(at-${(SHARP[0] + CLOSE / 2).toFixed(2)},.05);      // cocAt, backwards
          vec4 q=shift*vec4(gl_Position.xy*open*z,-z,1.);if(q.w<=0.){gl_Position=vec4(2.,2.,2.,1.);return;}gl_Position.xy=q.xy/q.w;}` : ''}glow=vec4(c.rgb*k*mix(1.,${GLOW.toFixed(2)},smoothstep(.9,2.,top(c.rgb)))/(3.1416*r*r),1.5/r);}`,
      fragmentShader: `varying vec4 glow;void main(){float r=length(gl_PointCoord*2.-1.);gl_FragColor=vec4(glow.rgb*(1.-smoothstep(1.-glow.a,1.,r))*(.8+.4*r*r),0.);}`}));      // a little brighter towards the rim, as in a real lens
    this.discs.frustumCulled = false; this.flat = new THREE.Camera();
    // Along the edge of a sharp needle a pixel is part needle, part background, though its depth is only one of them. Its neighbours tell the two colours,
    // and so how much of it is needle; only the rest is replaced. Without this, thin needles break up into dashes
    this.quad = pass(this.U, `vec4 near(vec2 q,float c,float k){vec4 t=texture2D(soft,q);float d=t.a-c;return vec4(t.rgb,1.)/(1.+k*d*d);}
      void main(){vec4 o=texture2D(tex,u);float z=dist(u),c=cocAt(z),m=soften(c),hi=m,lo=m,avg=0.;vec4 B=vec4(o.rgb,1.)*m*.25,N=vec4(o.rgb,1.)*(1.-m)*.25;
        for(int i=0;i<8;i++){float a=float(i)*.7854;vec2 q=u+vec2(cos(a),sin(a))*1.35*px;float y=dist(q),k=cocAt(y),f=soften(k);z=min(z,y);vec3 t=min(texture2D(tex,q).rgb,vec3(24.));B+=vec4(t,1.)*f*f;N+=vec4(t,1.)*(1.-f)*(1.-f);hi=max(hi,f);lo=min(lo,f);avg+=f;if(abs(k)>abs(c))c=k;}
        if(hi>0.){      // where everything around is sharp, the picture stays as it is
        float t=thin(z);if(t>0.){float n=thin(dist(u))+1e-4,f=m*n;for(int i=0;i<14;i++){float k=float(i)+.5,y=dist(u+vec2(cos(k*2.39996),sin(k*2.39996))*sqrt(k/14.)*px.y*reach),w=thin(y);f+=soften(cocAt(y))*w;n+=w;}
          m=mix(m,f/n,t);}      // a patch of a fine, distant spray gets one softness, needles and gaps alike. Decided pixel by pixel, it falls apart into flecks while it goes out of focus
        vec2 d=clamp(abs(c)*wide*.16,.5,1.6)/grid;vec4 s;float e=mix(240.,4.,t);s=near(u,c,e)*2.+near(u+d,c,e)+near(u-d,c,e)+near(u+vec2(d.x,-d.y),c,e)+near(u+vec2(-d.x,d.y),c,e);s.rgb/=s.a;
          vec3 plain=mix(o.rgb,s.rgb,m),b=B.rgb/max(B.a,1e-3),v=N.rgb/max(N.a,1e-3)-b;float vv=dot(v,v),part=clamp(dot(min(o.rgb,vec3(24.))-b,v)/(vv+1e-5),0.,1.),sure=vv/(vv+.12*dot(b,b)+1e-5);part=mix(1.-(m+avg*.125)*.5,part,sure);      // too alike to tell apart: go by the depths
          vec3 edge=mix(o.rgb,mix(s.rgb,mix(o.rgb,b+v,sure),part),hi);o.rgb=mix(plain,edge,smoothstep(.4,.8,hi-lo)*(1.-t));}
        gl_FragColor=o;}`);
  }
  /** Focus on the squirrel, at p (its feet). also: something behind it that should be sharp too */
  on(p, dt, also, bones = []) {
    const {at, deep} = this.U, far = (q, up) => -spot.copy(q).setY(q.y + up).applyMatrix4(this.cam.matrixWorldInverse).z; this.cam.updateMatrixWorld(); at.value = Math.max(.05, far(p, .08));
    let reach = .04; for (const b of bones) reach = Math.max(reach, far(spot.setFromMatrixPosition(b.matrixWorld), 0) - at.value + .03);       // the tail is sharp too, whichever way it points
    deep.value += (Math.max(Math.min(reach, .3), also ? THREE.MathUtils.clamp(far(also, .3) - at.value, 0, 1.6) : 0) - deep.value) * (1 - Math.exp(-dt * 4));
  }
  setSize(w, h) {
    const k = Math.min(.5, this.long / Math.max(w, h)), a = Math.ceil(w * k), b = Math.ceil(h * k);
    this.U.px.value.set(1 / w, 1 / h); this.U.grid.value.set(a, b); this.half.forEach(t => t.setSize(a, b)); this.fresh = true; this.discs.geometry.setDrawRange(0, a * b);
  }
  render(renderer, write) {
    const {U, from, half: [a, b]} = this, auto = renderer.autoClear;
    U.tex.value = from.texture; U.dep.value = from.depthTexture; U.nf.value.set(this.cam.near, this.cam.far); U.wide.value = U.grid.value.y * WIDE * this.blur * Math.min(1, BACK / U.at.value); U.lens.value = .5 / U.px.value.y * this.cam.projectionMatrix.elements[5]; U.reach.value = .0065 / U.px.value.y; U.soft.value = null;
    renderer.setRenderTarget(a); this.small.render(renderer); U.soft.value = a.texture;
    renderer.setRenderTarget(b); this.gather.render(renderer); renderer.autoClear = false;
    if (this.light) {
      const P = this.cam.projectionMatrix, last = this.half[2]; U.open.value.set(1 / P.elements[0], 1 / P.elements[5]); if (this.fresh) this.stood.copy(this.cam.matrixWorld); else U.soft.value = last.texture;
      U.shift.value.multiplyMatrices(P, this.cam.matrixWorldInverse).multiply(this.stood); this.stood.copy(this.cam.matrixWorld); this.fresh = false; this.half[0] = last; this.half[2] = a;
    }
    renderer.render(this.discs, this.flat); renderer.autoClear = auto; U.soft.value = b.texture;
    renderer.setRenderTarget(this.renderToScreen ? null : write); this.quad.render(renderer);
  }
  dispose() { for (const q of [this.quad, this.small, this.gather]) { q.material.dispose(); q.dispose(); } this.discs.geometry.dispose(); this.discs.material.dispose(); this.half.forEach(t => t.dispose()); }
}

/** Draws the glitter that shows where a leap goes on top of the finished picture, so that it stays sharp in front of a soft background. Comes right after the FocusPass */
export class GlitterPass extends Pass {
  /** from: the ScenePass */
  constructor(scene, from) { super(); this.scene = scene; this.cam = from.cam; this.needsSwap = false; this.scene.U.dep.value = from.target.depthTexture; }
  render(renderer, write, read) {
    const auto = renderer.autoClear; const {U, at} = this.scene; U.inv.value.copy(this.cam.projectionMatrixInverse); if (at) U.body.value.copy(at).applyMatrix4(this.cam.matrixWorldInverse);
    renderer.autoClear = false; renderer.setRenderTarget(read); renderer.render(this.scene, this.cam); renderer.autoClear = auto;
  }
}
