// Touch controls. A finger that lands in the circle around the squirrel moves it; one that lands anywhere else turns the camera
// (OrbitControls in main.js). A finger keeps its job until it is lifted, so one can walk while another looks around. They turn
// up on phones and tablets, or as soon as somebody touches the screen, and go away again when a mouse or the keyboard is used.
import * as THREE from 'three';
import {GIVING} from './player.js';
const CIRCLE = .34, BODY = .18;                    // the circle, and where a tap counts as on the squirrel: radius as a share of the screen's shorter side
const DEAD = 12, REACH = 92, FAST = 62, SLOW = 50;  // pixels from where the finger landed: before the squirrel moves, before that point is dragged along, and where it starts and stops running
const SWERVE = Math.cos(40 * Math.PI / 180);        // the squirrel keeps to its way until the finger points this much elsewhere, so that the camera can swing round meanwhile
const NEAR = 80, STILL = 12, QUICK = 350, PINCH = 250;      // a tap: pixels from the limb that still count, how little and how briefly a finger may move; a second finger this soon makes it a pinch (ms)
const CLOSE = .40;                                 // how near a pinch can bring the camera (metres), with the squirrel still in the picture
const NOTE = 2.5;                                  // how long the answer to a tap stays (seconds)
const TIMES = 2, READ = 1.5;                       // how many times each hint is shown, and how long it has to stay up to count as one of them (seconds)
const TIPS = {walk: 'Drag from the squirrel to walk\nDrag further to run\nDrag anywhere else to look around', leap: 'Tap the squirrel to leap', other: 'Tap a glowing branch to choose it', more: 'Look around for more options', up: 'Drag up to climb', higher: 'Tap the squirrel to leap higher', none: 'No branch within reach from here'};
const ONCE = [TIPS.up, GIVING], GLIMPSE = .5;       // so obvious that once is enough, and how long that has to be up (seconds)

export function createTouch({player, cam, orbit, canvas, body, now}) {
  const api = {on: false, tip: '', update() {}}, st = player.st;
  if (now) start(); else addEventListener('pointerdown', function first(e) { if (e.pointerType !== 'touch') return; removeEventListener('pointerdown', first, true); start()(e); }, true);
  return api;

  function start() {
    api.on = true; orbit.minDistance = CLOSE; document.body.classList.add('touch');
    const add = (id, html = '') => { const d = document.createElement('div'); d.id = id; d.innerHTML = html; d.setAttribute('aria-hidden', 'true'); document.body.append(d); return d; };
    const ring = add('ring', '<i></i>'), knob = ring.firstChild;
    const v = new THREE.Vector3(), w = new THREE.Vector3(), f = {p: new THREE.Vector3(), n: new THREE.Vector3(), t: new THREE.Vector3()}, mid = new THREE.Vector2();
    const seen = (p, o) => { v.copy(p).project(cam); if (v.z > 1) return false; o.set((v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight); return true; };
    const size = () => Math.min(innerWidth, innerHeight), {clamp} = THREE.MathUtils;
    /** The middle of the circle: the squirrel, or the nearest place well inside the screen, so that it can always be reached */
    const middle = () => { w.copy(body.position).y += .07; if (!seen(w, mid)) mid.set(innerWidth / 2, innerHeight / 2); const r = size() * BODY; mid.set(clamp(mid.x, r, innerWidth - r), clamp(mid.y, r, innerHeight - r)); };

    // ---- which finger does what ----
    const fingers = new Map(); let walker = null, passing = false, leapt = false, chosen = false, walked = 0, note = 0;      // passing: a finger is being handed over to the camera
    const drop = p => { if (walker === p) { walker = null; player.steer(0); } };
    function down(e) {
      if (!passing) api.on = e.pointerType !== 'mouse';
      if (passing || e.pointerType === 'mouse' || e.target !== canvas) return;
      if (walker && !walker.moved && e.timeStamp - walker.t < PINCH) {                   // two fingers at once: a pinch, so both belong to the camera
        const p = walker; drop(p); p.walks = false; passing = true;
        canvas.dispatchEvent(new PointerEvent('pointerdown', {pointerId: p.id, pointerType: 'touch', isPrimary: p.primary, clientX: p.x, clientY: p.y, bubbles: true, cancelable: true})); passing = false;
        fingers.set(e.pointerId, {id: e.pointerId}); p.tap = false; return;
      }
      middle(); const d = Math.hypot(e.clientX - mid.x, e.clientY - mid.y), alone = !fingers.size || !!walker?.moved;
      const p = {id: e.pointerId, primary: e.isPrimary, t: e.timeStamp, x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY, ox: e.clientX, oy: e.clientY, tap: alone, moved: false, onBody: d < size() * BODY, walks: !walker && !st.won && d < size() * CIRCLE};
      if (!alone) for (const o of fingers.values()) o.tap = false;
      fingers.set(p.id, p); if (p.walks) { walker = p; Object.assign(p, {ux: 0, uy: 0, want: 0, aimed: false, run: false, edge: null, dead: false}); e.stopPropagation(); }
    }
    function move(e) {
      const p = fingers.get(e.pointerId); if (!p) return; p.x = e.clientX; p.y = e.clientY; if (Math.hypot(p.x - p.x0, p.y - p.y0) > STILL) p.moved = true; if (!p.walks) return; e.stopPropagation();
      const dx = p.x - p.ox, dy = p.y - p.oy, l = Math.hypot(dx, dy); if (l > REACH) { p.ox = p.x - dx / l * REACH; p.oy = p.y - dy / l * REACH; }      // never far to go to turn round
    }
    function up(e) {
      const p = fingers.get(e.pointerId); if (!p) return; fingers.delete(p.id); if (p.walks) { e.stopPropagation(); drop(p); }
      if (e.type === 'pointerup' && p.tap && !p.moved && e.timeStamp - p.t < QUICK) tapped(p);
    }
    for (const [n, h] of [['pointerdown', down], ['pointermove', move], ['pointerup', up], ['pointercancel', up]]) addEventListener(n, h, true);      // before OrbitControls gets to see them
    addEventListener('keydown', e => { if (/^(Arrow|Shift|Space|Key[WASD]$)/.test(e.code)) api.on = false; }, true);
    addEventListener('blur', () => { if (walker) walker.dead = true; player.steer(0); }); canvas.addEventListener('contextmenu', e => e.preventDefault());

    // ---- walking: which way along the limb or the trunk is the finger pointing? ----
    /** 1 out along the limb or up the trunk, -1 the other way, 'down' from a limb onto the trunk below, 0 stay. x, y: where the finger points, y upwards */
    function way(x, y) {
      const e = st.edge; if (!e.limb) return Math.abs(y) < .35 ? 0 : Math.sign(y);
      const m = cam.matrixWorld.elements, t = e.at(st.s, f).t, flat = Math.hypot(m[8], m[10]) || 1;
      let a = t.x * m[0] + t.y * m[1] + t.z * m[2], b = t.x * m[4] + t.y * m[5] + t.z * m[6]; if (m[9] > -.15) b -= .3 * (t.x * m[8] + t.z * m[10]) / flat;      // as it lies on the screen; seen end on, away from the camera counts as up
      const l = Math.hypot(a, b) || 1, out = (a * x + b * y) / l;
      if (st.s >= player.near) return Math.abs(out) < .2 ? st.dir : Math.sign(out);
      // by the trunk there are more ways to go: the one closest to where the finger points
      const ways = [[out + (st.dir > 0 || !e.up ? .3 : 0), 1], [-out, -1], [y + (st.dir < 0 && e.up ? .3 : 0), -1]]; if (e.down) ways.push([-y, 'down']);
      return ways.reduce((a, b) => b[0] > a[0] ? b : a)[1];
    }
    function walk() {
      const p = walker; if (!p) return; if (st.move?.fall || st.won) p.dead = true;                 // after a fall, lift the finger first
      const dx = p.x - p.ox, dy = p.oy - p.y, l = Math.hypot(dx, dy); if (p.dead || l < DEAD) { p.aimed = p.run = false; p.edge = null; p.crawl = 0; player.steer(0); return; }
      const x = dx / l, y = dy / l; p.run = l > (p.run ? SLOW : FAST);
      if (p.aimed && (st.move || st.edge !== p.edge)) { p.want = st.dir; p.crawl = 0; }                              // from limb to trunk and back: carry on
      if (!st.move && (!p.aimed || x * p.ux + y * p.uy < SWERVE)) { p.want = way(x, y); p.crawl = !st.edge.limb && Math.abs(x) > .5 ? Math.sign(x) : 0; p.aimed = true; p.ux = x; p.uy = y; }
      p.edge = st.edge; player.steer(p.aimed ? p.want : 0, p.run, y < -.35, p.aimed ? p.crawl : 0);
    }

    // ---- tapping: the squirrel or the glowing limb to leap, another limb to choose that one ----
    const a = new THREE.Vector2(), b = new THREE.Vector2(), tap = new THREE.Vector2();
    const far = o => { let m = seen(o.p, a) ? a.distanceTo(tap) * .7 : 1e9; const P = o.to.P; for (let i = 3; i < P.length - 1; i++) if (seen(P[i], a) && seen(P[i + 1], b)) { b.sub(a); const t = THREE.MathUtils.clamp((tap.x - a.x) * b.x + (tap.y - a.y) * b.y, 0, b.lengthSq()) / (b.lengthSq() || 1); m = Math.min(m, a.addScaledVector(b, t).distanceTo(tap)); } return m; };
    function tapped(p) {
      if (st.move || st.won || !st.edge.limb) return; if (!st.target) { note = NOTE; return; } tap.set(p.x, p.y);
      let best = p.onBody ? st.target : null, m = NEAR; if (!best) for (const o of st.targets) { const d = far(o); if (d < m) { m = d; best = o; } } if (!best) { player.pulse(); return; }      // nothing there: show where one can go
      if (best === st.target) { leapt = true; player.key('Space', true); player.key('Space', false); } else { player.choose(best); chosen = true; }
    }

    // ---- what is drawn on top of the game ----
    const inside = o => seen(o.p, a) && a.x > 0 && a.x < innerWidth && a.y > 0 && a.y < innerHeight;
    /** How to leap, until it has been done, and how to choose, until that has */
    const tips = () => { const others = st.targets.filter(o => o !== st.target), near = others.some(inside); return [!leapt && TIPS.leap, !chosen && near && TIPS.other, !chosen && others.length && TIPS.more].filter(Boolean).join('\n'); };
    /** Shows where to drag. Goes as soon as the squirrel moves, and stays away once it has walked for a second in all */
    function circle() {
      const p = walker && !walker.dead ? walker : null, on = api.on && !st.won && !st.move && !st.v && walked < 1; ring.classList.toggle('on', on); if (!on) return; middle();
      const r = size() * CIRCLE; ring.style.width = ring.style.height = 2 * r + 'px'; ring.style.transform = `translate(${mid.x - r}px,${mid.y - r}px)`;
      const x = p ? p.x - p.ox : 0, y = p ? p.y - p.oy : 0, l = Math.hypot(x, y); knob.style.opacity = l < DEAD ? 0 : 1; if (l >= DEAD) knob.style.transform = `translate(-50%,-50%) rotate(${Math.atan2(y, x)}rad) translateX(${r}px)`;
    }
    const times = new Map(), showing = new Map();                  // for each hint: how often it has been shown, and for how long this time
    /** Leaves out the hints that have been shown often enough. The answer to a tap always comes, and so does what to do where the trunk is closed */
    function limit(tip, dt) {
      const warning = api.on && player.hint(true), lines = (warning || tip).split('\n').filter(l => l && (l === TIPS.none || l === warning && l !== GIVING || (times.get(l) ?? 0) < (ONCE.includes(l) ? 1 : TIMES)));
      for (const [l, t] of showing) if (!lines.includes(l)) { showing.delete(l); if (t >= (ONCE.includes(l) ? GLIMPSE : READ)) times.set(l, (times.get(l) ?? 0) + 1); }
      for (const l of lines) showing.set(l, (showing.get(l) ?? 0) + dt); return lines.join('\n');
    }
    let last = performance.now();
    api.update = () => {
      const t = performance.now(), dt = Math.min(.1, (t - last) / 1000); last = t; walk(); if (walker && st.v) walked += dt; note = Math.max(0, note - dt); player.offer = api.on && !st.won && st.fin <= 0; circle();
      api.tip = !api.on || st.move || st.fin > 0 ? '' : walked < 1 ? TIPS.walk : note && !st.target ? TIPS.none : !st.v && st.edge.up && st.dir < 0 && st.s < player.near ? TIPS.up : player.higher() ? TIPS.higher : st.target && !st.v && st.edge.limb ? tips() : '';
      api.tip = limit(api.tip, dt); if (innerHeight < 500) api.tip = api.tip.replaceAll('\n', '  ·  ');                 // a phone on its side has no room for several lines
    };
    return down;
  }
}
