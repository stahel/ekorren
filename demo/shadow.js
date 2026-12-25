// The soft shadow of the ceiling light, cheaper. three.js reads the shadow map 16 times for every pixel and blends the answers itself. Here the
// graphics card compares and blends, four neighbours at a time, so 4 reads give the same edge.
import * as THREE from 'three';

const SOFT = `
#ifdef KEY_SHADOW
			{ // three by three texels, sliding with the place: two reads in each direction, placed so that the card's own blending gives every texel its share
			vec2 s = shadowMapSize, p = shadowCoord.xy * s + .5, f = fract(p), b = floor(p) - .5, g = 2. - f, h = 1. + f; vec4 q = vec4(b - 1. + 1. / g, b + 1. + f / h) / s.xyxy;
			shadow = (g.x * g.y * texture(keyShadow, vec3(q.xy, shadowCoord.z)) + h.x * g.y * texture(keyShadow, vec3(q.zy, shadowCoord.z)) + g.x * h.y * texture(keyShadow, vec3(q.xw, shadowCoord.z)) + h.x * h.y * texture(keyShadow, vec3(q.zw, shadowCoord.z))) / 9.;
			}
#else`;
{ // for materials that have been through fast(); others go on as before
  const C = THREE.ShaderChunk, a = C.shadowmap_pars_fragment, from = a.indexOf('SHADOWMAP_TYPE_PCF_SOFT )') + 'SHADOWMAP_TYPE_PCF_SOFT )'.length, to = a.indexOf('#elif defined( SHADOWMAP_TYPE_VSM )');
  C.shadowmap_pars_fragment = '#ifdef KEY_SHADOW\nuniform highp sampler2DShadow keyShadow;\n#endif\n' + a.slice(0, from) + SOFT + a.slice(from, to) + '#endif\n' + a.slice(to);
}

/** Gives the light a shadow map that the card can compare by itself. Returns fast(shader), to call in onBeforeCompile. It works for one light only */
export function createShadow(light) {
  const {x, y} = light.shadow.mapSize, depth = new THREE.DepthTexture(x, y, THREE.UnsignedIntType); depth.compareFunction = THREE.LessEqualCompare; depth.minFilter = depth.magFilter = THREE.LinearFilter;
  light.shadow.map = new THREE.WebGLRenderTarget(x, y, {minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthTexture: depth}); light.shadow.camera.updateProjectionMatrix(); const U = {value: depth};
  return s => { s.uniforms.keyShadow = U; s.fragmentShader = '#define KEY_SHADOW\n' + s.fragmentShader; };
}
