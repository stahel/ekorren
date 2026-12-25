// How much to draw. Computers start with everything, and go down a few levels if they turn out to be slow; phones and tablets start on a lighter
// setting that moves up and down its own scale with the frame rate. Add ?quality=low or ?quality=high to the address to choose which of the two.
import * as THREE from 'three';
const asked = new URLSearchParams(location.search).get('quality');
export const HANDHELD = matchMedia('(pointer: coarse)').matches || /Android|iPhone|iPad|Mobile/.test(navigator.userAgent), LITE = asked ? asked === 'low' : HANDHELD;

// detail, tinsel: how close by needles and tinsel get simpler. twigs: how close by sprays lose their twigs, which shows much more.
// tile, wool and interval apply only to the squirrel in the ornaments.
// The lightest levels save on the squirrel's strands and the resolution, and keep the needles and the glow: those show more. Distance and pixel size
// limit the strands too. fur: share of the strands. coat: the fewest there are, in layers out of 40.
const STEPS = [
  {mp: 1.5,  fur: .3,  coat: 8,   detail: .75, twigs: 1,  tinsel: .75, samples: 4, glow: true,  tile: 192, wool: 5, interval: 2},
  {mp: 1.15, fur: .3,  coat: 8,   detail: .6,  twigs: .9, tinsel: .6,  samples: 4, glow: true,  tile: 160, wool: 4, interval: 2},
  {mp: .85,  fur: .24, coat: 5.5, detail: .6,  twigs: .9, tinsel: .5,  samples: 2, glow: true,  tile: 128, wool: 4, interval: 4},
  {mp: .65,  fur: .18, coat: 4,   detail: .6,  twigs: .9, tinsel: .45, samples: 2, glow: true,  tile: 128, wool: 3, interval: 4},
  {mp: .565, fur: .15, coat: 3.5, detail: .6,  twigs: .9, tinsel: .3,  samples: 2, glow: true,  tile: 96,  wool: 3, interval: 4}];
const DESK = [
  {mp: Infinity, most: 1.5,  fur: 1,   detail: 1,  samples: 4, glow: true,  tile: 256, wool: 6, interval: 2},
  {mp: 4,        most: 1.5,  fur: .35, detail: .7, samples: 4, glow: true,  tile: 224, wool: 5, interval: 2},
  {mp: 2.8,      most: 1.25, fur: .3,  detail: .5, samples: 4, glow: true,  tile: 192, wool: 4, interval: 2},
  {mp: 1.8,      most: 1,    fur: .25, detail: .4, samples: 2, glow: true,  tile: 160, wool: 4, interval: 4}];

// Both HDR targets use alpha-to-coverage. Keep the next higher sample count
// when the driver has no 2x mode. Rebuild attachments even at unchanged size.
export function sampleSettings(gl) {
  const counts = format => Array.from(gl.getInternalformatParameter(gl.RENDERBUFFER, format, gl.SAMPLES) ?? []);
  const depth = counts(gl.DEPTH_COMPONENT24);
  const supported = counts(gl.RGBA16F).filter(n => n >= 2 && depth.includes(n)).sort((a,b) => a-b);
  return (target, wanted) => {
    const samples = supported.find(n => n >= wanted) ?? supported.at(-1) ?? 4;
    if (target.samples === samples) return;
    target.dispose();
    target.samples = samples;
  };
}

const SLUGGISH = 42, HELPS = 1.08;                            // computers step down below this many frames per second, but only stay there if it gets this much faster
const SLOW = 25, FAST = 50, CRAWL = 18;                       // frames per second that make it step down or up, and that make it start a level lower. A phone in low-power mode stops at 30, which is fine
const ROOM = 40, SOON = 10, AGAIN = 60;                       // phones above ROOM frames per second have power to spare: up a level after SOON seconds. If that level was too slow before, after AGAIN seconds, and twice as long for each further time
const SPARE = 2;                                              // phones only go above this step (detail level 3), and stay there, while they manage ROOM frames per second
const LAST = 20;                                              // the lightest level looks the worst and saves little, so a phone only goes there below this many frames per second
const TRY = [15, 45, 120, 300], DROP = 5;                          // many phones never get to FAST, and some stop at 30. So after TRY[0] seconds above SLOW it tries a level up. A level that was too slow once gets
                                                              // another try after TRY[1] seconds, then TRY[2], and so on: jumping back and forth shows more than a lower level. DROP: seconds in a row below SLOW before it goes down. A hitch of three seconds can touch four of them, and is let pass
const HELD = 30;                                              // a phone that has managed a level for this many seconds can manage it: slowing down after that is a passing thing, and doesn't count against the level
const CHECK = 5, WORSE = .85;                                  // seconds at a lighter level before a phone judges whether that made it HELPS times faster. If not, something else holds it back: it returns, and only goes down again below this share of the speed it had
const SETBACK = 5;                                            // how many of those seconds a slow one costs, so that a single hitch does not start the count again

export const quality = {
  lite: LITE, step: 0, fur: 1, detail: 1,
  shadow: LITE ? 1024 : 2048, every: LITE ? 4 : 2, mirrors: LITE ? 2 : 6, casters: LITE ? 6 : 3, aniso: LITE ? 4 : 16,      // every: frames between two shadow maps; mirrors: ornaments that show the squirrel; casters: one in this many sprays casts a shadow
  slow: 0, fast: 0, top: 0, was: 0, settledAt: 0, cooldown: 0, retry: 0, steady: 0, held: 0, failed: [], sunk: 0, before: 0, check: 0, gained: 0, back: false, floor: 0,      // steady: seconds that were fast enough; held: seconds at this level; failed: how many times each level was too slow; sunk: the slow samples added up; before: frames per second before it went down; check, gained: seconds left until that is judged, and the samples since; back: it did not help, so return; floor: where to go down after that
  use(i) { this.step = i; Object.assign(this, (LITE ? STEPS : DESK)[i]); },
  /** Pixels per CSS pixel for a window of this size */
  ratio(w, h, mp = this.mp) { return Math.min(devicePixelRatio, LITE ? 2 : this.most, Math.sqrt(mp * 1e6 / (w * h))); },
  get minFurLayers() { return this.coat ?? 8; },
  // Size the coat like mobile level 3 on levels 1–3, and level 4 on levels 4–5.
  // Only the strand count uses this reference. The shader still sees the real screen height.
  furHeight(w, h) {
    if (!LITE) return undefined;
    const reference = STEPS[this.step < 3 ? 2 : 3];
    return h * this.ratio(w, h, reference.mp);
  },
  reset() {
    this.slow = this.fast = this.retry = this.settledAt = this.was = this.steady = this.held = this.sunk = this.check = this.floor = 0;
    this.back = false;
    this.failed = [];
    this.cooldown = 1;
  },
  /** One sample per second. Skip the first sample after reallocating render targets.
   * Only a graphics loss sets a permanent limit. Delay retries after a slowdown. moving: whether the squirrel is on its way somewhere, which hides a step up. */
  watch(fps, moving = true) {
    if (this.cooldown) { this.cooldown--; return false; }
    if (this.settledAt) {
      // A capped display may see no benefit from lower settings. Recheck if the load changes.
      if (Math.abs(fps - this.settledAt) < this.settledAt * .15) return false;
      this.settledAt = 0;
    }
    const last = (LITE ? STEPS : DESK).length - 1;
    const low = !LITE ? SLUGGISH : Math.min(this.floor || Infinity, this.step < SPARE ? ROOM : this.step === last - 1 ? LAST : SLOW);
    this.slow = fps < low ? this.slow + 1 : 0;
    this.sunk = this.slow ? this.sunk + fps : 0;
    this.fast = fps > (LITE ? ROOM : FAST) ? this.fast + 1 : 0;
    this.steady = fps >= SLOW ? this.steady + 1 : Math.max(0, this.steady - SETBACK);
    if (this.retry) this.retry--;
    this.held++;
    let next = this.step;
    if (LITE) {
      if (this.steady >= HELD) this.floor = 0;                // no longer held back
      if (this.check) {
        this.gained += fps;
        if (!--this.check && this.gained / CHECK < this.before * HELPS) { this.back = true; this.floor = this.before * WORSE; this.slow = this.sunk = 0; }
      }
      const failed = this.failed[this.step - 1] ?? 0;
      if (this.slow >= DROP) {
        next = Math.min(last, this.step + 1);                 // one at a time: the next one may be enough
        if (next > this.step) {
          this.failed[this.step] = this.held >= HELD ? 0 : (this.failed[this.step] ?? 0) + 1;
          this.before = this.sunk / this.slow; this.check = this.step >= SPARE ? CHECK : 0; this.gained = 0;      // from level 1 to 2 there is little to gain, but 3 is a lot faster
          this.back = false;
        }
      } else if (this.back && this.step > this.top && moving) {
        this.back = false;
        this.failed[--next] = 0;                              // it was not the level's fault
      } else if (this.step > this.top && moving && (this.step > SPARE && this.steady >= (TRY[failed] ?? TRY.at(-1)) || this.fast >= (failed ? AGAIN * 2 ** (failed - 1) : SOON))) --next;
    } else if (this.slow >= 2) {
      if (!this.step) this.was = fps;
      if (this.step < last) {
        next = this.step + 1;
        this.retry = 15;
      } else if (this.was && fps < this.was * HELPS) {
        this.settledAt = this.was;
        next = 0;
      }
    } else if (this.fast >= 6 && !this.retry && this.step > this.top) next--;
    if (next === this.step) return false;
    this.use(next);
    this.fast = this.slow = this.steady = this.held = this.sunk = 0;
    this.cooldown = 1;
    return true;
  },
  /** Before the start: goes down a level, and returns true, if a frame takes far too long (milliseconds). Frames drawn one by one behind the loading bar are slower than in play, so never to the lightest level */
  tooSlow(ms) { if (ms < 1000 / CRAWL || this.step >= STEPS.length - 2) return false; this.use(this.step + 1); return true; },
  lower() { this.reset(); this.top = Math.min(STEPS.length - 1, this.step + 1); this.use(this.top); },
  /** Phones have little memory for graphics: halve the larger textures. The canvas stays in ordinary memory, so that it survives losing the graphics */
  shrink(t) { const m = t.image; if (!LITE || Math.max(m.width, m.height) < 1024) return; const c = document.createElement('canvas'); c.width = m.width / 2; c.height = m.height / 2; const x = c.getContext('2d', {willReadFrequently: true}); x.imageSmoothingQuality = 'high'; x.drawImage(m, 0, 0, c.width, c.height); t.image = c; t.needsUpdate = true; },
};
quality.use(LITE ? SPARE : 0);

/** Attributes are packed from zero. Never request a zero-length WebGL upload. */
export function uploadInstances(attr, count) {
  attr.clearUpdateRanges();
  if (!count) return;
  attr.addUpdateRange(0, count * attr.itemSize);
  attr.needsUpdate = true;
}

/** Leaves out instances that are out of view. meshes share the same places; margin: how far one may reach or sag from its place (metres) */
export function createCull(meshes, margin) {
  const n = meshes[0].count, own = meshes.map(m => ['aSag', 'aHue'].map(k => m.geometry.attributes[k]).filter(Boolean)), src = meshes.map((m, j) => [m.instanceMatrix.array.slice(), own[j].map(a => a.array.slice())]), M = src[0][0], fr = new THREE.Frustum(), pv = new THREE.Matrix4(), last = new THREE.Matrix4(), ball = new THREE.Sphere(new THREE.Vector3(), margin);
  const indices = new Int32Array(n).fill(-1);
  for (const m of meshes) m.frustumCulled = false;
  return cam => {
    pv.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); if (pv.equals(last)) return; last.copy(pv); fr.setFromProjectionMatrix(pv); let k = 0, changed = false;
    for (let i = 0; i < n; i++) { const o = i * 16; ball.center.set(M[o + 12], M[o + 13], M[o + 14]); if (!fr.intersectsSphere(ball)) continue;
      if (indices[k] === i) { k++; continue; }
      indices[k] = i; changed = true;
      meshes.forEach((m, j) => { const [a, s] = src[j], t = m.instanceMatrix.array; for (let q = 0; q < 16; q++) t[k * 16 + q] = a[o + q]; own[j].forEach((a, q) => { a.array[k] = s[q][i]; }); }); k++; }
    meshes.forEach((m, j) => { m.count = k; m.visible = k > 0; if (changed) { uploadInstances(m.instanceMatrix, k); for (const a of own[j]) uploadInstances(a, k); } });
  };
}

/** The same for ornaments, which also cast shadows. The ones in view are moved to the front and only those are drawn, but the shadow map still gets them
 *  all. list: [{mesh, items}], where items has one entry for each instance and keeps its order. margin: how far one on a limb that bends may sag (metres) */
export function createOrnamentCull(list, margin) {
  const fr = new THREE.Frustum(), pv = new THREE.Matrix4(), last = new THREE.Matrix4(), ball = new THREE.Sphere(), m = new THREE.Matrix4();
  const sets = list.map(({mesh, items}) => {
    const all = mesh.count, g = mesh.geometry; g.computeBoundingSphere(); mesh.computeBoundingSphere(); let seen = all;
    mesh.onBeforeShadow = () => { mesh.count = all; }; mesh.onAfterShadow = () => { mesh.count = seen; };
    return {mesh, items, all, g, show(k) { mesh.count = seen = k; }};
  });
  const swap = (a, n, i, j) => { for (let k = 0; k < n; k++) { const x = a[i * n + k]; a[i * n + k] = a[j * n + k]; a[j * n + k] = x; } };
  return cam => {
    pv.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); if (pv.equals(last)) return; last.copy(pv); fr.setFromProjectionMatrix(pv);
    for (const {mesh, items, all, g, show} of sets) {
      const sags = g.attributes.aSag, own = [mesh.instanceMatrix, ...Object.values(g.attributes).filter(a => a.isInstancedBufferAttribute)]; let k = 0, moved = false;
      for (let i = 0; i < all; i++) {
        mesh.getMatrixAt(i, m); ball.copy(g.boundingSphere).applyMatrix4(m); ball.radius += sags.getX(i) ? margin : .01; if (!fr.intersectsSphere(ball)) continue;
        if (i !== k) { for (const a of own) swap(a.array, a.itemSize, i, k); swap(items, 1, i, k); moved = true; } k++;
      }
      if (moved) for (const a of own) a.needsUpdate = true; show(k);
    }
  };
}

/** For the wood and the wires, which are large single meshes: draws only the part between the lowest and the highest spot in view. The triangles are sorted by
 *  height once, so nothing has to be sent to the graphics card. The shadow map still gets everything. margin: how far limbs may sag (metres). sort: gives a number for a place, to put triangles with the same number together within each height */
export function createSlabs(meshes, margin, sort, step = .1) {
  const a = new THREE.Vector3(), fr = new THREE.Frustum(), pv = new THREE.Matrix4(), last = new THREE.Matrix4(), box = new THREE.Box3();
  const sets = meshes.map(mesh => {
    const g = mesh.geometry, P = g.attributes.position, I = g.index.array, n = I.length / 3, slab = new Int32Array(n), low = new Float32Array(n); g.computeBoundingBox(); const base = g.boundingBox.min.y, slabs = [];
    for (let i = 0; i < n; i++) { low[i] = Math.min(P.getY(I[i * 3]), P.getY(I[i * 3 + 1]), P.getY(I[i * 3 + 2])); slab[i] = Math.floor((low[i] - base) / step); }
    const out = new I.constructor(I.length); let at = 0;                           // within a slab the order stays, which the card's cache likes
    const by = []; for (let i = 0; i < n; i++) (by[slab[i]] ??= []).push(i);
    if (sort) { const mid = (i, k) => (P.getComponent(I[i * 3], k) + P.getComponent(I[i * 3 + 1], k) + P.getComponent(I[i * 3 + 2], k)) / 3, key = Float64Array.from({length: n}, (_, i) => sort(mid(i, 0), mid(i, 1), mid(i, 2))); by.forEach(list => list.sort((i, j) => key[i] - key[j])); }
    by.forEach(list => { const b = new THREE.Box3(), start = at; for (const i of list) for (let k = 0; k < 3; k++) { const v = I[i * 3 + k]; out[at++] = v; b.expandByPoint(a.fromBufferAttribute(P, v)); } b.min.y -= margin; b.max.y += margin; slabs.push({b, start, end: at}); });
    g.setIndex(new THREE.BufferAttribute(out, 1));
    const s = {mesh, g, slabs, start: 0, count: Infinity}; mesh.onBeforeShadow = () => g.setDrawRange(0, Infinity); mesh.onAfterShadow = () => g.setDrawRange(s.start, s.count); return s;
  });
  return cam => {
    pv.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); if (pv.equals(last)) return; last.copy(pv); fr.setFromProjectionMatrix(pv);
    for (const s of sets) {
      let start = -1, end = 0; for (const q of s.slabs) if (fr.intersectsBox(box.copy(q.b).applyMatrix4(s.mesh.matrixWorld))) { if (start < 0) start = q.start; end = q.end; }
      s.start = Math.max(start, 0); s.count = end - s.start; s.g.setDrawRange(s.start, s.count);
    }
  };
}
