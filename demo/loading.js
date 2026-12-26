// The loading bar. It follows the bytes of the large files, then the pictures that come after them, the shaders, and the first time everything is drawn.
import * as THREE from 'three';
const MB = {'tree.glb': 4.0, 'room.glb': 1.7, 'squirrel.glb': 1.0, 'cat.glb': .8, 'env.hdr': 1.7, 'tree.json': 1.0}, FILES = .45;      // sizes, about right is enough; the share of the bar for the files
const PARTS = {pictures: [FILES, .58], shaders: [.58, .75], draws: [.75, .93], mirror: [.93, .99]};      // where on the bar the rest begins and ends, by how long each takes on a first visit

const AGAIN = [.5, 1.5, 4];                         // seconds to wait before each new try at a file that didn't arrive

/** Runs get, which returns a promise, and tries again when the connection fails or the server is in trouble. Not when the server says no, as for a missing file: that won't change */
async function patiently(get) {
  for (let n = 0; ; n++) try { return await get(); } catch (e) {
    const status = e?.response?.status;
    if (n >= AGAIN.length || status >= 400 && status < 500 && status !== 408 && status !== 429) throw e;
    await new Promise(r => setTimeout(r, AGAIN[n] * 1000));
  }
}

/** Loads pictures like THREE.TextureLoader, but tries again when the connection fails. The loading bar waits for that too */
export class PatientTextureLoader extends THREE.TextureLoader {
  load(url, onLoad) {
    const t = new THREE.Texture(), M = this.manager, images = new THREE.ImageLoader(M);
    const attempt = n => images.load(n ? `${url}?again=${n}` : url, image => { t.image = image; t.needsUpdate = true; onLoad?.(t); }, undefined, () => {
      if (n >= AGAIN.length) { console.warn('Gave up on ' + url); return; }
      M.itemStart(url); setTimeout(() => { attempt(n + 1); M.itemEnd(url); }, AGAIN[n] * 1000);      // counts as loading while it waits
    });
    attempt(0); return t;
  }
}

export function createLoading() {
  const box = document.getElementById('load'), bar = document.getElementById('bar'), text = document.getElementById('percent'), got = {}, all = Object.values(MB).reduce((a, b) => a + b), M = THREE.DefaultLoadingManager;
  let shown = 0, open = 0, ended = 0, before = 0, files = true, idle = null;
  const show = f => { window.loadedAt = Date.now(); f = Math.min(1, f); if (f <= shown) return; shown = f; const p = Math.round(f * 100); bar.style.transform = `scaleX(${f})`; bar.parentNode.setAttribute('aria-valuenow', p); text.textContent = p + ' %'; };
  const part = (name, f) => { const [a, b] = PARTS[name]; show(a + (b - a) * f); };
  const {itemStart, itemEnd} = M;
  M.itemStart = u => { open++; itemStart(u); };
  M.itemEnd = u => { open--; ended++; itemEnd(u); if (!files) part('pictures', (ended - before) / (ended - before + open)); if (!open) idle?.(); };
  return {
    /** Loads url with a three.js loader, trying again if it doesn't arrive, and reports how it goes */
    load(loader, url) { const n = url.split('/').pop(); return patiently(() => loader.loadAsync(url, e => this.file(n, e.loaded / 1e6))).then(r => { this.file(n, MB[n]); return r; }); },
    /** The same for a JSON file */
    json(url) {
      const n = url.split('/').pop();
      return patiently(async () => { const r = await fetch(url); if (!r.ok) throw Object.assign(Error(n + ' ' + r.status), {response: r}); return r.json(); }).then(j => { this.file(n, 99); return j; });
    },
    file(n, mb) { if (!MB[n]) { window.loadedAt = Date.now(); return; } got[n] = Math.min(mb, MB[n]); show(FILES * Object.values(got).reduce((a, b) => a + b, 0) / all); },
    filesDone() { files = false; before = ended; show(FILES); },
    /** Once every picture has arrived */
    async ready() { if (open) await new Promise(r => { idle = r; }); part('pictures', 1); },
    /** How far one of PARTS has come, 0 to 1 */
    part,
    done() { show(1); box.classList.add('gone'); setTimeout(() => box.remove(), 900); },
  };
}
