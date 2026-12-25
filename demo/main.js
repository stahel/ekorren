import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {RGBELoader} from 'three/addons/loaders/RGBELoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {UnrealBloomPass} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
import {addHair} from './hair.js';
import {createPlayer,OTHERS} from './player.js';
import {createSag,SAG_HEAD,sagSet,sagMove,sagging,sagDepth} from './sag.js';
import {createReflections,REFL_VERT,REFL_SET,REFL_FRAG,REFL_LIGHT} from './reflect.js';
import {createTinsel,TIN_VERT,TIN_SET,TIN_FRAG,TIN_LIGHT} from './tinsel.js';
import {createNeedles,needleLights,NEEDLE_FRAG,NEEDLE_COLOR,NEEDLE_ROUGH,NEEDLE_THROUGH,NEEDLE_GLOW} from './needles.js';
import {openness} from './shade.js';
import {createShadow} from './shadow.js';
import {createGlow,GLOW,GLOW_SIDE,WAVE,HUE,HUES,createHalos} from './glow.js';
import {createGlass,createGhosts,VEIL,VEIL_WOOD,VEIL_TWIG,HUB,hubSet,cubeOf,splitNear} from './veil.js';
import {ScenePass,FocusPass,GlitterPass} from './focus.js';
import {createTreeMirror,TREE_VERT,TREE_SET,TREE_FRAG,TREE_LIGHT} from './mirror.js';
import {createCoatLight,COAT_VERT,COAT_SET,COAT_FRAG,COAT_LIGHT} from './coatlight.js';
import {createCat,CAT_OCC} from './cat.js';
import {createGrip} from './grip.js';
import {createTeeter} from './teeter.js';
import {createFeet} from './feet.js';
import {ground} from './floor.js';
import {createWin} from './win.js';
import {createFinale,WORDS,END} from './finale.js';
import {createLookout} from './lookout.js';
import {profile} from './profile.js';
import {quality,HANDHELD,createCull,createOrnamentCull,createSlabs,sampleSettings} from './quality.js';
import {createTouch} from './touch.js';
import {createLoading,PatientTextureLoader} from './loading.js';
import {createRecovery} from './recover.js';
import {warmUp,drawInParts} from './warmup.js';
// in a function, because browsers older than about 2021 can't wait (await) at the top level of a file
async function main(){

const V=(x,y,z)=>new THREE.Vector3(x,y,z), A='assets/', info=document.getElementById('info');
const loading=createLoading(), json=f=>fetch(A+f).then(r=>{if(!r.ok)throw Error(f+' '+r.status);return r.json()}).then(j=>{loading.file(f,99);return j});
const R=new THREE.WebGLRenderer({antialias:false,powerPreference:'high-performance'}); R.toneMapping=THREE.ACESFilmicToneMapping; R.toneMappingExposure=1.45;
R.shadowMap.enabled=true; R.shadowMap.type=THREE.PCFSoftShadowMap; document.body.prepend(R.domElement);
const S=new THREE.Scene(), cam=new THREE.PerspectiveCamera(42,1,.03,40), orb=new OrbitControls(cam,R.domElement); orb.enableDamping=true; orb.maxDistance=7; orb.minDistance=.18;

const GL=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), TL=new PatientTextureLoader(), aniso=Math.min(quality.aniso,R.capabilities.getMaxAnisotropy());
const [mats,lights,tree,roomG,treeG,sqG,catG,hdr,sShell,sFurn]=await Promise.all([json('materials.json'),json('lights.json'),json('tree.json'),loading.load(GL,A+'room.glb'),loading.load(GL,A+'tree.glb'),loading.load(GL,A+'squirrel.glb'),loading.load(GL,A+'cat.glb'),loading.load(new RGBELoader(),A+'env.hdr'),json('light_shell.json'),json('light_furn.json')]); loading.filesDone();
// the star needs room: leave out the few sprays that would stick up in front of it
const TIP=V(tree.star[0],3.95,tree.star[2]); tree.fronds=tree.fronds.filter(f=>{for(let k=0;k<7;k++){const u=k*.05,y=f[12]+f[5]*u,r=Math.hypot(f[11]+f[2]*u-TIP.x,f[13]+f[8]*u-TIP.z);if(y>TIP.y+.01&&r<.17||y>TIP.y+.07)return false}return true});
hdr.mapping=THREE.EquirectangularReflectionMapping; const light=()=>{const g=new THREE.PMREMGenerator(R); S.environment=g.fromEquirectangular(hdr).texture}; light();
const yup=p=>V(p[0],p[2],-p[1]);                       // Blender (Z up) -> three (Y up)
const tex=(n,srgb)=>{const t=TL.load(A+'tex/'+n+'.webp',t=>quality.shrink(t));t.wrapS=t.wrapT=THREE.RepeatWrapping;t.flipY=false;t.anisotropy=aniso;if(srgb)t.colorSpace=THREE.SRGBColorSpace;return t}; const cache={}, T=(n,s)=>cache[n]??=tex(n,s);
// glTF UVs are v-flipped relative to Blender's, so flipY=false matches
// ---------------- shared uniforms: squirrel occluders + light volume (how open every spot is) + the light of the fairy lights (glow.js) ----------------
const OCC=9, U={occ:{value:Array.from({length:OCC},()=>new THREE.Vector4(0,-9,0,.01))},time:{value:0},fire:{value:1},foldA:{value:new THREE.Vector3()},foldB:{value:new THREE.Vector3()},foldK:{value:1},foldW:{value:0},catOcc:{value:Array.from({length:CAT_OCC},()=>new THREE.Vector4(0,-9,0,.01))},spot:{value:new THREE.Vector4(0,-9,0,0)},others:{value:Array.from({length:OTHERS},()=>new THREE.Vector4(0,-9,0,0))},othersN:{value:0},around:{value:0},wave:{value:new THREE.Vector2(9,0)},starAt:{value:new THREE.Vector4(0,-9,0,0)}};
const sag=createSag(tree);
const TC=V(...tree.center), VB={min:V(TC.x-1.95,0,TC.z-1.95),size:V(3.9,4.4,3.9)}, VN=[60,68,60];
{const d=openness(tree.fronds,VB.min,VB.size,VN).map(v=>v*255), t=new THREE.Data3DTexture(new Uint8Array(d),...VN);t.format=THREE.RedFormat;t.minFilter=t.magFilter=THREE.LinearFilter;t.unpackAlignment=1;t.needsUpdate=true;U.vol={value:t};U.vmin={value:VB.min};U.vsize={value:VB.size};const [g,h]=createGlow(tree.bulbs,tree.hue,VB.min,VB.size,quality.lite?.048:.0325);U.glowVol={value:g};U.tintVol={value:h}}
// the ceiling light, for the tree and the squirrel (the room itself is baked)
const key=new THREE.SpotLight(0xffd6ae,28,9,.62,.6,2); key.position.set(-1.1,3.35,1.5); key.target.position.set(1.5,1.5,-1.4); key.castShadow=true; key.shadow.mapSize.set(quality.shadow,quality.shadow); key.shadow.camera.near=.6; key.shadow.camera.far=7; key.shadow.bias=-.0006; key.shadow.normalBias=.012; key.shadow.radius=5; S.add(key,key.target); const fast=createShadow(key);
const OCCS=`uniform vec4 occ[${OCC}],catOcc[${CAT_OCC}];
float catShade(vec3 p,vec3 n){float a=1.;vec3 c=catOcc[0].xyz-p;if(dot(c,c)>1.2)return 1.;for(int i=0;i<${CAT_OCC};i++){vec3 d=catOcc[i].xyz-p;float r=catOcc[i].w,l2=dot(d,d)+1e-5;float l=sqrt(l2);a*=1.-min(.86,1.7*clamp(dot(n,d)/l,0.,1.)*min(1.,r*r/l2));}return a;}
float sqOcc(vec3 p,vec3 n){float a=catShade(p,n);vec3 c=occ[1].xyz-p;if(dot(c,c)>.36)return a;for(int i=0;i<${OCC};i++){vec3 d=occ[i].xyz-p;float r=occ[i].w,l2=dot(d,d)+1e-5;if(l2<r*r*90.){float l=sqrt(l2);float o=clamp(dot(n,d)/l,0.,1.)*min(1.,r*r/l2);a*=1.-.85*o;}}return a;}
`, GLSL=`\n#define DEEP .18\nuniform float fire;uniform highp sampler3D vol;uniform vec3 vmin,vsize;varying vec3 vWP;
${OCCS}${GLOW}float openTo(vec3 p){vec3 q=(p-vmin)/vsize;if(any(lessThan(q,vec3(0)))||any(greaterThan(q,vec3(1))))return 1.;return mix(DEEP,1.,smoothstep(.04,.50,texture(vol,q).r));}
`;
// needles are matte: a flat sheen from the ambient light stands in for the costly blurred reflection
const MATTE=THREE.ShaderChunk.lights_fragment_maps.replace(/radiance \+= getIBLRadiance\([^;]*;/,'radiance += iblIrradiance * RECIPROCAL_PI;');
// what hangs between the camera and the squirrel makes way: see veil.js. The tiny strips of tinsel simply shrink away (foldK = 0 switches this off)
const FOLD=`uniform vec3 foldA,foldB;uniform float foldK,foldW;
float foldD(vec3 q){vec3 p=(modelMatrix*instanceMatrix*vec4(q,1.)).xyz,d=foldB-foldA;\n#ifdef SAGS\np.y+=sagY;\n#endif\nreturn length(foldA+d*clamp(dot(p-foldA,d)/dot(d,d),0.,.86+.14*foldW)-p)/(1.+.75*foldW);}
float foldScale(vec3 a,vec3 b,float r0,float r1){if(foldK<=0.)return 1.;float d=min(min(foldD(a),foldD(b)),foldD((a+b)*.5));return mix(1.,smoothstep(r0,r1,d),foldK);}
`;
// the light on the spot where a leap would land: xyz = just above the limb, w = strength. landOther: the other spots within reach, on phones and tablets, where the light also reaches round the limb (landWrap), to be seen from below
const SPOT=`uniform vec4 landAt;uniform vec4 landOther[${OTHERS}];uniform int landOthers;uniform float landWrap;
float landOne(vec4 at,vec3 p,vec3 n,float wrap){if(at.w<=.01)return 0.;vec3 d=at.xyz-p;float q=dot(d,d);if(q>.04)return 0.;float f=max(0.,1.-q/.04);return at.w*f*f/(1.+q/.0011)*max(0.,dot(n,d/sqrt(q+1e-6))*(1.-wrap)+wrap);}
vec3 landGlow(vec3 p,vec3 n,float wrap){wrap=max(wrap,landWrap);float g=landOne(landAt,p,n,wrap);for(int i=0;i<landOthers;i++)g+=landOne(landOther[i],p,n,wrap);return vec3(1.,.55,.20)*g;}
`;
// kind: 'baked' = lightmap only (env used for reflections); 'live' = env + key light; both get squirrel occlusion / bulb glow
function patch(m,kind,o={}){
  m.onBeforeCompile=s=>{Object.assign(s.uniforms,{occ:U.occ,fire:U.fire,vol:U.vol,glowVol:U.glowVol,tintVol:U.tintVol,wave:U.wave,starAt:U.starAt,vmin:U.vmin,vsize:U.vsize,foldA:U.foldA,foldB:U.foldB,foldK:U.foldK,foldW:U.foldW,catOcc:U.catOcc,landAt:U.spot,landOther:U.others,landOthers:U.othersN,landWrap:U.around},o.sag?sag.U:{},o.mirror?refl.U:{},o.mirror?mirror.U:{},o.coat?coat.U:{},o.tinsel?{time:U.time}:{});
    s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vWP;'+(o.frond?'attribute float aAO;varying float vAO;':'')+(o.near?NEEDLE_FRAG:'')+(o.hub?OCCS+'varying float vOcc;\n'+HUB:'')+(o.sag?'\n#define SAGS\n'+SAG_HEAD:'')+(o.fold?FOLD:'')+(o.mirror?REFL_VERT+TREE_VERT:'')+(o.tinsel?TIN_VERT:'')+(o.coat?COAT_VERT:''))
     .replace('#include <begin_vertex>','#include <begin_vertex>'+(o.sag?sagSet:'')+(o.fold?`\n#ifdef USE_INSTANCING\ntransformed*=foldScale(${o.fold});\n#endif`:'')+(o.sag?sagMove(o.sag==='hang'):'')).replace('#include <project_vertex>',`#include <project_vertex>
      vec4 wp_=vec4(transformed,1.);
      #ifdef USE_INSTANCING
      wp_=instanceMatrix*wp_;
      #endif
      vWP=(modelMatrix*wp_).xyz;${o.frond?'vAO=aAO;':''}${o.hub?hubSet(o.hub)+'vOcc=gl_Position.x==2.&&gl_Position.w==1.?1.:sqOcc(vWP,vec3(0.,1.,0.));':''}${o.near?'vNd=uv;vTone=.84+.32*fract(sin(dot(instanceMatrix[3].xyz,vec3(12.99,78.23,37.7)))*43758.5);':''}${o.mirror?REFL_SET+TREE_SET:''}${o.tinsel?TIN_SET:''}${o.coat?COAT_SET:''}`);
    if(kind==='live')fast(s);
    let f=s.fragmentShader.replace('#include <common>','#include <common>\n'+GLSL+(kind==='live'?SPOT:'')+(o.frond?'varying float vAO;':'')+(o.hub?'varying float vOcc;':'')+(o.near?NEEDLE_FRAG:'')+(o.mirror?REFL_FRAG+TREE_FRAG:'')+(o.tinsel?TIN_FRAG:'')+(o.coat?COAT_FRAG:''));
    const N='inverseTransformDirection(normal,viewMatrix)';
    if(kind==='baked') f=f.replace('#include <lights_fragment_end>',`#include <lights_fragment_end>
      {float so=sqOcc(vWP,${N});reflectedLight.directDiffuse=vec3(0.);reflectedLight.directSpecular=vec3(0.);reflectedLight.indirectDiffuse*=so;reflectedLight.indirectSpecular*=so*${(o.spec??.8).toFixed(2)};}`)
      .replace('#include <lights_fragment_maps>',THREE.ShaderChunk.lights_fragment_maps.replace('iblIrradiance += getIBLIrradiance( geometryNormal );',''));
    else f=f.replace('#include <lights_fragment_end>',`#include <lights_fragment_end>
      {vec4 gl=${o.coat?'starOn':'glowAt'}(vWP);float b=gl.w,ao=mix(1.,openTo(vWP),${(o.deep??1).toFixed(2)});${o.frond?`ao*=.55+.45*vAO;reflectedLight.indirectDiffuse*=${o.hub?'vOcc':'sqOcc(vWP,vec3(0.,1.,0.))'};reflectedLight.indirectSpecular*=.55;`:''}
      reflectedLight.indirectDiffuse*=ao;reflectedLight.indirectSpecular*=.3+.7*ao;reflectedLight.directDiffuse*=${o.frond?'.21+.45*ao':'.35+.65*ao'};reflectedLight.directSpecular*=.35+.65*ao;${o.coat?COAT_LIGHT:''}vec3 wn=${N},glowC=vec3(1.),glowT=${o.coat?'glowTint(b)':'glowHue(vWP,b)'};${o.near?NEEDLE_GLOW:GLOW_SIDE}
      reflectedLight.indirectDiffuse+=(diffuseColor.rgb+${o.frond?'vec3(.070,.031,.005)*min(b*1.5,1.)':'.012'})*glowT*b*glowC*${(o.glow??1.6).toFixed(2)};
      reflectedLight.indirectDiffuse+=diffuseColor.rgb*landGlow(vWP,wn,${o.frond?'.45':'.12'})*${o.frond?'7.0':'19.0'};
      vec3 fd=normalize(vec3(${lights.fire[0].toFixed(2)},.5,${(-lights.fire[1]).toFixed(2)})-vWP);float fl=length(vec3(${lights.fire[0].toFixed(2)},.5,${(-lights.fire[1]).toFixed(2)})-vWP);
      reflectedLight.indirectDiffuse+=diffuseColor.rgb*vec3(1.,.38,.11)*fire*max(0.,dot(wn,fd)*.7+.3)*.9/(1.+fl*fl)${o.frond?'*vAO':''};${o.tinsel?TIN_LIGHT:''}}`);
    if(o.frond)f=f.replace('#include <lights_fragment_maps>',MATTE).replace('#include <lights_fragment_begin>',needleLights(o.near));
    if(o.near)f=f.replace('#include <color_fragment>','#include <color_fragment>'+NEEDLE_COLOR).replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\n'+NEEDLE_ROUGH).replace('#include <lights_physical_pars_fragment>','#include <lights_physical_pars_fragment>'+NEEDLE_THROUGH);
    if(o.mirror)f=f.replace('#include <opaque_fragment>',TREE_LIGHT+REFL_LIGHT);
    if(o.veil)f=f.replace('#include <common>','#include <common>\n'+VEIL).replace('#include <map_fragment>',`diffuseColor.a*=veiled(veil(vWP,${o.veil}));\n#include <map_fragment>`);
    s.fragmentShader=f};
  if(o.veil)m.alphaToCoverage=true; if(o.hub&&!o.veil)m.defines={...m.defines,WHOLE:''}; m.customProgramCacheKey=()=>kind+JSON.stringify(o); return m}
let mirror, refl, coat;                                 // what the ornaments reflect: the tree, and the squirrel. Set up once the squirrel is there
// ---------------- room ----------------
// the view outside: a picture 14 m beyond the window, found by following the line of sight, so it shifts as the camera moves. Snow falls at five distances
const OUTSIDE=s=>{s.uniforms.time=U.time; s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 oP;flat varying vec2 oN;').replace('#include <project_vertex>','#include <project_vertex>\noP=(modelMatrix*vec4(transformed,1.)).xyz;oN=abs(normal.x)>.5?vec2(1.,0.):vec2(0.,1.);');
 s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>
varying vec3 oP;flat varying vec2 oN;uniform float time;
vec3 hash3(vec2 p){vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));q+=dot(q,q.yxz+33.33);return fract((q.xxy+q.yzz)*q.zyx);}
float flakes(vec2 p,float cell,float r,float px,float n){p.y+=time*(.55+.06*n);p.x+=.10*sin(time*.5+n*2.+p.y*.7);p/=cell;vec2 i=floor(p);vec3 h=hash3(i+n*71.);
 vec2 c=.22+.56*h.xy;float R=r*(.55+.7*h.z)/cell,w=max(px/cell,R*.35);return step(.35,h.z)*smoothstep(R+w,R-w,length(p-i-c))*min(1.,R*R/(w*w)*1.5);}`)
 .replace('#include <map_fragment>',`vec3 od=oP-cameraPosition;od/=max(abs(dot(od.xz,oN)),.02);vec3 q=oP+od*14.;float ou=dot(q.xz,oN.yx);
 diffuseColor*=texture2D(map,vec2(ou/32.+oN.x*.37,clamp(1.-(q.y+4.3)/16.,.002,.998)));float sn=0.;
 for(int k=0;k<5;k++){float n=float(k),D=.5+n*n*.55;vec3 a=oP+od*D;vec2 sp=vec2(dot(a.xz,oN.yx),a.y);sn+=flakes(sp,.16+.07*n,.0045+.0008*n,length(fwidth(sp))*.6,n)*(1.-.12*n);}
 diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.80,.86,1.),min(sn,1.)*.75);`)};
const LM={}; for(const g of['shell','furn']){const t=TL.load(A+`light_${g}.webp`);t.flipY=false;t.channel=1;t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;LM[g]=t}
const SHELL=new Set(['floor','wallpaint','whitewash','ceiling','trim','rug','treemat','matfringe','soot','hearth']); const room=roomG.scene; S.add(room);
room.traverse(o=>{if(!o.isMesh)return; o.renderOrder=1000; const d=mats[o.material.name],col=new THREE.Color().setRGB(...d.tint,THREE.SRGBColorSpace),has=d.tex&&d.tex!=='outside';
  if(d.emit){o.material=new THREE.MeshBasicMaterial({color:col.multiplyScalar(d.tex?1.15:o.name==='flame'?7:o.name==='ember'?3.2:1.05),map:d.tex?T(d.tex+'_c',1):null,side:THREE.DoubleSide}); if(d.tex==='outside'){o.material.onBeforeCompile=OUTSIDE;o.material.customProgramCacheKey=()=>'outside'} if(d.emit===1.15){o.material.onBeforeCompile=s=>{s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec2 su;').replace('#include <project_vertex>','#include <project_vertex>\nsu=uv;');s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec2 su;').replace('#include <color_fragment>','#include <color_fragment>\nfloat sv=clamp(su.y/.33,0.,1.);diffuseColor.rgb*=mix(vec3(1.,.72,.45),vec3(1.12,1.02,.86),exp(-pow((sv-.42)/.32,2.)))*(.55+.75*exp(-pow((sv-.42)/.40,2.)))*(.97+.03*sin(su.x*900.));')}} if(o.name==='ember')o.material.userData.ember=o.material.color.clone(); return}
  const g=SHELL.has(o.material.name)?'shell':'furn', m=new THREE.MeshStandardMaterial({color:col,roughness:d.rough??1,metalness:d.metal??0,side:['curtain','leaf','poinsettia','ribbon','ribbonred','ceramicblue','books'].includes(o.material.name)?THREE.DoubleSide:THREE.FrontSide,lightMap:LM[g],lightMapIntensity:(g==='shell'?sShell:sFurn)*Math.PI});
  if(d.tex){m.map=T(d.tex.startsWith('wrap')?d.tex:d.tex+'_c',1); if('nrm'in d){m.normalMap=T(d.tex+'_n');m.normalScale.set(d.nrm,-d.nrm)} if(!d.rough&&!d.only&&!d.norough)m.roughnessMap=T(d.tex+'_r')}
  if(d.weave){const[n,times,k]=d.weave,w=TL.load(A+'tex/'+n+'_c.webp',t=>quality.shrink(t));w.wrapS=w.wrapT=THREE.RepeatWrapping;w.repeat.setScalar(times);w.anisotropy=aniso;m.aoMap=w;m.aoMapIntensity=k}      // threads, as small shadows from another picture
  o.material=patch(m,'baked',{spec:o.material.name==='floor'?.75:.7}); o.name=o.material.name||o.name});
// ---------------- tree ----------------
let slabs,wood;                                          // tells which part of the wood and the wires is in view
const TG={}; treeG.scene.traverse(o=>{if(o.isMesh)TG[o.name]=o}); const treeGrp=new THREE.Group(); S.add(treeGrp);
{const bark=o=>patch(new THREE.MeshStandardMaterial({map:T('bark_c',1),normalMap:T('bark_n'),roughness:.95,vertexColors:true,color:0xffffff}),'live',{sag:1,glow:5,...o}), w=new THREE.Mesh(TG.treeWood.geometry,bark({veil:VEIL_WOOD}));
 for(const g of [w.geometry,TG.wires.geometry,TG.cords.geometry]){const t=g.attributes.uv1,a=new Float32Array(t.count); for(let i=0;i<t.count;i++)a[i]=t.getX(i); g.setAttribute('aSag',new THREE.BufferAttribute(a,1)); g.deleteAttribute('uv1')}
 treeGrp.add(new THREE.Mesh(TG.wires.geometry,patch(new THREE.MeshStandardMaterial({color:0x16301c,roughness:.45}),'live',{sag:1,glow:.8,veil:VEIL_TWIG}))); treeGrp.add(new THREE.Mesh(TG.cords.geometry,patch(new THREE.MeshStandardMaterial({color:0xe2b45c,metalness:.6,roughness:.42}),'live',{sag:1,glow:1.6,veil:VEIL_TWIG})));      // the loops the ornaments hang from
 w.customDepthMaterial=sagDepth(sag.U); w.castShadow=w.receiveShadow=true; treeGrp.add(w); slabs=createSlabs(treeGrp.children.filter(o=>o.isMesh),.3,quality.lite&&cubeOf); wood=()=>quality.lite?splitNear(w,bark(),U,sag.lowest):()=>{}}
const FROND={frond:1,sag:1,glow:5.6}, needleMat=o=>patch(new THREE.MeshStandardMaterial({color:new THREE.Color(.84,.78,.98),vertexColors:true,roughness:.52,side:THREE.DoubleSide}),'live',{...FROND,...o});
const tags=L=>new THREE.InstancedBufferAttribute(new Float32Array(L.map(t=>t??0)),1);   // which limb each instance hangs on
const HUBS=quality.lite?{hub:VEIL_TWIG}:{};              // phones sort the needles in the way first: see veil.js
const needles=createNeedles({fronds:tree.fronds,sagS:sag.U.sagS.value,geometry:(v,l)=>TG[`frond${v}_${l}`].geometry,near:needleMat({near:1}),far:needleMat(),nearSoft:needleMat({near:1,veil:VEIL_TWIG,...HUBS}),farSoft:needleMat({veil:VEIL_TWIG,...HUBS}),...(quality.lite?{nearWhole:needleMat({near:1,...HUBS}),farWhole:needleMat(HUBS)}:{}),U,parent:treeGrp,center:TC});
// tree self-shadowing comes from an invisible, light-weight caster (every 3rd frond, fewer on phones)
for(let v=0;TG[`frond${v}_3`];v++){const L=tree.fronds.filter((f,i)=>f[0]===v&&i%quality.casters===0),im=new THREE.InstancedMesh(TG[`frond${v}_3`].geometry.clone().setAttribute('aSag',tags(L.map(f=>f[14]))),new THREE.MeshBasicMaterial({colorWrite:false,depthWrite:false,side:THREE.DoubleSide}),L.length),m=new THREE.Matrix4(); L.forEach((f,i)=>im.setMatrixAt(i,m.set(f[2],f[3],f[4],f[11],f[5],f[6],f[7],f[12],f[8],f[9],f[10],f[13],0,0,0,1))); im.customDepthMaterial=sagDepth(sag.U); im.castShadow=true; im.frustumCulled=false; im.renderOrder=-1; im.count=0; im.onBeforeShadow=()=>{im.count=L.length}; im.onAfterShadow=()=>{im.count=0}; treeGrp.add(im)}   // drawn in the shadow pass only
const glassy=[], ORN={red:[0xc01018,.11,.94],gold:[0xf4be58,.09,1],blue:[0x1c4ed0,.11,.94],green:[0x1d6248,.11,.94],wood:[0xb48c60,.75,0],champ:[0xe6cfae,.20,1]};
{const by={}; for(const o of tree.orn)(by[o.k+'|'+o.col]??=[]).push(o); const M=new THREE.Matrix4(),q=new THREE.Quaternion(),caps=[],capOn=[],capOf=[];
 for(const k in by){const [kind,c]=k.split('|'),[hex,r,mt]=ORN[c],mat=patch(new THREE.MeshPhysicalMaterial({color:hex,roughness:r,metalness:mt,clearcoat:mt&&mt<1?1:0,clearcoatRoughness:.13}),'live',{glow:.7,sag:'hang',...(kind==='wstar'?{}:{mirror:1})}),im=new THREE.InstancedMesh(TG[kind+'__body'].geometry.clone().setAttribute('aSag',tags(by[k].map(o=>o.on))).setAttribute('aOrn',tags(by[k].map(o=>tree.orn.indexOf(o)))),mat,by[k].length);
  by[k].forEach((o,i)=>{q.setFromAxisAngle(V(0,1,0),o.a);const p=V(...o.p);if(kind==='wstar')p.y-=o.s;im.setMatrixAt(i,M.compose(p,q,V(o.s,o.s,o.s)));if(kind!=='wstar'){caps.push(M.clone());capOn.push(o.on);capOf.push(tree.orn.indexOf(o))}}); im.customDepthMaterial=sagDepth(sag.U,true); im.castShadow=im.receiveShadow=true; im.computeBoundingSphere(); treeGrp.add(im); glassy.push({mesh:im,items:by[k].map(o=>tree.orn.indexOf(o))})}
 const cap=new THREE.InstancedMesh(TG.cap__body.geometry.clone().setAttribute('aSag',tags(capOn)),sagging(new THREE.MeshStandardMaterial({color:0xd9b060,metalness:1,roughness:.3,side:THREE.DoubleSide}),sag.U,true),caps.length); caps.forEach((m,i)=>cap.setMatrixAt(i,m)); treeGrp.add(cap); glassy.push({mesh:cap,items:capOf})}
// fairy lights: glass with a hot core, in a green plastic socket. Both tilt a little around the point where the wire comes in
const hot=sagging(new THREE.MeshBasicMaterial({color:0xffffff}),sag.U,true); hot.alphaToCoverage=true; {const f=hot.onBeforeCompile; hot.onBeforeCompile=s=>{f(s); Object.assign(s.uniforms,{foldA:U.foldA,foldB:U.foldB,foldK:U.foldK,foldW:U.foldW,wave:U.wave});
 s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nattribute float aHue;varying float vHue;varying vec3 vBn,vBv,vBw;varying float vBh;').replace('#include <project_vertex>','#include <project_vertex>\nvHue=aHue;vBw=(modelMatrix*instanceMatrix*vec4(transformed,1.)).xyz;vBn=normalMatrix*mat3(instanceMatrix)*normal;vBv=-mvPosition.xyz;vBh=position.y;');
 s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying float vHue;varying vec3 vBn,vBv,vBw;varying float vBh;\n'+WAVE+HUE+VEIL).replace('#include <opaque_fragment>',`diffuseColor.a*=veiled(veil(vBw,${VEIL_TWIG}));float bn=clamp(dot(normalize(vBn),normalize(vBv)),0.,1.),core=pow(bn,9.)*smoothstep(.0005,.006,vBh)*smoothstep(.0175,.012,vBh);
  vec3 lampC=hueOf(vHue),glassC=vHue<.5?mix(vec3(.80,.26,.05),vec3(1.25,.55,.15),bn):lampC*mix(.22,.50,bn),hotC=vHue<.5?vec3(7.,3.9,1.5):lampC*.7;outgoingLight=glassC+hotC*core*waveAt(vBw.y);outgoingLight+=(vHue<.5?vec3(.5):vec3(.12))*pow(1.-bn,4.);\n#include <opaque_fragment>`)}; hot.customProgramCacheKey=()=>'fairy'}
const SOCK=.022, GLASS=.0092; let cullBulbs; /* length of a socket, and how far up the glass its middle is */ {const on=()=>tags(tree.bulbs.map(b=>b[3])),n=tree.bulbs.length,bulb=new THREE.InstancedMesh(TG.bulb__body.geometry.clone().setAttribute('aSag',on()).setAttribute('aHue',tags(tree.hue)),hot,n),sock=new THREE.InstancedMesh(TG.socket__body.geometry.clone().setAttribute('aSag',on()),patch(new THREE.MeshStandardMaterial({color:0x1d4a2a,roughness:.38}),'live',{sag:'hang',glow:1.2,veil:VEIL_TWIG}),n);
 const M=new THREE.Matrix4(),q=new THREE.Quaternion(),e=new THREE.Euler(),one=V(1,1,1),mid=[]; tree.bulbs.forEach((b,i)=>{const h=k=>{const x=Math.sin(i*k)*43758.5;return x-Math.floor(x)}; q.setFromEuler(e.set((h(12.9)-.5)*.9,h(3.7)*6.28,(h(78.2)-.5)*.9)); const p=V(0,SOCK,0).applyQuaternion(q); M.compose(p.add(V(b[0],b[1]-SOCK,b[2])),q,one); bulb.setMatrixAt(i,M); sock.setMatrixAt(i,M); mid.push([...V(0,GLASS,0).applyMatrix4(M).toArray(),b[3]])}); sock.receiveShadow=true; treeGrp.add(bulb,sock,createHalos(mid,tree.hue,U,sag.U)); cullBulbs=createCull([bulb,sock],.3)}
const ghosts=createGhosts(treeGrp,U); wood=wood();           // after the ghosts, which look for what dissolves
const tinsel=createTinsel(tree.tinsel,patch(new THREE.MeshStandardMaterial({color:0xdfe4ea,metalness:1,roughness:.24,side:THREE.DoubleSide}),'live',{tinsel:1,sag:1,glow:.35,fold:'vec3(-.035,0.,0.),vec3(.035,0.,0.),.06,.13'}),treeGrp);
// ---------------- lights for the tree + squirrel (the room itself is baked) ----------------
const rim=new THREE.DirectionalLight(0x86aaff,.30); rim.position.set(1.5,3,-5); S.add(rim);
const fill=new THREE.PointLight(0xffdcb8,.10,2.2,2); S.add(fill);   // follows the squirrel; baked surfaces ignore it
// ---------------- fire ----------------
const FP=yup(lights.fire), flameMat=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,uniforms:{t:U.time,s:{value:0}},vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:`varying vec2 u;uniform float t,s;float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}float fb(vec2 p){return .55*n(p)+.28*n(p*2.1+7.)+.17*n(p*4.3+3.);}
 void main(){vec2 p=u;float q=fb(vec2(p.x*4.+s*9.,p.y*2.6-t*1.7+s*5.));p.x+=(q-.5)*.34*p.y;float w=abs(p.x-.5)*2.;float tong=.42+.58*n(vec2(p.x*5.+s*13.,t*.9+s*3.));float b=(1.-w*w)*tong-p.y+(q-.5)*.75*p.y;b*=smoothstep(0.,.10,u.y);float a=smoothstep(.02,.42,b);vec3 c=mix(vec3(1.5,.22,.02),vec3(3.6,1.55,.35),smoothstep(.08,.55,b));c=mix(c,vec3(4.2,2.9,1.2),smoothstep(.45,.85,b));gl_FragColor=vec4(c*a*.62,a);}`});
[[0,.0,.62,.50,0],[-.10,.07,.46,.40,.35],[.12,.06,.46,.44,.7],[.02,-.08,.52,.34,1.1]].forEach(([x,z,w,h,s])=>{const m=flameMat.clone();m.uniforms.t=U.time;m.uniforms.s={value:s};const f=new THREE.Mesh(new THREE.PlaneGeometry(w,h),m);f.position.set(FP.x+x,.19+h/2,FP.z+z+.03);f.rotation.y=(s-.5)*.35;S.add(f)});
// ---------------- squirrel ----------------
const SC=tree.scale, sq=sqG.scene; sq.scale.setScalar(SC); S.add(sq); let skinned; sq.traverse(o=>{if(o.isMesh){o.castShadow=o.receiveShadow=true;o.frustumCulled=false;o.material.color.setRGB(1.06,1.38,1.42);/* offsets the warm room light so the fur stays russet */patch(o.material,'live',{glow:2.6,deep:.45,coat:1});if(o.isSkinnedMesh)skinned=o}});
const fur=addHair(skinned);
refl=createReflections({renderer:R,scene:S,squirrel:sq,lights:[key,rim,fill],fur,orn:tree.orn,sag,center:tree.center,mirrors:quality.mirrors});
mirror=createTreeMirror({renderer:R,scene:S,tree,group:treeGrp,key:key.position,U,size:quality.lite?256:512,looks:[c=>needles.update(c,1),c=>tinsel.update(c,1),c=>cullBulbs(c),c=>cullOrn(c),c=>slabs(c)]});
coat=createCoatLight({bulbs:tree.bulbs,hues:tree.hue.map(h=>h?HUES[h]:null),orn:tree.orn,where:refl.where,tint:o=>new THREE.Color(ORN[o.col][0]).toArray()});
const glass=createGlass({orn:tree.orn,list:glassy,where:refl.where,U,parent:treeGrp}), cullOrn=createOrnamentCull(glassy,.3);
const occB=[['Hips',.17],['Chest',.15],['Head',.18],['Tail2',.10],['Tail4',.15],['HandL',.055],['HandR',.055],['ToesL',.065],['ToesR',.065]].map(([n,r])=>[sq.getObjectByName(n),r*SC]);
const grip=createGrip({squirrel:sq,scale:SC}), teeter=createTeeter({squirrel:sq,scale:SC}), feet=createFeet({animal:sq,ground}), onFloor=m=>m?.fall&&!m.grab&&m.phase>2&&m.phase<6;
const mix=new THREE.AnimationMixer(sq), act={}; for(const c of sqG.animations)act[c.name]=mix.clipAction(c); for(const n of['JumpStart','Land']){act[n].setLoop(THREE.LoopOnce);act[n].clampWhenFinished=true}
let cur; function play(n,fade=.15){if(cur===act[n])return;const a=act[n];a.reset().setEffectiveWeight(1).play();if(cur)a.crossFadeFrom(cur,fade,false);cur=a}
const wp=V(0,0,0),wg=V(0,0,0);                         // where the player's camera wants to be, and what it looks at
const finale=createFinale({axis:TIP,star:V(TIP.x,TIP.y+.034,TIP.z)});                     // the ending
const player=createPlayer({finale,tree,gifts:lights.gifts,sag,scale:SC,scene:S,spot:U.spot.value,others:U.others.value,play:(n,fade,ts)=>{play(n,fade);cur.timeScale=ts}});
player.cam=cam;
const cat=createCat({gltf:catG,scene:S,patch,tree,gifts:lights.gifts,lights,sag,player,squirrel:sq,U,quality});
function control(dt){player.update(dt,sq);U.foldW.value+=((player.st.move?.fall?1:0)-U.foldW.value)*(1-Math.exp(-dt*7));wp.copy(player.camPos);wg.copy(player.look)}
const hint=document.getElementById('hint'), win=createWin({scene:treeGrp,tip:TIP,U,ending:document.getElementById('ending'),again:()=>player.start(),down:()=>player.descend(),turn:()=>lookout.go(lookout.place==='room'?'squirrel':'room')});
const lookout=createLookout({cam,canvas:R.domElement,player,squirrel:sq,axis:TIP,changed:(place,first)=>win.look(place,first)});      // looking around after the ending
addEventListener('keydown',e=>{if(!e.metaKey&&!e.ctrlKey&&!e.altKey&&player.key(e.code,true))e.preventDefault()});
addEventListener('keyup',e=>player.key(e.code,false)); addEventListener('blur',()=>player.release());
let grab=false, free=99, was=null;                      // free: seconds since the camera was last dragged
const turned=()=>[orb.getAzimuthalAngle(),orb.getPolarAngle(),orb.getDistance()];
orb.addEventListener('start',()=>{grab=true;was??=[free,...turned()]}); orb.addEventListener('end',()=>{grab=false;if(!was)return;const [f,...a]=was,b=turned();was=null;free=a.some((x,i)=>Math.abs(x-b[i])>.01)?0:f});      // a tap leaves the camera alone
if(HANDHELD)orb.enablePan=false; const touch=createTouch({player,cam,orbit:orb,canvas:R.domElement,body:sq,now:HANDHELD});
// ---------------- render loop ----------------
const comp=new EffectComposer(R,new THREE.WebGLRenderTarget(1,1,{type:THREE.HalfFloatType,depthBuffer:false}));
const view=new ScenePass(S,cam), focus=new FocusPass(view,quality.lite), reaching=[];
sq.traverse(o=>{if(o.isBone)reaching.push(o)});
const glitter=new GlitterPass(player.glitter,view), output=new OutputPass(), bloom=new UnrealBloomPass(new THREE.Vector2(256,256),.30,.55,1.15);
for(const pass of [view,focus,glitter,bloom,output])comp.addPass(pass);
let setSamples=sampleSettings(R.getContext()), furHeight;
const fit=()=>{
 const pr=quality.ratio(innerWidth,innerHeight);
 furHeight=quality.furHeight(innerWidth,innerHeight);
 fur.minimum=quality.minFurLayers;
 setSamples(view.target,quality.samples);
 setSamples(refl.rt,quality.tile<192?2:quality.samples);
 refl.configure(quality);
 bloom.enabled=quality.glow;
 R.setPixelRatio(pr);R.setSize(innerWidth,innerHeight);comp.setPixelRatio(pr);comp.setSize(innerWidth,innerHeight);cam.aspect=innerWidth/innerHeight;player.back=cam.aspect<.75?1.28:1;cam.fov=(cam.aspect<1?62:42)+8;cam.updateProjectionMatrix()}; addEventListener('resize',()=>{quality.reset();fit()});
const GOAL='Climb to the star at the top of the tree', TOLD=5; let telling=0;      // the first hint, before those about how to steer, and for how long (seconds)
const LESS=.2;                                          // how much of the blur is left by the squirrel after the ending; in the room there is none
const HOLD=4;                                           // seconds of walking before a view that was dragged drifts back
const tmp=V(0,0,0),prev=V(0,0,0), BX=[-3.8,3.8,.12,4.3,-3.45,3.45]; let time=0;
let fc=0; R.shadowMap.autoUpdate=false; function step(dt){R.shadowMap.needsUpdate=fc++%quality.every===0;time+=dt;U.time.value=time;const fl=.82+.11*Math.sin(time*9.1)+.07*Math.sin(time*23.7+1)+.05*Math.sin(time*4.3);U.fire.value=fl;
 control(dt); U.othersN.value=player.lit; U.around.value=player.offer?.55:0; const fin=player.st.fin; win.update(dt,fin,player.st.won); orb.enabled=!player.st.won; if(!orb.enabled){grab=false;free=99} U.foldK.value=lookout.on||lookout.near?lookout.near:1-player.wide;
 focus.blur=THREE.MathUtils.lerp(1,LESS*lookout.near,THREE.MathUtils.smoothstep(fin,WORDS-1.5,END));
 teeter.undo(); grip.undo(); feet.undo(); mix.update(dt); finale.pose(fin,sq,skinned.skeleton); grip.update(dt,player.st); teeter.update(dt,player.st); if(onFloor(player.st.move)){sq.updateMatrixWorld(true);feet.update()} sq.updateMatrixWorld(true); cat.update(dt,cam); occB.forEach(([b,r],k)=>{b.getWorldPosition(tmp);U.occ.value[k].set(tmp.x,tmp.y,tmp.z,r)});
 prev.copy(orb.target);orb.target.copy(wg);cam.position.add(prev.sub(wg).negate()); // dragging orbits the squirrel; the camera drifts back afterwards
  // and only once the squirrel moves on: sitting still, the view stays where it was put
  free=grab?0:free+(free<HOLD&&!player.st.v&&!player.st.w&&!player.st.move?0:dt); if(free>HOLD){cam.position.lerp(wp,free>HOLD+5?1:1-Math.exp(-dt*(free-HOLD)*1.2)); const d=cam.position.distanceTo(wg);if(free<HOLD+5&&d<.45)cam.position.sub(wg).setLength(.45).add(wg)}
 orb.update(); cam.position.x=THREE.MathUtils.clamp(cam.position.x,BX[0],BX[1]);cam.position.y=THREE.MathUtils.clamp(cam.position.y,BX[2],BX[3]);cam.position.z=THREE.MathUtils.clamp(cam.position.z,BX[4],BX[5]); lookout.update(dt);
 fill.position.copy(cam.position).sub(sq.position).setLength(.32).add(sq.position); fill.position.y+=.06;
 U.foldA.value.copy(cam.position); U.foldB.value.copy(sq.position).y+=.09; glass.update(dt); ghosts(); wood(); coat.update(tmp.copy(sq.position).setY(sq.position.y+.07)); fur.lod(cam,quality.fur,furHeight); needles.update(cam,quality.detail,quality.twigs); cullBulbs(cam); cullOrn(cam); slabs(cam); focus.on(sq.position,dt,cat.up||cat.job&&player.st.move?.wide?cat.group.position:null,reaching); tinsel.update(cam,quality.tinsel??quality.detail); refl.update(dt,cam);
 touch.update(); telling=Math.max(0,telling-dt); const h=telling&&!player.st.fin&&player.st.slip<.15?GOAL:touch.on?touch.tip:player.hint(false); if(hint.textContent!==h)hint.textContent=h;
 comp.render(dt)}
R.info.autoReset=false; const clk=new THREE.Clock();let paused=false,frames=0,acc=0,fps=0;
const recover=createRecovery({canvas:R.domElement,player,lost(){if(quality.lite&&!document.hidden){quality.lower();fit()}},rebuild(){setSamples=sampleSettings(R.getContext());fit();light();mirror.take();fc=0;step(1/60);clk.getDelta();frames=acc=0}});      // lost while playing: probably short of memory, so draw less from now on
fit(); player.start(); if(new URLSearchParams(location.search).has('top'))player.nearTop(); recover.resume(); control(0); cam.position.copy(wp); orb.target.copy(wg);
// Behind the loading bar: draw everything once, hidden things such as the cat too, so that nothing has to be prepared in the middle of play. Then find a level this phone can manage
const breathe=()=>new Promise(r=>setTimeout(r,20)), px=new Uint8Array(4), finish=()=>{const g=R.getContext();g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,px)};
const shaders=warmUp({renderer:R,scene:S,cam,composer:comp,target:view.target});      // they get ready while the last pictures arrive
await loading.ready(); await shaders.ready(f=>loading.part('shaders',f)); cam.layers.disable(0); step(1/60); cam.layers.enable(0);      // everything in its place, but nothing drawn yet except the passes after the scene
{const hidden=[],culled=[],draw=paint=>()=>{R.shadowMap.needsUpdate=true;paint();R.setRenderTarget(null);finish()}; S.traverse(o=>{if(!o.visible&&!o.isLight){hidden.push(o);o.visible=true}if(o.frustumCulled){culled.push(o);o.frustumCulled=false}});
 await drawInParts({renderer:R,scene:S,draw:draw(()=>view.render(R)),progress:f=>loading.part('draws',f)}); for(const o of hidden)o.visible=false;
 await drawInParts({renderer:R,scene:S,root:treeGrp,draw:draw(()=>{R.setRenderTarget(mirror.rt,0);R.clear();R.render(S,cam)}),progress:f=>loading.part('mirror',f)}); for(const o of culled)o.frustumCulled=true}      // the picture in the ornaments is of another kind, which the driver prepares for separately
mirror.take(); await breathe();
if(quality.lite)for(;;){const n=quality.every*2; step(1/60); finish(); const t=performance.now(); for(let i=0;i<n;i++)step(1/60); finish(); if(!quality.tooSlow((performance.now()-t)/n))break; fit(); await breathe()}
for(let i=0;i<3;i++){step(1/60);finish();await new Promise(requestAnimationFrame)} info.textContent=''; loading.done(); telling=TOLD; clk.getDelta();
const timings=new URLSearchParams(location.search).has('profile')?profile(R,refl,{scene:view,focus,glitter,bloom,output}):null;
R.setAnimationLoop(()=>{const dt=clk.getDelta();if(paused||recover.lost)return;
 frames++;acc+=dt;if(dt>.5)frames=acc=0;                 // back from another tab
 if(acc>1){fps=frames/acc;frames=acc=0;if(time>4&&quality.watch(fps,!!(player.st.move||player.st.v)))fit();
  info.textContent=`${Math.round(fps)} fps · detail level ${quality.step+1} · ${(R.info.render.triangles/1e6).toFixed(1)} M triangles drawn${quality.lite?'':' · drag to look around'}`}
 R.info.reset();timings?.begin(dt);step(Math.min(dt,.05));timings?.end()});
window.dbg={timings,ghosts,coat,cullBulbs,finale,grip,teeter,feet,onFloor,win,lookout,recover,player,cat,tinsel,refl,mirror,sag,fur,THREE,S,sq,mix,act,cam,orb,R,comp,bloom,key,tree,step,needles,focus,glass,quality,touch,U,skinned,room,lights,pause:v=>paused=v,get fps(){return fps}};
}
main();
