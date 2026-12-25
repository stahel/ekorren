// Phones may drop a page's graphics while another app is in front, or when memory runs short. three.js sends the models and
// pictures to the graphics card again when it is given back; this waits for that, and reloads the page if it never comes.
const KEY = 'squirrel-was-at', WAIT = 5, AGAIN = 30;      // seconds in view without graphics before the page reloads; and seconds after a reload in which it asks first

export function createRecovery({canvas, player, lost, rebuild}) {
  const box = document.createElement('div'); box.id = 'lost'; box.setAttribute('role', 'status'); document.body.append(box);
  let timer = 0, loaded = -1e9, leaving = false;
  const api = {
    lost: false,
    /** Puts the squirrel back where it was, if the page had to reload */
    resume() {
      let was; try { was = JSON.parse(sessionStorage.getItem(KEY)); sessionStorage.removeItem(KEY); } catch {}
      if (!was) return; if (was.reloaded) loaded = performance.now();
      if ((was.reloaded || document.wasDiscarded) && player.limb(was.k)) player.place(was.k, was.s, was.dir);
    },
  };
  const save = reloaded => { const st = player.st; try { if (!st.won) sessionStorage.setItem(KEY, JSON.stringify({k: st.edge.k, s: st.s, dir: st.dir, reloaded})); } catch {} };
  const reload = () => { save(true); leaving = true; location.reload(); };
  const wait = () => {
    clearTimeout(timer); if (!api.lost || document.hidden) return;
    timer = setTimeout(() => { if (performance.now() - loaded > AGAIN * 1000) return reload(); box.textContent = 'The graphics stopped. Tap to reload.'; box.onclick = reload; }, WAIT * 1000);
  };
  document.addEventListener('visibilitychange', () => { if (document.hidden && !leaving) save(false); wait(); });      // the browser may also throw the whole page away
  canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); api.lost = true; player.release(); lost(); box.textContent = 'Bringing the picture back…'; box.className = 'on'; wait(); });
  canvas.addEventListener('webglcontextrestored', () => { clearTimeout(timer); api.lost = false; rebuild(); box.className = ''; box.onclick = null; });
  return api;
}
